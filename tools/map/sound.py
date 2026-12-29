#!/usr/bin/env python3
"""Decoder of all sound of RoboCop (ZX Spectrum +3), from the bytes of original/Robocop.dsk.

  sound.py list                 every item with its size and time
  sound.py tune N [TICKS]       12 AY register values (R0 to R11) of each tick of tune N
  sound.py speech NAME OUT.wav  one speech sample as a WAV
  sound.py beeper NAME          edges of a play effect, in T-states inside the drawing pass

Functions: tune_ticks(n), tune_length(n), speech(name), beeper_passes(name). Formats: docs/sound.md."""
import os, struct, sys, wave

CLOCK = 3546900
DSK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'original', 'Robocop.dsk')


# ---- the disk image ---------------------------------------------------------------------------
def load(path=DSK):
    """Return (image, stream): stream[i] is the file offset of byte i of tracks 3 to 23."""
    d = open(path, 'rb').read()
    at, stream = 256, []
    for t in range(24):
        h, p, sec = d[at:at + 256], at + 256, []
        for n in range(h[21]):
            i = h[24 + 8 * n:32 + 8 * n]
            z = i[6] + 256 * i[7]
            sec.append((i[2], p, z))
            p += z
        if t >= 3:
            for _, q, z in sorted(sec):
                stream += range(q, q + z)
        at = p
    return d, stream


IMAGE, STREAM = load()
BANK = {1: 0x1C00, 3: 0x5C00, 4: 0x9C00, 6: 0xDC00, 7: 0x11C00}   # stream offset of 0xC000 of each bank
# Resident sound data: address when the game runs, stream offset, length
RESIDENT = {0x664C: (0x191A6, 39)}


def stream_at(bank, addr):
    if bank is None:
        for a, (s, n) in RESIDENT.items():
            if a <= addr < a + n:
                return s + addr - a
        raise ValueError(hex(addr))
    return BANK[bank] + addr - 0xC000


def data(bank, addr, n):
    s = stream_at(bank, addr)
    return bytes(IMAGE[STREAM[i]] for i in range(s, s + n))


def pieces(bank, addr, n):
    """The runs in the file that hold these n bytes: [(offset, length)]"""
    s, out = stream_at(bank, addr), []
    for i in range(s, s + n):
        o = STREAM[i]
        if out and out[-1][0] + out[-1][1] == o:
            out[-1][1] += 1
        else:
            out.append([o, 1])
    return [tuple(x) for x in out]


# ---- AY tunes ---------------------------------------------------------------------------------
TUNES, NOTES, ARPS, ENVS = 0xC7D3, 0xC481, 0xC541, 0xC58D
UNSET = []
B3 = data(3, 0xC000, 0x1000)


def rb(a):
    if a < 0xC000:                        # a pointer that no tune has set yet is 0: the game reads the ROM
        UNSET.append(a)
        return 0xF3
    return B3[a - 0xC000]


def rw(a): return rb(a) | rb(a + 1) << 8


class Channel:
    def __init__(self, mask):
        self.mask = mask                  # bit of tone (0-2) and bit of noise (3-5) in R7
        # the start values are those of the file, 37 bytes for each channel from 0xC066
        w = 0xC066 + 37 * {0x09: 0, 0x12: 1, 0x24: 2}[mask]
        self.slide, self.slide_delay = rb(w + 13), rb(w + 14)
        self.arp, self.env, self.env_speed = rw(w + 9), rw(w + 20), rb(w + 15)
        self.arp_p, self.env_p = rw(w + 11), rw(w + 22)
        self.env_v, self.env_count, self.vol = rb(w + 24), rb(w + 25), rb(w + 19)
        self.vib_depth, self.vib_step, self.vib_pos = rb(w + 26), rb(w + 27), rb(w + 28)
        self.dur, self.noise_note = rb(w + 17), rb(w + 30) & 1
        self.note = self.slide_acc = self.vib = self.click = 0
        self.alt = self.sliding = self.env_on = False
        self.odd = 0
        self.glide = 0


class Player:
    """The player. Its state stays between tunes, as in the game (a tune sets what it uses)."""

    def __init__(self):
        self.ch = [Channel(0x09), Channel(0x12), Channel(0x24)]
        self.mix = 0x38                   # tone or noise of each channel, set by commands
        self.r7 = 0x38
        self.noise = 0                    # noise period as notes set it
        self.on = False
        self.seen = {}                    # address -> what, for the map

    def start(self, n):
        e = TUNES + 7 * n
        self.speed = rb(e)
        for i, c in enumerate(self.ch):
            c.transpose = c.repeat = 0
            c.left = 1
            c.alt = c.sliding = c.env_on = False
            c.odd = c.glide = c.vib = c.click = 0
            c.list, c.at = rw(e + 1 + 2 * i), 2
            c.p = rw(c.list)
            self.mark(c.list, 2, 'list')
        self.transpose = 0
        self.count = 1
        self.on = True

    def mark(self, a, n, what):
        for i in range(a, a + n):
            self.seen[i] = what

    def stop(self):
        self.on = False
        for c in self.ch:
            c.vol = 0

    def next_pattern(self, c):
        if c.repeat:
            c.repeat -= 1
            if c.repeat:
                return c.again
            c.at += 2
        c.transpose = 0
        while True:
            a = c.list + c.at
            v = rw(a)
            self.mark(a, 2, 'list')
            if v == 0:
                c.at = 2
                return rw(c.list)
            if v == 1:
                c.transpose = rb(a + 2)
                self.mark(a + 2, 1, 'list')
                c.at += 3
                continue
            if v == 2:
                c.repeat = rb(a + 2)
                c.again = rw(a + 3)
                self.mark(a + 2, 3, 'list')
                c.at += 3
                return c.again
            c.at += 2
            return v

    def row(self, c):
        """One step of the tempo for one channel. False: the tune stops here."""
        c.left = (c.left - 1) & 255
        if c.left:
            if c.glide:
                c.note = (c.note + c.glide) & 255
            return True
        c.alt = c.sliding = c.env_on = False
        c.odd = c.glide = 0
        while True:
            a = rb(c.p)
            self.mark(c.p, 1, 'pattern')
            c.p += 1
            if a < 0x80:
                c.note = (a + c.transpose) & 255
                if c.noise_note:
                    self.noise = c.note
                c.arp_p = c.arp
                c.env_p = c.env
                c.env_v = c.vol = rb(c.env)
                c.env_count = c.env_speed
                c.env_on = True
                break
            if a >= 0xE0:
                c.dur = a - 0xDF
            elif a >= 0xD0:
                p = ENVS + 2 * (a - 0xD0)
                self.mark(p, 2, 'envtable')
                c.env = rw(p)
                c.env_speed = rb(c.env - 1)
                self.mark(c.env - 1, 1, 'env')
                q = c.env
                while rb(q) < 0x80:
                    self.mark(q, 1, 'env')
                    q += 1
                self.mark(q, 1, 'env')
            elif a >= 0xC0:
                p = ARPS + a - 0xC0
                self.mark(p, 1, 'arptable')
                c.arp = c.arp_p = p + rb(p)
                q = c.arp
                while rb(q) < 0x80:
                    self.mark(q, 1, 'arp')
                    q += 1
                self.mark(q, 1, 'arp')
            elif a >= 0xB8:
                self.speed = a - 0xB7
            elif a == 0x80:
                c.vol = 0
                break
            elif a == 0x81:
                c.vib = 0
            elif a == 0x82:
                c.vib = 0x40
            elif a == 0x83:
                c.vib = 0xC0
            elif a == 0x84:
                v = rb(c.p)
                c.slide, c.slide_delay = v - 256 if v & 128 else v, rb(c.p + 1)
                self.mark(c.p, 2, 'pattern')
                c.slide_acc = 0
                c.sliding = True
                c.p += 2
            elif a == 0x85:
                c.glide = -1
            elif a == 0x86:
                c.glide = 1
            elif a == 0x87:
                c.p = self.next_pattern(c)
            elif a == 0x88:
                c.vib_step, c.vib_depth = rb(c.p), rb(c.p + 1)
                c.vib_pos = c.vib_depth
                self.mark(c.p, 2, 'pattern')
                c.p += 2
            elif a == 0x89:
                self.transpose = rb(c.p)
                self.mark(c.p, 1, 'pattern')
                c.p += 1
            elif a == 0x8A:
                self.mix = self.mix & ~c.mask | c.mask & 0x38
                c.noise_note = 0
            elif a == 0x8B:
                self.mix = self.mix & ~c.mask | c.mask & 0x07
                c.noise_note = 1
            elif a == 0x8C:
                self.mix &= ~c.mask
                c.noise_note = 1
            elif a == 0x8D:
                c.alt = True
            elif a == 0x8E:
                return False
            elif a == 0x8F:
                c.env_on = False
                break
            elif a == 0x90:
                c.click = 0xFF
            elif a == 0x91:
                c.click = 0
            else:
                raise ValueError('command %02X at %04X' % (a, c.p - 1))
        c.left = c.dur
        if c.click:
            c.click = 0xFF
        return True

    def voice(self, c):
        """One tick of one channel: its period and volume."""
        if c.env_on:
            c.env_count -= 1
            if c.env_count < 0:
                c.env_count = c.env_speed
                v = rb(c.env_p + 1)
                if v < 0x80:
                    c.env_p += 1
                    c.env_v = v
            c.vol = c.env_v
        v = rb(c.arp_p)
        c.arp_p += 1
        if v & 0x80:
            c.arp_p = c.arp
            v &= 0x7F
        i = (self.transpose + c.note + v) * 2 & 255
        self.mark(NOTES + i, 2, 'note')
        period = rw(NOTES + i)
        if c.vib & 0x40:
            top = c.vib_depth * 2 & 255
            if not (c.vib & 0x80 and c.odd):
                if c.vib & 0x20:
                    c.vib_pos += c.vib_step
                    if c.vib_pos >= top:
                        c.vib_pos = top
                        c.vib &= ~0x20
                else:
                    c.vib_pos -= c.vib_step
                    if c.vib_pos < 0:
                        c.vib_pos = 0
                        c.vib |= 0x20
            off = c.vib_pos - top // 2
            k = i + 0xA0
            while k < 256:
                off *= 2
                k += 0x18
            period = (period + off) & 0xFFFF
        c.odd ^= 1
        if c.sliding:
            c.slide_delay = (c.slide_delay - 1) & 255
            if c.slide_delay == 0:
                c.slide_delay = 1
                c.slide_acc += c.slide
                period = (period + c.slide_acc) & 0xFFFF
        if c.alt and c.odd == 1:
            self.r6 = self.noise ^ 8
            m = 0x07
        else:
            m = self.mix
        self.r7 = self.r7 & ~c.mask | m & c.mask
        if c.click & 0x80:
            c.click = 0x7F
            self.r7 &= ~(c.mask & 0x38)
            self.r6 = 0x41
        return period, c.vol

    def tick(self):
        """One call of the player. R0 to R11, or None when the tune stops or no tune plays."""
        if not self.on:
            return None
        self.r6 = self.noise
        self.count -= 1
        if self.count == 0:
            for c in self.ch:
                if not self.row(c):
                    self.stop()
                    return None
            self.count = self.speed
        out, vols = [], []
        for c in self.ch:
            p, v = self.voice(c)
            out += [p & 255, p >> 8]
            vols.append(v)
        return out + [self.r6, self.r7] + vols + [0]

    def state(self):
        return repr([sorted(vars(c).items()) for c in self.ch]) + repr((self.mix, self.r7, self.noise, self.count, self.speed, self.transpose))


def tune_ticks(n, ticks, player=None):
    p = player or Player()
    p.start(n)
    out = []
    for _ in range(ticks):
        r = p.tick()
        if r is None:
            break
        out.append(r)
    return out


def tune_length(n, limit=200000):
    """('ends', ticks) or ('loops', first tick of the loop, ticks in the loop)"""
    p, seen = Player(), {}
    p.start(n)
    for t in range(limit):
        s = p.state()
        if s in seen:
            return 'loops', seen[s], t - seen[s]
        seen[s] = t
        if p.tick() is None:
            return 'ends', t
    return ('unknown',)


# ---- speech -----------------------------------------------------------------------------------
SPEECH = {'directive1': (1, 0xC600), 'directive2': (1, 0xDB00), 'directive3': (1, 0xECCA),
          'robocop': (3, 0xCD80), 'death': (3, 0xD71E)}


# Usual measured levels of the AY's volume steps, 0 to 1: not from the game
AY_LEVEL = [0, .0137, .0205, .0291, .0423, .0618, .0847, .1369, .1691, .2647, .3527, .4499, .5704, .6873, .8482, 1]


def speech(name):
    """The samples, 0 to 15: low half of each byte first."""
    bank, a = SPEECH[name]
    n = struct.unpack('<H', data(bank, a, 2))[0]
    return [v for b in data(bank, a + 2, n) for v in (b & 15, b >> 4)]


# ---- beeper effects in play ------------------------------------------------------------------
BEEPER = {'shot': 0x664C, 'hit': 0x666B}
STEPS, FIRST, TOGGLE, COLUMN = 112, 424, 47, 122
STEP = {0: 622, 2: 618}                   # by the vertical fine scroll, (0x9CCB) and 14


def beeper_draw(ptr, level=0, y=0):
    """One drawing pass. ptr: address in the effect's data. Returns (edges, ptr, level).
    An edge is (T-states after the start of 0x9362, level after it). Contention adds 0 to 14 T to each gap."""
    d = data(None, ptr, 39 - (ptr - 0x664C))
    i, left, t, edges = 0, d[0], FIRST, []
    for s in range(STEPS):
        if s and s % 8 == 0:
            t += COLUMN
        t += STEP[y]
        left -= 1
        if left == 0:
            level ^= 1
            edges.append((t, level))
            t += TOGGLE
            i += 1
            left = d[i]
    return edges, ptr + i, level


def beeper_passes(name, level=0, y=0):
    """The edges of each drawing pass until the effect is over."""
    p, out = BEEPER[name], []
    while data(None, p, 1)[0] != 0xFF:
        e, p, level = beeper_draw(p, level, y)
        out.append(e)
    return out


def main(a):
    if not a or a[0] == 'list':
        for n in range(5):
            print('tune', n, 'speed', rb(TUNES + 7 * n), tune_length(n))
        for n in SPEECH:
            s = speech(n)
            print('speech', n, len(s), 'samples')
        for n in BEEPER:
            print('beeper', n, 'edges in each pass', [len(x) for x in beeper_passes(n)])
    elif a[0] == 'speech':
        w = wave.open(a[2], 'wb')
        w.setnchannels(1); w.setsampwidth(1); w.setframerate(round(CLOCK / 455.5))
        w.writeframes(bytes(min(255, round(255 * AY_LEVEL[v])) for v in speech(a[1])))
        w.close()
    elif a[0] == 'beeper':
        for i, e in enumerate(beeper_passes(a[1])):
            for t, v in e:
                print(i, t, v)
    elif a[0] == 'tune':
        for t, r in enumerate(tune_ticks(int(a[1]), int(a[2]) if len(a) > 2 else 3000)):
            print(t, *('%02X' % v for v in r))


if __name__ == '__main__':
    main(sys.argv[1:])

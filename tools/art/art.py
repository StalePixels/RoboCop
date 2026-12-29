#!/usr/bin/env python3
"""The colours of the tiles, the people and RoboCop.

The original's pictures have one bit for each pixel. A painted picture is an
8-bit palette PNG of the same size in art/, which git ignores. Git has only the
difference between the painted picture and the original's, in gfx/art/, and
nobody can see anything in it without the original.

  art.py png GROUP [--force]   write art/GROUP/*.png, painted if there is a mask
  art.py make GROUP            write gfx/art/GROUP.msk from the PNGs
  art.py check                 compare the PNGs that are there with the masks
  art.py pack                  write gfx/art/art.bin, the data of all sets and of the
                               front part for the NEX
  art.py list                  every group and its pictures

Groups: tilesA, tilesB, tilesC, robocop, peopleA, peopleB, peopleC.

Tiles use the colours 0 to 127 of gfx/art/tiles?.pal, one for each set. Layer 2
has the colours of the sprites from 128 on, for the wipes. The plain tile has 0 for a set bit and 1 for the paper.

People and RoboCop are sprites of 4 bits. A picture uses one group of 16 colours
of gfx/art/sprites.pal, 0 to 5: its indexes are 16 * group + 1 to 15, and
16 * group is transparent. The plain picture has 1 for a set bit and 2 for the paper inside
the outline. The outline cannot change: transparent stays transparent, and
everything else stays solid.

A .pal file is text: one colour in a line, as R G B with digits 0 to 7, then its
name. A line can be a comment with #. tilesX_sceneN.pal has the colours that are
other ones in scene N, by name.
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
from original import Original  # noqa: E402
sys.path.insert(0, HERE)
import front  # noqa: E402

ART = os.path.join(ROOT, 'art')
KEPT = os.path.join(ROOT, 'gfx', 'art')
TILE_FIRST, TILE_LAST = 0x10, 0x61
# The records of the pictures, in the order of src/scenery/scenery.h.
BODY, LEGS, SHOTS, PEOPLE = 0, 9, 35, 41
PICTURES = PEOPLE + 104
RECORDS = {'A': 96, 'B': 84, 'C': 104}
FOUR_PICTURES = 0x44            # from this record on, each is a picture of its own
BURST = {'A': 0x71DA, 'B': 0x8421, 'C': 0x71DA}


class Plain:
    """The original's pictures as rows of small numbers."""

    def __init__(self):
        self.o = Original()

    def tile(self, name, n):
        d = self.o.bytes(name, 0x6500 + 32 * n, 32)
        return [[0 if (d[2 * y] << 8 | d[2 * y + 1]) >> (15 - x) & 1 else 1 for x in range(16)]
                for y in range(16)]

    def picture(self, name, address):
        """0 clear, 1 ink, 2 paper. None when there is no picture."""
        try:
            h, w = self.o.byte(name, address), self.o.byte(name, address + 1)
            if not (0 < h <= 80 and 0 < w <= 8):
                return None
            d = self.o.bytes(name, address + 2, 2 * h * w)
        except ValueError:
            return None
        rows, at = [], 0
        for y in range(h):
            row = [0] * (8 * w)
            for n in range(w):
                x = 8 * (n if y % 2 == 0 else w - 1 - n)
                for b in range(8):
                    bit = 0x80 >> b
                    row[x + b] = 1 if d[at + 1] & bit else 0 if d[at] & bit else 2
                at += 2
            rows.append(row)
        return rows

    def addresses(self, name):
        """The address of each picture of a set, or 0, in the program's order."""
        o, out = self.o, [0] * PICTURES
        for n in range(SHOTS):
            out[n] = o.word(name, 0x9CCE + 4 * n + 2)
        for n in range(4):
            out[SHOTS + n] = o.word(name, 0x8401 + 8 * n)
        out[SHOTS + 4] = o.word(name, BURST[name])
        out[SHOTS + 5] = o.word(name, 0x842B)
        for n in range(RECORDS[name]):
            if n >= FOUR_PICTURES or n % 4 == 0:
                out[PEOPLE + n] = o.word(name, 0xAF00 + 4 * n + 2)
        return [a if a >= 0x5B00 else 0 for a in out]


def group_items(p, group):
    """[(name, rows)] of a group."""
    if group.startswith('tiles'):
        s = group[-1]
        last = TILE_LAST if s != 'A' else 0x5F
        return [(f't{n:02x}', p.tile(s, n)) for n in range(TILE_FIRST, last + 1)]
    seen, out = set(), []
    if group == 'robocop':
        a = p.addresses('B')
        for n in range(SHOTS + 4):
            rows = a[n] and a[n] not in seen and p.picture('B', a[n])
            if rows:
                seen.add(a[n])
                kind, k = ('body', n) if n < LEGS else ('legs', n - LEGS) if n < SHOTS else ('shot', n - SHOTS)
                out.append((f'{kind}{k}', rows))
        return out
    s = group[-1]
    a = p.addresses(s)
    for n in [SHOTS + 4, SHOTS + 5] + list(range(PEOPLE, PICTURES)):
        rows = a[n] and a[n] not in seen and p.picture(s, a[n])
        if rows:
            seen.add(a[n])
            out.append((f'r{n - PEOPLE:02x}' if n >= PEOPLE else ('burst', 'beam')[n - SHOTS - 4], rows))
    return out


GROUPS = ['tilesA', 'tilesB', 'tilesC', 'robocop', 'peopleA', 'peopleB', 'peopleC']


def palette_lines(path):
    """[(colour, name)] of a .pal file."""
    out = []
    if os.path.exists(path):
        for line in open(path):
            if line.strip() and not line.startswith('#'):
                part = line.split(None, 3)
                out.append((tuple(int(c) for c in part[:3]), part[3].strip() if len(part) > 3 else ''))
    return out


def palette(group, scene=None):
    name = group if group.startswith('tiles') else 'sprites'
    path = os.path.join(KEPT, name + '.pal')
    lines = palette_lines(path)
    colours = [c for c, _ in lines]
    if scene is not None:
        names = [n for _, n in lines]
        for c, n in palette_lines(os.path.join(KEPT, f'{name}_scene{scene}.pal')):
            if n not in names:
                sys.exit(f'{name}_scene{scene}.pal: {name}.pal has no colour {n}')
            colours[names.index(n)] = c
    colours += [(0, 0, 0)] * (256 - len(colours))
    if not os.path.exists(path):
        colours[1] = (7, 7, 7) if group.startswith('tiles') else (0, 0, 0)
        colours[2] = (7, 7, 7)
    return colours[:256]


def mask_path(group):
    return os.path.join(KEPT, group + '.msk')


def masks(p, group):
    """{name: painted rows} for a group, from its mask file. The file has the
    painted values XOR the plain ones, one byte for each pixel, in order."""
    path, items = mask_path(group), group_items(p, group)
    if not os.path.exists(path):
        return {}
    d = open(path, 'rb').read()
    out, at = {}, 0
    for name, rows in items:
        painted = []
        for row in rows:
            painted.append([d[at + x] ^ row[x] for x in range(len(row))])
            at += len(row)
        out[name] = painted
    if at != len(d):
        sys.exit(f'{path} has {len(d)} bytes, not {at}: it is not for these pictures')
    return out


def save_png(path, rows, colours, clear=None):
    from PIL import Image
    im = Image.new('P', (len(rows[0]), len(rows)))
    flat = []
    for r, g, b in colours:
        flat += [r * 255 // 7, g * 255 // 7, b * 255 // 7]
    im.putpalette(flat)
    im.putdata([v for row in rows for v in row])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, **({} if clear is None else {'transparency': bytes(0 if i % 16 == 0 else 255 for i in range(256))}))


def load_png(path):
    from PIL import Image
    im = Image.open(path)
    if im.mode != 'P':
        sys.exit(f'{path} is not an 8-bit palette PNG')
    w, h = im.size
    d = list(im.getdata())
    return [d[y * w:(y + 1) * w] for y in range(h)]


def judge(group, name, plain, painted):
    """What is wrong with a painted picture, or None."""
    if len(painted) != len(plain) or len(painted[0]) != len(plain[0]):
        return 'its size changed'
    if group.startswith('tiles'):
        return 'it uses an index above 127' if any(v > 127 for row in painted for v in row) else None
    groups = set()
    for a, b in zip(plain, painted):
        for x, y in zip(a, b):
            if (x == 0) != (y % 16 == 0):
                return 'its outline changed'
            if x:
                groups.add(y >> 4)
    if len(groups) > 1 or max(groups, default=0) > 5:
        return f'it uses the colour groups {sorted(groups)}: one of 0 to 5 is possible'
    return None


def main(a):
    p = Plain()
    if a[:1] == ['list']:
        for g in GROUPS:
            items = group_items(p, g)
            print(g, 'painted' if os.path.exists(mask_path(g)) else 'plain', len(items),
                  ' '.join(f'{n}:{len(r[0])}x{len(r)}' for n, r in items))
    elif a[:1] == ['png'] and len(a) > 1:
        done = masks(p, a[1])
        for name, rows in group_items(p, a[1]):
            path = os.path.join(ART, a[1], name + '.png')
            if not os.path.exists(path) or '--force' in a:
                save_png(path, done.get(name, rows), palette(a[1]), None if a[1].startswith('tiles') else 0)
    elif a[:1] == ['make'] and len(a) > 1:
        out = bytearray()
        for name, rows in group_items(p, a[1]):
            path = os.path.join(ART, a[1], name + '.png')
            painted = load_png(path) if os.path.exists(path) else rows
            wrong = judge(a[1], name, rows, painted)
            if wrong:
                sys.exit(f'{a[1]}/{name}: {wrong}')
            for x, y in zip(rows, painted):
                out += bytes(i ^ j for i, j in zip(x, y))
        os.makedirs(KEPT, exist_ok=True)
        open(mask_path(a[1]), 'wb').write(out)
        print(mask_path(a[1]), len(out))
    elif a[:1] == ['check']:
        bad = 0
        for g in GROUPS:
            done = masks(p, g)
            for name, rows in group_items(p, g):
                path = os.path.join(ART, g, name + '.png')
                painted = load_png(path) if os.path.exists(path) else done.get(name, rows)
                wrong = judge(g, name, rows, painted)
                if not wrong and done and painted != done[name]:
                    wrong = 'the mask is older than the PNG'
                if wrong:
                    print(f'{g}/{name}: {wrong}')
                    bad = 1
        sys.exit(bad)
    elif a[:1] == ['pack']:
        pack(p, os.path.join(KEPT, 'art.bin'))
    else:
        sys.exit(__doc__)


# --- the data for the NEX ------------------------------------------------------
#
# For each set, in this order, all of a fixed size but the last:
#   3*512  palettes of Layer 2 for the three scenes, 9 bits: RRRGGGBB, then the
#          low blue bit
#   512    palette of the sprites
#   145    the colour group of each picture, + 7 bytes unused
#   20992  82 tiles of 256 bytes, XOR the plain ones
#   n*128  the sprite tiles, XOR the plain ones, in the order of pictures.c
# Then three entries of the front part: gfx/art/front.msk (tools/art/front.py),
# gfx/art/faces.msk (tools/art/faces.py), and the backdrop of the menu.
# Then a table with an entry for each of these: the place, counted back from the end of all this
# as a negative number of 4 bytes, and the length, 4 bytes.
def pal9(colours):
    out = bytearray()
    for r, g, b in colours:
        out += bytes([r << 5 | g << 2 | b >> 1, b & 1])
    return out


def pack(p, path):
    out, table = bytearray(), []
    done = {g: masks(p, g) for g in GROUPS}
    names = {}
    for g in GROUPS[3:]:
        s = 'B' if g == 'robocop' else g[-1]
        for name, rows in group_items(p, g):
            names[(g, name)] = rows
    for s in 'ABC':
        start = len(out)
        sprites = palette('robocop')
        for scene in range(3 * 'ABC'.index(s), 3 * 'ABC'.index(s) + 3):
            out += pal9(palette('tiles' + s, scene)[:128] + sprites[:96] + [(0, 0, 0)] * 32)
        out += pal9(sprites)
        a = p.addresses(s)
        groups, tiles, seen = bytearray(152), bytearray(), {}
        for n in range(PICTURES):
            rows = a[n] and p.picture(s, a[n])
            if not rows:
                continue
            painted = rows
            for g in ('robocop', 'people' + s):
                for name, plain in done[g].items():
                    if names[(g, name)] == rows:
                        painted = plain
            solid = [v for row in painted for v in row if v % 16]
            groups[n] = solid[0] >> 4 if solid else 0
            if a[n] in seen:
                continue
            seen[a[n]] = n
            w, h = len(rows[0]), len(rows)
            for ty in range(0, h, 16):
                for tx in range(0, w, 16):
                    old, new = [], []
                    for y in range(ty, ty + 16):
                        for x in range(tx, tx + 16):
                            inside = y < h and x < w
                            old.append(rows[y][x] if inside else 0)
                            new.append(painted[y][x] % 16 if inside else 0)
                    if any(old):
                        x = [i ^ j for i, j in zip(old, new)]
                        tiles += bytes(x[i] << 4 | x[i + 1] for i in range(0, 256, 2))
        if len(tiles) > 255 * 128:
            sys.exit(f'set {s}: {len(tiles) // 128} sprite tiles, 255 are possible')
        out += groups
        for n in range(TILE_FIRST, TILE_LAST + 1):
            painted = done['tiles' + s].get(f't{n:02x}')
            if painted:
                for x, y in zip(p.tile(s, n), painted):
                    out += bytes(i ^ j for i, j in zip(x, y))
            else:
                out += bytes(256)
        out += tiles
        table.append((start, len(out) - start))
        print(f'set {s}: {len(tiles) // 128} sprite tiles, {len(out) - start} bytes')
    for data in (open(os.path.join(KEPT, 'front.msk'), 'rb').read(),
                 open(os.path.join(KEPT, 'faces.msk'), 'rb').read(),
                 bytes(v for row in front.backdrop() for v in row)):
        table.append((len(out), len(data)))
        out += data
    end = len(out) + 8 * len(table)
    for at, n in table:
        out += struct.pack('<iI', at - end, n)
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    open(path, 'wb').write(out)


if __name__ == '__main__':
    main(sys.argv[1:])

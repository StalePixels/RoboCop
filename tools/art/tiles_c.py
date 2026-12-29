#!/usr/bin/env python3
"""Paint art/tilesC/*.png: the offices with lifts (scene 6), the site before the
OCP building (scene 7) and the board room (scene 8).

usage: tools/art/tiles_c.py, then art.py make tilesC

The colours come by name from gfx/art/tilesC.pal. Tile 10 is a wall in the offices,
the sky at the site and the carpet in the board room, so all three are the same
dusk blue. The lamp 4e is on a wall of the offices and on the wood of the board room:
it has a wooden plate of its own."""
from tiles_b import Book, NEAR, crate, cylinder, drum, item, lattice, logo, plant, robot

HAZE = ('dusk2', 'dusk2', 'dusk2', 'dusk3', 'dusk3', 'dusk3', 'dusk4', 'dusk4',
        'dusk5', 'dusk5', 'dusk5', 'dusk6', 'dusk6', 'dusk6', 'dusk7', 'dusk7')


# --- the surfaces -----------------------------------------------------------------

def dusk(x, y):
    return 'dusk2'


def haze(x, y):
    """The sky just above the city."""
    return HAZE[y % 16]


def foot(x, y):
    """The lowest part of an office: wall, skirting, carpet."""
    if y < 8:
        return 'dusk2'
    return ('wood6', 'wood4', 'wood4', 'wood1', 'carpet1', 'carpet2', 'carpet1', 'carpet0')[y - 8]


def flute(x, y):
    return f'bronze{(2, 3, 5, 3)[x % 4]}'


def boards(x, y):
    """The wood of the board room: upright boards with grain and small gold pins."""
    k = x % 16
    if k in (5, 11):
        return 'brass2' if y % 16 in (1, 9) else 'wood1'
    if k in (6, 12):
        return 'wood5'
    if k in (2, 8, 14) and (y + k * 3) % 16 < 9 or k in (3, 9) and 9 <= (y + k * 3) % 16 < 13:
        return 'wood3'
    return 'wood4'


def band(x, y):
    """A long pane of dark glass in a frame."""
    if y == 0:
        return 'brass2'
    if y == 15:
        return 'brass0'
    return 'glass0' if y == 1 else 'glass3' if y == 2 else 'glass1' if y > 11 else 'glass2'


def marble(x, y):
    """A round column with one vein."""
    tone = (1, 4, 6, 7, 8, 7, 7, 6, 6, 5, 5, 4, 3, 3, 2, 1)[x]
    if (y + x * 3 // 2) % 16 == 13 and 3 < x < 8:
        tone -= 2
    if (y * 2 + 31 - x) % 32 == 3 and 7 < x < 13:
        tone -= 1
    return f'stone{tone}'


POST = ('rust1', 'rust5', 'rust4', 'rust3', 'rust3', 'rust3', 'rust3', 'rust2', 'rust1',
        'rust4', 'rust3', 'rust1', 'rust0', 'rust0', 'rust0', 'rust0')
BEAM = ('rust6', 'rust5', 'rust3', 'rust3', 'rust3', 'rust3', 'rust2', 'rust1',
        'rust4', 'rust3', 'rust1', 'rust0', 'rust0', 'rust0')


def post(x, y):
    """An upright girder: the front flange with rivets, the web, the dark side."""
    if x in (3, 6) and y % 8 == 3:
        return 'rust5'
    if x in (3, 6) and y % 8 == 4:
        return 'rust1'
    return POST[x]


def beam(x, y):
    """A level girder. People walk on it, so its upper edge is light."""
    if y > 13:
        return 'dusk2'
    if x % 8 == 3 and y == 3:
        return 'rust5'
    if x % 8 == 3 and y == 4:
        return 'rust1'
    return BEAM[y]


# --- the offices ------------------------------------------------------------------

def simple(b, n, surface):
    p = b.paper([n])
    p.fill(surface)
    b.keep(p)


def offices(b):
    simple(b, 0x10, dusk)
    for n in (0x36, 0x57, 0x58, 0x59, 0x5a, 0x5b, 0x5c):
        simple(b, n, lambda x, y: 'dark1')
    simple(b, 0x18, foot)
    simple(b, 0x16, marble)
    simple(b, 0x17, lambda x, y: marble(x, y) if y < 11 else
           (f'stone{max(0, int(marble(x, 0)[-1]) - 3)}' if y in (11, 15) else
            f'stone{min(8, int(marble(x, 0)[-1]) + (y == 12))}'))
    simple(b, 0x3e, flute)
    simple(b, 0x29, lambda x, y: (
        'brass2', 'brass3', 'wood1', 'wood0', 'stone1', 'stone1', 'stone2',
        'stone5', 'stone5', 'stone5', 'stone5', 'stone5', 'stone6', 'wood1', 'brass2', 'wood0')[y])
    # A pilaster of polished wood.
    tones = dict(zip(range(6, 15), (1, 5, 6, 5, 4, 4, 4, 2, 0)))
    simple(b, 0x12, lambda x, y: 'dusk2' if x not in tones else
           f'wood{max(0, tones[x] - (1 if (y + x * 5) % 16 < 7 and x == 11 else 0))}')
    # The flat stone at the sides of a column.
    simple(b, 0x43, lambda x, y: 'stone0' if x == 0 else 'stone2' if x == 1 else 'stone6' if x == 2
           else 'stone1' if x == 15 else 'stone3' if x == 14 else 'stone4')
    p = b.paper([0x26])
    logo(p, plate=('dark2', 'dark1'))
    b.keep(p)
    for n in (0x47, 0x48, 0x49):
        p = b.paper([n])
        p.fill(band)
        for x, y in p.every():
            if n != 0x48 and 0 < y < 15 and (11 < x + y < 16 or x + y == 17):
                p.put(x, y, 'glass3')
            if (n == 0x47 and x == 0) or (n == 0x49 and x == 15):
                p.put(x, y, 'brass1')
        b.keep(p)
    p = b.paper([0x25])                         # a screen in the wall
    for x, y in p.every():
        edge = min(x, y, 15 - x, 15 - y)
        if edge == 0:
            name = band(x, y) if y in (0, 15) else 'brass1'
        elif edge < 3:
            lit = x == edge or y == edge
            name = ('stone6' if lit else 'stone3') if edge == 1 else 'stone0' if lit else 'stone5'
        else:
            name = 'glass4' if p.ink(x, y) and x > 4 and y < 12 else 'glass0' if x + y < 17 else 'glass1'
        p.put(x, y, name)
    b.keep(p)
    for n in (0x4a, 0x4b):                      # the rails of a lift
        p = b.paper([n])
        rail = ('stone1', 'stone3', 'stone8', 'stone6', 'stone1', 'stone5', 'dark2')
        p.fill(lambda x, y: (rail + ('dark0',) * 9)[x if n == 0x4a else 15 - x])
        b.keep(p)
    p = b.paper([0x15])
    p.fill(foot)
    out = p.around()
    out |= {(x, y) for x, y in p.every() if y > 9 and (x < 5 or x > 10)}
    out |= {(x, y) for x, y in p.every() if x > 13 and y > 6}
    plant(p, out, 9, ('brass0', 'brass1', 'brass3', 'brass4'))
    b.keep(p)
    p = b.paper([0x4e])                         # a lamp on its plate
    for x, y in p.every():
        edge = min(x, y, 15 - x, 15 - y)
        name = boards(x, y) if x not in (5, 11) else 'wood3'
        if edge == 0:
            name = 'wood5' if x == 0 or y == 0 else 'wood0'
        elif y < 5 and abs(x - 7.5) < y + 2:
            name = ('', 'wood4', 'wood5', 'wood6', 'brass3')[y]
        elif 4 < y < 13 and abs(x - 7.5) < (6, 6, 6, 5, 5, 4, 3, 2)[y - 5]:
            name = 'brass5' if y == 5 else 'brass1' if y in (7, 12) or x > 10 else \
                'brass4' if x < 7 else 'brass3' if x < 9 else 'brass2'
        p.put(x, y, name)
    b.keep(p)
    p = b.paper([0x44])
    crate(p)
    b.keep(p)


# --- the site ---------------------------------------------------------------------

def frame(b):
    simple(b, 0x22, post)
    simple(b, 0x20, beam)
    for n in (0x27, 0x42, 0x28, 0x1f):
        p = b.paper([n])
        for x, y in p.every():
            if n == 0x28:
                name = post(x, y)
            elif n == 0x1f:
                name = beam(x, y) if y < 14 else 'rust0'
            else:
                left = 0 if n == 0x27 else 6
                if left <= x < left + 9 and y < 8:          # the plate with its bolts
                    k = x - left
                    name = 'rust5' if y == 0 or k == 0 else 'rust1' if y == 7 or k == 8 else 'rust4'
                    if k in (2, 6) and y in (2, 5):
                        name = 'rust6'
                    elif k in (3, 6) and y in (3, 6):
                        name = 'rust2'
                elif left <= x and y > 7:
                    name = post(x - left, y)
                else:
                    name = beam(x, y)
            p.put(x, y, name)
        b.keep(p)
    for n in (0x21, 0x2e):                      # the end of a frame, with its strut
        p = b.paper([n])
        p.fill(dusk)
        out = p.flood((15, 0), (15, 2))
        for x, y in p.every():
            if (x, y) in out:
                continue
            if x < 9:
                name = post(x, y) if y > 7 else 'rust5' if y == 0 or x == 0 else 'rust1' if y == 7 or x == 8 else 'rust4'
                if y < 7 and x in (3, 6) and y in (2, 5):
                    name = 'rust6'
            elif y > 7 and n == 0x2e:
                name = post(x, y) if x > 10 or y > 13 else 'rust1'
            else:
                d = x - y
                name = 'rust4' if d > 6 else 'rust3' if d > 4 else 'rust2' if d > 2 else 'rust1' if d > 1 else 'rust0'
                if x > 13 and y > 11 or y > 12:
                    name = 'rust0'
                if y > 13 and x in (9, 10):
                    name = post(x, y)
            p.put(x, y, name)
        b.keep(p)
    for n in (0x2c, 0x2d):                      # thin braces
        p = b.paper([n])
        p.fill(dusk)
        for x, y in p.every():
            d = x - y if n == 0x2c else 15 - x - y
            if abs(d) <= 1:
                p.put(x, y, 'rust4' if d == 0 else 'rust3' if d > 0 else 'rust1')
        b.keep(p)
    p = b.paper([0x31])
    lattice(p, 'rust', 'dark0')
    b.keep(p)
    p = b.paper([0x34])
    for x, y in p.every():
        if y < 3:
            name = ('rust3', 'rust5', 'rust1')[y]
        elif y > 11:
            name = ('rust1', 'rust4', 'rust2', 'rust0')[y - 12]
        elif p.ink(x, y):
            name = 'dark0'
        else:
            name = 'rust3' if p.ink(x, y - 1) or p.ink(x - 1, y) else 'rust2'
        p.put(x, y, name)
    b.keep(p)
    for n in (0x4c, 0x4d, 0x2a):                # not in the maps
        p = b.paper([n])
        p.relief('rust', list(p.every()), ink=0, low=2, high=4)
        out = p.around() if n != 0x2a else set()
        p.fill(dusk, out)
        b.keep(p)


def sky(b):
    p = b.paper([0x11])                         # a thin cloud
    p.fill(dusk)
    for y, x0, x1, name in ((5, 6, 11, 'dusk3'), (6, 3, 14, 'dusk4'), (7, 1, 12, 'dusk5'),
                            (8, 2, 8, 'dusk3'), (11, 8, 14, 'dusk3')):
        for x in range(x0, x1):
            p.put(x, y, name)
    b.keep(p)
    p = b.paper([0x54])                         # an aircraft
    p.fill(dusk)
    out = p.around()
    for x, y in p.every():
        if (x, y) in out:
            continue
        name = ('city0' if y > 6 else 'city1') if p.ink(x, y) else 'stone6' if y < 6 else 'stone4' if y < 8 else 'stone2'
        if p.ink(x, y) and y > 10 or (x > 13 and y < 4) or (y > 11):
            name = 'dusk1'
        p.put(x, y, name)
    p.put(1, 9, 'red0')
    b.keep(p)


def city(b):
    """Towers against the last light, with some windows lit."""
    p = b.paper([0x2b, 0x55, 0x56])
    p.fill(haze)
    out = p.flood((0, 0), (15, 0), (15, 5), (31, 0), (33, 0), (31, 10), (35, 5))
    for x, y in p.every():
        if (x, y) in out:
            continue
        ink = p.ink(x, y)
        lit = (x * 7 + y * 5) % 11 < 4
        if x < 16:
            if y < 8:                           # the dome
                name = 'city1' if ink else 'city3' if x < 10 else 'city2'
            elif x < 6:
                name = 'city0' if ink else 'city2' if y > 8 and (y // 2 + x) % 5 else 'city3'
            elif x in (6, 14, 15):
                name = 'city1' if x == 6 else 'city0'
            else:
                name = ('city4' if lit or x == 8 else 'city0') if ink and x != 14 else 'city2' if x < 12 else 'city1'
        elif x < 32:
            k = x - 16
            if y == 0 or k == 0:
                name = 'city3'
            elif k in (13, 14):
                name = 'city0'
            elif k == 15 or y == 11 and k > 12:
                name = 'city1'
            elif k % 2 == 0 and y > 1:
                name = 'city4' if (k * 3 + y // 3 * 5) % 13 < 3 and y % 3 else 'city0'
            else:
                name = 'city2'
        else:
            k = x - 32
            if k < 4:
                name = 'city3' if y == 11 else 'city4' if ink and k == 1 else 'city0' if ink else 'city1'
            elif y == 0:
                name = 'city3'
            elif k in (4, 9, 14, 15):
                name = 'city3' if k == 4 else 'city0'
            elif ink:
                name = 'city5' if (y + k) % 4 < 2 else 'city4'
            else:
                name = 'city2' if k < 9 else 'city1'
        p.put(x, y, name)
    b.keep(p)


def fence(x, y):
    """Iron sheet with folds in a frame."""
    if x in (0, 15) or y == 15:
        return 'fence0'
    if y == 0:
        return 'fence4'
    if y in (1, 14):
        return 'fence1'
    return f'fence{(3, 4, 3, 2)[x % 4]}'


def yard(b):
    p = b.paper([0x23])
    p.fill(fence)
    for x, y in p.every():
        if p.ink(x, y) and 1 < y < 14 and (x == 2 or x == 13):
            p.put(x, y, 'fence1')
        elif (x in (6, 7) and y < 8 - x % 2 * 3 and y > 1) or (x == 10 and 1 < y < 4):
            p.put(x, y, 'fence1')
    b.keep(p)
    p = b.paper([0x33])
    p.fill(fence)
    gap = p.flood((8, 0), (0, 0), (15, 0))
    top = {(x, y) for x, y in p.every() if y < 7 and not any(p.ink(x, k) for k in range(y + 1))}
    for x, y in p.every():
        if (x, y) in top and (x, y) in gap:
            p.put(x, y, 'city1')
        elif (x, y - 1) in top:
            p.put(x, y, 'fence5')
    b.keep(p)
    p = b.paper([0x24])                         # rubble on dark earth
    for x, y in p.every():
        if y < 6:
            if p.ink(x, y):
                name = 'earth1' if not p.ink(x, y - 1) else 'earth0'
            else:
                name = 'earth3' if p.ink(x, y - 1) or y == 0 else 'earth2'
        else:
            name = 'earth1' if y < 12 else 'earth2' if y == 14 else 'earth1'
            if y == 6 or y == 15:
                name = 'earth0'
            for sx, sy, w in ((2, 9, 3), (10, 8, 2), (6, 12, 4), (13, 11, 2)):
                if y == sy and sx <= x < sx + w:
                    name = 'earth2'
                elif y == sy + 1 and sx <= x < sx + w:
                    name = 'earth0'
        p.put(x, y, name)
    b.keep(p)
    p = b.paper([0x38], [0x37])
    p.fill(dusk)
    drum(p, {(x, y) for x, y in p.every() if y < 10}, 0, 15)
    b.keep(p)


def cars(b):
    p = b.paper([0x39, 0x30, 0x35, 0x3a], [0x2f, 0x30, 0x35, 0x32])
    p.fill(dusk)
    out = p.flood((0, 0), (63, 0), (63, 15))
    for x, y in p.every():
        if (x, y) in out:
            continue
        k = y % 16
        side = y > 15 and (x in (0, 1, 62, 63) or (x > 59 and p.ink(x - 1, y)))
        if p.ink(x, y):
            around = sum(p.ink(x + a, y + c, True) for a, c in NEAR)
            name = 'fence0' if side else 'car0' if around == 4 else 'car1' if around == 3 or k > 9 else 'car2'
        elif side:
            name = 'fence3'
        else:
            tone = 5 if k < 6 else 4 if k < 8 else 3
            if p.ink(x, y - 1) and k > 3 and x % 16 not in (0, 15):
                tone += 1
            if p.ink(x, y + 1) and k > 5:
                tone -= 1
            name = f'car{tone}' if k < 11 else 'wood4' if p.ink(x, y - 1) else 'wood1'
        p.put(x, y, name)
    b.keep(p)


def guard(b):
    p = b.paper([0x3b, 0x3c, 0x3d], [0x19, 0x1a, 0x3e], [0x1b, 0x1c, 0x3e])
    for x, y in p.every():
        if x > 31:
            name = flute(x, y)
        elif 15 < y < 32:
            name = band(x, y - 16)
        else:
            name = 'dusk2' if y < 47 else 'dusk1'
        p.put(x, y, name)
    out = p.flood((0, 0), (1, 12), (2, 20), (1, 35), (30, 45), *[(x, 0) for x in range(29, 48)],
                  *[(x, 15) for x in range(33, 48)], *[(31, y) for y in range(15, 32)])
    body = set()
    for x, y in p.every():
        if (x, y) in out or (x > 31 and y > 15):
            continue
        if x > 31 and p.ink(x, y) and (x + 1, y) in out and ((x - 1, y) in out or y > 10):
            continue
        if y in (16, 31) and x < 16 or y == 47 and x < 12 or (x == 30 and y == 0):
            continue
        body.add((x, y))
    robot(p, body)
    b.keep(p, 0x3b, 0x3c, 0x3d, 0x19, 0x1a, 0x1b, 0x1c)
    p = b.paper([0x1d, 0x1e])                   # not in the maps
    p.fill(dusk)
    out = p.around()
    robot(p, {q for q in p.every() if q not in out})
    b.keep(p)


# --- the board room ---------------------------------------------------------------

def board_room(b):
    simple(b, 0x14, boards)
    simple(b, 0x13, lambda x, y: boards(x, y) if y < 9 else
           ('brass3', 'wood5', 'wood1', 'wood0', 'wood4', 'wood3', 'wood0')[y - 9])
    simple(b, 0x45, lambda x, y: ('dark2', 'dusk0', 'dusk1')[y] if y < 3 else 'dusk2')
    for n in (0x3f, 0x40, 0x41):                # the window at the left, seen from the side
        p = b.paper([n])
        for x, y in p.every():
            if n == 0x41 and x + y > 15:
                name = 'dusk2'
            elif n == 0x41 and x + y > 13:
                name = 'brass2' if x + y == 14 else 'wood0'
            elif x == 15:
                name = 'wood0'
            elif x > 9 or n == 0x41 or (n == 0x40 and x + y > 17):
                name = 'wood4' if x == 10 or x + y == 18 and n == 0x40 else 'wood3'
            elif x > 4:
                name = ('brass1', 'brass3', 'brass2', 'wood1', 'wood3')[x - 5]
            else:
                name = 'glass0' if p.ink(x, y) else 'city4' if y in (4, 12) else 'glass2'
            p.put(x, y, name)
        b.keep(p)
    p = b.paper([0x4f, 0x50], [0x51, 0x52])     # the door
    for x, y in p.every():
        k = min(x, 31 - x)
        if y < 3 or k < 3:
            m = min(y, k)
            name = ('wood0', 'brass3', 'brass0')[m]
        elif p.ink(x, y):
            name = 'door0'
        else:
            left, up = p.ink(x - 1, y), p.ink(x, y - 1)
            right, down = p.ink(x + 1, y), p.ink(x, y + 1)
            tone = 3 if (left or up) and not (right or down) else 1 if (right or down) and not (left or up) else 2
            name = f'door{tone}'
        p.put(x, y, name)
    b.keep(p)
    p = b.paper([0x46, 0x36, 0x53])             # the table, with papers at its ends
    p.fill(dusk)
    out = p.around()
    for x, y in p.every():
        if (x, y) in out:
            continue
        rim = any((x + a, y + c) in out for a, c in NEAR) or y == 0
        near = x if x < 16 else 47 - x
        sheet = p.ink(x, y) and sum(not p.ink(x + a, y + c, True) for a, c in NEAR) > 1
        name = 'brass2' if rim and near < 16 else 'stone4' if sheet else 'dark1' if p.ink(x, y) else 'stone7' if x < 24 else 'stone6'
        p.put(x, y, name)
    b.keep(p, 0x46, 0x53)


def items(b):
    for n, ramp in ((0x5d, 'energy'), (0x5e, 'pistol'), (0x5f, 'fast'), (0x60, 'three'), (0x61, 'big')):
        p = b.paper([n])
        item(p, ramp, dusk)
        b.keep(p)


def main():
    b = Book('tilesC')
    for paint in (offices, frame, sky, city, yard, cars, guard, board_room, items):
        paint(b)
    b.save()


if __name__ == '__main__':
    main()

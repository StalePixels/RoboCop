#!/usr/bin/env python3
"""Paint art/tilesB/*.png: the drug factory (scene 4) and the hall (scene 5).

usage: tools/art/tiles_b.py, then art.py make tilesB

The colours come by name from gfx/art/tilesB.pal. The original's pixels come from
art.py when this runs. Every surface is a function of x and y that is the same in
all tiles, so tiles join. The wall has one look for both scenes: tile 10 is in both.
tiles_c.py uses the tools in the first part."""
import os

import art

NEAR = ((0, -1), (-1, 0), (1, 0), (0, 1))


def names(group):
    """{name: index} of a palette. The names of a ramp end in a digit."""
    out, n = {}, 0
    for line in open(os.path.join(art.KEPT, group + '.pal')):
        if line.strip() and not line.startswith('#'):
            out.setdefault(line.split()[3], n)
            n += 1
    if n > 128:
        raise SystemExit(f'{group}.pal has {n} colours, 128 are possible')
    return out


class Paper:
    """Some tiles side by side: the original's pixels, and what is painted."""

    def __init__(self, plain, group, rows):
        self.rows, self.w, self.h = rows, 16 * len(rows[0]), 16 * len(rows)
        self.colour = names(group)
        tiles = [[plain.tile(group[-1], n) for n in row] for row in rows]
        self.set = [[tiles[y // 16][x // 16][y % 16][x % 16] == 0 for x in range(self.w)]
                    for y in range(self.h)]
        self.out = [[None] * self.w for _ in range(self.h)]

    def ink(self, x, y, outside=False):
        return self.set[y][x] if 0 <= x < self.w and 0 <= y < self.h else outside

    def put(self, x, y, name):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.out[y][x] = self.colour[name]

    def every(self):
        return ((x, y) for y in range(self.h) for x in range(self.w))

    def fill(self, surface, where=None):
        """surface(x, y) gives a name, or None to leave the pixel."""
        for x, y in self.every():
            if where is None or (x, y) in where:
                name = surface(x, y)
                if name:
                    self.put(x, y, name)

    def flood(self, *seeds):
        """The paper that hangs together with the seeds."""
        done, todo = set(), list(seeds)
        while todo:
            x, y = todo.pop()
            if (x, y) in done or not (0 <= x < self.w and 0 <= y < self.h) or self.set[y][x]:
                continue
            done.add((x, y))
            todo += [(x + a, y + b) for a, b in NEAR]
        return done

    def around(self):
        """The paper that hangs together with the edge of the tiles."""
        return self.flood(*[(x, y) for x, y in self.every()
                            if x in (0, self.w - 1) or y in (0, self.h - 1)])

    def relief(self, ramp, where, ink=0, low=2, high=4, line=None):
        """A thing with depth. Paper is a face: its upper and left edges have the
        light, its lower and right edges the shade. Ink is a line or a hollow; one
        that has light on it from above is a tone up."""
        for x, y in where:
            if self.ink(x, y):
                lit = not self.ink(x, y - 1, True) and not self.ink(x, y + 1, True)
                self.put(x, y, f'{ramp}{line if line is not None and lit else ink}')
            else:
                up = self.ink(x, y - 1) or self.ink(x - 1, y)
                down = self.ink(x, y + 1) or self.ink(x + 1, y)
                self.put(x, y, f'{ramp}{high if up and not down else low if down and not up else (low + high) // 2}')

    def tiles(self):
        for j, row in enumerate(self.rows):
            for i, n in enumerate(row):
                yield n, [r[16 * i:16 * i + 16] for r in self.out[16 * j:16 * j + 16]]


class Book:
    """All tiles of a group. A tile that is painted twice keeps the first."""

    def __init__(self, group):
        self.group, self.plain, self.done = group, art.Plain(), {}

    def paper(self, *rows):
        return Paper(self.plain, self.group, rows)

    def keep(self, paper, *only):
        for n, rows in paper.tiles():
            if (not only or n in only) and n not in self.done:
                if any(v is None for r in rows for v in r):
                    raise SystemExit(f'{self.group}/t{n:02x}: a pixel has no colour')
                self.done[n] = rows

    def save(self):
        colours = art.palette(self.group)
        for name, _ in art.group_items(self.plain, self.group):
            n = int(name[1:], 16)
            if n not in self.done:
                raise SystemExit(f'{self.group}/{name} is not painted')
            art.save_png(os.path.join(art.ART, self.group, name + '.png'), self.done[n], colours)


def item(p, ramp, back):
    """A thing to take: a bright case with its picture in it."""
    out = p.around()
    for x, y in p.every():
        edge = min(x, y, 15 - x, 15 - y)
        if (x, y) in out and edge < 2:
            p.put(x, y, back(x, y))
        elif p.ink(x, y):
            p.put(x, y, 'item0')
        elif edge < 4:
            p.put(x, y, f'{ramp}{2 if y < 4 or x < 3 else 0 if y > 12 or x > 13 else 1}')
        else:
            p.put(x, y, 'white' if p.ink(x, y - 1) or p.ink(x - 1, y) else f'{ramp}2')


# --- the surfaces of set B ------------------------------------------------------

def wall(x, y):
    """Two courses of blocks. The joints are one weak tone from the face."""
    x, y = x % 16, y % 16
    if y % 8 == 7 or x == (4 if y < 8 else 12):
        return 'wall2'
    return 'wall4' if y % 8 == 0 else 'wall3'


def plain(x, y):
    """The wall without joints: its lowest course, and the back of a case."""
    return 'wall3'


def shade(x, y):
    """The wall just below a floor or a sill."""
    return 'wall0' if y % 8 == 7 else 'wall1'


def flute(x, y):
    """Bronze with folds: the sides of the stairs, and the columns."""
    return f'bronze{(2, 3, 5, 3)[x % 4]}'


def panel(x, y):
    """Dark marble with small studs. The studs are where the original has dots."""
    x, y = x % 8, y % 4
    if (x, y) in ((1, 1), (5, 1), (3, 3), (7, 3)):
        return 'panel3'
    return 'panel2'


def glass(x, y):
    """A polished panel in a frame, with one reflection."""
    if y < 3:
        return 'wall1'
    if 12 < x + y < 17 and y < 13 or x + y == 18 and y < 11:
        return 'wall5'
    return 'wall3'


FLOOR = (1, 2, 2, 3, 3, 4, 4, 4, 5, 4, 4, 4, 3, 4, 3, 2)


def floor(x, y):
    return f'floor{FLOOR[y % 16]}'


def cylinder(ramp, x, left, right):
    """The tone of a round thing between two columns, light from the left."""
    k = (x - left) / max(1, right - left)
    for limit, tone in ((.06, 1), (.16, 3), (.24, 4), (.36, 5), (.52, 4), (.70, 3), (.86, 2)):
        if k <= limit:
            return f'{ramp}{tone}'
    return f'{ramp}1'


# --- the tiles --------------------------------------------------------------------

def plain_walls(b):
    for n in (0x10, 0x27, 0x30, 0x48, 0x5c):
        p = b.paper([n])
        p.fill(wall)
        b.keep(p)
    p = b.paper([0x32])
    p.fill(lambda x, y: 'dark0')
    b.keep(p)


def marks(b, p, where=None):
    """Damage on a wall. Ink that is close together is plaster that fell off, with
    brick behind; dots with space between them are damp; a dot alone is a chip."""
    where = where or set(p.every())
    solid = {(x, y) for x, y in where if p.ink(x, y)
             and sum(p.ink(x + a, y + c) for a, c in NEAR) >= 2}
    hole = solid | {(x + a, y + c) for x, y in solid for a, c in NEAR if p.ink(x + a, y + c)}
    dots = {(x, y) for x, y in where if p.ink(x, y)} - hole
    damp = set()
    for x, y in where:
        near = sum((x + i, y + j) in dots for i in (-1, 0, 1) for j in (-2, -1, 0, 1, 2))
        if near >= 2 and (x, y) not in hole:
            damp.add((x, y))
    for x, y in where:
        if (x, y) in hole:
            above = (x, y - 1) in hole
            p.put(x, y, 'brick0' if not above else 'brick1' if y % 4 == 3 or (x + y // 4 * 3) % 6 == 0 else 'brick3')
        elif (x, y) in damp:
            low = (x, y + 1) not in damp
            side = (x - 1, y) not in damp or (x + 1, y) not in damp
            p.put(x, y, 'wall2' if low or side else 'damp2')
        elif (x, y - 1) in hole or (x - 1, y) in hole:
            p.put(x, y, 'wall5')
        elif (x, y) in dots:
            p.put(x, y, 'damp2')


def damage(b):
    for n in (0x11, 0x12, 0x13, 0x14, 0x19, 0x1a, 0x1b, 0x28):
        p = b.paper([n])
        p.fill(wall)
        if n == 0x28:
            p.fill(lambda x, y: 'bronze3' if x == 0 else None)
        marks(b, p, {(x, y) for x, y in p.every() if n != 0x28 or x > 0})
        b.keep(p)


def pipe(x, y):
    return f'steel{(1, 2, 3, 4, 3, 3, 2, 2, 1, 0)[x - 6]}'


def pipes(b):
    for n in (0x17, 0x18):
        p = b.paper([n])
        p.fill(wall)
        p.fill(lambda x, y: pipe(x, y) if x > 5 else None)
        if n == 0x18:
            eaten = {(x, y) for x, y in p.every() if 7 < x < 14 and p.ink(x, y)}
            for x, y in p.every():
                if (x, y) in eaten:
                    p.put(x, y, 'rust1' if (x + 1, y) in eaten or x < 10 else 'rust2')
                elif 6 < x < 15 and any((x + i, y + j) in eaten for i, j in NEAR):
                    p.put(x, y, 'rust4' if (x + 1, y) in eaten else 'rust3')
        else:
            for x in range(6, 16):
                p.put(x, 6, 'steel1' if x > 12 or x < 7 else 'steel2')
                p.put(x, 7, 'steel4' if 7 < x < 12 else 'steel2')
                p.put(x, 9, 'steel0' if x > 12 or x < 7 else 'steel1')
        b.keep(p)
    p = b.paper([0x23])
    p.fill(wall)
    for x, y in p.every():
        if x < 6:
            p.put(x, y, f'steel{(1, 4, 1, 4, 3, 1)[x]}')
        elif x < 14:
            p.put(x, y, cylinder('steel', x, 6, 13))
        if 3 < x < 14 and p.ink(x, y) and p.ink(x + 1, y) and y > 9 and x < 12:
            p.put(x, y, 'rust3' if y % 2 else 'rust2')
    b.keep(p)


def drum(p, out, left=6, right=23):
    for x, y in p.every():
        if (x, y) in out:
            continue
        side = p.ink(x, y) and p.ink(x + 1, y) and p.ink(x - 1, y)
        name = cylinder('drum', x, left, right)
        tone = int(name[-1])
        if side and 8 < x < 21:                         # the lid and the hoops
            above = p.ink(x, y - 1)
            tone = max(0, tone - 2) if above else min(5, tone + 1)
        elif p.ink(x, y - 1) and p.ink(x + 1, y - 1) and p.ink(x - 1, y - 1):
            tone = max(0, tone - 2)
        p.put(x, y, f'drum{tone}')


def drums(b):
    for top in ((0x15, 0x3b), (0x3d, 0x3e)):
        p = b.paper(top, (0x16, 0x3c))
        p.fill(wall)
        if top[0] == 0x3d:
            boards(p, 0, 7)
            p.fill(lambda x, y: 'wall2' if y == 8 else None)
        out = p.around()
        out |= {(x, y) for x, y in p.every() if y < 8 or (top[0] == 0x3d and y < 10)}
        drum(p, out)
        b.keep(p)


def boards(p, first, last):
    """Old planks nailed before a window. rows: from first to last of the drawing."""
    lower = first == 0 and last < 8
    for x, y in p.every():
        if not first <= y <= last:
            continue
        if lower and y > 3:
            p.put(x, y, ('plank0', 'plank5', 'plank1', 'wall1')[y - 4])
        elif p.ink(x, y):
            p.put(x, y, 'plank0' if y == 0 or x % 32 > 29 or (p.ink(x - 1, y) and p.ink(x, y - 1)) else 'plank1')
        else:
            tone = 4 if p.ink(x - 1, y, True) else 3
            if (x // 3 + x // 16) % 3 == 1:
                tone -= 1
            if not lower and y == 1:
                tone = 1
            if not lower and y > 1 and (y + x // 3 * 5) % 11 == 0:
                tone -= 1
            p.put(x, y, f'plank{tone}')


def windows(b):
    p = b.paper([0x35, 0x36])
    boards(p, 0, 15)
    b.keep(p)
    p = b.paper([0x37, 0x38, 0x39])
    p.fill(wall)
    boards(p, 0, 7)
    marks(b, p, {(x, y) for x, y in p.every() if x > 31 and y > 7})
    p.fill(lambda x, y: 'wall2' if y == 8 else None)
    b.keep(p)


def slab(p, x, y):
    """A floor: its lit edge, the web of the girder, the flange and its shadow."""
    x %= 16
    if y < 2:
        return ('rust5', 'rust6')[y]
    if y == 2:
        return 'rust1'
    if y == 8:
        return 'rust4'
    if y == 9:
        return 'rust3'
    if y in (10, 11, 12):
        return ('rust2', 'rust1', 'rust0')[y - 10]
    if y > 12:
        return shade(x, y) if y < 15 else 'wall2'
    if x in (0, 15):
        return 'rust3' if x else 'rust4'
    if not p.ink(x, y):
        return 'rust4' if p.ink(x, y - 1) else 'rust3'
    return 'rust1' if not p.ink(x, y - 1) or y == 3 else 'rust0'


def lintel(p, x, y):
    """The edge of a roof and the head of a door."""
    x %= 16
    if y < 5:
        return ('bronze3', 'bronze7', 'bronze1', 'bronze5', 'bronze1')[y]
    if y < 11:
        if y in (6, 8) and not p.ink(x, y):
            return 'brass1'
        if y == 7 and not p.ink(x, y):
            return 'brass3'
        return 'bronze2' if y in (5, 10) else 'bronze1'
    if y < 13:
        return ('bronze3', 'bronze0')[y - 11]
    return shade(x, y) if y < 15 else 'wall2'


def floors(b):
    p = b.paper([0x34])
    p.fill(lambda x, y: slab(p, x, y))
    b.keep(p)
    p = b.paper([0x2e])
    p.fill(lambda x, y: lintel(p, x, y))
    b.keep(p)
    solid = b.paper([0x34])
    for n in (0x40, 0x41, 0x46):
        p = b.paper([n])
        roof = b.paper([0x2e])
        for x, y in p.every():
            stairs = x > (7 if n == 0x40 else 8) if n != 0x46 else x < 7
            if y > 9 or (stairs and y > 0):
                name = flute(x, y)
            else:
                name = lintel(roof, x, y) if n == 0x40 else slab(solid, x, y)
                if y == 9:
                    name = 'bronze1'
            p.put(x, y, name)
        b.keep(p)
    for n in (0x3f, 0x45):
        p = b.paper([n])
        p.fill(wall)
        out = p.flood((0, 0), (15, 0))
        for x, y in p.every():
            if (x, y) in out:
                continue
            top = 0 if (x > 7) == (n == 0x3f) else 8
            name = flute(x, y)
            if y == top:
                name = 'bronze7'
            elif y == top + 1:
                name = 'bronze1'
            elif n == 0x45 and x == 7 and y < 8:
                name = 'bronze1'
            elif n == 0x3f and x == 8 and y < 8:
                name = 'bronze5'
            p.put(x, y, name)
        b.keep(p)
    p = b.paper([0x2f])
    p.fill(flute)
    b.keep(p)


def lattice(p, ramp, hollow):
    """An upright of two angles with braces between them."""
    for x, y in p.every():
        if x in (0, 15):
            name = f'{ramp}{1 if x else 2}'
        elif x in (1, 14):
            name = f'{ramp}{5 if x == 1 else 4}'
        elif x in (2, 13) and p.ink(x, y):
            name = f'{ramp}1'
        elif p.ink(x, y):
            name = hollow
        else:
            lit = p.ink(x, y - 1) or p.ink(x - 1, y)
            name = f'{ramp}{4 if lit else 3}'
        p.put(x, y, name)


def crate(p, ramp='wood'):
    """A box with a frame and a cross. Behind the cross are upright boards."""
    for x, y in p.every():
        edge = min(x, y, 15 - x, 15 - y)
        if edge == 0:
            tone = 1 if x == 15 or y == 15 else 3
        elif edge == 1:
            tone = 6 if y == 1 else 5 if x == 1 else 4 if x == 14 else 3
            if (x, y) in ((1, 1), (14, 1), (1, 14), (14, 14)):
                tone = 1
        elif edge == 2:
            tone = 1 if y == 2 or x == 2 else 2
        elif p.ink(x, y):
            tone = 1 if x in (5, 10) or p.ink(x, y - 1) != p.ink(x, y) else 2
        else:
            tone = 6 if p.ink(x, y - 1) else 5 if p.ink(x - 1, y) else 4
        p.put(x, y, f'{ramp}{tone}')


def boxes(b):
    p = b.paper([0x31])
    lattice(p, 'rust', 'dark0')
    b.keep(p)
    p = b.paper([0x44])
    crate(p)
    b.keep(p)
    p = b.paper([0x43])                     # slats on two posts
    for x, y in p.every():
        s = y % 4
        tone = (5, 4, 3, 0)[s]
        if (x + y // 4 * 7) % 13 == 5 and s in (1, 2):
            tone -= 1
        if x in (2, 13) and s == 1:
            tone = 1
        if x == 15 or (s < 3 and x == 14):
            tone = max(0, tone - 1 - (x == 15))
        if x == 0 and s < 3:
            tone += 1
        p.put(x, y, f'wood{tone}')
    b.keep(p)
    p = b.paper([0x42])                     # a machine's cabinet
    p.relief('steel', list(p.every()), ink=1, low=2, high=4)
    for x, y in p.every():
        if y in (0, 15) or x in (0, 15):
            p.put(x, y, 'steel3' if y == 0 else 'steel1' if x == 0 else 'steel0')
        elif y == 1 or y == 8:
            p.put(x, y, 'steel5' if y == 1 else 'steel4')
        elif 10 < y < 14 and 3 < x < 12:
            p.put(x, y, 'dark0' if p.ink(x, y) else 'pistol1' if x < 7 else 'fast1' if x < 9 else 'red0')
    b.keep(p)


def lab(b):
    """The table with the powder."""
    p = b.paper([0x1c, 0x2d, 0x2d, 0x22])
    p.fill(wall)
    out = p.flood((0, 0), (63, 0))
    for x, y in p.every():
        if (x, y) in out:
            continue
        if y > 9:
            end = x < 7 or x > 50
            p.put(x, y, ('steel1', 'steel6', 'steel4', 'steel1', 'steel2', 'wall1')[y - 10] if not end or y in (11, 12)
                  else 'steel1')
        elif x < 16:                        # a jar with a green liquid
            if p.ink(x, y):
                p.put(x, y, 'steel1' if x < 13 else 'steel2')
            else:
                p.put(x, y, 'snow2' if y < 4 else 'leaf4' if x < 11 else 'leaf3')
            if p.ink(x, y) and 9 < x < 12 and 3 < y < 10:
                p.put(x, y, 'leaf2')
        else:
            p.put(x, y, 'snow0' if p.ink(x, y) and not p.ink(x, y - 1) else 'snow1' if p.ink(x, y)
                  else 'snow2')
    b.keep(p)
    p = b.paper([0x1d])
    p.fill(wall)
    for x, y in p.every():
        if 9 < x < 15:
            p.put(x, y, f'steel{(1, 4, 3, 1, 0)[x - 10]}')
        if y < 2 and x > 8:
            p.put(x, y, 'steel1' if 9 < x < 15 else 'wall1')
    b.keep(p)
    p = b.paper([0x3a])                     # a lamp under the floor above
    p.fill(wall)
    for x, y in p.every():
        if y < 7:
            if y in (3, 4):
                name = 'steel1' if x < 3 or x > 12 else 'snow2' if not p.ink(x, y) or y == 4 else 'snow1'
            else:
                name = ('steel1', 'steel4', 'steel2', '', '', 'snow1', 'snow0')[y]
                if x in (0, 15):
                    name = 'steel1'
        elif y == 7:
            name = 'steel1'
        else:
            wide = 7 - (y - 8) // 2
            inside = abs(x - 7.5) < wide - 1
            name = ('wall7' if y < 9 else 'wall6' if y < 11 else 'wall5') if inside and y < 14 else wall(x, y)
        p.put(x, y, name)
    b.keep(p)


def brick(b):
    p = b.paper([0x1f])
    for x, y in p.every():
        if y < 2:
            name = ('plank2', 'plank5')[y]
        elif not p.ink(x, y):
            name = 'brick0'
        else:
            tone = 3 if not p.ink(x, y - 1) else 2
            if (x - (4 if y // 4 % 2 else 11)) % 16 < 5 and y // 4 % 2:
                tone -= 1
            if not p.ink(x + 1, y, True):
                tone = 1
            name = f'brick{tone}'
        p.put(x, y, name)
    b.keep(p)


def logo(p, ramp='brass', plate=('dark1', 'dark0')):
    for x, y in p.every():
        if p.ink(x, y):
            edge = min(x, y, 15 - x, 15 - y)
            p.put(x, y, f'{ramp}{1 if x == 15 or y == 15 else 2}' if edge == 0 else plate[y > 7])
        else:
            lit = x + y < 15
            p.put(x, y, f'{ramp}{4 if lit else 3}')


def hall(b):
    p = b.paper([0x25])
    p.fill(panel)
    b.keep(p)
    for n in (0x55, 0x56, 0x57, 0x58, 0x59):
        p = b.paper([n])
        p.fill(panel)
        for x, y in p.every():
            left = n in (0x55, 0x59) and x < 4
            right = n in (0x56, 0x58) and x > 11
            foot = n in (0x55, 0x56, 0x57) and y > 11
            k = x if left else x - 12 if right else None
            f = y - 12 if foot else None
            if foot and (k is None or (n == 0x55 and k + f > 2)):
                p.put(x, y, ('brass1', 'brass3', 'brass1', 'brass0')[f])
            elif k is not None:
                p.put(x, y, ('brass0', 'brass3', 'brass2', 'brass0')[k])
            elif (n in (0x55, 0x59) and x == 4):
                p.put(x, y, 'panel1')
        b.keep(p)
    p = b.paper([0x24])
    p.fill(panel)
    for x, y in p.every():
        if 3 < y < 12:
            p.put(x, y, 'brass5' if not p.ink(x, y) and 0 < x < 15 else 'brass2' if y == 4 else 'brass0' if y == 11
                  else 'dark0')
    b.keep(p)
    p = b.paper([0x26])
    logo(p)
    b.keep(p)
    for n in (0x54, 0x5a):
        p = b.paper([n])
        p.fill(floor)
        for x, y in p.every():
            if n == 0x5a and y == 0:
                p.put(x, y, 'floor0')
            elif p.ink(x, y):
                p.put(x, y, f'floor{max(1, FLOOR[y] - 1)}')
                for a in (-1, 1):
                    if not p.ink(x + a, y, True):
                        p.put(x + a, y, f'floor{max(1, FLOOR[y] - 1)}')
        b.keep(p)
    # Frames: a rail above, posts at the sides. 1e and 2a are only posts.
    for n in (0x1e, 0x2a, 0x20, 0x21, 0x33, 0x4d):
        p = b.paper([n])
        p.fill(glass if n in (0x20, 0x33) else (lambda x, y: 'wall1' if y < 3 else 'wall3') if n == 0x21
               else plain if n == 0x4d else wall)
        for x, y in p.every():
            if n in (0x20, 0x21, 0x33) and y < 2:
                p.put(x, y, ('bronze6', 'bronze1')[y])
            elif (n in (0x20, 0x2a) and x == 0) or (n in (0x21, 0x1e) and x == 15):
                p.put(x, y, 'bronze2')
            elif n == 0x20 and x == 1:
                p.put(x, y, 'wall5')
            elif n == 0x4d and y > 13:
                p.put(x, y, ('panel1', 'panel0')[y - 14])
            elif n == 0x4d and y == 13:
                p.put(x, y, 'wall5')
        b.keep(p)
    p = b.paper([0x4c])                     # arms on a board
    p.fill(plain)
    for x, y in p.every():
        if p.ink(x, y):
            p.put(x, y, 'brass4' if not p.ink(x, y - 1) and not p.ink(x - 1, y) else 'brass3' if x < 10 else 'brass2')
        elif p.ink(x - 1, y - 1) and not p.ink(x, y - 1) and not p.ink(x - 1, y):
            p.put(x, y, 'wall1')
    b.keep(p)
    p = b.paper([0x4b])                     # a bowl with its light on the wall
    p.fill(wall)
    out = p.around()
    for x, y in p.every():
        if y < 4 and abs(x - 7) < 7 - (3 - y):
            p.put(x, y, ('wall4', 'wall5', 'wall6', 'wall7')[y])
        if (x, y) in out:
            continue
        if y == 4:
            name = 'brass5'
        elif p.ink(x, y):
            name = 'brass1' if x > 9 or y > 10 else 'brass2'
        else:
            name = 'brass4' if x < 7 else 'brass3'
        p.put(x, y, name)
    b.keep(p)


def desk(b):
    """The man at the desk, his pens and his terminal."""
    p = b.paper([0x52, 0x53, 0x5b])
    p.fill(wall)
    out = p.around()
    for x, y in p.every():
        if (x, y) in out:
            continue
        ink = p.ink(x, y)
        if x > 30:                                      # the terminal
            name = ('steel1' if x < 43 else 'steel2') if ink else 'pistol1' if y < 7 else 'steel4'
            if ink and not p.ink(x, y - 1) and y < 9:
                name = 'steel5'
            if x > 42 and ink and not p.ink(x - 1, y):
                name = 'steel4'
        elif 13 < x < 22 and y < 8:                     # the head
            name = ('brick1' if y < 3 or x in (15, 20, 21) else 'brick0') if ink else 'skin2' if x < 18 else 'skin1'
        elif 4 < x < 10 and (y < 13):
            name = 'brass2' if ink else 'brass4'
            if y < 4:
                name = 'red0' if y == 0 else 'brass5'
        elif x < 4:
            name = 'plank3' if ink else 'plank6'
        elif 15 < x < 21 and y > 7:                     # shirt and tie
            name = 'suit0' if ink else 'white' if y < 12 else 'snow1'
            if x == 18 and y > 9:
                name = 'red0'
        elif x > 22 and y > 13 and not ink:
            name = 'skin1'
        elif x == 27 and y < 11:
            name = 'plank6'
        else:
            name = ('suit1' if not p.ink(x, y - 1) or not p.ink(x - 1, y) else 'suit0') if ink else 'suit2'
        p.put(x, y, name)
    b.keep(p)


def plant(p, out, pot, pots):
    """Leaves above, a pot below. pot: its first row; pots: the tones of the pot."""
    for x, y in p.every():
        if (x, y) in out:
            continue
        ink = p.ink(x, y)
        if y < pot:
            if ink:
                name = 'leaf0' if p.ink(x, y - 1) and p.ink(x - 1, y) else 'leaf1' if p.ink(x, y - 1) else 'leaf2'
            else:
                name = 'leaf4' if p.ink(x, y - 1) and x < 9 else 'leaf3'
        else:
            tone = 0 if ink and y > pot else 3 if x < 6 else 2 if x < 9 else 1
            name = pots[tone]
        p.put(x, y, name)


def hall_plant(b):
    p = b.paper([0x29])
    p.fill(panel)
    for x, y in p.every():
        if y > 11:
            p.put(x, y, ('brass1', 'brass3', 'brass1', 'brass0')[y - 12])
    out = p.flood((0, 0), (15, 0), (15, 5), (15, 9), (14, 8), (0, 10), (0, 8), (0, 13), (15, 13), (15, 6))
    out |= {(x, y) for x, y in p.every() if y > 11 and (x < 4 or x > 11)}
    out |= {(x, y) for x, y in p.every() if x in (0, 1, 13, 14, 15) and y > 7}
    plant(p, out, 9, ('brick1', 'brick2', 'brick4', 'rust6'))
    b.keep(p)


def robot(p, body):
    """ED-209: grey steel, dark below, with a red light in front."""
    for x, y in body:
        if p.ink(x, y):
            around = sum(p.ink(x + a, y + c, True) for a, c in NEAR)
            edge = any((x + a, y + c) not in body for a, c in NEAR)
            name = 'robot0' if edge or around < 3 else 'robot2' if y % 3 else 'robot1'
        else:
            up = p.ink(x, y - 1) or p.ink(x - 1, y)
            down = p.ink(x, y + 1) or p.ink(x + 1, y)
            tone = 6 if up and not down else 4 if down and not up else 5
            if y > 13:
                tone -= 1
            if y > 40:
                tone += 1
            name = f'robot{tone}'
        p.put(x, y, name)
    for x in range(2, 8):
        if (x, 9) in body and not p.ink(x, 9):
            p.put(x, 9, 'red0' if x < 4 else 'robot6')


def guard(b):
    p = b.paper([0x4e, 0x4f, 0x50], [0x51, 0x47, 0x2f], [0x49, 0x4a, 0x54])
    for x, y in p.every():
        if y > 31:
            name = floor(x, y)
        elif x > 31 or (x > 29 and y < 5):
            name = flute(x, y)
        elif y > 29:
            name = ('panel1', 'panel0')[y - 30]
        else:
            name = 'wall5' if y == 29 else plain(x, y) if y > 15 else wall(x, y)
        p.put(x, y, name)
    out = p.flood((0, 0), (1, 12), (47, 0), (2, 20), (0, 33), (1, 45), (30, 40), (31, 34), *[(x, 0) for x in range(29, 48)],
                  *[(x, 15) for x in range(33, 48)], *[(31, y) for y in range(20, 32)], (0, 47))
    body = set()
    for x, y in p.every():
        if (x, y) in out or (x > 31 and y > 15) or (y > 31 and p.ink(x, y) and not any(
                p.ink(x + a, y + c) for a, c in ((0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)))):
            continue
        if x > 31 and p.ink(x, y) and (x + 1, y) in out and ((x - 1, y) in out or y > 10):
            continue
        if 29 < y < 32 and x < 16:
            continue
        if x < 3 and 33 < y < 40:
            continue
        if x == 30 and y == 0:
            continue
        body.add((x, y))
    robot(p, body)
    b.keep(p, 0x4e, 0x4f, 0x50, 0x51, 0x47, 0x49, 0x4a)
    p = b.paper([0x2b, 0x2c])               # not in the maps
    p.fill(wall)
    out = p.around()
    robot(p, {q for q in p.every() if q not in out})
    b.keep(p)


def items(b):
    for n, ramp in ((0x5d, 'energy'), (0x5e, 'pistol'), (0x5f, 'fast'), (0x60, 'three'), (0x61, 'big')):
        p = b.paper([n])
        item(p, ramp, wall)
        b.keep(p)


def main():
    b = Book('tilesB')
    for paint in (plain_walls, damage, pipes, drums, windows, floors, boxes, lab, brick, hall, desk,
                  hall_plant, guard, items):
        paint(b)
    b.save()


if __name__ == '__main__':
    main()

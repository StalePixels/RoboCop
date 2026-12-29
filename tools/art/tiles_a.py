#!/usr/bin/env python3
"""Paints the tiles of the street, set A. usage: tools/art/tiles_a.py

It writes art/tilesA/*.png. Then run art.py make tilesA and sheet.py tilesA.

A painter gets one tile and gives a colour name for each pixel. It asks the
original's tile, read by art.py, only whether a pixel is set. The materials
(brick, plaster, concrete) are functions of x and y with a period of 16, so that
tiles join on every side. The light comes from the upper left.
"""
import os

import art

GROUP = 'tilesA'


def names():
    path, out = os.path.join(art.KEPT, GROUP + '.pal'), {}
    lines = [li for li in open(path) if li.strip() and not li.startswith('#')]
    for n, li in enumerate(lines):
        name = li.split()[3]
        assert name not in out, name
        out[name] = n
    assert len(out) <= 128
    return out


class Tile:
    """The original's pixels. Outside the tile, a pixel is like the nearest inside."""

    def __init__(self, rows):
        self.rows = rows

    def __call__(self, x, y):
        return self.rows[min(15, max(0, y))][min(15, max(0, x))] == 1

    def near(self, x, y, r, want=True):
        return any(self(x + i, y + j) == want for j in range(-r, r + 1) for i in range(-r, r + 1)
                   if 0 <= x + i < 16 and 0 <= y + j < 16)


# --- materials -----------------------------------------------------------------

# Trowel marks, which are haze in the sky and stains on the ground: x, y, length.
MARKS = [(2, 3, 11), (6, 4, 5), (11, 10, 9), (13, 11, 4)]


def plaster(x, y):
    for a, b, n in MARKS:
        if y % 16 == b and (x - a) % 16 < n:
            return 'plaster6'
    return 'plaster5'


def in_mortar(x, y):
    """Courses of 4 pixels, half a brick to the side in every second one."""
    row = y >> 2 & 3
    return y & 3 == 3 or x in ((2, 11) if row & 1 else (6, 15))


# The sort of each brick: two in each course.
SORTS = ['AB', 'CA', 'BA', 'AC']


def brick(x, y, joint):
    row = y >> 2 & 3
    if joint:
        return 'mortar0' if y & 3 == 3 else 'mortar1'
    first, second = (3, 11) if row & 1 else (7, 15)
    sort = SORTS[row][int(not first <= x <= second)]
    left = x == first or x == (12 if row & 1 else 0)
    level = 2 if y & 3 == 0 or left and y & 3 == 1 else 1
    if y & 3 == 2 and x in (second - 1, 5, 1):
        level = 0
    return f'brick{sort}{level}'


def concrete(x, y, white):
    """The wall under a shop window: two ledges, then the face."""
    if y == 0:
        return 'stone7'
    if y == 1:
        return 'stone2'
    if y == 2:
        return 'stone6'
    if y == 3:
        return 'stone1'
    if y == 4:
        return 'stone4' if white else 'stone2'
    if y >= 14:
        return 'stone3' if white else 'stone1'
    if y == 5:
        return 'stone6' if x % 8 < 5 else 'stone5'
    return 'stone3' if y == 13 else 'stone4' if y >= 11 or y == 9 and 3 < x < 9 else 'stone5'


def kerb(x, y, white):
    """Rows 0 to 6 of the pavement and of a lintel."""
    if y == 0:
        return 'stone0'
    if y < 4:
        if x == 15:
            return 'stone2'
        return ('stone7', 'stone6', 'stone5')[y - 1]
    if y == 4:
        return 'stone4' if white else 'stone1'
    return 'stone0' if y == 5 else 'stone5'


def ledge(x, y, white):
    """Rows 0 to 7 of the ledge on a brick wall: a slab on small blocks."""
    if y in (1, 2):
        return 'stone1' if not white else 'stone7' if y == 1 else 'stone5'
    if y in (4, 5):
        return 'stone0' if not white else 'stone6' if y == 4 else 'stone3'
    return 'stone0' if y < 7 else 'mortar0'


def dark(x, y):
    """Behind glass and in doorways, and the asphalt."""
    return 'night2'


# Wet marks on the asphalt: x, y, length.
WET = [(2, 9, 4), (10, 11, 5), (5, 14, 3)]


def dim_wall(x, y):
    """Bricks that are nearly too dark to see: alleys and the backs of shops."""
    if y & 3 == 3 and (x + 4 * (y >> 2 & 1)) % 8 < 6 or y & 3 != 3 and x == (3 if y & 4 else 7) + 8 * (y >> 3):
        return 'night1'
    return dark(x, y)


# The light of a room, seen in the lowest rows of its window.
LIGHT = [None, None, None, 'glow0', 'glow0', 'glow1', 'glow1', 'glow2', 'glow3', 'glow3', 'glow4']


def bars(x, y, white):
    if not white:
        return 'iron0'
    return 'iron3' if x % 4 == 1 else 'iron2'


# --- the painters ----------------------------------------------------------------

PAINT = {}


def paints(*numbers):
    def keep(f):
        for n in numbers:
            PAINT[n] = f
        return f
    return keep


@paints(0x10, 0x5c, 0x14, 0x1b)
def wall(t, n, x, y):
    return plaster(x, y) if t(x, y) else 'plaster2'


@paints(0x11, 0x12)
def dirt(t, n, x, y):
    """Damp that runs down: the space between two marks of a column is wet."""
    if not t(x, y):
        return 'plaster3'
    marks = sum(not t(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if 0 <= x + i < 16)
    if marks >= 2:
        return 'plaster4'
    return plaster(x, y)


@paints(0x13, 0x15, 0x16)
def cracks(t, n, x, y):
    if not t(x, y):
        return 'plaster1' if t(x - 1, y) or t(x, y - 1) else 'plaster2'
    if x and y and (not t(x - 1, y) or not t(x, y - 1)):
        return 'plaster7' if not t(x - 1, y - 1) or not t(x, y - 1) else 'plaster6'
    return plaster(x, y)


@paints(0x4b)
def peeled(t, n, x, y):
    """Plaster that fell off a brick wall."""
    if t(x, y):
        if y and not t(x, y - 1) or x and not t(x - 1, y):
            return 'plaster7'
        return plaster(x, y)
    if y and t(x, y - 1):
        return 'mortar0'
    return brick(x, y, in_mortar(x, y))


@paints(0x30)
def bricks(t, n, x, y):
    return brick(x, y, t(x, y))


@paints(0x27)
def broken(t, n, x, y):
    if t(x, y) and not in_mortar(x, y):
        return 'plaster6' if y and t(x, y - 1) and not in_mortar(x, y - 1) else 'plaster5'
    if t(x, y):
        beside = [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]
        if sum(t(i, j) and not in_mortar(i, j) for i, j in beside if 0 <= i < 16 and 0 <= j < 16) >= 2:
            return 'plaster5'
        return brick(x, y, True)
    return 'mortar0' if in_mortar(x, y) else brick(x, y, False)


@paints(0x3e)
def wall_ledge(t, n, x, y):
    return ledge(x, y, t(x, y)) if y < 8 else brick(x, y, t(x, y))


@paints(0x28)
def rubbish(t, n, x, y):
    """Bags, boards, tins and paper on the ground."""
    bag = y < 9
    if not t(x, y):
        if y and t(x, y - 1):
            return 'night4' if bag else 'wood4'
        return 'night1' if bag else 'wood2' if x & 1 else 'wood1'
    around = sum(not t(x + i, y + j) for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1)))
    if around >= 3:
        return 'paper'
    if around == 2:
        return 'bottle' if bag and x > 6 else 'wood3' if not bag else 'night4'
    return 'plaster4' if y and not t(x, y - 1) else plaster(x, y)


@paints(0x29, 0x2a)
def corner(t, n, x, y):
    if not t(x, y):
        edge = y < 15 and t(x, y + 1)
        inside = n == 0x29 and x < y or n == 0x2a and x > 15 - y
        return 'plaster2' if inside else 'night1' if edge else dim_wall(x, y)
    if y and not t(x, y - 1):
        return 'plaster4'
    return plaster(x, y)


@paints(0x1a)
def horizon(t, n, x, y):
    return 'plaster1' if y == 0 else 'plaster7' if y == 1 else 'plaster4' if y == 2 else plaster(x, y)


@paints(0x1c, 0x19)
def pole(t, n, x, y):
    if x < 3:
        if n == 0x19 and 2 <= y <= 4:
            return 'iron1' if y == 4 else 'iron3'
        return ('iron1', 'iron4', 'iron0')[x]
    return 'iron0' if not t(x, y) else plaster(x, y)


@paints(0x21, 0x23)
def traffic(t, n, x, y):
    lamps = {0x23: [(4, 'stop', 'red1'), (12, 'wait', 'crate1')], 0x21: [(4, 'go', 'iron1')]}[n]
    for cy, on, off in lamps:
        if (x - 8) ** 2 + (y - cy) ** 2 <= 5:
            return on if t(x, y) or (x, y) == (8, cy) else off
    top, bottom = (0, 7) if n == 0x21 else (3, 15)
    inside = top <= y <= bottom and (4 <= x <= 12 or x >= 1 and 2 <= (y - (0 if y < 8 else 8)) <= 6)
    if not t(x, y):
        return 'night1'
    return ('crate3' if x < 8 else 'crate2') if inside and t.near(x, y, 1, False) else plaster(x, y)


# --- the city ------------------------------------------------------------------

def pane(n, x, y):
    """The windows of a block far away. Some have a light."""
    if n in (0x22, 0x24) and y >> 3 and x in (9, 10) and y & 7 > 4:
        return 'citylamp'
    return 'city2' if y & 7 == 5 else 'city1' if x & 3 else 'city0'


@paints(0x17, 0x18, 0x22, 0x24)
def block(t, n, x, y):
    if n in (0x18, 0x22) and y < 10 or n in (0x17, 0x18) and x < 6:
        return plaster(x, y) if t(x, y) else 'city1' if x & 1 else 'city0'
    if n in (0x18, 0x22) and y < 14:
        return 'city1' if not t(x, y) else 'city5' if y == 11 else 'city4'
    if n in (0x17, 0x18) and x == 6 or n in (0x22, 0x24) and x == 15:
        return 'city1'
    if t(x, y):
        return 'city5' if n in (0x17, 0x18) and x == 7 else 'city3'
    return pane(n, x, y)


@paints(0x1d, 0x1e, 0x1f, 0x20)
def tower(t, n, x, y):
    ribs = n == 0x20 and x >= 7 or n == 0x1f and y > 11 and x > 7
    if ribs:
        return 'city4' if n == 0x1f and y == 12 and x < 15 else 'city3' if t(x, y) else 'city1'
    if n in (0x1d, 0x1f) and x > y or n == 0x1f and x > 7 and y < 11:
        return plaster(x, y)
    if n == 0x1f and (x == 7 or x > 7 and y == 11):
        return 'city1'
    if n == 0x1d and x == y or n == 0x1f and x == y:
        return 'city5'
    if x == 0 and n in (0x1d, 0x1e):
        return 'city1'
    if t(x, y):
        return 'city6'
    return 'citylamp' if (x, y) == (8, 6) else 'city1'


@paints(0x4d)
def offices(t, n, x, y):
    if y < 2 or x == 2 or x < 2:
        return 'city3' if t(x, y) else 'city0' if y == 1 or x == 2 else 'city1'
    if t(x, y):
        return 'plaster4' if y == 2 or x == 3 else 'plaster2'
    return 'city1' if x % 3 else 'city0'


# --- windows and doors -----------------------------------------------------------

@paints(0x32)
def black(t, n, x, y):
    return dim_wall(x, y)


def glass(x, y):
    """Two bands of the street's light on the glass."""
    if x + y in (9, 10, 12) and 4 <= x <= 11:
        return 'night3'
    return dark(x, y)


@paints(0x34, 0x36, 0x37, 0x38, 0x39, 0x2f)
def window(t, n, x, y):
    left, right = n in (0x34, 0x37, 0x2f), n in (0x36, 0x38)
    low = n in (0x37, 0x38, 0x39)
    if low and y > 10:
        if left and x == 0 or right and x > 13:
            return 'mortar0'
        return {11: 'frame3', 12: 'frame0', 13: 'frame2', 14: 'night0', 15: 'night1'}[y]
    if left and x < 3:
        return ('mortar0', 'frame3', 'night0')[x]
    if right and x > 12:
        return ('frame1', 'mortar0', 'mortar0')[x - 13]
    if n == 0x2f and t(x, y):
        return 'frame2'
    if low and LIGHT[y]:
        return LIGHT[y]
    return glass(x, y) if n in (0x34, 0x36) else dark(x, y)


@paints(0x3a, 0x33, 0x47)
def pavement(t, n, x, y):
    if n == 0x33 and x > 13 or n == 0x47 and x == 0:
        return 'stone0'
    if y < 7:
        return kerb(x, y, t(x, y))
    if n == 0x33 and x == 13:
        return 'frame1'
    if n == 0x47 and x == 1:
        return 'frame3'
    if n == 0x47 and x == 2 or y == 7:
        return 'night0'
    if n == 0x3a and any(y == b and a <= x < a + k for a, b, k in WET):
        return 'night1'
    return dark(x, y)


@paints(0x25, 0x26)
def panes(t, n, x, y):
    if x in (0, 15) or y in (0, 15):
        return 'mortar0'
    if x in (1, 14) or y in (1, 14):
        return 'frame3' if y == 1 or x == 1 else 'frame1'
    if n == 0x25:
        if t(x, y):
            return 'night6' if x + y < 16 else 'night5'
        return 'night3' if x + y < 9 or x + y > 23 else 'night0'
    if x == 2 or y == 2:
        return 'glow2'
    if x + y in (12, 13, 15):
        return 'glow5'
    return 'glow4' if y > 9 else 'glow3'


@paints(0x41, 0x42, 0x44)
def base(t, n, x, y):
    if n == 0x41 and x == 0 or n == 0x44 and x == 15:
        return 'stone0'
    if 5 < y < 13:
        if not t(x, y):
            return 'stone1'
        if x and not t(x - 1, y):
            return 'stone6'
    return concrete(x, y, t(x, y))


# --- stairs, iron and wood --------------------------------------------------------

@paints(0x40)
def railing(t, n, x, y):
    return bars(x, y, t(x, y))


@paints(0x2c, 0x2d)
def flight(t, n, x, y):
    """Bars above a string that goes down at a slant, bricks below it."""
    d = 14 - x - y if n == 0x2c else x - y
    if d < (-1 if n == 0x2c else -1):
        return brick(x, y, t(x, y))
    if d <= 0:
        return 'iron4' if d == 0 else 'iron1'
    return bars(x, y, t(x, y))


@paints(0x3f, 0x45, 0x48, 0x49)
def steps(t, n, x, y):
    left = n in (0x3f, 0x48)
    if y < 8 and (x < 8 if left else x >= 8):
        if n in (0x48, 0x49):
            if x == (7 if left else 8):
                return 'stone1'
            return ledge(x, y, t(x, y))
        return brick(x, y, t(x, y))
    if y in (8, 9) and (x <= 8 if left else x >= 7):
        return 'iron4' if y == 8 else 'iron1'
    if y < 8 and x == (8 if left else 7):
        return 'iron4' if left else 'iron1'
    return bars(x, y, t(x, y))


@paints(0x31)
def pipes(t, n, x, y):
    k = x % 5
    if k == 0 or x == 15:
        return 'pipe0'
    if t(x, y):
        return ('', 'pipe4', 'pipe3', 'pipe2', 'pipe2')[k]
    return ('', 'pipe2', 'pipe2', 'pipe1', 'pipe1')[k]


@paints(0x35, 0x2b)
def boards(t, n, x, y):
    if n == 0x2b and y < 8:
        return dark(x, y)
    board = (x + 1) // 3
    if not t(x, y):
        return 'wood0'
    if x % 3 == 1:
        return 'wood4' if board & 1 else 'wood3'
    return 'wood2' if board != 3 else 'wood1'


@paints(0x43)
def crate(t, n, x, y):
    if not t(x, y):
        return 'crate0' if y % 2 or y == 0 or x in (0, 15) else 'crate1'
    if x < 5 or x == 14:
        return 'crate4' if x in (1, 3) else 'crate3'
    return 'crate4' if y == 2 else 'crate2' if y % 4 == 0 else 'crate3'


# --- signs and shops --------------------------------------------------------------

def neon(t, x, y, letter, near, far, ground):
    if t(x, y):
        return letter
    if t.near(x, y, 1):
        return near
    if 0 < x < 15 and 0 < y < 15 and t.near(x, y, 2):
        return far
    return ground


@paints(0x4e)
def sale(t, n, x, y):
    if t(x, y):
        return 'pink3'
    return neon(t, x, y, '', 'pink1', 'pink0', dim_wall(x, y))


@paints(0x4c)
def way_out(t, n, x, y):
    if y in (1, 9) and t(x, y):
        return 'red3'
    if 1 < y < 9 and 0 < x < 15:
        return 'red4' if t(x, y) else 'red0'
    return dim_wall(x, y)


@paints(0x4a)
def pits(t, n, x, y):
    if 4 < y < 13 and 0 < x < 15:
        if y in (5, 12) or x in (1, 14):
            return 'amber0'
        return 'amber2' if t(x, y) else 'amber1' if t.near(x, y, 1) else 'amber0'
    return concrete(x, y, t(x, y))


@paints(0x3b, 0x3c, 0x3d)
def board(t, n, x, y):
    if y in (0, 15) or n == 0x3b and x == 0 or n == 0x3d and x == 15:
        return 'sign0'
    slot = n == 0x3c or n == 0x3b and x > 7 or n == 0x3d and x < 8
    if slot and 3 <= y <= 7:
        return ('tube1' if y == 4 else 'tube0') if t(x, y) else 'sign0'
    if not t(x, y):
        return 'sign0'
    if y == 1 or n == 0x3b and x == 1:
        return 'sign3'
    if slot and y in (2, 8):
        return 'sign3'
    return 'sign1' if y > 10 or n == 0x3d and x == 14 else 'sign2'


@paints(0x2e)
def television(t, n, x, y):
    if x in (0, 15) or y in (0, 11, 15):
        return 'night0'
    if y > 11:
        return 'night0' if not t(x, y) else 'wood3' if y == 12 else 'wood2'
    if x == 1 or y == 1 or x == 12 or y == 10 or x > 12:
        return ('wood4' if x == 1 or y == 1 else 'wood2') if t(x, y) else 'wood0'
    if x == 2 or y == 2 or x == 11:
        return 'tv0'
    return 'tv3' if t(x, y) else 'tv2' if x + y < 11 else 'tv1'


@paints(0x46)
def telephone(t, n, x, y):
    r = (x - 7.5) ** 2 + (y - 7) ** 2
    if r < 12:
        return ('frame3' if x + y < 16 else 'frame2') if t(x, y) else 'frame0'
    if t(x, y):
        return 'red3' if y < 6 and x < 10 or y == 13 and x < 8 else 'red2'
    return 'red1' if 3 < x < 12 and 3 < y < 13 else dark(x, y)


# --- the petrol station -------------------------------------------------------------

@paints(0x58, 0x59, 0x5a)
def canopy(t, n, x, y):
    if n == 0x58 and y > 8 and x < y - 8 and t(x, y):
        return plaster(x, y)
    if n == 0x5a and 9 < y < 14 and t(x, y):
        return 'night1'
    if y == 0:
        return 'stone0'
    if y == 1:
        return 'red3'
    if y == 2:
        return 'red1'
    if 3 <= y <= 7:
        if n == 0x58 and x == 0 or n == 0x5a and x == 15:
            return 'red0'
        return 'glow6' if not t(x, y) else 'red1' if y == 7 else 'red2'
    if y == 9 and t(x, y):
        return 'glow6'
    if y == 14 and t(x, y):
        return 'red1'
    return 'stone0' if y == 8 or y == 15 else 'night1'


@paints(0x57, 0x5b)
def shop(t, n, x, y):
    post = n == 0x57 and 7 <= x <= 9
    if post:
        return 'iron3' if t(x, y) else 'iron1' if x < 9 else 'iron0'
    if y > 13:
        return plaster(x, y) if t(x, y) else 'iron0'
    if y > 10:
        return 'frame3' if t(x, y) else 'frame0'
    if t(x, y):
        return 'glow5' if (x + y) % 8 < 3 else 'glow4'
    return 'glow2' if x % 4 == 2 or y % 3 == 2 else 'glow3'


@paints(0x53, 0x54, 0x55, 0x56)
def pump(t, n, x, y):
    if n == 0x53:
        if x == 0 and t(x, y):
            return plaster(x, y)
        if y < 8:
            if 2 <= y <= 5 and 3 <= x <= 14:
                return 'glow6' if t(x, y) else 'night0'
            return ('frame3' if y == 1 else 'frame2') if t(x, y) else 'night1'
        if t(x, y):
            return 'red3' if y > 9 and t.near(x, y, 1, False) and 3 < x < 15 else plaster(x, y)
        return 'red1' if 11 < y < 15 and 3 < x < 11 else 'night1'
    if n == 0x54:
        return plaster(x, y) if t(x, y) else 'plaster1' if y == 15 and x > 11 else 'night1'
    if n == 0x55:
        if x < 2:
            return ('night1', 'red1')[x]
        if 4 <= x and 1 <= y <= 13:
            if x < 6 or y in (1, 13) or x == 15 or y == 12:
                return 'night1' if not t(x, y) else 'red2'
            if not t(x, y):
                return 'night1'
            return 'frame3' if y == 2 or x == 6 else 'frame2' if y < 8 else 'frame1'
        return 'night1' if not t(x, y) else 'red3' if x == 2 or y == 0 else 'red2'
    if x < 3:
        return 'red2' if x < 2 else 'red1'
    if x >= 12 and 1 <= y <= 13 and t(x, y) and x < 15 and not t(x - 1, y):
        return 'red3'
    return plaster(x, y) if t(x, y) else 'night1'


@paints(0x4f, 0x50, 0x51, 0x52)
def cashier(t, n, x, y):
    """The window of the station: a man at the till."""
    right, low = n in (0x50, 0x52), n in (0x51, 0x52)
    px, py = x + 16 * right, y + 16 * low
    if py < 3:
        return 'plaster2' if py == 2 and not t(x, y) else plaster(x, y) if t(x, y) else 'plaster2'
    if py > 24:
        return ('frame3' if py < 28 else plaster(x, y)) if t(x, y) else 'frame0'
    if px in (0, 31) or py == 3:
        return 'mortar0'
    if not t(x, y):
        return 'skin0' if 16 < px < 24 and 10 < py < 16 else 'night1'
    if 16 < px < 25 and 5 < py < 16:
        return 'skin2' if px < 21 else 'skin1'
    if 9 < px < 18 and 15 < py < 20:
        return 'skin1'
    if 16 < px < 29 and py > 15:
        return 'shirt1' if px < 22 else 'shirt0'
    if px < 11 and py > 11:
        return 'frame2'
    return 'glow5' if py < 10 else 'glow4'


# --- the items -----------------------------------------------------------------------

@paints(0x5d, 0x5e, 0x5f)
def item(t, n, x, y):
    low, mid, high = {0x5d: ('green0', 'green1', 'green2'), 0x5e: ('orange0', 'orange1', 'orange2'),
                      0x5f: ('blue0', 'blue1', 'blue2')}[n]
    edge = min(x, y, 15 - x, 15 - y)
    if edge == 0:
        return 'black' if not t(x, y) else high
    if not t(x, y):
        return low if 3 <= x <= 12 and 3 <= y <= 12 else 'black'
    if edge <= 2:
        return high if x + y < 16 else mid
    return 'white' if y < 9 else high


def main():
    index, plain = names(), art.Plain()
    colours = art.palette(GROUP)
    for name, rows in art.group_items(plain, GROUP):
        n, t = int(name[1:], 16), Tile(rows)
        painted = [[index[PAINT[n](t, n, x, y)] for x in range(16)] for y in range(16)]
        art.save_png(os.path.join(art.ART, GROUP, name + '.png'), painted, colours)


if __name__ == '__main__':
    main()

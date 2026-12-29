#!/usr/bin/env python3
"""The colours of the panel, the frame, the font and the logo.

  front.py make          write gfx/art/front.msk

The panel is painted as one picture of 32x7 cells, with the frame around the
play area, and then cut into tiles of 4 bits. Every tile has a character of the
original as its source, or a cell of the logo, and gfx/art/front.msk has the
painted tile XOR that source. A pixel of the source is 1 where its bit is set.

front.msk: 16 palettes of 16 colours of 2 bytes; then cells, each a tile and an
attribute: 7 rows of 32 for the panel, 32 for the top border, 16 for the left
border, 16 for the right one; the number of tiles; for each tile its source and
32 bytes. A source is a character's code, or SOURCE_LOGO and the number of a cell
of the logo. The first tiles are those of src/front/front.h, in that order.

The backdrop of the menu and the high scores is all ours. art.py packs it: the
rows 128 to 191 of Layer 2, one byte a pixel.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
from original import Original  # noqa: E402

# Palettes. Entry 15 is transparent in all.
STEEL, DARK, TEXT, LABEL, PLAY, FLASH, NUMBER, GUNS_A, GUNS_B, LAMP, BAR_LOW, BAR_MID, BAR_HIGH, LOGO = range(14)
PLAY_OVER = 15                  # the colours of PLAY over a scene; loaded in its place
GUN = '001 112 223 334 445 667 777 310 531 763'
COLOURS = {
    # Steel from dark to light in 1 to 9; trim, a red and an amber lamp.
    STEEL: '000 001 112 113 223 224 334 445 556 777 012 024 157 500 640',
    DARK: '000 ' * 15,
    # The font: see font_colours.
    TEXT: 'font 777 677 667 567 456 356 245 235 000 000',
    LABEL: 'font 334 445 556 556 445 445 334 223 000 000',
    NUMBER: 'font 740 750 761 761 750 740 630 520 000 000',
    PLAY: 'font 473 575 473 372 372 262 151 141 010 000',
    # Steel in red, for the key that flashes.
    FLASH: '000 100 300 400 510 611 721 732 743 776 000 200 500 500 640',
    # Metal in 1 to 7, brass in 8 to 10, then two accents of two tones.
    GUNS_A: '000 ' + GUN + ' 030 262 520 751',
    GUNS_B: '000 ' + GUN + ' 024 267 303 727',
    LAMP: '000 001 112 223 334 445 556 667 777 012 135 321 642 754 111',
    BAR_LOW: '000 001 112 223 334 445 667 300 500 700 731 763 100 777 012',
    BAR_MID: '000 001 112 223 334 445 667 410 620 740 751 774 110 777 012',
    BAR_HIGH: '000 001 112 223 334 445 667 030 050 160 372 676 010 777 012',
    # Upper and lower cells of the logo.
    LOGO: '000 013 024 035 146 157 377 677 777 677 667 124 124 023 000',
    LOGO + 1: '000 777 210 320 431 542 653 764 667 776 777 310 210 210 000',
    PLAY_OVER: 'font 774 776 774 763 762 751 640 530 001 001',
}

FONT_FIRST, FONT_LAST = 0x2E, 0x5A

# The entries of the font: row y has its paper in 2 * PAIR[y] and its ink in the
# entry after it. So a row of the data is the same for every letter, and shows none.
PAIR = (1, 0, 1, 2, 3, 4, 5, 6)


def font_colours(line):
    """'font', the ink of rows 0 to 7, the paper of even and of odd rows. Rows 0 and
    2 have one pair, with the ink of row 2."""
    c, out = line.split()[1:], ['000'] * 16
    for y in range(8):
        out[2 * PAIR[y]], out[2 * PAIR[y] + 1] = c[8 + y % 2], c[y]
    return out


for n_, line_ in COLOURS.items():
    if line_.startswith('font'):
        COLOURS[n_] = ' '.join(font_colours(line_))
PANEL = 0x5F2F                  # 7 rows of 32 characters, less the last 3
BORDER = 0x600F
BAR, BAR_LOWER = 0x71, 0x79
BOX = 0x6C
LAMPS = (0x83, 0x84, 0x89, 0x8A)
LOGO_AT = 0xADAF
SOURCE_LOGO = 0xA0              # a source: this and the number of the cell
FROM_LOGO = SOURCE_LOGO
W, H = 256, 56


def pictures(text):
    return [line.rstrip('\n') for line in text.strip('\n').split('\n')]


# Our own drawings, 16 pixels wide. A sign is an entry, by the table below it.
GUN_SIGNS = {'.': 0, '1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, 'b': 8, 'c': 9, 'd': 10,
             'g': 11, 'G': 12, 'y': 13, 'Y': 14}
GUNS = [pictures("""
................
................
................
................
.56666666666651.
2444444444455321
233Gg3gGg3333321
122222222222211.
.12331..........
.2342...........
.2332...........
.121............
................
................
................
................
"""), pictures("""
................
................
................
.....56665......
.566666666616661
2444444444414421
23Yy3YyYy331331.
1222222222212211
.1233.231.......
.2342.231.......
.2331.231.......
.121..121.......
................
................
................
................
"""), pictures("""
................
................
................
................
.5666666666.561.
244444444421442.
23Gg3GgGg321331.
1222222222112211
.123.......dcb..
.234.......1111.
.233.......dcb..
.121.......1111.
...........dcb..
...........1111.
................
................
"""), pictures("""
................
................
.......566.....6
5.5666644466..56
4566666666666664
4444444444444443
4433YyYyYy333332
4332222222222221
432..231.1.231..
43...231...231..
33...231...121..
21...121........
................
................
................
................
""")]
MAGAZINE = pictures("""
................
................
...5555555555...
..5dddddddddc6..
..4cccccccccc56.
..3bbbbbbbbbb54.
...2222222222...
................
""")
HELMET = pictures("""
....345666......
..3456778865....
.345678887665...
.3456777665544..
23456666554433..
2345555aaaa9991.
234449a9999999a1
23333999999999a.
2222399999999991
.2222333222cdc..
.12222eebccddc..
.11223eebbcdcc..
..12e.eebbbccb..
...1e..eebbb....
...eee.eee......
................
""")
HELMET_SIGNS = {'.': 0, '1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, 'a': 10,
                'b': 11, 'c': 12, 'd': 13, 'e': 14}


class Front:
    def __init__(self):
        self.o = Original()

    def glyph(self, code):
        d = self.o.bytes('A', 0x5B00 + 8 * (code - 0x2E), 8) if code < FROM_LOGO \
            else self.o.bytes('A', LOGO_AT + 8 * (code - FROM_LOGO), 8)
        return [[b >> (7 - x) & 1 for x in range(8)] for b in d]

    def panel(self):
        """The picture, as entries, and the palette of each cell."""
        p = [[0] * W for _ in range(H)]
        pal = [[STEEL] * 32 for _ in range(7)]
        edge = 232

        def rect(x0, y0, x1, y1, v):
            for y in range(max(y0, 0), min(y1, H - 1) + 1):
                for x in range(x0, x1 + 1):
                    p[y][x] = v

        # The plate: brushed, lighter to the top.
        brush = [0, 1, 0, 0, 1, 0, 1, 0]
        for y in range(H):
            for x in range(edge):
                p[y][x] = 4 + brush[y % 8] - (1 if y > 47 else 0)
        for y in range(8, 48):          # short marks of the brush
            for x in range(edge):
                if 24 <= y < 32 and (x % 16, y % 8) in ((2, 3), (3, 3), (4, 3), (9, 5), (10, 5), (11, 5)):
                    p[y][x] += 1
        # The rim, with a groove inside it.
        for x in range(edge):
            for y, v in enumerate((2, 8, 7, 6, 5, 2)):
                p[y][x] = v
            for y, v in ((50, 2), (51, 7), (52, 5), (53, 4), (54, 2), (55, 1)):
                p[y][x] = v
        for y in range(4, 52):
            for x, v in ((0, 2), (1, 8), (2, 6), (3, 5), (4, 4), (5, 2)):
                p[y][x] = v
            for x, v in ((226, 7), (227, 5), (228, 5), (229, 4), (230, 2), (231, 1)):
                p[y][x] = v
        for n, inset in enumerate((5, 3, 2, 1, 1)):     # round corners
            for x in range(inset):
                for y in (n, H - 1 - n):
                    p[y][x] = p[y][edge - 1 - x] = 0
            for y in (n, H - 1 - n):
                p[y][inset] = 2
                p[y][edge - 1 - inset] = 1
        # Seams in the rim.
        for x in range(15, edge - 8, 32):
            for y in range(1, 5):
                p[y][x], p[y][x + 1] = 2, 8 if y < 3 else 6
            for y in range(51, 54):
                p[y][x], p[y][x + 1] = 1, 6

        def window(x0, y0, x1, y1):
            """Recessed: dark above and left, light below and right."""
            rect(x0 - 2, y0 - 2, x1 + 2, y1 + 2, 3)
            for x in range(x0 - 1, x1 + 2):
                p[y0 - 1][x], p[y1 + 1][x] = 1, 7
            for y in range(y0 - 1, y1 + 2):
                p[y][x0 - 1], p[y][x1 + 1] = 1, 7 if y >= y0 else 1
            for x in range(x0 - 1, x1 + 2):
                p[y1 + 2][x] = 2
            rect(x0, y0, x1, y1, 0)

        for i, (x, y) in enumerate(((8, 8), (48, 8), (8, 32), (48, 32))):
            window(x, y, x + 31, y + 15)
            paint(p, GUNS[i], GUN_SIGNS, x, y)
            paint(p, MAGAZINE, GUN_SIGNS, x + 16, y)
            for cy in range(2):
                for cx in range(4):
                    pal[y // 8 + cy][x // 8 + cx] = GUNS_A if i < 2 else GUNS_B
        for y in (8, 32):
            window(88, y, 127, y + 15)
        # The seam between the two halves.
        for y in range(6, 50):
            p[y][132], p[y][133] = 1, 7
        # Energy: a glass tube in a window.
        window(144, 9, 215, 21)
        window(136, 32, 223, 47)
        for cx in range(17, 28):
            for cy in (1, 2):
                if 18 <= cx <= 26:
                    pal[cy][cx] = BAR_HIGH
        for cx in range(17, 28):
            pal[4][cx] = pal[5][cx] = LAMP
        # Rivets, each inside one cell.
        for x, y in ((10, 26), (43, 26), (83, 26), (43, 10), (43, 42), (138, 9), (219, 9), (138, 26), (219, 26), (178, 26), (122, 26)):
            for dy, row in enumerate(((0, 7, 6, 0), (8, 9, 6, 3), (6, 6, 4, 2), (0, 2, 2, 0))):
                for dx, v in enumerate(row):
                    if v:
                        p[y + dy - 1][x + dx - 1] = v
        # A small red and an amber lamp beside the tube.
        for x, v in ((139, 13), (220, 14)):
            rect(x - 1, 14, x + 1, 16, 1)
            p[15][x] = p[14][x] = v
        return p, pal

    def bar(self, upper, units):
        """A cell of the energy bar with 0 to 4 units: 8 x 16 pixels, upper or lower half."""
        out = [[0] * 8 for _ in range(16)]
        for x in range(8):
            out[0][x] = 1                       # the window's edge
            for y, v in ((1, 1), (2, 2), (3, 3), (4, 2), (11, 2), (12, 5), (13, 3)):
                out[y][x] = v
        both = self.glyph(BAR) + self.glyph(BAR_LOWER)
        shade = (11, 10, 9, 9, 8, 7)
        for y in range(5, 11):
            for x in range(8):
                if both[y][x]:
                    out[y][x] = shade[y - 5] if x < units * 2 else 12
        for x in range(8):                      # the plate under the window
            out[0][x] = 1
            out[14][x] = 6
            out[15][x] = 2
        return out[:8] if upper else out[8:]

    def text(self, code):
        return [[2 * PAIR[y] + v for v in row] for y, row in enumerate(self.glyph(code))]

    def box(self):
        """The sign of a file in the list: a lit key."""
        return [[0] * 8, [0] + [8] * 6 + [0], [0, 8, 5, 5, 5, 5, 3, 0], [0, 7, 5, 9, 7, 4, 3, 0],
                [0, 7, 5, 7, 6, 4, 2, 0], [0, 6, 4, 4, 4, 4, 2, 0], [0] + [2] * 6 + [0], [0] * 8]

    def rail(self, y0):
        """The top border: a tube with a clamp in every second cell pair."""
        rows = [[0] * W for _ in range(8)]
        for x in range(232):
            for y, v in enumerate((2, 7, 8, 6, 5, 3, 1, 11)):
                rows[y][x] = v
            if x % 32 in (15, 16, 17, 18):
                for y, v in enumerate((3, 9, 8, 7, 5, 4, 2, 1)):
                    rows[y][x] = v if x % 32 in (16, 17) else (1 if x % 32 == 18 else max(v - 1, 2))
        for y, n in enumerate((3, 2, 1, 1)):
            for x in range(n):
                rows[y][x] = rows[y][231 - x] = 0
        return rows

    def side(self, right, stud):
        rows = [[2, 8, 6, 5, 4, 3, 1, 11] if not right else [11, 1, 7, 6, 5, 4, 2, 1] for _ in range(8)]
        if stud:
            for y, v in ((2, 9), (3, 8), (4, 6), (5, 2)):
                for x in (3, 4):
                    rows[y][x] = v if x == 3 or y == 2 else v - 1
            rows[1][3] = rows[1][4] = 2
        return rows

    def logo(self):
        """10 x 2 cells: metal letters. Entry 15 stays free."""
        w, h = 80, 16
        ink = [[0] * w for _ in range(h)]
        for c in range(10):
            for r in range(2):
                for y, row in enumerate(self.glyph(FROM_LOGO + 2 * c + r)):
                    ink[8 * r + y][8 * c:8 * c + 8] = row
        # The set bits are the outline of the letters. A clear area with more than
        # 60 pixels that does not reach the top is the face of a letter.
        face, seen = set(), set()
        for y in range(h):
            for x in range(w):
                if ink[y][x] or (x, y) in seen:
                    continue
                part, todo = set(), [(x, y)]
                while todo:
                    a, b = todo.pop()
                    if 0 <= a < w and 0 <= b < h and not ink[b][a] and (a, b) not in part:
                        part.add((a, b))
                        todo += [(a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)]
                seen |= part
                if len(part) > 60 and not any(b == 0 for _, b in part):
                    face |= part
        # The entries 1 to 7 are the face by rows, 8 to 14 the outline.
        out = [[0] * w for _ in range(h)]
        for y in range(h):
            for x in range(w):
                if (x, y) in face:
                    out[y][x] = 1 + min(y % 8, 6) if y > 7 else max(y, 1)
                elif ink[y][x]:
                    light = (x, y + 1) in face or (x + 1, y) in face or (x + 1, y + 1) in face
                    out[y][x] = 8 + min(y % 8, 7) // 3 if light else 11 + min(y % 8, 7) // 3
        return out


def paint(p, rows, signs, x0, y0):
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            v = signs[c]
            if v:
                p[y0 + y][x0 + x] = v


def digits():
    """The cells of the panel, column and row from its top, that the game prints."""
    out = {(c + i, r + j) for c in (3, 8) for r in (2, 5) for i in (0, 1) for j in (0,)}
    out |= {(c, r) for c in range(11, 16) for r in (1, 2, 4, 5)}
    out |= {(c, r) for c in range(18, 27) for r in (1, 2)}
    return out | {(17 + 3 * n + i, r) for n in range(4) for i in (0, 1) for r in (4, 5)}


def cut(p, x, y):
    return [row[x:x + 8] for row in p[y:y + 8]]


def tiles(f):
    """[(source, rows)], and the cells of the panel, the border and the sides."""
    out = [(c, f.text(c)) for c in range(FONT_FIRST, FONT_LAST + 1)]
    space = 0x40 - FONT_FIRST
    out.append((0x40, [[15] * 8] * 8))                              # TILE_CLEAR
    for units in range(5):                                          # TILE_BAR
        out += [(BAR, f.bar(1, units)), (BAR_LOWER, f.bar(0, units))]
    order = [0, 2, 4, 6, 1, 3, 5, 7]
    for n in range(8):                                              # TILE_WIPE
        out.append((0x40, [[0 if order.index(y) <= n else 15] * 8 for y in range(8)]))
    logo = f.logo()
    out += [(SOURCE_LOGO + n, cut(logo, n // 2 * 8, n % 2 * 8)) for n in range(20)]     # TILE_LOGO
    helmet = [[HELMET_SIGNS[c] for c in row] for row in HELMET]
    out += [(LAMPS[n], cut(helmet, n % 2 * 8, n // 2 * 8)) for n in range(4)]           # TILE_LAMP
    out.append((BOX, f.box()))                                      # TILE_BOX
    known = {}

    def cell(source, rows, palette):
        key = tuple(map(tuple, rows))
        if not any(map(any, rows)):
            return bytes([space, TEXT << 4])
        if key not in known:
            known[key] = len(out)
            out.append((source, rows))
        return bytes([known[key], palette << 4])

    p, pal = f.panel()
    codes = f.o.bytes('A', PANEL, 221) + bytes([0x5B] * 3)
    cells = bytearray()
    for r in range(7):
        for c in range(32):
            cells += bytes([space, TEXT << 4]) if (c, r) in digits() else \
                cell(codes[r * 32 + c], cut(p, c * 8, r * 8), pal[r][c])
    top = f.rail(0)
    for c, code in enumerate(f.o.bytes('A', BORDER, 32)):
        cells += cell(code, cut(top, c * 8, 0), STEEL)
    for right in (0, 1):
        for r in range(16):
            cells += cell(0x74, f.side(right, r % 4 == 1), STEEL)
    if len(out) > 160:
        sys.exit(f'{len(out)} tiles, 160 are possible')
    return out, cells


def backdrop():
    """Rows 128 to 191: the roofs of a town at night and their light on a river.
    0 black, 1 the near roofs, 2 the far ones, 3 an edge, 4 and 5 light over the
    town, 6 a light on the water, 7 a lit window."""
    p = [[0] * W for _ in range(64)]
    ground = 40
    # The light over the town, a flat arch.
    for y in range(20, ground):
        for x in range(W):
            d = ((x - 128) / 150) ** 2 + ((ground - y) / 22) ** 2
            p[y][x] = 5 if d < .25 else 4 if d < .75 else 0

    def roofs(x, seed, heights, colour):
        while x < W:
            seed = (seed * 37 + 11) % 251
            w, h = 7 + seed % 12, heights[seed % len(heights)]
            h = int(h * (1 - .5 * abs(x + w / 2 - 128) / 128))
            for yy in range(ground - h, ground):
                for xx in range(max(x, 0), min(x + w, W)):
                    p[yy][xx] = 3 if colour == 1 and (xx == x or yy == ground - h) else colour
            if seed % 5 == 0:
                for yy in range(ground - h - 5, ground - h):
                    if 0 <= x + w // 2 < W:
                        p[yy][x + w // 2] = colour
            if colour == 1:
                for wy in range(ground - h + 3, ground - 2, 3):
                    for wx in range(x + 2, min(x + w - 1, W), 3):
                        if (wx * 5 + wy * 7 + seed) % 11 < 2:
                            p[wy][wx] = 7
            x += w + (seed % 3 if colour == 1 else 0)

    roofs(-3, 90, (18, 25, 14, 29, 21), 2)
    roofs(-6, 17, (9, 15, 12, 20, 7), 1)
    # The river: the town upside down in short level strokes.
    for y in range(ground, 64):
        k = y - ground
        for x in range(W):
            v = p[max(ground - 1 - k, 0)][(x + (k * 5) % 3 - 1) % W]
            stroke = (x + k * 23) // (5 + k // 3) % 3
            if k == 0:
                p[y][x] = 3
            elif k % 2 and v in (4, 5):
                p[y][x] = 4 if stroke else 0
            elif k % 2 and v == 7:
                p[y][x] = 6
            else:
                p[y][x] = 1 if v and k % 2 == 0 and stroke == 1 and k < 16 else 0
    return p


def make():
    f = Front()
    out, cells = tiles(f)
    data = bytearray()
    for n in range(16):
        c = COLOURS.get(n, '').split()
        for v in c + ['000'] * (16 - len(c)):
            r, g, b = (int(k) for k in v)
            data += bytes([r << 5 | g << 2 | b >> 1, b & 1])
    data += cells + bytes([len(out)])
    for source, rows in out:
        data.append(source)
        for row, plain in zip(rows, f.glyph(source)):
            v = [a ^ b for a, b in zip(row, plain)]
            data += bytes(v[x] << 4 | v[x + 1] for x in range(0, 8, 2))
    path = os.path.join(ROOT, 'gfx', 'art', 'front.msk')
    open(path, 'wb').write(data)
    print(path, len(out), 'tiles', len(data), 'bytes')


if __name__ == '__main__':
    if sys.argv[1:2] == ['make']:
        make()
    else:
        sys.exit(__doc__)

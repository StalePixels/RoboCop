#!/usr/bin/env python3
"""Paints the loading screen: art/loading/screen.png, from the original's.

  loading.py [FILE]      FILE: also the picture, five times as large

The original draws in black and one colour for each cell, with chequered areas
for the tones between. This program turns that into tones first: a chequered
area becomes even, and a solid edge stays sharp. Then each region has a
material, which is a ramp of colours from dark to light, and light falls from
the upper left. Then: tools/masks.py palette loading art/loading/screen.png, and
tools/masks.py make loading.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
from original import Original  # noqa: E402

W, H = 256, 192
Y, X = np.mgrid[0:H, 0:W].astype(float)


def screen():
    """Set bits, and the attribute of each pixel."""
    o = Original()
    d = bytes(o.disk[o.offsets[n]] for n in range(6912))
    bits, attr = np.zeros((H, W), bool), np.zeros((H, W), int)
    for y in range(H):
        for x in range(W):
            at = (y & 0xC0) << 5 | (y & 7) << 8 | (y & 0x38) << 2 | x >> 3
            bits[y, x] = d[at] >> (7 - x % 8) & 1
            attr[y, x] = d[6144 + (y >> 3) * 32 + (x >> 3)]
    # A cell with black ink on a colour is the same as its colour on black.
    turned = (attr & 7 == 0) & (attr >> 3 & 7 != 0)
    bits ^= turned
    attr = np.where(turned, attr & 0x40 | attr >> 3 & 7, attr)
    return bits, attr


def area(*points):
    im = Image.new('1', (W, H))
    ImageDraw.Draw(im).polygon(points, fill=1, outline=1)
    return np.array(im, bool)


def box(x0, y0, x1, y1):
    return (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)


def shift(a, dx, dy):
    """The pixel at (x + dx, y + dy), the border again outside."""
    return a[np.clip(Y + dy, 0, H - 1).astype(int), np.clip(X + dx, 0, W - 1).astype(int)]


def soft(a, r):
    """Gauss, r pixels."""
    n = int(3 * r) + 1
    k = np.exp(-(np.arange(-n, n + 1) ** 2) / (2 * r * r))
    k /= k.sum()
    p = np.pad(a.astype(float), n, mode='edge')
    p = np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 0, p)
    return np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 1, p)


# --- colours -------------------------------------------------------------------

RAMPS = {
    'night': '000 001 002 003 013 014 024 124 125 235',
    'town': '000 000 001 112',
    'steel': '000 001 001 002 112 113 223 224 334 335 445 446 556 557 567 667 667 777 777',
    'dome': '000 001 002 112 113 223 224 334 335 445 446 556 557 667 667 777',
    'car': '000 001 002 012 013 023 024 034 134 135 245 246 356 357 467 577 677 777',
    'visor': '000 001 011 012 023 034 145 256',
    'skin': '100 200 210 311 321 421 432 532 543 643 653 754 754 765 776',
    'red': '100 200 300 400 510 611 721 742',
    'lamp': '123 224 234 345 445 556 665 666 776 777',
    'green': '030 140 150 251 262 373 575 676',
    'white': '334 345 446 556 667 777',
    'gold': '310 420 530 640 750 761 773 776',
    'sea': '013 024 035 046 146 157 267 377 577 777',
}


class Colours:
    """Gives the indexes 0 to 226 and 228 to 255 to the colours that are used."""

    def __init__(self):
        self.of, self.list = {}, []

    def __call__(self, name):
        c = tuple(int(v) for v in name)
        if c not in self.of:
            n = len(self.list)
            if n >= 227:
                n += 1
            self.of[c] = n
            self.list.append(c)
        return self.of[c]

    def flat(self):
        out = [(0, 0, 0)] * 256
        for c, n in self.of.items():
            out[n] = c
        out[227] = (7, 0, 7)
        return [v * 255 // 7 for c in out for v in c]


def paint():
    """The regions, the tones, and the picture with its night sky."""
    bits, attr = screen()
    ink = attr & 7
    bright = attr >> 6 & 1
    is_ = lambda n: bits & (ink == n)

    # Regions, in the order of their depth.
    head = area((187, 56), (184, 46), (181, 36), (180, 27), (181, 17), (185, 10), (191, 5), (200, 1), (214, 0),
                (225, 4), (232, 10), (236, 19), (237, 30), (235, 39), (231, 50), (225, 57), (214, 60), (198, 60))
    figure = head | area((186, 56), (187, 70), (180, 77), (176, 88), (168, 90), (160, 89), (151, 95), (145, 101),
                         (137, 107), (125, 113), (111, 124), (113, 127), (112, 139), (94, 142), (76, 159),
                         (62, 177), (51, 191), (255, 191), (255, 56), (245, 53), (239, 53), (231, 59), (223, 63),
                         (224, 56))
    title = box(0, 46, 184, 81) & ((ink == 5) | (Y < 49) | (Y > 78) | (X < 140)) & ~(box(176, 68, 190, 91) & (X > 184))
    title &= ~figure | (ink == 5) & (Y < 76) & (X < 185)
    small = box(3, 83, 147, 107) & (ink == 7) & ~figure
    top = is_(4)
    sea = box(40, 123, 111, 139) & ((ink == 5) | (Y > 134)) & ~box(52, 139, 70, 160) & (Y < 139)
    sign = is_(6) & (Y > 160)
    trade = box(178, 68, 184, 72)
    title &= ~trade & ~box(177, 73, 190, 90)
    light = bits & (ink == 5) & box(177, 73, 190, 90)
    marks = light & ~figure | top | (small & bits) | (title & bits) | (sea & bits) | sign | (trade & bits)

    # Tones of the original, 0 to 1.
    level = np.where(bits, np.choose(ink, [0, .35, .5, .5, .5, .62, .68, .8]) + .2 * bright, 0.)
    level[marks] = 0
    # A chequered pixel takes half of its neighbours, a lone one nearly all.
    m4 = sum(shift(level, i, j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))) / 4
    mx = sum(shift(level, i, j) for i, j in ((1, 1), (-1, 1), (1, -1), (-1, -1))) / 4
    on = level > .2
    lone = (sum((shift(on, i, j) != on).astype(int) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 3) & ~marks
    level = np.where(lone, np.where(np.abs(mx - m4) < .3, m4 * .85 + level * .15, (m4 + level) / 2), level)
    even = soft(level, .85)
    broad = soft(level, 4.5)
    n4 = sum(shift(bits & ~marks, i, j).astype(int) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    n8 = n4 + sum(shift(bits & ~marks, i, j).astype(int) for i, j in ((1, 1), (-1, 1), (1, -1), (-1, -1)))
    solid = np.where(bits, n8 >= 6, n8 <= 1) & ~lone
    tone = np.where(solid, level * .8 + even * .2, even)
    tone = np.clip(tone, 0, 1)

    colours = Colours()
    out = np.zeros((H, W), int)

    def fill(where, ramp, value):
        """value 0 to 1 along the ramp."""
        r = np.array([colours(c) for c in (RAMPS[ramp].split() if isinstance(ramp, str) else ramp)])
        n = np.clip((np.asarray(value) * len(r)).astype(int), 0, len(r) - 1)
        out[where] = np.broadcast_to(r[n], (H, W))[where]

    colours('000')
    # Night: lighter towards the ground, with the glow of the town.
    fill(np.ones((H, W), bool), 'night', .02 + .50 * (Y / H) ** 1.4)

    # The town: roofs of our own, dark before the sky, with some windows lit.
    x = 0
    for n, w, top_ in ((0, 13, 163), (1, 9, 151), (2, 16, 168), (3, 11, 158), (4, 7, 146), (5, 15, 171), (6, 12, 161), (7, 14, 174)):
        house = box(x, top_, x + w - 1, H) & ~figure
        fill(house, 'town', np.where(X == x, .8, .3 if n % 2 else .55))
        for wy in range(top_ + 3, H - 1, 5):
            for wx in range(x + 2, x + w - 2, 3):
                if (wx * 7 + wy * 13 + n) % 3 == 0 and not (wx < 36 and 164 < wy < 188):
                    fill(house & (X == wx) & (Y >= wy) & (Y <= wy + 1), ['421', '532', '653'], ((wx + wy) % 3) / 3 + .1)
        x += w
    fill(box(23, 141, 23, 150) & ~figure, 'town', .8)

    # Street lamps: a light core and a halo.
    glow = np.zeros((H, W))
    for cx, cy, size in ((60, 20.5, 1), (115.5, 36, 1), (252.5, 36, 1), (12, 115.5, 1), (43.5, 109, 1), (20, 156, 1),
                         (43.5, 172, 1), (59.5, 139, 1)):
        glow = np.maximum(glow, np.clip(1.30 - np.hypot(X - cx, Y - cy) / (7.4 * size), 0, 1))
    lit = ~figure & (glow > .08)
    fill(lit, 'lamp', glow ** 1.15)

    # Light from the upper left on an edge, shade on the other side.
    edge = np.clip(shift(even, 1, 1) - shift(even, -1, -1), -1, 1)
    # A plate is a round surface: light on the side to the upper left.
    turn = shift(broad, 4, 4) - shift(broad, -4, -4)
    relief = np.where(tone > .5, tone * .74 + turn * .42 + edge * .12, tone * .86 + soft(level, 7) * .16 + edge * .08)
    return dict(locals())


def finish(v):
    """The figure, the car and the texts."""
    fill = v['fill']
    figure, head, relief, tone, bits, ink, level = (v[k] for k in ('figure', 'head', 'relief', 'tone', 'bits', 'ink', 'level'))

    # The car: everything in the figure to the left of the door's edge and under it.
    car = figure & area((113, 126), (145, 112), (172, 100), (178, 96), (150, 160), (138, 191), (50, 191), (94, 142), (112, 139))
    fill(figure, 'steel', .06 + relief * .92)
    fill(car, 'car', .05 + relief * .92)

    # The helmet.
    dome = head & (Y < 41)
    round_ = np.clip(1 - np.hypot((X - 203) / 34, (Y - 14) / 40), 0, 1)
    rim = np.clip((X - 222) / 14, 0, 1)
    fill(dome, 'dome', .10 + .30 * round_ + relief * .80)
    red = dome & (ink == 2) & (tone > .12)
    fill(red, 'red', .10 + tone * 1.1)
    slit = area((190, 29), (223, 29), (223, 33), (190, 33))
    fill(slit, 'visor', .02 + .55 * np.clip((Y - 28) / 6, 0, 1) * np.clip(1 - np.abs(X - 206) / 22, 0, 1))
    # The face under it.
    face = head & (Y >= 40) & area((186, 40), (228, 40), (227, 50), (222, 57), (196, 57), (189, 52))
    flat = np.where(level > .05, np.minimum(level / .72, 1), 0) * .70 + .10
    lines = flat * .55 + soft(flat, .8) * .45
    side = np.clip((212 - X) / 50, -.28, .10) + .10 * np.clip((50 - Y) / 8, -1, .5)
    fill(face, 'skin', lines * .92 + side + .05)
    fill(head & ~dome & ~face, 'dome', .05 + relief * .5)
    lip = area((203, 49), (207, 48), (212, 49), (211, 51), (204, 51)) & (lines > .3)
    fill(lip, ['532', '622', '632', '743'], lines + side - .25)
    neck = figure & area((187, 57), (224, 57), (214, 66), (207, 76), (190, 82), (187, 70))
    fill(neck, 'steel', .05 + .10 * np.clip((X - 186) / 30, 0, 1) + relief * .5)
    fill(neck & (ink == 2) & bits, 'red', .75)
    fill(v['light'], 'car', .62 + .3 * (88 - Y) / 14)
    texts(v)


def texts(v):
    fill, bits = v['fill'], v['bits']
    title, small, top, sea, sign, trade = (v[k] for k in ('title', 'small', 'top', 'sea', 'sign', 'trade'))
    fill(top, 'green', 1 - (Y % 8) / 8)
    fill(small & bits, 'white', 1 - ((Y - 84) % 8) / 9)
    fill(sign, 'gold', .95 - .6 * (Y - 168) / 17)
    fill(trade & bits, 'sea', .8)
    fill(sea & bits, 'sea', .25 + .75 * (Y - 124) / 14)
    # Sky above the horizon, ground below it.
    rows = ['777', '577', '024', '035', '046', '046', '146', '157', '267', '377', '477', '577', '677', '777', '777', '777',
            '210', '310', '321', '431', '432', '542', '543', '653', '654', '764', '765', '776', '777', '777', '210', '321', '321', '210', '210']
    r = [rows[min(max(y - 47, 0), len(rows) - 1)] for y in range(H)]
    for y in range(46, 82):
        fill(title & bits & (Y == y), [r[y]], 0)
    # The dots around the letters are their shadow: one even line.
    on = title & bits
    near = sum(shift(on, i, j).astype(int) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    dot = on & (near == 0)
    gap = ~on & title & (shift(dot, 1, 0) & shift(dot, -1, 0) | shift(dot, 0, 1) & shift(dot, 0, -1)
                         | shift(dot, 1, 0) & shift(dot, 0, 1) | shift(dot, -1, 0) & shift(dot, 0, 1)
                         | shift(dot, 1, 0) & shift(dot, 0, -1) | shift(dot, -1, 0) & shift(dot, 0, -1))
    fill(dot | gap, ['013', '014', '024', '210', '310', '420'], np.clip((Y - 47) / 35, 0, .99))


def main(a):
    v = paint()
    finish(v)
    im = Image.fromarray(v['out'].astype('uint8'), 'P')
    im.putpalette(v['colours'].flat())
    path = os.path.join(ROOT, 'art', 'loading', 'screen.png')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)
    print(path, len(v['colours'].list), 'colours')
    if a:
        im.convert('RGB').resize((W * 5, H * 5), 0).save(a[0])


if __name__ == '__main__':
    main(sys.argv[1:])

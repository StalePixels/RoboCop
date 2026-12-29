#!/usr/bin/env python3
"""Whole people in build/art/people_whole.png: legs and upper bodies joined as the
game joins them, on several background colours. usage: tools/art/people_sheet.py"""
import os

from PIL import Image

import art
from sheet import OUT, current, rgb

p = art.Plain()
colours = rgb(art.palette('robocop'))
BACK = [(70, 90, 160), (170, 100, 70), (20, 20, 24), (150, 190, 200)]
LEGS, BODY, PEOPLE = 0x9CF2, 0x9CCE, 0xAF00


def painted(s, index):
    rows = p.picture(s, p.addresses(s)[index])
    for g in ('robocop', 'people' + s):
        for name, plain in art.group_items(p, g):
            if plain == rows:
                return current(g, name, rows)


def put(im, s, table, first, n, x, y):
    rows = painted(s, first + n)
    right = p.o.byte(s, table + 4 * n + 1)
    x -= 8 * (right - 256 if right > 127 else right)
    y -= p.o.byte(s, table + 4 * n)
    for j, row in enumerate(rows):
        for i, v in enumerate(row):
            if v % 16 and 0 <= x + i < im.width and 0 <= y + j < im.height:
                im.putpixel((x + i, y + j), colours[v])


def robocop(im, body, legs, x, y):
    put(im, 'B', LEGS, art.LEGS, legs, x, y)
    put(im, 'B', BODY, art.BODY, body, x, y - p.o.byte('B', LEGS + 4 * legs))


def person(im, s, legs, body, x, y):
    put(im, s, PEOPLE, art.PEOPLE, legs, x, y)
    put(im, s, PEOPLE, art.PEOPLE, body, x, y)


def row(im, draw, pairs, step, *more):
    for i, pair in enumerate(pairs):
        draw(im, *more, *pair, 14 + i * step, 60)


def row_a(im):
    for legs, body, x, y in ((0x18, 0x34, 20, 60), (4, 0x4C, 80, 60), (0x5D, 0x5C, 140, 60),
                             (0x55, 0x54, 228, 62), (0x58, 0x59, 220, 62), (0x5A, 0x5B, 300, 62)):
        person(im, 'A', legs, body, x, y)


def row_c(im):
    for legs, body, x, y in ((0x58, 0x58, 24, 60), (0x57, 0x56, 24, 58), (0x59, 0x59, 88, 60),
                             (0x55, 0x54, 88, 58), (4, 0x40, 160, 60)):
        person(im, 'C', legs, body, x, y)
    for i in range(4):
        robocop(im, i, 0, 236 + i * 36, 60)
        put(im, 'C', PEOPLE, art.PEOPLE, 0x60 + i, 236 + i * 36, 38)


ROWS = [
    (0, lambda im: row(im, robocop, [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6), (7, 7), (0, 24), (8, 25)], 37)),
    (1, lambda im: row(im, robocop, [(0, 8), (0, 9), (1, 11), (1, 12), (6, 13), (6, 14), (0, 16), (0, 17), (2, 18), (2, 21)], 37)),
    (2, lambda im: row(im, person, [(0, 0x10), (4, 0x10), (0x0C, 0x28), (0x30, 0x2C), (0x0C, 0x1C), (0x24, 0x20), (4, 0x14), (0x3C, 0x38), (0x0C, 0x40)], 40, 'A')),
    (0, row_a),
    (3, lambda im: row(im, person, [(0, 0x10), (4, 0x10), (8, 0x10), (0x0C, 0x50), (0x24, 0x20), (4, 0x14), (0x30, 0x2C), (0x18, 0x34)], 42, 'B')),
    (1, row_c),
]


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    out = Image.new('RGB', (1500, 268 * len(ROWS)))
    for n, (back, draw) in enumerate(ROWS):
        im = Image.new('RGB', (375, 66), BACK[back])
        draw(im)
        out.paste(im.resize((1500, 264), Image.NEAREST), (0, 268 * n))
    path = os.path.join(OUT, 'people_whole.png')
    out.save(path)
    print(path)

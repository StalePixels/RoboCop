#!/usr/bin/env python3
"""Sheets to judge the pictures by, in build/art/. usage: tools/art/sheet.py GROUP
tiles?: every tile with its number, and the maps of the set drawn with them.
Others: every picture, the original's beside the painted one, 4 times larger."""
import os
import sys

from PIL import Image, ImageDraw

import art
from items import SCENES

OUT = os.path.join(art.ROOT, 'build', 'art')


def rgb(palette):
    return [tuple(c * 255 // 7 for c in p) for p in palette]


def tiles(p, group):
    s, colours = group[-1], rgb(art.palette(group))
    painted = art.masks(p, group)
    pictures = {}
    for name, rows in art.group_items(p, group):
        rows = current(group, name, painted.get(name, rows))
        im = Image.new('RGB', (16, 16))
        im.putdata([colours[v] for row in rows for v in row])
        pictures[int(name[1:], 16)] = im
    sheet = Image.new('RGB', (16 * 72, (len(pictures) + 15) // 16 * 84), (60, 60, 60))
    draw = ImageDraw.Draw(sheet)
    for k, (n, im) in enumerate(pictures.items()):
        x, y = k % 16 * 72 + 4, k // 16 * 84 + 2
        draw.text((x, y), f'{n:02x}', fill=(255, 255, 255))
        sheet.paste(im.resize((64, 64), Image.NEAREST), (x, y + 13))
    sheet.save(os.path.join(OUT, group + '.png'))
    for n, (name, at) in SCENES.items():
        if name != s:
            continue
        blank, w, h = p.o.byte(name, at + 1), p.o.byte(name, at + 4), p.o.byte(name, at + 5)
        im = Image.new('RGB', (16 * w, 16 * h))
        here = rgb(art.palette(group, n))
        pictures = {}
        for tile, rows in art.group_items(p, group):
            pictures[int(tile[1:], 16)] = one = Image.new('RGB', (16, 16))
            one.putdata([here[v] for row in current(group, tile, painted.get(tile, rows)) for v in row])
        for i, t in enumerate(p.o.bytes(name, at + 6, w * h)):
            im.paste(pictures[t if t in pictures else blank], (i % w * 16, i // w * 16))
        im.save(os.path.join(OUT, f'{group}_scene{n}.png'))


def current(group, name, rows):
    path = os.path.join(art.ART, group, name + '.png')
    return art.load_png(path) if os.path.exists(path) else rows


def people(p, group):
    colours, painted = rgb(art.palette(group)), art.masks(p, group)
    plain = [(0, 0, 0), (0, 0, 0), (255, 255, 255)]
    x = y = tall = 0
    sheet = Image.new('RGB', (1500, 2400), (60, 60, 60))
    draw = ImageDraw.Draw(sheet)
    for name, rows in art.group_items(p, group):
        new = current(group, name, painted.get(name, rows))
        w, h = len(rows[0]) * 4, len(rows) * 4
        if x + 2 * w + 16 > sheet.width:
            x, y, tall = 0, y + tall + 18, 0
        draw.text((x + 2, y), name, fill=(255, 255, 255))
        for k, (r, c) in enumerate(((rows, plain), (new, colours))):
            im = Image.new('RGB', (len(r[0]), len(r)), (70, 90, 160))
            im.putdata([c[v] if v % 16 else (70, 90, 160) for row in r for v in row])
            sheet.paste(im.resize((w, h), Image.NEAREST), (x + k * (w + 4), y + 13))
        x += 2 * w + 16
        tall = max(tall, h)
    sheet.crop((0, 0, sheet.width, y + tall + 20)).save(os.path.join(OUT, group + '.png'))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    plain = art.Plain()
    for g in sys.argv[1:]:
        (tiles if g.startswith('tiles') else people)(plain, g)
        print(os.path.join(OUT, g + '.png'))

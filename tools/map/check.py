#!/usr/bin/env python3
"""Decode every item of tools/map/*.json from the player's disk.

Writes PNGs to build/map/items/, stops at an item that does not fit its
decoder, then lists the ranges of the file that are in no item, and what they are.
usage: tools/map/check.py [--no-png]
"""
import glob
import json
import os
import struct
import sys
import zlib

from original import Original, ROOT

OUT = os.path.join(ROOT, 'build', 'map', 'items')
PAPER, INK, CLEAR = 0, 255, 96

# What is in the ranges of the file that no item has: a set and addresses, or
# places in the stream (set None). docs/map.md says more.
REST = [
    ('A', 0x5E28, 0x5E88, 'tables of the poses: where a bullet starts'),
    ('A', 0x604E, 0x6396, 'code'),
    ('A', 0x63F1, 0x64E9, 'code'),
    ('A', 0x65EC, 0x664B, 'table of the types of people'),
    ('A', 0x8100, 0x83FD, 'tables for the plotter'),
    ('A', 0x83FE, 0x84DB, 'variables, and tables of the shots'),
    ('A', 0x84DC, 0x9C82, 'code'),
    ('A', 0x9CB7, 0x9CCD, 'variables'),
    ('A', 0x9D5A, 0x9F6B, 'pictures of the shots'),
    ('A', 0xAA30, 0xAA56, 'empty'),
    ('A', 0xAB1C, 0xAEB8, 'code of the menu'),
    ('A', 0x7146, 0x7482, 'code of scene 1, with its variables'),
    ('B', 0x7821, 0x7954, 'code of ED-209'),
    ('B', 0x7BA5, 0x7BEB, 'part of a map, and empty'),
    ('B', 0xAEB2, 0xAEFF, 'the end of the text of the menu, not used'),
    ('B', 0xD6BA, 0xD717, 'part of a picture, not used'),
    ('B', 0xD718, 0xD7FF, 'code of ED-209, and a picture'),
    ('C', 0x7146, 0x7461, 'code of scene 8, with its variables'),
    ('C', 0x7E47, 0x7FFE, 'code of the ending'),
    ('C', 0xAABE, 0xAABF, 'part of a picture, not used'),
    ('C', 0xADDA, 0xAEFF, 'part of a picture, and code of the big gun'),
    ('C', 0xD7D8, 0xD7FF, 'the interrupt routine'),
    (None, 0x0000, 0x1BFF, 'the loading screen, and empty'),
    (None, 0x1FE7, 0x5BFF, 'empty, in no set'),
    (None, 0x5C00, 0x19254, 'empty, or a few bytes between two parts'),
    (None, 0x19255, 0x193FF, 'after the resident part, not used'),
    (None, 0x19400, 0x1A3FF, 'filler'),
]


def rest_names(o):
    """What REST says, for each byte of the file."""
    names = [None] * len(o.disk)
    at = 256
    names[:256] = ['the header of the image'] * 256
    for track in range(24):
        size = 256 + 256 * sum(o.disk[at + 30 + 8 * n] + 256 * o.disk[at + 31 + 8 * n] for n in range(o.disk[at + 21])) // 256
        names[at:at + 256] = ['the header of a track'] * 256
        if track < 3:
            what = 'the loader' if track == 0 else 'filler'
            names[at + 256:at + size] = [what] * (size - 256)
        at += size
    for name, first, last, what in reversed(REST):
        for a in range(first, last + 1):
            place = o.offsets[a] if name is None else o.place(name, a)
            if place is not None:
                names[place] = what
    return names


def png(path, width, height, rows):
    def chunk(kind, body):
        return (struct.pack('>I', len(body)) + kind + body
                + struct.pack('>I', zlib.crc32(kind + body)))
    raw = b''.join(b'\0' + bytes(r) for r in rows)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 0, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def zigzag(item, data):
    """Mask and pixel bytes in pairs, each row the other way from the last."""
    height, width = data[0], data[1]
    if (height, width) != (item['height'], item['width_bytes']):
        raise ValueError('its size is not the one in the map')
    if len(data) != 2 + 2 * height * width:
        raise ValueError('its length is not the one that its size gives')
    rows, at = [], 2
    for y in range(height):
        row = [CLEAR] * (8 * width)
        for n in range(width):
            x = n if y % 2 == 0 else width - 1 - n
            mask, pixels = data[at], data[at + 1]
            at += 2
            for b in range(8):
                bit = 0x80 >> b
                row[8 * x + b] = INK if pixels & bit else CLEAR if mask & bit else PAPER
        rows.append(row)
    return 8 * width, height, rows


def tile_row(data, tile, y):
    word = data[32 * tile + 2 * y] << 8 | data[32 * tile + 2 * y + 1]
    return [INK if word >> (15 - x) & 1 else PAPER for x in range(16)]


def tiles(item, data):
    if len(data) % 32:
        raise ValueError('it is not a whole number of tiles')
    count = len(data) // 32
    wide = 16
    rows = []
    for first in range(0, count, wide):
        for y in range(16):
            row = []
            for t in range(first, first + wide):
                row += tile_row(data, t, y) if t < count else [CLEAR] * 16
            rows.append(row)
    return 16 * wide, len(rows), rows


def scene(item, data, sets):
    blank, width, height = data[1], data[4], data[5]
    cells, at = data[6:6 + width * height], 6 + width * height
    while at < len(data):
        while at < len(data) and data[at]:
            at += 4
        at += 1
    if at != len(data):
        raise ValueError(f'its groups of people end at {at}, not at {len(data)}')
    graphics, first = sets[item['set']]
    rows = []
    for cy in range(height):
        for y in range(16):
            row = []
            for cell in cells[cy * width:(cy + 1) * width]:
                row += tile_row(graphics, (cell if 0x10 <= cell <= 0x5C else blank) - first, y)
            rows.append(row)
    return 16 * width, 16 * height, rows


def main():
    o = Original()
    items = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'tools', 'map', '*.json'))):
        with open(path) as f:
            items += json.load(f)
    if len({i['id'] for i in items}) != len(items):
        sys.exit('two items have the same id')
    data = {}
    owner = [None] * len(o.disk)
    for i in items:
        body = b''
        for p in i['pieces']:
            end = p['offset'] + p['length']
            if p['file'] != 1 or end > len(o.disk):
                sys.exit(f"{i['id']}: a piece is outside the file")
            body += o.disk[p['offset']:end]
            for n in range(p['offset'], end):
                owner[n] = i['id']
        if len(body) != i.get('length', len(body)):
            sys.exit(f"{i['id']}: its pieces have {len(body)} bytes, not {i['length']}")
        data[i['id']] = body
    sets = {i['set']: (data[i['id']], i['first']) for i in items if i['kind'] == 'tiles'}
    starts = {(i['set'], int(i['address'], 16)) for i in items if i['kind'] == 'zigzag'}
    for i in items:
        try:
            if i['kind'] == 'zigzag':
                picture = zigzag(i, data[i['id']])
            elif i['kind'] == 'tiles':
                picture = tiles(i, data[i['id']])
            elif i['kind'] == 'scene':
                picture = scene(i, data[i['id']], sets)
            else:
                if i['kind'] == 'speech-4bit' and data[i['id']][0] + 256 * data[i['id']][1] + 2 != len(data[i['id']]):
                    raise ValueError('the length in its first word is another one')
                if i['kind'] == 'records':
                    for n in range(0, len(data[i['id']]), 4):
                        address = data[i['id']][n + 2] | data[i['id']][n + 3] << 8
                        if (i['set'], address) not in starts:
                            raise ValueError(f'record {n // 4} leads to {address:#06x}, which is no picture')
                continue
        except (ValueError, IndexError) as e:
            sys.exit(f"{i['id']}: {e}")
        if '--no-png' not in sys.argv:
            png(os.path.join(OUT, i['id'] + '.png'), *picture)
    print(f'{len(items)} items decoded')
    names, run = rest_names(o), None
    for n in range(len(owner) + 1):
        what = (names[n] or 'UNKNOWN') if n < len(owner) and owner[n] is None else None
        if run and run[1] != what:
            print(f'in no item: {run[0]}:{n - run[0]} {run[1]}')
            run = None
        if what and not run:
            run = (n, what)


if __name__ == '__main__':
    main()

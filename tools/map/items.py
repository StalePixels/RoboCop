#!/usr/bin/env python3
"""Write tools/map/map.json: every picture, tile set and map, by following the
game's own tables. usage: tools/map/items.py"""
import json
import os

from original import Original, ROOT, SETS

ROBOCOP = [(0x9CCE, 9, 'body'), (0x9CF2, 26, 'legs')]
PEOPLE = 0xAF00
RECORDS = {'A': 96, 'B': 84, 'C': 104}
TILES, FIRST_TILE, LAST_TILE = 0x6500, 0x10, 0x60
SCENES = {0: ('A', 0x750D), 1: ('A', 0x7483), 2: ('A', 0x7AA6), 4: ('B', 0x7287),
          5: ('B', 0x7122), 6: ('C', 0x7ADC), 7: ('C', 0x74EC), 8: ('C', 0x7462)}
# In set B only: the poses on stairs and the arrest.
B_ONLY = set(range(0x7955, 0x7BA5)) | set(range(0xAA58, 0xAEB2))


def scene_length(o, name, at):
    width, rows = o.byte(name, at + 4), o.byte(name, at + 5)
    start = at + 6
    groups = sum(b < 7 for b in o.bytes(name, start, width * rows))
    if at in (0x7122, 0x74EC):
        groups += 1                     # the pieces of ED-209 have no mark
    end = start + width * rows
    for _ in range(groups):
        while o.byte(name, end):
            end += 4
        end += 1
    return end - at


def main():
    o, items = Original(), []

    def add(ident, kind, name, address, length, **more):
        items.append(dict(id=ident, kind=kind, set=name, address=f'{address:#06x}',
                          pieces=[{'file': 1, 'offset': a, 'length': n}
                                  for a, n in o.pieces(name, address, length)], **more))

    def picture(ident, name, address, used_by):
        height, width = o.byte(name, address), o.byte(name, address + 1)
        if not (0 < height <= 80 and 0 < width <= 8):
            raise SystemExit(f'{ident}: {height} x {width} at {address:#06x} is no picture')
        add(ident, 'zigzag', name, address, 2 + 2 * height * width,
            height=height, width_bytes=width, masked=True, used_by=used_by)

    done = set()
    for table, count, part in ROBOCOP:
        for n in range(count):
            address = o.word('B', table + 4 * n + 2)
            if address in done:
                continue
            done.add(address)
            picture(f'robocop/{part}{n}', 'B', address, f'record {n} of {table:#06x}')
        add(f'tables/robocop_{part}', 'records', 'B', table, 4 * count, used_by='the plotter')
    for name, count in RECORDS.items():
        done = set()
        for n in range(count):
            address = o.word(name, PEOPLE + 4 * n + 2)
            if address in done:
                continue
            done.add(address)
            picture(f'people{name}/r{n}', name, address, f'record {n} of {PEOPLE:#06x}')
        add(f'tables/people{name}', 'records', name, PEOPLE, 4 * count, used_by='the plotter')
        add(f'tiles/{name}', 'tiles', name, TILES + 32 * FIRST_TILE,
            32 * (LAST_TILE + 1 - FIRST_TILE), first=FIRST_TILE, used_by='the scroll')
    for n, (name, at) in SCENES.items():
        add(f'scenes/s{n}', 'scene', name, at, scene_length(o, name, at), used_by='0x63f1')
    with open(os.path.join(ROOT, 'tools', 'map', 'map.json'), 'w') as f:
        f.write('[\n' + ',\n'.join(' ' + json.dumps(i) for i in items) + '\n]\n')
    print(len(items), 'items')


if __name__ == '__main__':
    main()

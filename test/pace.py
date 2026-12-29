#!/usr/bin/env python3
"""How many pictures the game shows, from pass.txt of probe.lua.
usage: test/pace.py FILE..."""
import re
import sys

for path in sys.argv[1:]:
    pics = frames = 0
    worst, last, sprites, sends = [], None, 0, 0
    for n, line in enumerate(open(path)):
        m = re.search(r'pic=(\d+) fr=(\d+) spr=(\d+) up=(\d+)', line)
        if not m:
            continue
        pic, frame, spr, up = (int(v) for v in m.groups())
        sprites, sends = max(sprites, spr), max(sends, up)
        if last:
            a, b = (pic - last[0]) % 256, (frame - last[1]) % 256
            if b < 30:
                pics, frames = pics + a, frames + b
                worst.append((a - b, n + 1, a, b))
        last = pic, frame
    lost = sum(w[0] < 0 for w in worst)
    print(f'{path}: {pics} pictures in {frames} frames; {lost} of {len(worst)} passes lose a picture;'
          f' at most {sprites} sprites, {sends} new patterns; worst {sorted(worst)[:3]}')

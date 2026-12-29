#!/usr/bin/env python3
"""Compare the original's memory on the Next with tools/map/original.py.
usage: test/image.py FOLDER, with image0.bin to image2.bin of probe.lua."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'map'))
from original import Original, SETS  # noqa: E402

o, bad = Original(), 0
for n, name in enumerate('ABC'):
    path = os.path.join(sys.argv[1], f'image{n}.bin')
    if not os.path.exists(path):
        print(f'set {name}: not in this run')
        continue
    with open(path, 'rb') as f:
        ram = f.read()
    for first, _, length in SETS[name]:
        wrong = [a for a in range(first, first + length) if ram[a - 0x4000] != o.byte(name, a)]
        bad += len(wrong)
        print(f'set {name} {first:#06x}: {length} bytes, {len(wrong)} wrong' + (f', first {wrong[0]:#06x}' if wrong else ''))
sys.exit(bad > 0)

#!/usr/bin/env python3
"""Compare two logs of passes, the original's and this game's.
usage: test/compare.py ORIGINAL OURS [PASSES]
A line of the original is the state before its pass, one of ours after it. A
burst (0x40) is left out: the original clears it in the pass that makes it."""
import re
import sys


def fields(line, ours):
    def g(p, base=10):
        m = re.search(p, line)
        return int(m[1], base) if m else None
    people = []
    for m in re.finditer(r'\[(\w\w) (\w\w) (\d+) (\d+) \S+ t(\d+) e(\d+) k(\d+)', line):
        if m[3] == '255' and m[4] == '0':
            continue                    # what other variables look like as a person
        people.append((int(m[1], 16), int(m[2], 16)) + tuple(int(m[n]) for n in range(3, 8)))
    shots = line.split(' b=')[1].split(' e=')
    bullets = [sorted((int(a, 16) & 0x7F if int(a, 16) < 0xFD else int(a, 16), int(x), int(y))
                      for a, x, y in re.findall(r'\((\w\w) (\d+) (\d+)\)', part) if a != '40') for part in shots[:2]]
    out = {'wait': g(r' w=(\d+)'), 'body': g(r'tb=(\w\w)', 16), 'legs': g(r'leg=(\w\w)', 16), 'y': g(r' y=(\d+)'),
           'people': people, 'shots': bullets[0], 'theirs': bullets[1]}
    if ours:
        out['fine'] = g(r'view=(\d+)') & 15
        m = re.search(r'score=(\d)(\d)(\d)(\d)', line)
        out['score'] = ''.join(m.groups())
        out['clock'] = re.search(r'clk=(\S+)', line)[1]
    else:
        out['fine'] = g(r'x=\d+,(\d+)')
        out['score'] = re.search(r'sc=(\d+)', line)[1]
        out['clock'] = re.search(r'clk=(\S+)', line)[1]
    return out


a = [fields(l, False) for l in open(sys.argv[1]) if ' b=' in l][1:]
b = [fields(l, True) for l in open(sys.argv[2]) if ' b=' in l]
n = min(len(a), len(b), int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 6)
first, count = {}, {}
for i in range(n):
    for k in a[i]:
        if a[i][k] != b[i][k]:
            count[k] = count.get(k, 0) + 1
            first.setdefault(k, i)
print(n, 'passes')
for k in sorted(a[0]) if n else []:
    if k in first:
        i = first[k]
        print(f'{k}: {count[k]} passes differ, first {i + 1}: original {a[i][k]} ours {b[i][k]}')
    else:
        print(f'{k}: equal')
sys.exit(bool(first))

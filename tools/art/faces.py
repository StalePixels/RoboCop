#!/usr/bin/env python3
"""The colours of the five faces of the photo-fit.

  faces.py make          write gfx/art/faces.msk
  faces.py sheet FILE    the five men, and some mixed faces

The original has the left half of each face, one bit a pixel; the right half is
its mirror. A painted face is 80x96 pixels of 4 bits, so the light can come from
one side. An entry is 0 for what is not in the face, 1 to 7 for the skin, the
same colours in every face and every part, and 8 to 14 for the colours that only
some parts have.

faces.msk is three pages of 8K, the last one cut. A man is 3840 bytes, two pixels
in each, the left one in the high half: the painted pixels XOR the plain ones,
which are 1 where a bit is set. Men 1 and 2, then the 7 groups of 16 colours of 2
bytes; at 8192 men 3 and 4; at 16384 man 5.

Groups 0 to 4: the hair of each man, part 6. Group 5: the eyes, part 1.
Group 6: the other parts.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'map'))
from original import Original  # noqa: E402

FACES, PARTS = 0xECEC, 0xFD4F
W, H = 80, 96
SKIN = '000 210 321 421 532 643 754 765 '
GROUPS = [SKIN + c for c in (
    '210 321 432 543 653 764 775',      # sand
    '000 001 112 113 224 335 446',      # black
    '111 211 322 333 433 544 655',      # grey and brown
    '112 223 334 445 556 667 777',      # silver
    '100 100 210 210 211 321 432',      # dark brown
    '000 100 211 556 135 777 411',      # eyes: lashes, brows, white, iris, glint, lid
    '000 100 211 333 444 521 632',      # beard from dark to light, lips
)]
# What each man has of his own: the hair line, from the outside to the middle, in
# the left half; None where the hair is the original's black area.
HAIR = {
    1: [(0, 47), (0, 0), (39.5, 0), (39.5, 9), (34, 10), (30, 12), (25, 17), (21, 21), (18, 28), (17, 36), (15, 38), (15, 60), (13, 60), (11, 48), (5, 44)],
    2: None,
    3: [(0, 47), (0, 33), (9, 30), (10, 38), (14, 40), (16, 46), (15, 60), (12, 60), (10, 47)],
    4: [(0, 47), (0, 0), (39.5, 0), (39.5, 22), (33, 21), (28, 20), (24, 19), (21, 23), (20, 32), (18, 38), (17, 46), (15, 54), (13, 56), (10, 46)],
    5: None,
}
BEARD = {1: (10, 13), 4: (10, 13), 5: (8, 11)}      # darkest and lightest entry
CHIN = {1: 93, 2: 93, 3: 89, 4: 91, 5: 91}


class Faces:
    def __init__(self):
        self.o = Original()

    def bytes(self, a, n):
        """Set B above 0xD800, which original.py does not list."""
        return bytes(self.o.disk[self.o.offsets[0x0C340 + a - 0xAA58 + i]] for i in range(n))

    def plain(self, man):
        d = self.bytes(FACES + 480 * man, 480)
        half = np.array([[d[y * 5 + x // 8] >> (7 - x % 8) & 1 for x in range(40)] for y in range(H)])
        return np.hstack([half, half[:, ::-1]])

    def parts(self):
        """The number of the part of each pixel, 0 for none."""
        out = np.zeros((H, 40), int)
        q = self.bytes(PARTS, 24)
        for n in range(6):
            x, y, a = q[4 * n], q[4 * n + 1], q[4 * n + 2] | q[4 * n + 3] << 8
            h, w = self.bytes(a, 2)
            d = self.bytes(a + 2, h * w)
            for r in range(h):
                for i in range(w * 8):
                    if d[r * w + i // 8] >> (7 - i % 8) & 1:
                        out[y + r, x * 8 + i] = n + 1
        return np.hstack([out, out[:, ::-1]])


def both(points):
    """A shape of the left half, and its mirror."""
    im = Image.new('1', (W * 4, H * 4))
    d = ImageDraw.Draw(im)
    d.polygon([(x * 4 + 2, y * 4 + 2) for x, y in points], fill=1)
    a = np.array(im)[2::4, 2::4]
    return a | a[:, ::-1]


def near(a):
    p = np.pad(a.astype(int), 1)
    return sum(p[1 + j:H + 1 + j, 1 + i:W + 1 + i] for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j)


def paint(ink, part, man):
    y, x = np.mgrid[0:H, 0:W].astype(float)
    half = np.minimum(x, 79 - x)
    n8 = near(ink)
    # Inside: from the first line on each row to its mirror.
    first = np.full(H, 40)
    for r in range(H):
        on = [c for c in range(40) if ink[r, c] and (n8[r, c] > 1 or c > 7)]
        if on:
            first[r] = on[0]
    for r in range(H):
        a = first[max(r - 2, 0):r + 3]
        m = int(np.median(a))
        first[r] = min(first[r], m + 1) if first[r] > m - 4 else m
    inside = half >= first[:, None]
    inside &= y >= min(r for r in range(H) if first[r] < 40)

    # The light on a head: from the upper left, and from the front.
    nx, ny = (x - 39.5) / 37, (y - 46) / 54
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, .02, 1))
    light = np.clip(-.50 * nx - .42 * ny + .76 * nz, 0, 1)
    tone = 1.9 + 5.3 * light
    nose = (np.abs(x - 39.5) < 6) & (y > 43) & (y < 67)
    tone += np.where(nose, np.where(x < 40, .7, -.9), 0)
    tone -= .7 * np.exp(-(((half - 28) / 9) ** 2 + ((y - 49) / 5) ** 2))        # sockets
    tone += .6 * np.exp(-(((half - 25) / 6) ** 2 + ((y - 60) / 4) ** 2))        # cheeks
    tone -= .6 * np.exp(-(((half - 23) / 4) ** 2 + ((y - 74) / 7) ** 2))
    tone -= np.where(half < 17.5, .7, 0) * (y > 44)                              # ears
    c = CHIN[man]
    neck = both([(0, 73), (18, 73), (22, 79), (26, 85), (31, c - 3), (35, c - 1), (39.5, c), (39.5, 96), (0, 96)])
    tone -= np.where(neck, 2.1, 0)

    # Lines, dots and chequered areas of the drawing.
    skin = tone.copy()
    skin -= np.where(ink, np.where(n8 <= 1, 1.0, 2.7), np.where(n8 >= 4, .5, 0))
    out = np.clip(np.floor(skin), 2, 7).astype(int)
    out[(ink > 0) & (n8 > 1)] = np.clip(np.floor(skin), 1, 3).astype(int)[(ink > 0) & (n8 > 1)]
    edge = inside & (half == first[:, None])
    out[edge] = 1

    # Hair: strands follow the drawing, with a band of light.
    if HAIR[man]:
        hair = both(HAIR[man]) & (part == 6)
    else:
        solid = near(ink) + ink >= 5
        hair = (solid | (ink > 0) & (near(solid) > 0)) & (part == 6)
        hair |= (part == 6) & (near(hair) >= 5)
        for c in range(W):              # nothing but hair over the first hair
            on = np.nonzero(hair[:, c])[0]
            if len(on):
                hair[:on[0], c] |= inside[:on[0], c]
    turn = np.arctan2(39.5 - x, 74 - y)                  # strands go out from the face
    strand = np.floor(turn * (26 if HAIR[man] is None else 20) + .5 * np.sin(y / 5)) % 2
    shine = np.exp(-(((np.hypot((x - 32) / 1.15, y - 50) - 33) / 4.5) ** 2))
    h = 2.0 + 3.0 * light + 1.6 * shine * (x < 60) + .9 * strand - .7
    if HAIR[man]:
        h -= np.where(ink, 2.6, 0)
    else:
        h -= 1.6
        h -= np.where(near(hair) < 6, .6, 0)
    where = hair & inside
    out[where] = 8 + np.clip(np.floor(h), 0, 6).astype(int)[where]
    out[edge & hair] = 8

    # Eyes.
    eyes = part == 1
    brow = eyes & (ink > 0) & (y < 43) & (half < 34)
    out[brow] = 9 + (n8[brow] < 3)
    lash = eyes & (ink > 0) & (y > 43) & (half > 19) & (half < 36)
    out[lash] = np.where(n8[lash] > 4, 8, 9)
    hole = both([(21, 49.6), (24, 47.6), (29, 47.4), (33, 49.6), (31, 51.4), (24, 51.4)])
    out[hole & (ink == 0)] = 11
    iris = np.hypot(half - 27.5, y - 49.5) < 2.3
    out[iris & hole] = 12
    out[(np.abs(half - 27.5) < 1) & (np.abs(y - 49.5) < 1) & hole] = 8
    for gx in (26, 79 - 29):
        out[48, gx] = 13
    out[eyes & (ink > 0) & (y >= 52) & (y < 56) & (half > 21) & (half < 33)] = 2

    # Beard and mouth.
    mouth = part == 2
    if man in BEARD:
        dark, pale = BEARD[man]
        if man == 5:
            b = mouth & (y < 75) & (n8 + ink >= 4) & (half > 29)
        else:
            b = mouth & both([(25, 76), (29, 73), (34, 68), (38, 66.4), (39.5, 67), (39.5, 74), (33, 74.6)])
        v = dark + (light > .7).astype(int) + ((x * 2 + y) % 5 < 2) + (ink == 0)
        out[b] = np.clip(v, dark, pale)[b]
    lips = mouth & (y >= 75) & (y < 80) & (half >= 32)
    out[lips & (ink > 0)] = np.where(y >= 78, 13, np.where(y < 76.5, 1, 8))[lips & (ink > 0)]
    out[lips & (ink == 0) & (half >= 35) & (y > 76)] = 14
    out[~inside] = 0
    return out


def colours(group):
    c = GROUPS[group].split()
    return [tuple(int(v) for v in n) for n in c] + [(0, 0, 0)] * (16 - len(c))


def group_of(part, man):
    return man - 1 if part == 6 else 5 if part == 1 else 6


def image(faces, parts, men):
    """The face with part n + 1 of men[n]."""
    im = Image.new('RGB', (W, H))
    for y in range(H):
        for x in range(W):
            n = parts[y, x]
            c = (0, 1, 0) if y % 2 else (0, 0, 0)
            if n and faces[men[n - 1]][y, x]:
                c = colours(group_of(n, men[n - 1]))[faces[men[n - 1]][y, x]]
            im.putpixel((x, y), tuple(v * 255 // 7 for v in c))
    return im


def main(a):
    f = Faces()
    parts = f.parts()
    plain = {m: f.plain(m) for m in range(1, 6)}
    faces = {m: paint(plain[m], parts, m) for m in plain}
    if a[:1] == ['make']:
        out, table = bytearray(), bytearray()
        for g in range(len(GROUPS)):
            for r, gr, b in colours(g):
                table += bytes([r << 5 | gr << 2 | b >> 1, b & 1])
        for m in range(1, 6):
            v = (faces[m] ^ plain[m]).reshape(-1, 2)
            out += bytes(int(p) << 4 | int(q) for p, q in v)
            if m == 2:
                out += table
            if m % 2 == 0:
                out += bytes(-len(out) % 8192)
        path = os.path.join(ROOT, 'gfx', 'art', 'faces.msk')
        open(path, 'wb').write(out)
        print(path, len(out))
    elif a[:1] == ['sheet']:
        rows = [[(m,) * 6 for m in range(1, 6)], [(1, 2, 3, 4, 5, 2), (5, 4, 3, 2, 1, 4), (3, 5, 1, 2, 4, 5), (2, 3, 4, 5, 1, 1), (4, 1, 5, 3, 2, 3)]]
        im = Image.new('RGB', (5 * 88, 2 * 104))
        for j, row in enumerate(rows):
            for i, men in enumerate(row):
                im.paste(image(faces, parts, men), (i * 88 + 4, j * 104 + 4))
        im.resize((im.width * 4, im.height * 4), 0).save(a[1])
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])

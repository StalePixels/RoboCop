"""How a picture of people is painted. people.py has the rules of each picture.

A rule gives a material to a region of the picture. The region's pixels then get
their tone from the original's drawing: a line is dark, a surface is light,
a chequered surface is between them, and the side to the upper left is lighter
than the side to the lower right. The outermost pixel all round is the edge."""

RAMPS = {}


def ramp(name, group, tones, cloth=0, bands=None):
    """tones: 7 colours of the group. 0 is the edge, 1 to 6 go from dark to light.
    cloth: how many tones lighter the large dark areas are, for dark clothes.
    bands: the tones of every second row, for a striped shirt; its stripes count
    and not the original's drawing."""
    RAMPS[name] = (group, tones, cloth, bands)


def inside(shape, x, y):
    if len(shape) == 4 and not isinstance(shape[0], tuple):
        return shape[0] <= x <= shape[2] and shape[1] <= y <= shape[3]
    x, y, odd = x + .01, y + .01, False
    for (ax, ay), (bx, by) in zip(shape, shape[1:] + shape[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            odd = not odd
    return odd


def paint(rows, rules, dots=(), joins='', move=0, joint=None):
    """rules: (material, shape, ...) in order, the last one that covers a pixel
    counts. dots: (colour, (x, y), ...). joins: the sides, of 'tblr', where
    another picture goes on, so that there is no edge. move: how far the picture is
    to the right of the one that the rules are for. joint: (first row, last row,
    colour), where the middle of a dark area is a joint of the armour."""
    h, w = len(rows), len(rows[0])
    mat = [[rules[0][0]] * w for _ in rows]
    for name, *shapes in rules[1:]:
        for shape in shapes:
            for y in range(h):
                for x in range(w):
                    if inside(shape, x - move, y):
                        mat[y][x] = name

    def at(x, y):
        """0 clear, 1 ink, 2 paper; beyond a joined side the last pixel again."""
        if x < 0 and 'l' in joins or x >= w and 'r' in joins:
            x = min(max(x, 0), w - 1)
        if y < 0 and 't' in joins or y >= h and 'b' in joins:
            y = min(max(y, 0), h - 1)
        return rows[y][x] if 0 <= x < w and 0 <= y < h else 0

    FOUR = (-1, 0), (0, -1), (1, 0), (0, 1)
    edge = [[bool(rows[y][x]) and any(at(x + i, y + j) == 0 for i, j in FOUR) for x in range(w)] for y in range(h)]

    def kind(x, y):
        """1 line, 2 chequered, 3 surface; 0 outside or edge."""
        v = at(x, y)
        if not v or 0 <= x < w and 0 <= y < h and edge[y][x]:
            return 0
        near = [at(x + i, y + j) for i, j in FOUR]
        other = sum(1 for n in near if n and n != v)
        corners = sum(1 for i, j in ((-1, -1), (1, -1), (-1, 1), (1, 1)) if at(x + i, y + j) == v)
        return 2 if other >= 3 and corners >= 2 else 1 if v == 1 else 3

    kinds = [[kind(x, y) for x in range(w)] for y in range(h)]

    def same(x, y, i, j):
        a, b = x + i, y + j
        return 0 <= a < w and 0 <= b < h and kinds[b][a] == kinds[y][x] and mat[b][a] == mat[y][x]

    def place(x, y, like):
        """Where a pixel is in its run of like pixels, 0 to 1, and how wide that is."""
        a = b = x
        while a and like(a - 1):
            a -= 1
        while b < w - 1 and like(b + 1):
            b += 1
        return (x - a + .5) / (b - a + 1), b - a + 1

    out = [[0] * w for _ in rows]
    tone = [[0] * w for _ in rows]
    for y in range(h):
        for x in range(w):
            if not rows[y][x]:
                continue
            group, tones, cloth, bands = RAMPS[mat[y][x]]
            k = kinds[y][x]
            if bands and k:
                part = place(x, y, lambda i: mat[y][i] == mat[y][x] and kinds[y][i])[0]
                out[y][x] = 16 * group + (bands if y % 2 else tones)[5 if part < .3 else 4 if part < .7 else 2]
                continue
            if not k:
                t = 0
            else:
                lit = (not same(x, y, -1, 0)) + (not same(x, y, 0, -1))
                dim = (not same(x, y, 1, 0)) + (not same(x, y, 0, 1))
                t = {1: 1, 2: 3, 3: 5}[k]
                if k == 1:
                    left = x > 0 and edge[y][x - 1] or y > 0 and edge[y - 1][x]
                    t = 3 if left else 2 if lit > dim else 1
                    part, wide = place(x, y, lambda i: same(x, y, i - x, 0))
                    if wide > 3:
                        t = (3 if part < .3 else 2 if part < .75 else 1) + cloth
                elif k == 3:
                    t += (lit > dim) - (dim > lit)
            tone[y][x] = t
    # A pixel far from all its neighbours is dirt: it takes the nearest tone of them.
    for y in range(h):
        for x in range(w):
            if not rows[y][x] or out[y][x]:
                continue
            group, tones = RAMPS[mat[y][x]][:2]
            t = tone[y][x]
            near = [tone[y + j][x + i] for i, j in FOUR if 0 <= x + i < w and 0 <= y + j < h
                    and kinds[y + j][x + i] and mat[y + j][x + i] == mat[y][x]]
            if t and len(near) > 1:
                t = min(max(t, min(near)), max(near))
            out[y][x] = 16 * group + tones[t]
    if joint:
        for y in range(joint[0], joint[1] + 1):
            for x in range(w):
                if kinds[y][x] == 1 and sum(at(x + i, y + j) == 1 and not edge[y + j][x + i]
                                            for i, j in FOUR if 0 <= x + i < w and 0 <= y + j < h) > 2:
                    out[y][x] = 16 * group_of(out) + joint[2]
    for colour, *places in dots:
        for x, y in places:
            x += move
            if 0 <= x < w and 0 <= y < h and rows[y][x]:
                out[y][x] = 16 * group_of(out) + colour
    return out


def group_of(out):
    return next((v >> 4 for row in out for v in row if v), 0)

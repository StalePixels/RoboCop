#!/usr/bin/env python3
"""Paint RoboCop and the people. usage: tools/art/people.py [GROUP ...]

It writes art/GROUP/*.png for robocop, peopleA, peopleB and peopleC. After it,
art.py make GROUP writes the masks. The colours are in gfx/art/sprites.pal, and
people_engine.py says how a rule paints. A picture that is in more than one set
has one rule, by the name it has in the first set.

The shapes here are loose regions, as (left, top, right, bottom) or the corners
of a polygon. What they do not say comes from the original's picture."""
import os
import sys

import art
from people_engine import paint, ramp

# --- the materials: group, then edge and six tones from dark to light ---------
ramp('steel', 0, (1, 2, 3, 4, 5, 6, 8))
ramp('suit', 0, (1, 14, 14, 2, 3, 4, 5))
ramp('chin', 0, (1, 11, 11, 11, 11, 11, 11))
ramp('visor', 0, (1, 12, 12, 12, 12, 12, 12))
ramp('gun', 0, (1, 2, 3, 15, 15, 6, 7))

ramp('jeans', 2, (1, 2, 2, 3, 4, 4, 5))
ramp('red', 2, (1, 9, 9, 10, 11, 11, 11))
ramp('stripes', 2, (1, 9, 9, 10, 10, 11, 11), bands=(1, 15, 15, 12, 12, 12, 12))
ramp('stripes2', 2, (1, 15, 15, 12, 12, 12, 12), bands=(1, 9, 9, 10, 10, 11, 11))
ramp('skin', 2, (1, 6, 6, 7, 7, 8, 8))
ramp('hair', 2, (1, 13, 13, 13, 14, 14, 14))
ramp('shoes', 2, (1, 15, 15, 15, 12, 12, 12))
ramp('pistol', 2, (1, 15, 15, 15, 15, 15, 12))

ramp('sawskin', 3, (1, 2, 2, 3, 3, 4, 4))
ramp('green', 3, (1, 5, 5, 6, 7, 7, 7), cloth=1)
ramp('sawhair', 3, (1, 11, 11, 12, 12, 13, 13))
ramp('saw', 3, (1, 8, 8, 9, 9, 10, 10), cloth=1)
ramp('blade', 3, (1, 12, 12, 13, 13, 14, 14), cloth=1)
ramp('yellow', 3, (1, 8, 8, 9, 10, 10, 10), cloth=1)
ramp('mohawk', 3, (15, 15, 15, 15, 9, 9, 9))
ramp('leather', 3, (1, 11, 11, 11, 12, 12, 13))
ramp('bandana', 3, (1, 15, 15, 15, 15, 9, 9))
ramp('darkskin', 3, (1, 2, 2, 8, 8, 8, 8))
ramp('biggun', 3, (1, 11, 12, 12, 13, 13, 14))
ramp('tyre', 3, (1, 11, 11, 11, 12, 12, 13))
ramp('chrome', 3, (1, 12, 12, 13, 13, 14, 14))
ramp('tank', 3, (1, 15, 15, 8, 9, 9, 10))

ramp('herskin', 4, (1, 2, 2, 3, 3, 4, 4))
ramp('blonde', 4, (1, 5, 5, 6, 6, 7, 7))
ramp('pink', 4, (1, 8, 8, 9, 9, 10, 10))
ramp('jacket', 4, (1, 11, 11, 12, 12, 12, 12))
ramp('trousers', 4, (1, 13, 13, 14, 14, 15, 15))
ramp('boots', 4, (1, 11, 11, 12, 12, 12, 12))

ramp('navy', 5, (1, 2, 2, 3, 4, 6, 6), cloth=1)
ramp('shoe', 5, (1, 13, 13, 13, 14, 14, 14))
ramp('grey', 5, (1, 5, 5, 6, 7, 7, 8))
ramp('whitehair', 5, (1, 5, 6, 7, 8, 8, 8))
ramp('oldskin', 5, (1, 9, 9, 10, 10, 11, 11))
ramp('shirt', 5, (1, 7, 7, 8, 8, 8, 8), cloth=1)
ramp('greyhair', 5, (1, 5, 5, 6, 6, 7, 7))
ramp('tie', 5, (1, 12, 12, 12, 12, 12, 12))
ramp('cage', 5, (1, 5, 5, 6, 6, 7, 7), cloth=1)

ramp('shot', 1, (4, 7, 7, 8, 8, 8, 9))
ramp('fire', 1, (3, 4, 5, 6, 7, 8, 9))
ramp('blast', 1, (3, 2, 4, 5, 6, 7, 8))
ramp('beam', 1, (14, 14, 15, 15, 9, 9, 9))

RULES, SHARED = {}, {}


def rule(names, *rules, **more):
    """names: 'group/picture', or more of them with a space between."""
    for name in names.split():
        RULES[name] = (rules, more)


def robocop():
    # Straight, slant up, slant down, up, slant up behind him, punch, no gun, hit.
    rule('robocop/body0', ('steel',), ('visor', (4, 4, 9, 6)), ('suit', (3, 7, 5, 8), (2, 17, 10, 19)),
         ('chin', (6, 7, 8, 8)), ('gun', (12, 10, 23, 14)), dots=[(13, (7, 4), (8, 4))], joins='b')
    rule('robocop/body1', ('steel',), ('visor', (11, 5, 17, 6)), ('suit', (11, 7, 13, 8), (9, 17, 18, 20)),
         ('chin', (14, 7, 16, 8)), ('gun', [(22, 7), (29, -1), (32, -1), (32, 4), (28, 7), (24, 9)]), dots=[(13, (15, 5), (16, 5))], joins='b')
    rule('robocop/body2', ('steel',), ('visor', [(5, 4), (12, 6), (12, 8), (7, 8), (4, 6)]), ('suit', (3, 6, 5, 8), (3, 17, 10, 20)),
         ('chin', (7, 7, 9, 8)), ('gun', [(15, 15), (19, 14), (24, 19), (24, 21), (19, 21)]), dots=[(13, (9, 5), (10, 5))], joins='b')
    rule('robocop/body3', ('steel',), ('visor', [(16, 5), (19, 4), (20, 7), (15, 9), (13, 8)]), ('suit', (10, 9, 18, 10), (9, 20, 18, 22)),
         ('gun', (15, 0, 19, 2)), joins='b')
    rule('robocop/body4', ('steel',), ('visor', (15, 4, 21, 6)), ('suit', (17, 7, 20, 8), (12, 16, 20, 19)),
         ('chin', (15, 7, 16, 8)), ('gun', [(2, 3), (8, 3), (13, 8), (12, 10), (8, 9)]), dots=[(13, (16, 4), (17, 4))], joins='b')
    rule('robocop/body5', ('steel',), ('visor', (12, 4, 18, 6)), ('suit', (12, 7, 14, 8), (10, 16, 18, 19)),
         ('chin', (15, 7, 17, 8)), dots=[(13, (16, 4), (17, 4))], joins='b')
    rule('robocop/body6', ('steel',), ('visor', (12, 4, 18, 6)), ('suit', (12, 7, 14, 8), (11, 15, 18, 19)),
         ('chin', (15, 7, 17, 8)), dots=[(13, (16, 4), (17, 4))], joins='b')
    rule('robocop/body7', ('steel',), ('visor', [(8, 6), (13, 2), (16, 4), (11, 8), (9, 8)]), ('suit', (9, 8, 15, 8), (8, 15, 18, 18)),
         ('chin', (12, 5, 14, 7)), joins='b')
    rule('robocop/body8', ('steel',), ('suit', (12, 6, 18, 8), (11, 19, 21, 24)), joins='b')
    for n in range(24):
        rule(f'robocop/legs{n}', ('steel',), joint=(5, 11, 14), joins='t')
    rule('robocop/legs24', ('steel',), joins='t')
    rule('robocop/legs25', ('steel',), joins='t')
    for n in range(4):
        rule(f'robocop/shot{n}', ('shot',))
    # His big gun, over the arm.
    rule('peopleC/r60', ('gun',), ('steel', (2, 0, 9, 9)))
    rule('peopleC/r61', ('gun',), ('steel', [(-1, 6), (5, 9), (14, 9), (15, 15), (-1, 15)]), joins='lb')
    rule('peopleC/r62', ('steel',), ('gun', [(10, 5), (22, 11), (22, 15), (12, 12)]), joins='lb')
    rule('peopleC/r63', ('gun',), joins='b')
    rule('peopleC/r64', ('gun',), ('steel', (13, 11, 22, 18)), joins='rb')


def gang():
    # The legs of all who walk: jeans and trainers.
    rule('peopleA/r00', ('jeans',), ('shoes', (4, 17, 17, 21)), joins='t')
    rule('peopleA/r04', ('jeans',), ('shoes', [(4, 14), (9, 16), (16, 18), (16, 21), (4, 21)], (20, 17, 31, 21)), joins='t')
    rule('peopleA/r0c', ('jeans',), ('shoes', (0, 18, 10, 21), (13, 18, 23, 21)), joins='t')
    rule('peopleB/r00', ('jeans',), ('shoes', (5, 16, 18, 21)), joins='t')
    rule('peopleB/r24', ('jeans',), ('shoes', (0, 17, 22, 20)), ('pistol', (10, 0, 12, 11)), joins='t')
    rule('peopleA/r30', ('jeans',), ('shoes', (0, 10, 6, 13), (15, 10, 23, 13)), joins='t')
    rule('peopleA/r18', ('jeans',), ('shoes', (40, 3, 47, 11), (14, 8, 20, 11)), joins='t')
    rule('peopleA/r3c', ('jeans',), ('shoes', (0, 6, 15, 8)), joins='t')

    rule('peopleA/r10', ('stripes2', ), ('hair', (14, 0, 24, 8)), ('skin', (18, 4, 20, 9), (22, 15, 29, 20)),
         ('red', [(6, 8), (15, 8), (15, 16), (11, 21), (5, 16)]), dots=[(1, (20, 5))], joins='b')
    rule('peopleB/r10', ('stripes2',), ('hair', (6, 0, 15, 8)), ('skin', (10, 4, 12, 9), (12, 15, 18, 20), (0, 15, 12, 18)),
         ('red', [(0, 15), (0, 11), (4, 8), (8, 8), (8, 15)]), dots=[(1, (12, 5))], joins='b')
    rule('peopleA/r28', ('stripes',), ('hair', (6, 0, 15, 8)), ('skin', (10, 4, 12, 9), [(5, 9), (19, 9), (19, 7), (24, 10), (24, 16), (12, 14), (5, 13)]),
         ('red', [(0, 9), (6, 8), (6, 15), (0, 15)]), ('pistol', (19, 7, 28, 8), (22, 7, 28, 11)), dots=[(1, (12, 5))], joins='b')
    rule('peopleA/r1c', ('stripes2',), ('hair', (6, 0, 17, 4), (6, 5, 9, 7)), ('skin', (10, 4, 17, 8), [(4, 12), (9, 12), (22, 13), (22, 20), (13, 20), (12, 17)]),
         ('red', [(0, 6), (6, 6), (7, 12), (4, 14), (0, 14)]), ('pistol', [(17, 14), (21, 13), (27, 18), (27, 20), (21, 20)]), dots=[(1, (14, 5))], joins='b')
    rule('peopleA/r20', ('stripes',), ('hair', (4, 0, 14, 3), (4, 4, 5, 6), (13, 4, 14, 6)), ('skin', (6, 4, 12, 7), (3, 11, 13, 17)),
         ('red', (0, 7, 6, 12), (13, 7, 18, 13)), ('pistol', (8, 13, 10, 17)), dots=[(1, (8, 5), (11, 5))], joins='b')
    rule('peopleA/r24', ('pistol',), ('skin', (5, 0, 7, 3), (11, 0, 14, 3)), joins='t')
    rule('peopleB/r20', ('stripes',), ('hair', (6, 0, 16, 3), (6, 4, 7, 6), (15, 4, 16, 6)), ('skin', (8, 4, 14, 7), (5, 11, 15, 15)),
         ('red', (2, 7, 8, 12), (15, 7, 20, 13)), ('pistol', (10, 12, 12, 15)), dots=[(1, (10, 5), (12, 5))], joins='b')
    for names, move in (('peopleB/r44', -2), ('peopleB/r50', 0), ('peopleB/r51', 2), ('peopleB/r52', 4)):
        rule(names, ('stripes',), ('hair', (6, 0, 15, 8)), ('skin', (10, 4, 12, 9), [(7, 10), (15, 9), (20, 5), (24, 8), (22, 12), (14, 14), (7, 14)], (14, 16, 21, 20)),
             ('red', [(1, 9), (7, 9), (7, 14), (1, 14)]), ('pistol', [(16, 7), (22, -1), (27, 3), (22, 6), (18, 9)]), dots=[(1, (12, 5))], joins='b', move=move)
    for names, move in (('peopleA/r51', 2), ('peopleA/r52', 4), ('peopleA/r53', 6)):
        RULES[names] = (RULES['peopleA/r1c'][0], dict(RULES['peopleA/r1c'][1], move=move))
    rule('peopleA/r38', ('red',), ('hair', (12, 0, 18, 4)), ('jeans', [(-1, 9), (6, 9), (13, 12), (13, 18), (-1, 18)]),
         ('skin', [(18, 6), (22, 5), (31, 9), (31, 15), (20, 12)]), joins='b')


def saw_and_bike():
    rule('peopleA/r14', ('yellow',), ('sawhair', (6, 1, 14, 8)), ('mohawk', (8, 0, 16, 2)), ('sawskin', (9, 3, 12, 8), (12, 13, 18, 19), (2, 14, 11, 16)),
         dots=[(1, (12, 4))], joins='b')
    for name, move in (('peopleA/r40', 0), ('peopleA/r48', 6), ('peopleA/r49', 4)):
        rule(name, ('green',), ('sawhair', (4, 6, 13, 13)), ('sawskin', (8, 9, 12, 14), [(0, 14), (7, 14), (9, 18), (18, 15), (18, 21), (0, 23)]),
             ('saw', (14, 14, 22, 23)), ('blade', (14, 0, 21, 13)), ('sawskin', (14, 16, 17, 19)), dots=[(1, (11, 10))], joins='b', move=move)
    for name, move in (('peopleA/r4c', 0), ('peopleA/r4d', 2), ('peopleA/r4e', 4), ('peopleA/r4f', 6)):
        rule(name, ('green',), ('sawhair', (3, 0, 12, 7)), ('sawskin', (7, 3, 11, 8), [(-1, 8), (6, 8), (9, 13), (17, 13), (17, 16), (5, 17), (-1, 17)]),
             ('saw', [(12, 9), (17, 10), (20, 13), (17, 19), (12, 20), (12, 17), (18, 14), (12, 13)]), ('blade', [(15, 10), (23, 0), (29, 3), (20, 14)]), dots=[(1, (10, 4))], joins='b', move=move)
    rule('peopleA/r5c', ('leather',), ('bandana', (8, 0, 22, 2), (16, 2, 23, 8)), ('sawskin', (11, 3, 15, 8)), dots=[(1, (12, 5))], joins='b')
    rule('peopleA/r5d', ('chrome',), ('green', [(20, 0), (38, 0), (38, 4), (33, 9), (26, 14), (22, 11), (27, 6), (21, 4)], (26, 20, 35, 25)),
         ('tank', [(3, 13), (8, 7), (19, 6), (24, 8), (22, 10), (14, 10), (8, 10)], [(32, 5), (50, 3), (57, 12), (57, 15), (49, 10), (36, 10)]),
         ('tyre', [(3, 13), (8, 9), (15, 9), (20, 13), (20, 20), (14, 27), (7, 27), (2, 20)], [(38, 12), (44, 9), (50, 10), (56, 15), (53, 22), (48, 27), (42, 27), (36, 20)]),
         ('chrome', (7, 13, 15, 21), (40, 14, 49, 21)), joins='t')


def hostages():
    rule('peopleA/r54', ('blonde',), ('herskin', (14, 5, 19, 10), [(14, 12), (19, 10), (24, 12), (24, 15), (14, 15)], (13, 15, 23, 23),
         [(3, 30), (3, 21), (9, 14), (13, 16), (12, 20), (9, 27)], [(24, 14), (29, 14), (33, 22), (33, 30), (26, 25), (24, 20)], (14, 10, 19, 14), (22, 16, 31, 27)),
         ('pink', (12, 16, 24, 21), (12, 24, 25, 27)), dots=[(1, (15, 7), (18, 7))], joins='b')
    rule('peopleA/r55', ('pink',), ('herskin', (11, 14, 22, 20), (24, 12, 29, 21), [(24, 2), (28, 0), (32, 4), (32, 9), (26, 9)]),
         ('boots', (12, 20, 21, 23), (24, 21, 31, 23)), joins='t')
    rule('peopleA/r58 peopleA/r5a', ('trousers',), ('boots', (0, 24, 31, 27)), joins='t')
    for name, move in (('peopleA/r59', 0), ('peopleA/r5b', -4)):
        rule(name, ('jacket',), ('herskin', (14, 3, 21, 10), [(3, 11), (11, 11), (11, 17), (19, 15), (19, 18), (11, 22), (3, 25)], [(27, 11), (32, 11), (37, 20), (37, 28), (28, 28), (27, 19)]),
             ('blonde', (18, 18, 19, 26)), dots=[(1, (16, 7), (20, 7))], joins='b', move=move)

    rule('peopleC/r54', ('greyhair',), ('oldskin', (5, 3, 10, 9)), dots=[(1, (6, 5), (9, 5))], joins='b')
    rule('peopleC/r55', ('navy',), ('oldskin', (4, 4, 8, 8), (25, 10, 31, 16)), ('shirt', [(12, 0), (19, 0), (17, 7), (17, 16), (13, 16), (13, 7)]),
         ('tie', (15, 1, 16, 7)), ('shoe', (0, 40, 9, 43), (24, 39, 31, 43)), joins='t')
    rule('peopleC/r56', ('navy',), ('greyhair', (13, 0, 25, 8)), ('oldskin', (17, 3, 22, 9), (8, 14, 12, 18), (29, 20, 38, 26)),
         ('shirt', [(16, 10), (23, 10), (21, 17), (21, 28), (17, 28), (17, 17)]), ('tie', (19, 11, 20, 17)), dots=[(1, (18, 5), (21, 5))], joins='b')
    rule('peopleC/r57', ('navy',), ('shoe', (0, 23, 7, 27), (15, 22, 23, 27)), joins='t')
    for name, move in (('peopleC/r58', 0), ('peopleC/r59', -4)):
        rule(name, ('grey',), ('whitehair', (14, 0, 19, 3), (14, 4, 15, 7)), ('oldskin', (16, 3, 19, 9), (8, 20, 13, 23)),
             ('shoe', (7, 48, 16, 52)), dots=[(1, (17, 5))], joins='r', move=move)
    rule('peopleC/r40', ('green',), ('sawhair', (14, 0, 22, 2), (14, 3, 16, 5)), ('darkskin', (17, 3, 22, 7)), ('biggun', [(12, 11), (22, 7), (30, 7), (32, 9), (47, 8), (47, 15), (30, 15), (15, 15)]),
         ('darkskin', (12, 15, 17, 17), (26, 13, 30, 17)), dots=[(1, (20, 4))], joins='b')
    rule('peopleC/r4c peopleC/r4d peopleC/r4e peopleC/r4f', ('biggun',))
    rule('peopleC/r5c peopleC/r5d peopleC/r5e peopleC/r5f', ('cage',))


def effects():
    rule('peopleA/burst', ('fire',))
    rule('peopleC/beam', ('beam',))
    rule('peopleB/r48 peopleB/r49', ('blast',))


def main(groups):
    robocop(), gang(), saw_and_bike(), hostages(), effects()
    p, colours, first = art.Plain(), art.palette('robocop'), {}
    for g in ('robocop', 'peopleA', 'peopleB', 'peopleC'):
        for name, rows in art.group_items(p, g):
            name = f'{g}/{name}'
            ruled = first.setdefault(str(rows), name)
            if g in groups:
                rules, more = RULES[ruled]
                art.save_png(os.path.join(art.ART, name + '.png'), paint(rows, rules, **more), colours, 0)


if __name__ == '__main__':
    main(sys.argv[1:] or ['robocop', 'peopleA', 'peopleB', 'peopleC'])

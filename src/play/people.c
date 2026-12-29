/* The people: walking, deciding, shooting, jumping, falling. */
#include "play.h"

person_t people[PEOPLE];
bullet_t theirs[THEIRS];
static uint8_t their_next;

#define TYPES 0x65EC            /* 4 bytes for each type */
#define AIMS  0x5E28            /* 5 bytes for each type */

#define TILE_WALL 0x31

/* What the types do first. The tables of the original have the pictures. */
static const uint8_t first_act[24] = {
    P_WALK_R, P_WALK_R, P_WALK_R, P_WALK_R, P_WALK_L, P_WALK_L, P_WALK_L,
    P_WALK_R, P_WALK_L, P_WINDOW, P_RUN_R, P_RUN_L, P_ED209, P_ARREST,
    P_BLAST, P_BLAST, P_TAKER, P_HOSTAGE, P_SAW_R, P_SAW_L, P_BIKE_L,
    P_HOSTAGE, P_TAKER, P_GUNNER
};

uint8_t beam_col = 0xFF, beam_y;

static void person_go(person_t *p, uint8_t act)
{
    p->act = act;
    p->count = 1;
}

/* The next group of the scene comes. */
void people_group(void)
{
    const uint8_t *g = orig_at(people_next), *t;
    person_t *p = people;
    uint8_t n = PEOPLE, x, y, time, type;

    while ((x = g[0]) != 0) {
        y = g[1];
        time = g[2];
        type = g[3];
        people_next += 4;
        while (n && p->body != 0xFF) {
            ++p;
            --n;
        }
        if (n && type < 24) {
            t = orig_at(TYPES + ((uint16_t)type << 2));
            p->legs = 0x44;
            p->body = t[0];
            p->hits = t[1];
            p->x = x;
            p->y = y;
            p->top = y;
            p->act = first_act[type];
            p->count = 1;
            p->time = time;
            p->type = type;
            p->fresh = 1;
        }
        g = orig_at(people_next);
    }
    ++people_next;
}

static void person_gone(person_t *p)
{
    p->body = 0xFF;
    p->x = 0xC0;
}

/* The map cell of a person, `right` cells from his own. A fault of the original:
 * for one who is left of the screen it is 256 cells further on. */
static uint8_t cell_near(const person_t *p, int8_t right)
{
    uint8_t x = p->x + (((uint8_t)view_x & 15) >> 1);
    uint16_t at = (uint16_t)((uint8_t)(view_y >> 4) + (p->y >> 4)) * map_w + (uint8_t)(view_x >> 4) - 1;

    at += x >= 0xC0 ? (uint8_t)(0xE0 | (x >> 3)) : x >> 3;
    at += right;
    return at < (uint16_t)map_w * map_h ? map_cells[at] : orig_byte(map_start + at);
}

static void legs_walk(person_t *p, uint8_t side)
{
    p->legs = ((p->legs + 4) & 0x0C) | side;
}

/* 0 or 1, from the counter of the memory refresh. */
uint8_t coin(void) __naked
{
    __asm
        ld a,r
        and 1
        ld l,a
        ret
    __endasm;
}

/* Where to go and how long, by where RoboCop is. x is his place, or the one that
 * a wall kept him from. */
static void decide(person_t *p, uint8_t x)
{
    int16_t level = (int16_t)robo.y - p->y;
    int8_t away;
    uint8_t type, time, right, d;

    level = (level >> 1) + 10;
    if (level >= 0 && level < 20) {
        type = coin() + 5;
        away = (int8_t)(x - 61);
        if (away >= 0) {
            right = 0;
            d = (uint8_t)away;
        } else {
            type = (type - 1) & 0xFB;
            right = 1;
            d = (uint8_t)-away;
        }
        if (d >= 32)
            time = d - 32;
        else {
            right ^= 1;
            time = 24;
            type = 0xFF;
        }
    } else if (level > 0) {             /* RoboCop is lower */
        d = (uint8_t)level - 10;
        away = (int8_t)(x - 62);
        right = away < 0;
        time = right ? (uint8_t)-away : (uint8_t)away;
        type = right ? 2 : 4;
        if (time >= d)
            time -= d;
        else if (scene < 3) {
            time = right ? 24 : 32;
            right ^= 1;
        } else
            type = 3;
    } else {                            /* RoboCop is higher */
        d = (uint8_t)(10 - level);
        away = (int8_t)(x - 61);
        if (away < 0) {
            time = (uint8_t)-away;
            right = 1;
            type = 7;
            if (time >= d)
                time -= d + 2;
            else {
                right = 0;
                time = 24;
                type = 0xFF;
            }
        } else {
            /* A fault of the original: only a distance 1 or 2 short of the
             * slant counts as right. In every other case he walks away. */
            time = (uint8_t)away - d + 2;
            right = 0;
            type = 8;
            if (time >= 2) {
                right = 1;
                time = 24;
                type = 0xFF;
            }
        }
    }
    p->body = right ? 0x10 : 0x90;
    p->time = time + 4;
    p->type = type;
    person_go(p, right ? P_WALK_R : P_WALK_L);
}

/* A wall, or the end of the screen. x is where he wanted to be. */
static void walked_into(person_t *p, uint8_t x)
{
    if (x & 0x80) {
        person_gone(p);
        return;
    }
    if ((uint8_t)(p->type + 1) < 0x0B) {
        decide(p, x);
        return;
    }
    if (p->type < 24) {
        p->type ^= 1;
        p->body = orig_byte(TYPES + ((uint16_t)p->type << 2));
        person_go(p, first_act[p->type]);
    }
}

static void walk(person_t *p, uint8_t right, uint8_t step)
{
    uint8_t was = p->x;

    if (right)
        p->x += step;
    else
        p->x -= step;
    if (--p->count)
        return;
    p->count = 3;
    legs_walk(p, right ? 0 : LEFT);
    if (cell_near(p, right ? 1 : -1) == TILE_WALL) {
        uint8_t to = p->x;

        p->x = was;                     /* he stays, but decides from there */
        walked_into(p, to);
    }
}

static void shoot(person_t *p)
{
    const uint8_t *a;
    bullet_t *b;
    uint8_t x, y;

    if (pass_no & 1)
        return;
    if (p->type & 0x80) {
        decide(p, p->x);
        return;
    }
    a = orig_at(AIMS + p->type * 5);
    p->body = a[0];
    p->legs = a[1];
    y = p->y + a[2];
    x = (uint8_t)(p->x + a[3]) + p->x;
    if ((uint16_t)(uint8_t)(p->x + a[3]) + p->x > 255)
        y = 0xC0;
    b = &theirs[their_next];
    if (++their_next == THEIRS)
        their_next = 0;
    b->dir = a[4];
    b->x = x;
    b->y = y;
    if (--p->count)
        return;
    p->count = 8;
    p->act = P_REST;
}

static void rest(person_t *p)
{
    if (--p->count)
        return;
    if (p->type == 3) {
        p->type = 0xFF;
        p->time = 0x4A;
        if (coin()) {
            p->body = 0x10;
            person_go(p, P_WALK_R);
        } else {
            p->body = 0x90;
            person_go(p, P_WALK_L);
        }
        return;
    }
    if (p->type < 9) {
        decide(p, p->x);
        return;
    }
    p->time = 50;
    if (p->type < 12) {
        p->act = P_WINDOW;
        return;
    }
    people[0].count = (rnd() & 0x1F) + 1;
    p->act = P_ED209;
}

/* He looks where RoboCop is, and shoots when his time comes. */
static void window(person_t *p)
{
    const uint8_t *a;
    uint8_t c, d;

    if (p->x >= 0xC0 && p->x < 0xD0) {
        person_gone(p);
        return;
    }
    c = (uint8_t)(robo.y - p->y) >> 2;
    d = 60 - p->x;
    p->type = 9;
    if (d >= c && (uint16_t)d + c < 256)
        p->type = ((d + c) & 0x80) ? 10 : 11;
    a = orig_at(AIMS + p->type * 5);
    p->body = a[0];
    p->legs = a[1];
    if (--p->time)
        return;
    p->count = scene + 1;
    p->act = P_SHOOT;
}

static void run_at(person_t *p, uint8_t right)
{
    uint8_t from = right ? 0x22 : 0x5C;

    uint8_t was = p->x;

    p->x += right ? 2 : -2;
    if ((uint8_t)(was - from) < 3) {
        p->body = right ? 0x34 : 0xB4;
        p->legs = right ? 0x18 : 0x98;
        p->count = 0xF8;
        p->act = right ? P_JUMP_R : P_JUMP_L;
        return;
    }
    if (--p->count)
        return;
    p->count = 2;
    legs_walk(p, right ? 0 : LEFT);
    if (cell_near(p, right ? 1 : -1) == TILE_WALL) {
        uint8_t to = p->x;

        p->x = was;                     /* he stays, but decides from there */
        walked_into(p, to);
    }
}

static void jump(person_t *p, uint8_t right)
{
    p->x += right ? 3 : -3;
    ++p->count;
    if (!p->count && (uint8_t)(robo.hand - 0x0E) < p->y && robo.y >= p->y)
        robo_hit(3);
    if (p->count == 8) {
        p->body = right ? 0x14 : 0x94;
        p->legs = right ? 0x30 : 0xB0;
        person_go(p, right ? P_RUN_R : P_RUN_L);
        return;
    }
    p->y += p->count;
}

static void saw(person_t *p, uint8_t right)
{
    if (p->x >= 0x80 && p->x < 0xF0) {
        p->x = right ? 0x74 : 0xF8;
        p->body = right ? 0xC0 : 0x40;
        person_go(p, right ? P_SAW_L : P_SAW_R);
        return;
    }
    if ((uint8_t)(p->x - (right ? 0x34 : 0x44)) < 3) {
        robo_hit(4);
        p->body = right ? 0x4C : 0xCC;
        p->count = 6;
        p->act = P_SAW_CUT;
        return;
    }
    walk(p, right, 1);
}

static void saw_cut(person_t *p)
{
    if (--p->count)
        return;
    if (p->body & LEFT) {
        p->body = 0x40;
        person_go(p, P_SAW_R);
    } else {
        p->body = 0xC0;
        person_go(p, P_SAW_L);
    }
}

static void bike(person_t *p, uint8_t right)
{
    if (right) {
        p->x = (p->x + 5) & 0xFC;
        if (p->x == 0x88) {
            p->body &= 0x7F;
            p->act = P_BIKE_L;
            return;
        }
    } else {
        p->x = (p->x - 3) & 0xFC;
        if (p->x == 0xE0) {
            p->body |= LEFT;
            p->act = P_BIKE_R;
            return;
        }
    }
    if (p->x == 0x3C)
        robo_hit(3);
    p->legs = right ? 0xDD : 0x5D;
}

static void arrest(person_t *p)
{
    arrest_text = TEXT_DIRECTIVE;
    robo_stun(1);                       /* it adds up, and goes on when the man is gone */
    if (--p->time)
        return;
    robo.weapon = 0;                    /* the rounds stay, but he has no gun here */
    arrest_text = 0;
    person_gone(p);
}

/* A tile of the map changes. n: 0 to 3, one for each change in a pass. */
void tile_put(uint16_t at, uint8_t tile, uint8_t n)
{
    map_cells[at] = tile;
    map_changed[n] = at;
}

/* ED-209 breaks: the next group are his pieces, and three tiles are his wreck. */
static void ed209_dead(person_t *p)
{
    person_t *q = people;
    uint8_t x = p->x, n, had = 0, bit = 1;
    uint16_t at, wreck;

    for (n = 0; n != PEOPLE; ++n, bit <<= 1)
        if (people[n].body != 0xFF)
            had |= bit;
    people_group();
    if (scene == 7) {
        for (n = 0; n != PEOPLE; ++n, ++q, had >>= 1)
            if (!(had & 1) && q->body != 0xFF) {
                q->x = x;               /* the pieces start where he is */
                x += 4;
            }
        at = 11 * (uint16_t)map_w + 70;
        wreck = 0xAECF;
    } else {
        at = (uint16_t)((uint8_t)(view_y >> 4) + 5) * map_w + (uint8_t)(view_x >> 4) + 7;
        wreck = 0x863B;
    }
    for (n = 0; n != 3; ++n)
        tile_put(at + n, orig_byte(wreck + n), n);
    person_gone(p);
}

/* A piece of ED-209 in flames. When it is out, the way to the right is open. */
static void blast(person_t *p)
{
    if (pass_no & 1)
        return;
    p->body = (p->body + (p->body & LEFT ? 0x82 : 0x81)) & 0xFD;
    if (--p->time)
        return;
    robo.no_right = 0;
    person_gone(p);
}

/* The man with the big gun. His time is signed: below 0 he walks to the left,
 * above 0 to the right, and at 0 he fires. */
static void gunner(person_t *p)
{
    if (++p->time) {
        if (p->time & 0x80) {
            walk(p, 0, 1);
            return;
        }
        p->time -= 2;
        if (p->time) {
            walk(p, 1, 1);
            return;
        }
    }
    beam_col = (uint8_t)(((int8_t)(p->x & 0xF8)) >> 2);
    if (p->body & LEFT)
        beam_col -= 3;
    beam_y = p->y;
    person_go(p, P_BEAM);
}

/* The beam goes 16 pixels in a pass, on the screen and not in the map. */
static void gunner_beam(person_t *p)
{
    if (beam_col >= 0x1E) {
        beam_col = 0xFF;
        p->body ^= LEFT;
        p->time = (p->body & LEFT) ? 0xEC : 0x14;
        person_go(p, P_GUNNER);
        return;
    }
    beam_col += (p->body & LEFT) ? -2 : 2;
    beam_y = p->y;
    if ((beam_col & 0x1E) == 0x0E && p->y >= robo.hand && (uint8_t)(p->y - 0x28) < robo.y)
        robo_hit(4);
}

/* His gun jumps up, falls, and lies there. */
static void drop(person_t *p)
{
    if ((int8_t)(p->count - 0xF9) >= 0) {
        p->y -= p->count;
        --p->count;
    }
    if (p->x != 0x40 || (uint8_t)(robo.y - p->y) != 0xE5)
        return;
    ammo_add(3, 10);
    score_add(2, 5);
    person_gone(p);
}

/* The last pass of a dead person. */
static void person_over(person_t *p)
{
    if (p->type == 23) {
        beam_col = 0xFF;
        p->body = 0x4C;
        p->legs = 0x44;
        person_go(p, P_DROP);
        return;
    }
    score_add(0, 5);
    person_gone(p);
}

static void fall(person_t *p)
{
    p->y += p->count;
    if (p->y >= 0x86) {
        if (map_h != 8) {
            person_over(p);
            return;
        }
        p->y = 0x86;
        p->act = P_VANISH;
        return;
    }
    ++p->count;
    p->body = 0x38;
    p->legs = 0x3C;
}

static void vanish(person_t *p)
{
    if (p->type == 12) {
        ed209_dead(p);
        return;
    }
    if (!--p->count)
        person_over(p);
}

/* The top of his picture, for the bullets. Outside the screen it stays. */
static void top_find(person_t *p)
{
    uint8_t n = (p->body & 0x7F) | (p->x & 3);

    if (p->x & 0x80)
        return;
    if (p->body & LEFT)
        n ^= 3;
    p->top = p->y - orig_byte(0xAF00 + ((uint16_t)n << 2));
}

void people_move(void)
{
    person_t *p = people;
    uint8_t n;

    for (n = PEOPLE; n; --n, ++p) {
        if (p->body == 0xFF)
            continue;
        p->was_x = p->x;
        p->was_y = p->y;
        p->y -= robo.dy;
        if ((uint8_t)(p->y + 32) >= 0xC0) {
            person_gone(p);
            continue;
        }
        p->x -= robo.dx >> 1;
        switch (p->act) {
        case P_WALK_R:
        case P_WALK_L:
            if (!--p->time) {
                p->count = 3;
                p->act = P_SHOOT;
            } else
                walk(p, p->act == P_WALK_R, 1);
            break;
        case P_SHOOT:   shoot(p); break;
        case P_REST:    rest(p); break;
        case P_WINDOW:  window(p); break;
        case P_RUN_R:   run_at(p, 1); break;
        case P_RUN_L:   run_at(p, 0); break;
        case P_JUMP_R:  jump(p, 1); break;
        case P_JUMP_L:  jump(p, 0); break;
        case P_SAW_R:   saw(p, 1); break;
        case P_SAW_L:   saw(p, 0); break;
        case P_SAW_CUT: saw_cut(p); break;
        case P_BIKE_L:  bike(p, 0); break;
        case P_BIKE_R:  bike(p, 1); break;
        case P_ED209:
            if (!--p->count) {
                p->count = 6;
                p->act = P_SHOOT;
            }
            break;
        case P_ARREST:  arrest(p); break;
        case P_GONE:    person_gone(p); break;
        case P_BLAST:   blast(p); break;
        case P_GUNNER:  gunner(p); break;
        case P_BEAM:    gunner_beam(p); break;
        case P_DROP:    drop(p); break;
        case P_FALL:    fall(p); break;
        case P_VANISH:  vanish(p); break;
        case P_TAKER:
        case P_HOSTAGE: hostage_move(p); break;
        }
        if (p->body != 0xFF)
            top_find(p);
    }
}

/* The people's bullets. One hits when it is in the middle 24 pixels, between
 * RoboCop's head and feet. */
void theirs_move(void)
{
    bullet_t *b = theirs;
    const uint8_t *v;
    uint8_t n;

    for (n = THEIRS; n; --n, ++b) {
        if (b->dir == SHOT_NONE)
            continue;
        v = orig_at(0x842D + (b->dir & 0x0E));
        b->x += (int8_t)v[0] - robo.dx;
        b->y += (int8_t)v[1] - robo.dy;
        b->dir &= 0x7F;
        if (b->x >= 0xE8 || (b->y & 0x80)) {
            b->dir = SHOT_NONE;
            continue;
        }
        if ((uint8_t)(b->x - 0x68) >= 0x18 || b->y < (uint8_t)(robo.hand - 0x15) || b->y > robo.y)
            continue;
        b->dir = SHOT_BURST;
        robo_hit(1);
        snd_effect(FX_HIT);
    }
}

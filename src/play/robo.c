/* RoboCop: walking, stairs, lifts, aiming, firing, being hit. */
#include "play.h"

robocop_t robo;

#define FINE ((uint8_t)view_x & 15)

#define TILE_WALL 0x31
#define TILE_LIFT 0x4A
#define TILE_ITEM 0x5D

#define POSES 0x5E69            /* first place of a bullet, for each pose */

static uint8_t under(int8_t right, int8_t down)
{
    return map_cells[cell_under() + right + (int16_t)down * map_w];
}

/* The parity that the legs take from the column. */
static uint8_t odd_column(void)
{
    uint16_t at = map_start + (uint8_t)(view_x >> 4) - 1;

    if ((map_w & 1) && !((uint8_t)(view_y >> 4) & 1))
        ++at;
    return (uint8_t)at & 1;
}

void weapon_pick(void)
{
    uint8_t n;

    for (n = 4; n; --n)
        if (ammo[n - 1])
            break;
    robo.weapon = n;
}

void ammo_add(uint8_t n, uint8_t count)
{
    ammo[n] += count;
    if (ammo[n] > 99)
        ammo[n] = 99;
    weapon_pick();
    panel_dirty |= PANEL_AMMO;
}

static void item_take(uint16_t at)
{
    uint8_t item = map_cells[at], n;

    if (item < TILE_ITEM)
        return;
    map_cells[at] = map_fill;
    for (n = 0; n != 4; ++n)
        if (map_changed[n] == 0xFFFF) {
            map_changed[n] = at;
            break;
        }
    score_add(2, 5);
    robo.wait = 12;
    if (item == TILE_ITEM) {
        /* The bar has nine cells of 4 units. The cell in use fills, and two more. */
        n = (energy + 3) & 0xFC;
        n += 8;
        energy = n > 36 ? 36 : n;
        panel_dirty |= PANEL_ENERGY;
    } else {
        n = item - TILE_ITEM - 1;
        if (n < 4)
            ammo_add(n, 25 - 5 * n);
    }
}

static void walk_right(uint8_t body)
{
    uint8_t turned = robo.legs & LEFT;
    uint16_t at;

    robo.moving = ST_FREE;
    robo.body = body;
    robo.legs &= 0x7F;
    if (turned)
        return;
    robo.legs = (FINE >> 2) + (odd_column() << 2);
    if (FINE == 8) {
        at = cell_under() + 1;
        item_take(at);
        if (map_cells[at + 1] == TILE_WALL)
            return;
    }
    if (!robo.no_right)
        robo.dx = 2;
}

static void walk_left(uint8_t body)
{
    uint8_t turned = robo.legs & LEFT;
    uint16_t at;

    robo.moving = ST_FREE;
    robo.body = body;
    robo.legs |= LEFT;
    if (!turned)
        return;
    robo.legs = 0x87 - (FINE >> 2) - (odd_column() << 2);
    if (!FINE) {
        at = cell_under();
        item_take(at);
        if (map_cells[at - 1] == TILE_WALL)
            return;
    }
    if (!robo.no_left)
        robo.dx = -2;
}

static void rise(int8_t dy)
{
    if (robo.rise)
        robo.y += dy;
    else
        robo.dy = dy;
}

/* The four ways on stairs. */
static void stairs_up_right(uint8_t keys)
{
    robo.moving = ST_STAIRS_R;
    if (pass_no & 1)
        return;
    robo.body = (keys & KEY_UP) ? 1 : 0;
    robo.legs = (FINE >> 1) + 8;
    robo.dx = 2;
    rise(-2);
}

static void stairs_down_left(uint8_t keys)
{
    robo.moving = ST_STAIRS_R;
    if (pass_no & 1)
        return;
    robo.body = (keys & KEY_DOWN) ? LEFT | 2 : LEFT;
    robo.legs = (FINE >> 1) + 0x90;
    robo.dx = -2;
    rise(2);
}

static void stairs_up_left(uint8_t keys)
{
    robo.moving = ST_STAIRS_L;
    if (pass_no & 1)
        return;
    robo.body = (keys & KEY_UP) ? 4 : LEFT;
    robo.legs = 0x8F - (FINE >> 1);
    robo.dx = -2;
    rise(-2);
}

static void stairs_down_right(uint8_t keys)
{
    robo.moving = ST_STAIRS_L;
    if (pass_no & 1)
        return;
    robo.body = (keys & KEY_DOWN) ? 2 : 0;
    robo.legs = (FINE >> 1) ^ 0x17;
    robo.dx = 2;
    rise(2);
}

static uint8_t is_stairs_r(uint8_t t) { return (uint8_t)(t - 0x3F) < 3; }
static uint8_t is_stairs_l(uint8_t t) { return (uint8_t)(t - 0x45) < 2; }

static void go_down_left(uint8_t keys)
{
    if (FINE == 8 && !is_stairs_r(under(1, 1)))
        walk_left(LEFT | 2);
    else if (FINE == 8 || robo.moving == ST_STAIRS_R)
        stairs_down_left(keys);
    else
        walk_left(LEFT | 2);
}

static void go_down_right(uint8_t keys)
{
    if (FINE == 8 && !is_stairs_l(under(1, 1)))
        walk_right(2);
    else if (FINE == 8 || robo.moving == ST_STAIRS_L)
        stairs_down_right(keys);
    else
        walk_right(2);
}

static void go_up_right(uint8_t keys)
{
    if (FINE == 8 && !is_stairs_r(under(2, 0)))
        walk_right(1);
    else if (FINE == 8 || robo.moving == ST_STAIRS_R)
        stairs_up_right(keys);
    else
        walk_right(1);
}

static void go_up_left(uint8_t keys)
{
    if (FINE == 8 && !is_stairs_l(under(0, 0)))
        walk_left(4);
    else if (FINE == 8 || robo.moving == ST_STAIRS_L)
        stairs_up_left(keys);
    else
        walk_left(4);
}

static void crouch(void)
{
    robo.legs = (robo.legs & LEFT) + 0x18;
}

static void aim_up(void)
{
    robo.legs &= 0x7F;
    if (robo.legs == 0x18)
        robo.legs = 0;
    robo.body = 3;
}

static void lift_leave(uint8_t right)
{
    uint8_t at = robo.lift + 0x50, n;

    for (n = 4; n; --n) {
        at -= 0x28;
        if (!at) {
            robo.moving = ST_FREE;
            if (right)
                walk_right(0);
            else
                walk_left(LEFT | 2);
            return;
        }
    }
}

static void lift_keys(uint8_t keys)
{
    uint8_t right = keys & KEY_RIGHT, left = keys & KEY_LEFT;

    if (keys & KEY_UP) {
        if (right) {
            robo.body = 1;
            robo.legs = 2;
        } else if (left) {
            robo.body = 4;
            robo.legs = 0x82;
        }
        if (robo.y < 0x30)
            return;
        if (!(robo.lift & 7) && under(0, -3) != TILE_LIFT) {
            robo.lift = 0;
            return;
        }
        ++robo.lift;
        rise(-2);
    } else if (keys & KEY_DOWN) {
        if (right) {
            robo.body = 2;
            robo.legs = 2;
        } else if (left) {
            robo.body = LEFT | 2;
            robo.legs = 0x82;
        }
        if (robo.y >= 0x84)
            return;
        if (!(robo.lift & 7) && under(0, 1) != TILE_LIFT) {
            robo.lift = 0;
            return;
        }
        --robo.lift;
        rise(2);
    } else if (right) {
        robo.body = 0;
        robo.legs = 2;
        lift_leave(1);
    } else if (left) {
        robo.body = LEFT;
        robo.legs = 0x82;
        lift_leave(0);
    }
}

static void free_keys(uint8_t keys)
{
    if ((keys & (KEY_UP | KEY_DOWN)) && !FINE && under(0, 0) == TILE_LIFT)
        robo.moving = ST_LIFT;
    keys &= 0x0F;
    if (robo.moving == ST_LIFT) {
        lift_keys(keys);
        return;
    }
    switch (keys) {
    case KEY_RIGHT:
        if (robo.moving == ST_STAIRS_R)
            go_up_right(keys);
        else if (robo.moving == ST_STAIRS_L)
            go_down_right(keys);
        else
            walk_right(0);
        break;
    case KEY_LEFT:
        if (robo.moving == ST_STAIRS_R)
            go_down_left(keys);
        else if (robo.moving == ST_STAIRS_L)
            go_up_left(keys);
        else
            walk_left(LEFT);
        break;
    case KEY_DOWN:
        if (robo.moving == ST_STAIRS_R)
            go_down_left(keys);
        else if (robo.moving == ST_STAIRS_L)
            go_down_right(keys);
        else
            crouch();
        break;
    case KEY_DOWN | KEY_RIGHT:
        if (robo.moving == ST_STAIRS_R)
            break;
        if (robo.y >= 0x70 && robo.moving != ST_STAIRS_L)
            crouch();
        else
            go_down_right(keys);
        break;
    case KEY_DOWN | KEY_LEFT:
        if (robo.moving == ST_STAIRS_L)
            break;
        if (robo.y >= 0x7E && robo.moving != ST_STAIRS_R)
            crouch();
        else
            go_down_left(keys);
        break;
    case KEY_UP:
        if (robo.moving == ST_FREE)
            aim_up();
        else {
            if (robo.legs & LEFT)
                robo.legs ^= 0x9F;
            robo.body = 3;
        }
        break;
    case KEY_UP | KEY_RIGHT:
        if (robo.moving == ST_STAIRS_L) {
            robo.body = 1;
            robo.legs = (robo.legs & 7) | 0x10;
        } else
            go_up_right(keys);
        break;
    case KEY_UP | KEY_LEFT:
        if (robo.moving == ST_STAIRS_R) {
            robo.body = 4;
            robo.legs = (robo.legs & 7) | 0x90;
        } else
            go_up_left(keys);
        break;
    }
}

/* He cannot act for 4 passes for each unit. A second hit adds to it. */
void robo_stun(uint8_t units)
{
    if ((robo.body & 0x7F) != 7) {
        robo.body = (robo.legs & LEFT) | 7;
        robo.count = 0;
    }
    robo.state = ST_HIT;
    robo.count += units << 2;
    robo.wait = robo.count + 1;
}

void robo_hit(uint8_t units)
{
    uint8_t n = damage_double ? units << 1 : units;

    if (!energy)
        return;
    energy = energy > n ? energy - n : 0;
    panel_dirty |= PANEL_ENERGY;
    robo_stun(units);
}

void robo_keys(uint8_t keys)
{
    robo.dx = robo.dy = 0;
    switch (robo.state) {
    case ST_FREE:
        free_keys(keys);
        break;
    case ST_PUNCH:
        if (!--robo.count) {
            robo.body &= LEFT;
            robo.state = ST_FREE;
        }
        break;
    case ST_HIT:
        if (--robo.count)
            break;
        if (energy) {
            robo.body &= LEFT;
            robo.state = ST_FREE;
            break;
        }
        robo.state = ST_DYING;
        robo.count = 8;
        robo.wait = 8;
        robo.legs = (robo.legs & LEFT) | 0x18;
        break;
    case ST_DYING:
        if (!--robo.count)
            play_end = END_LOST;
        break;
    case ST_HOME:
        robo.no_left = robo.no_right = 0;
        if (home_right)
            walk_right(0);
        else
            walk_left(LEFT);
        break;
    case ST_LEAVE:
        if (pass_no & 7)
            break;
        robo.body ^= LEFT;
        robo.legs = robo.body + 0x11;
        robo.y -= 3;
        if (robo.y < 0x70)
            play_end = END_WON;
        break;
    }
}

/* --- fire ------------------------------------------------------------------*/

bullet_t shots[SHOTS];
static uint8_t shot_next;

static void shot_put(uint8_t dir, uint8_t x, uint8_t y)
{
    bullet_t *b = &shots[shot_next];

    if (++shot_next == SHOTS)
        shot_next = 0;
    b->dir = dir;
    b->x = x;
    b->y = y;
}

void bullets_clear(void)
{
    uint8_t n;

    for (n = 0; n != SHOTS; ++n)
        shots[n].dir = SHOT_NONE;
    for (n = 0; n != THEIRS; ++n)
        theirs[n].dir = SHOT_NONE;
    shot_next = 0;
}

static void punch(void)
{
    robo.state = ST_PUNCH;
    robo.count = 5;
    robo.wait = 5;
    robo.body = (robo.legs & LEFT) | 5;
    shot_put(SHOT_PUNCH, (robo.legs & LEFT) ? 0x78 : 0x80, robo.hand - 0x10);
}

static uint8_t beam_dir;        /* one for all beams, as in the original */

void robo_fire(uint8_t keys)
{
    const uint8_t *p;
    uint8_t dir, x, y;

    if (robo.wait > 1) {
        --robo.wait;
        return;
    }
    if (!(keys & KEY_FIRE)) {
        robo.wait = robo.burst + 1;
        robo.burst = robo.held = 0;
        return;
    }
    robo.held ^= 1;
    if (!robo.held || robo.burst == 3)
        return;
    ++robo.burst;
    snd_effect(FX_SHOT);
    if (robo.weapon == 5) {
        hostage_fire();
        return;
    }
    if (!robo.weapon) {
        punch();
        return;
    }
    p = orig_at(POSES + ((uint16_t)(uint8_t)((robo.body & 0x7F) + ((robo.body & LEFT) ? 5 : 0)) << 2));
    dir = p[0];
    x = p[1];
    y = robo.hand + p[2];
    switch (robo.weapon) {
    case 1:
        shot_put(dir, x, y);
        break;
    case 2:
        robo.wait = 5;
        shot_put(dir | 1, x, y);
        break;
    case 3:
        robo.wait = 6;
        shot_put(((dir - 2) & 0x0E) | SHOT_NEW, x, y);
        shot_put(((dir + 2) & 0x0E) | SHOT_NEW, x, y);
        shot_put(dir, x, y);
        break;
    case 4:
        robo.wait = 7;
        beam_dir = dir;
        shot_put(SHOT_BEAM, x, y);
        break;
    }
    --ammo[robo.weapon - 1];
    panel_dirty |= PANEL_AMMO;
    if (!ammo[robo.weapon - 1])
        weapon_pick();
}

/* Moves by the pair for the direction: x and y in pixels, less the scroll. */
static uint8_t bullet_move(bullet_t *b, uint8_t dir, uint8_t twice, uint8_t limit)
{
    const uint8_t *v = orig_at(0x842D + (dir & 0x0E));
    int8_t vx = (int8_t)v[0] - robo.dx, vy = (int8_t)v[1] - robo.dy;

    if (twice) {
        vx <<= 1;
        vy <<= 1;
    }
    b->x += vx;
    b->y += vy;
    if (b->x >= limit || (b->y & 0x80)) {
        b->dir = SHOT_NONE;
        return 0;
    }
    return 1;
}

static void person_die(person_t *p, uint8_t y)
{
    if (y >= 0x40 || p->type == 23) {       /* the man with the big gun never falls */
        p->act = P_VANISH;
        p->count = 0x0A;
    } else {
        p->act = P_FALL;
        p->count = 0xFE;
    }
}

/* A hit at the gun turns into a punch, and the round comes back. */
static void point_blank(void)
{
    robo.state = ST_PUNCH;
    robo.count = 5;
    robo.wait = 5;
    robo.body = (robo.body & LEFT) | 5;
    if (robo.weapon && robo.weapon != 5)
        ammo_add(robo.weapon - 1, 1);
}

/* The people that the bullet is in. A burst ends it, but the fast gun's bullet
 * and the beam go on. */
static void shot_test(bullet_t *b)
{
    person_t *p = people;
    uint8_t n, dir = b->dir, first = (b->x >> 1) + 14, hurt;

    hurt = dir == SHOT_BEAM ? 10 : (dir & 0x81) ? 3 : 1;
    for (n = PEOPLE; n; --n, ++p) {
        if (p->body & 1)
            continue;
        if (p->x >= first || (uint8_t)(first - p->x) > 14)
            continue;
        if ((int8_t)(b->y - p->y) >= 0 || (int8_t)(b->y - p->top) < 0)
            continue;
        score_add(0, hurt);
        p->hits += hurt;
        if (p->hits < hurt)
            person_die(p, b->y);
        if (dir == SHOT_BEAM)
            continue;
        if (dir & SHOT_NEW) {
            point_blank();
            b->dir = SHOT_BURST;
            return;
        }
        if (!dir) {
            /* A fault of the original: to the left, only the first is hit. */
            b->dir = SHOT_BURST;
            return;
        }
        if (!(dir & 1))
            b->dir = dir = SHOT_BURST;  /* it still hits the others that it is in */
    }
}

void shots_move(void)
{
    uint8_t n, dir;
    bullet_t *b = shots;

    for (n = SHOTS; n; --n, ++b) {
        dir = b->dir;
        if (dir == SHOT_NONE)
            continue;
        if (dir == SHOT_PUNCH) {
            if ((robo.body & 0x7F) == 5)
                shot_test(b);
            else
                b->dir = SHOT_NONE;
            continue;
        }
        if (dir == SHOT_BEAM) {
            if (bullet_move(b, beam_dir, 1, 0xE0))
                shot_test(b);
            continue;
        }
        /* A burst of the hostage scenes comes here too, as a bullet to the left. */
        /* The fast gun's bullet has its double speed from the second pass on. */
        if (bullet_move(b, dir, (dir & 0x81) == 1, 0xE0))
            shot_test(b);
    }
}

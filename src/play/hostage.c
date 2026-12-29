/* The two scenes with a man behind a hostage: the sight, the man, the hits.
 * The first place in people[] is the man, the second the hostage. */
#include "play.h"

#define SHAPES_A 0x736A         /* which cells of the pictures can be hit */
#define SHAPES_C 0x735D

static uint8_t cell_x = 13, cell_y = 7;     /* the sight, in cells */

static void sight_show(void)
{
    sight_on = 1;
    sight_x = ((cell_x - 1) << 3) + 2;
    sight_y = (cell_y << 3) + 2;
}

void hostage_sight(uint8_t keys)
{
    if ((keys & KEY_RIGHT) && cell_x < 0x1B)
        ++cell_x;
    if ((keys & KEY_LEFT) && cell_x > 1)
        --cell_x;
    if ((keys & KEY_DOWN) && cell_y < 15)
        ++cell_y;
    if ((keys & KEY_UP) && cell_y > 1)
        --cell_y;
    sight_show();
}

static uint8_t person_hit(const person_t *p, uint8_t who)
{
    uint8_t row = cell_y - 6, col, at, bits;

    if (row >= 8)
        return 0;
    if (scene == 1) {
        at = (p->x & 2) | p->body;
        if (at & LEFT)
            at -= 0x7E;
        bits = orig_byte(SHAPES_A + ((uint16_t)(uint8_t)(at - 0x54) << 2) + row);
    } else
        bits = orig_byte(SHAPES_C + (uint8_t)((((p->x & 3) | (who ? 0 : 1)) & 3) << 3) + row);
    col = (p->x >> 2) + 1 - cell_x;
    if (col >= 6)
        return 0;
    return (bits >> (7 - col)) & 1;
}

static void burst_at(bullet_t *b, uint8_t x, uint8_t y)
{
    b->dir = SHOT_BURST;
    b->x = x;
    b->y = y;
}

/* Here a hit does not stop him. */
static void hurt(uint8_t units)
{
    robo_hit(units);
    robo.state = ST_NONE;
    if (!energy)
        play_end = END_LOST;
}

/* A shot on the hostage does not change the wait for the next one. The man's own
 * shots do: they hold the player's fire. */
static void hurt_by_own(uint8_t units)
{
    uint8_t wait = robo.wait;

    hurt(units);
    robo.wait = wait;
}

/* A window pane breaks. */
static void pane_break(void)
{
    uint16_t at = (uint16_t)((uint8_t)(view_y >> 4) + (cell_y >> 1)) * map_w
        + (uint8_t)(view_x >> 4) + ((cell_x + 1) >> 1) - 1;
    uint8_t whole = scene == 1 ? 0x26 : 0x47, broken = scene == 1 ? 0x25 : 0x2A;

    if (map_cells[at] == whole)
        tile_put(at, broken, 0);
}

void hostage_fire(void)
{
    person_t *p;
    uint8_t who;

    burst_at(&shots[0], (cell_x * 2 + 1) << 2, 0x76);
    for (who = 1;; --who) {             /* the hostage stands in front */
        p = &people[who];
        if (p->body != 0xFF && person_hit(p, who))
            break;
        if (!who) {
            burst_at(&shots[1], cell_x << 3, (cell_y - 1) << 3);
            pane_break();
            return;
        }
    }
    burst_at(&shots[1], (cell_x << 3) + 2, cell_y << 3);    /* it hits him once more */
    if (p->body != 0x44) {
        p->keep_legs = p->legs;
        p->keep_body = p->body;
    }
    p->legs = p->body = 0x44;
    p->count = 2;
    if (!++p->time) {
        p->act = P_GONE;                /* at the end of the pass: the burst still hits */
        if (!who) {
            play_end = END_WON;
            return;
        }
        snd_say(SAY_DIRECTIVE2);
        hurt_by_own(scene == 1 ? 8 : 4);
        score_add(scene == 1 ? 1 : 2, 0);
        return;
    }
    if (who)
        hurt_by_own(2);
    else if (!p->type)
        p->type = (rnd() & 4) - 2;
    score_add(scene == 1 ? 1 : 2, 0);
}

/* A new way: -2, 0 or 2 units in each second pass. */
static void taker_turns(person_t *p)
{
    uint8_t r;

    do
        r = rnd() & 6;
    while (!r);
    p->type = r - 4;
    p->count = (rnd() & 7) + (scene == 1 ? 4 : 2);
}

static void taker(person_t *p)
{
    uint8_t x;

    p->legs = scene == 1 ? 0x59 : 0x55;
    if (!(pass_no & 1))
        return;
    if (p->act == P_TAKER && p->type >= 16 && p->type < 24)
        p->type = 0;                    /* his first pass: the type is the way from here on */
    if (!--p->count)
        taker_turns(p);
    for (;;) {
        if (scene == 8 && !p->type) {   /* he stands and fires */
            if (people[1].body != 0xFF && people[1].x - 2 < p->x)
                return;
            burst_at(&shots[2], ((p->x << 1) | 6) - 0x18, 0x42);
            hurt(1);
            snd_effect(FX_HIT);
            return;
        }
        x = p->x + p->type;
        if ((uint8_t)(x - 0x1C) < 0x48)
            break;
        taker_turns(p);
    }
    p->x = x;
}

static void hostage(person_t *p)
{
    uint8_t to = people[0].x;

    if (scene == 1) {
        if (pass_no & 3)
            return;
        if (--p->count)
            return;
        to = (to + 2) & 0xFC;
        if (to == p->x) {
            p->count = 2;
            return;
        }
        p->count = 1;
        if (to < p->x) {
            p->x -= 4;
            p->body = 0x54;
        } else {
            p->x += 4;
            p->body = 0xD4;
        }
        p->legs = p->body + 1;
        return;
    }
    p->legs = 0xD8;
    p->body = 0x58;
    if (pass_no & 1)
        return;
    if (--p->count)
        return;
    if (to == p->x) {
        p->count = 6;
        return;
    }
    p->count = 1;
    p->x += to < p->x ? -2 : 2;
}

void hostage_move(person_t *p)
{
    if (p->body == 0x44) {              /* the flash of a hit */
        if (--p->count)
            return;
        p->count = 1;
        p->legs = p->keep_legs;
        p->body = p->keep_body;
    }
    if (p->act == P_TAKER)
        taker(p);
    else
        hostage(p);
}

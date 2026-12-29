/* The things of a picture as hardware sprites. Pattern RAM is a cache: a tile
 * that was in the last picture keeps its place. */
#include <stdint.h>
#include <string.h>
#include <arch/zxn.h>
#include <z80.h>
#include "sprite/sprite.h"
#include "game/game.h"
#include "inside.h"

#define SPRITES_MAX 120
#define SIGHT_PATTERNS 2            /* the last ones: upright, level */
#define PATTERNS (128 - SIGHT_PATTERNS)
#define NOWHERE 0xFF

typedef struct { uint8_t x, y, flags, pattern, ext; } attribute_t;

static attribute_t attributes[SPRITES_MAX];
uint8_t sprites;                    /* in this picture */
static uint8_t sprites_before;

static uint8_t place_of[256];       /* the pattern that has a tile */
static uint8_t tile_in[PATTERNS];
static uint8_t used_in[PATTERNS];   /* the number of the picture that used it last */
uint8_t picture_now;                /* counts pictures, from 1 */
static uint8_t hand;

static uint8_t send_tile[PATTERNS], send_to[PATTERNS];
uint8_t sends;                      /* new patterns in this picture */

uint8_t sprites_lost;               /* tiles of the last picture that found no place */

/* A line of 3 pixels, paper between ink, through the middle of a tile. */
static void sight_patterns(void)
{
    static uint8_t pattern[128];
    uint8_t n;

    memset(pattern, 0, 128);
    for (n = 0; n != 128; n += 8) {
        pattern[n] = SPR_INK << 4 | SPR_PAPER;
        pattern[n + 1] = SPR_INK << 4;
    }
    sp_spr_4bpp_pattern_upload(PATTERNS, 1, pattern);
    memset(pattern, 0, 128);
    memset(pattern, SPR_INK << 4 | SPR_INK, 8);
    memset(pattern + 8, SPR_PAPER << 4 | SPR_PAPER, 8);
    memset(pattern + 16, SPR_INK << 4 | SPR_INK, 8);
    sp_spr_4bpp_pattern_upload(PATTERNS + 1, 1, pattern);
}

void sprites_clear(void)
{
    memset(place_of, NOWHERE, sizeof place_of);
    memset(used_in, 0, sizeof used_in);
    memset(tile_in, 0, sizeof tile_in);
    picture_now = 1;
    hand = 0;
    sprites_before = 0;
    sp_spr_hide_all(0, 0);
    sight_patterns();
}

static uint8_t pattern_for(uint8_t tile)
{
    uint8_t p = place_of[tile], n, old;

    if (p != NOWHERE) {
        used_in[p] = picture_now;
        return p;
    }
    p = hand;
    for (n = PATTERNS; n; --n) {
        if (++p == PATTERNS)
            p = 0;
        if (used_in[p] == picture_now)
            continue;
        hand = p;
        old = tile_in[p];
        if (place_of[old] == p)
            place_of[old] = NOWHERE;
        place_of[tile] = p;
        tile_in[p] = tile;
        used_in[p] = picture_now;
        send_tile[sends] = tile;
        send_to[sends] = p;
        ++sends;
        return p;
    }
    ++sprites_lost;
    return NOWHERE;
}

static void sprite_add(int16_t x, int16_t y, uint8_t pattern, uint8_t flags, uint8_t scale)
{
    attribute_t *a = &attributes[sprites];
    uint16_t sx = (uint16_t)(x + 40);

    a->x = (uint8_t)sx;
    a->y = (uint8_t)(y + 40);
    a->flags = flags | (uint8_t)((sx >> 8) & 1);
    a->pattern = 0xC0 | (pattern >> 1);
    a->ext = 0x80 | (uint8_t)((pattern & 1) << 6) | scale;
    ++sprites;
}

/* The top left of a thing. */
static int16_t left_of(const thing_t *t, const picture_t *p)
{
    if (t->flags & THING_FLIP)
        return t->x + p->xo + 2 - p->w;
    return t->x - p->xo;
}

void sprites_plan(void)
{
    const thing_t *t = things;
    const picture_t *p;
    const cell_t *c;
    int16_t left, top, x, y;
    uint8_t n, k, pattern;

    sprites = 0;
    sends = 0;
    sprites_lost = 0;
    if (++picture_now == 0) {
        memset(used_in, 0, sizeof used_in);
        picture_now = 1;
    }
    if (sight_on) {
        sprite_add((int16_t)sight_x, 0, PATTERNS, 0, SP_SPR_YSCALE_8X);
        sprite_add(0, (int16_t)sight_y, PATTERNS + 1, 0, SP_SPR_XSCALE_8X);
        sprite_add(128, (int16_t)sight_y, PATTERNS + 1, 0, SP_SPR_XSCALE_8X);
    }
    for (n = thing_count; n; --n, ++t) {
        p = &pictures[t->pic];
        if (!p->n)
            continue;
        left = left_of(t, p);
        top = t->y - p->yo;
        c = &picture_cells[p->first];
        for (k = p->n; k; --k, ++c) {
            x = left + ((t->flags & THING_FLIP) ? (int16_t)p->w - 16 - c->dx : (int16_t)c->dx);
            y = top + c->dy;
            if (x <= -16 || x >= PLAY_W || y <= -16 || y >= PLAY_H)
                continue;
            if (sprites == SPRITES_MAX)
                return;
            pattern = pattern_for(c->tile);
            if (pattern != NOWHERE)
                sprite_add(x, y, pattern, (t->flags & THING_FLIP) | picture_group[t->pic], 0);
        }
    }
}

void sprites_send(void)
{
    uint8_t n;
    const uint8_t *a;

    for (n = 0; n != sends; ++n) {
        ZXN_WRITE_MMU0(PAGE_PEOPLE + (send_tile[n] >> 6));
        sp_spr_4bpp_pattern_upload(send_to[n], 1, (const uint8_t *)((uint16_t)(send_tile[n] & 63) << 7));
    }
    /* A sprite that is not used any more keeps its fifth byte: with bit 6 off
     * it would have four, and all after it would be read from a wrong place. */
    for (n = sprites; n < sprites_before; ++n) {
        attributes[n].pattern = 0x40;
        attributes[n].ext = 0x80;
    }
    n = sprites > sprites_before ? sprites : sprites_before;
    sprites_before = sprites;
    IO_303B = 0;
    for (a = (const uint8_t *)attributes; n; --n) {
        IO_57 = *a++;
        IO_57 = *a++;
        IO_57 = *a++;
        IO_57 = *a++;
        IO_57 = *a++;
    }
}

/* For the wipes: the things as pixels in l2_page, the last one first. */
void sprites_paint(void)
{
    static uint8_t tile[128];
    const thing_t *t;
    const picture_t *p;
    const cell_t *c;
    int16_t left, top, x, y;
    uint8_t n, k, row, col, v, line;

    for (n = thing_count; n; --n) {
        t = &things[n - 1];
        p = &pictures[t->pic];
        left = left_of(t, p);
        top = t->y - p->yo;
        for (k = 0; k != p->n; ++k) {
            c = &picture_cells[p->first + k];
            ZXN_WRITE_MMU0(PAGE_PEOPLE + (c->tile >> 6));
            memcpy(tile, (const uint8_t *)((uint16_t)(c->tile & 63) << 7), 128);
            for (row = 0; row != 16; ++row) {
                y = top + c->dy + row;
                if (y < 0 || y >= PLAY_H)
                    continue;
                line = (uint8_t)(((uint16_t)view_y + y) % 192);
                ZXN_WRITE_MMU0(l2_page + (line >> 5));
                for (col = 0; col != 16; ++col) {
                    v = tile[(row << 3) | (col >> 1)];
                    v = (col & 1) ? v & 15 : v >> 4;
                    if (!v)
                        continue;
                    x = left + ((t->flags & THING_FLIP) ? (int16_t)p->w - 1 - c->dx - col : (int16_t)c->dx + col);
                    if (x >= 0 && x < PLAY_W)
                        *(uint8_t *)(((uint16_t)(line & 31) << 8) | (uint8_t)((uint8_t)view_x + (uint8_t)x)) = L2_SPRITES + picture_group[t->pic] + v;
                }
            }
        }
    }
}

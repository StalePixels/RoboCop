/* The background: tiles in Layer 2, which is a ring of 16 x 12 tiles that the
 * scroll registers move. */
#include <stdint.h>
#include <arch/zxn.h>
#include "game/game.h"
#include "inside.h"

#define TILE_FIRST 0x10
#define TILE_LAST  0x61         /* the items too */
#define TILES      0x6500

#define COLS 15                 /* the most that can be in view */
#define ROWS 9

uint8_t l2_page = PAGE_L2;
static uint8_t seen_col, seen_row;      /* the first tile in view that is drawn */

/* One bit to one byte for each pixel. */
void tiles_make(void)
{
    uint8_t t, n, k, bits;
    const uint8_t *src;
    uint8_t *to;

    for (t = TILE_FIRST; t <= TILE_LAST; ++t) {
        src = orig_at(TILES + ((uint16_t)t << 5));
        n = t - TILE_FIRST;
        ZXN_WRITE_MMU0(PAGE_TILES + (n >> 5));
        to = (uint8_t *)((uint16_t)(n & 31) << 8);
        for (n = 32; n; --n) {
            bits = *src++;
            for (k = 8; k; --k) {
                *to++ = (bits & 0x80) ? INK : PAPER;
                bits <<= 1;
            }
        }
    }
}

/* Copies 16 rows of 16 bytes to rows of 256.
 * for (n = 16; n; --n, to += 240) for (k = 16; k; --k) *to++ = *from++; */
static void tile_copy(uint8_t *to, const uint8_t *from) __naked __z88dk_callee __preserves_regs(iyl,iyh)
{
    (void)to; (void)from;
    __asm
        pop bc
        pop de
        pop hl
        push bc
        ld a,16
    tile_copy_row:
        ld bc,16
        push de
        ldir
        pop de
        inc d
        dec a
        jr nz,tile_copy_row
        ret
    __endasm;
}

/* Tile (col, row) of the map, at its place in the ring. */
static void tile_draw(uint8_t col, uint8_t row)
{
    uint8_t t = map_blank, line;

    if (row < map_h && col < map_w) {
        t = map_cells[(uint16_t)row * map_w + col];
        if (t < TILE_FIRST || t > TILE_LAST)
            t = map_blank;
    }
    t -= TILE_FIRST;
    while (row >= 12)
        row -= 12;
    line = row << 4;
    ZXN_WRITE_MMU0(l2_page + (line >> 5));
    ZXN_WRITE_MMU1(PAGE_TILES + (t >> 5));
    tile_copy((uint8_t *)(((uint16_t)(line & 0x10) << 8) | (uint8_t)(col << 4)),
              (const uint8_t *)(0x2000 | ((uint16_t)(t & 31) << 8)));
}

static void col_draw(uint8_t col)
{
    uint8_t n;

    for (n = 0; n != ROWS; ++n)
        tile_draw(col, seen_row + n);
}

static void row_draw(uint8_t row)
{
    uint8_t n;

    for (n = 0; n != COLS; ++n)
        tile_draw(seen_col + n, row);
}

void view_draw(void)
{
    uint8_t n;

    seen_col = (uint8_t)(view_x >> 4);
    seen_row = (uint8_t)(view_y >> 4);
    for (n = 0; n != ROWS; ++n)
        row_draw(seen_row + n);
}

void view_follow(void)
{
    uint8_t col = (uint8_t)(view_x >> 4), row = (uint8_t)(view_y >> 4), n;
    uint16_t at;

    while (seen_col != col)
        if ((int8_t)(col - seen_col) > 0) {
            ++seen_col;
            col_draw(seen_col + COLS - 1);
        } else {
            --seen_col;
            col_draw(seen_col);
        }
    while (seen_row != row)
        if ((int8_t)(row - seen_row) > 0) {
            ++seen_row;
            row_draw(seen_row + ROWS - 1);
        } else {
            --seen_row;
            row_draw(seen_row);
        }
    for (n = 0; n != 4; ++n) {
        at = map_changed[n];
        if (at == 0xFFFF)
            continue;
        map_changed[n] = 0xFFFF;
        row = 0;
        while (at >= map_w) {
            at -= map_w;
            ++row;
        }
        if ((uint8_t)((uint8_t)at - seen_col) < COLS && (uint8_t)(row - seen_row) < ROWS)
            tile_draw((uint8_t)at, row);
    }
}

/* The play area starts at (8, 8) of the screen. */
void view_scroll(void)
{
    uint8_t row = (uint8_t)(view_y >> 4);
    int16_t y;

    while (row >= 12)
        row -= 12;
    y = (int16_t)((row << 4) | ((uint8_t)view_y & 15)) - 8;
    if (y < 0)
        y += 192;
    ZXN_NEXTREGA(0x16, (uint8_t)((uint8_t)view_x - 8));
    ZXN_NEXTREGA(0x17, (uint8_t)y);
}

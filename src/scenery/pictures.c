/* The pictures of people and shots, from the original's form to sprite tiles.
 *
 * The original has a mask byte and a pixel byte for each 8 pixels, and every
 * second row goes from right to left (docs/map.md). A sprite tile here has
 * 16 x 16 pixels of 4 bits. Tiles with no pixel are left out. */
#include <stdint.h>
#include <arch/zxn.h>
#include "game/game.h"
#include "inside.h"

#define RECORDS_BODY   0x9CCE   /* and the legs right after it */
#define RECORDS_PEOPLE 0xAF00
#define SHOT_WORDS     0x8401
#define BEAM_WORD      0x842B

picture_t pictures[PICS];
cell_t picture_cells[256];

static uint16_t cell_next;
static uint8_t tile_next;
static uint16_t made_from[PICS];    /* the address of each picture: equal ones share cells */

static uint16_t orig_word(uint16_t address)
{
    const uint8_t *p = orig_at(address);

    return p[0] | ((uint16_t)p[1] << 8);
}

/* One tile of a picture at `src`: w bytes wide, h rows; the tile starts at
 * byte column bx and row by. Writes to `to`. Returns 0 when it is empty. */
static uint8_t tile_from(const uint8_t *src, uint8_t w, uint8_t h, uint8_t bx, uint8_t by, uint8_t *to)
{
    uint8_t y, n, k, col, mask, pix, two, any = 0;
    const uint8_t *row;

    for (y = by; y != (uint8_t)(by + 16); ++y)
        for (n = 0; n != 2; ++n) {
            col = bx + n;
            mask = 0xFF;
            pix = 0;
            if (y < h && col < w) {
                row = src + ((uint16_t)y * w << 1);
                row += (uint8_t)(((y & 1) ? w - 1 - col : col) << 1);
                mask = row[0];
                pix = row[1];
            }
            for (k = 4; k; --k) {
                two = 0;
                if (pix & 0x80)
                    two = SPR_INK << 4;
                else if (!(mask & 0x80))
                    two = SPR_PAPER << 4;
                if (pix & 0x40)
                    two |= SPR_INK;
                else if (!(mask & 0x40))
                    two |= SPR_PAPER;
                *to++ = two;
                any |= two;
                mask <<= 2;
                pix <<= 2;
            }
        }
    return any;
}

/* Picture `pic` from the data at `address`. */
static void picture_make(uint8_t pic, uint16_t address, int8_t xo, uint8_t yo)
{
    picture_t *p = &pictures[pic];
    const uint8_t *src;
    uint8_t h, w, bx, by, n;

    made_from[pic] = address;
    p->n = 0;
    if (address < 0x5B00)
        return;
    src = orig_at(address);
    h = src[0];
    w = src[1];
    if (!h || h > 80 || !w || w > 8)
        return;                     /* a record of another set */
    p->xo = xo;
    p->yo = yo;
    p->w = w << 3;
    p->h = h;
    for (n = 0; n != pic; ++n)
        if (made_from[n] == address && pictures[n].n) {
            p->first = pictures[n].first;
            p->n = pictures[n].n;
            return;
        }
    p->first = (uint8_t)cell_next;
    for (by = 0; by < h; by += 16)
        for (bx = 0; bx < w; bx += 2) {
            if (cell_next == 256 || tile_next == 255)
                return;
            ZXN_WRITE_MMU0(PAGE_PEOPLE + (tile_next >> 6));
            if (!tile_from(src + 2, w, h, bx, by, (uint8_t *)((uint16_t)(tile_next & 63) << 7)))
                continue;
            picture_cells[cell_next].dx = bx << 3;
            picture_cells[cell_next].dy = by;
            picture_cells[cell_next].tile = tile_next++;
            ++cell_next;
            ++p->n;
        }
}

static void record_make(uint8_t pic, uint16_t record)
{
    const uint8_t *r = orig_at(record);
    uint8_t yo = r[0], xo = r[1];
    uint16_t address = r[2] | ((uint16_t)r[3] << 8);

    picture_make(pic, address, (int8_t)(xo << 3), yo);
}

uint8_t pictures_make(void)
{
    uint8_t n;

    cell_next = 0;
    tile_next = 0;
    for (n = 0; n != PIC_SHOT; ++n)
        record_make(n, RECORDS_BODY + ((uint16_t)n << 2));
    for (n = 0; n != 4; ++n)
        picture_make(PIC_SHOT + n, orig_word(SHOT_WORDS + ((uint16_t)n << 3)), 0, 0);
    picture_make(PIC_SHOT + 4, orig_word(burst_table), 0, 0);
    picture_make(PIC_SHOT + 5, orig_word(BEAM_WORD), 0, 0);
    /* From record 0x44 on the four of a group can be four pictures. Before it
     * they are one picture, moved by 2 pixels each: the first is enough. */
    for (n = 0; n != PICS - PIC_PEOPLE; ++n)
        if (n >= 0x44 || !(n & 3))
            record_make(PIC_PEOPLE + n, RECORDS_PEOPLE + ((uint16_t)n << 2));
        else
            pictures[PIC_PEOPLE + n].n = 0;
    return tile_next;
}

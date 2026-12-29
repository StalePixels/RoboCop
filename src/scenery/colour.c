/* The colours of a set, over the plain tiles and pictures. */
#include <stdint.h>
#include <arch/zxn.h>
#include "game/game.h"
#include "inside.h"

#define TILES_PAINTED 82

uint8_t picture_group[PICS];        /* the 16 colours of each picture, in bits 7 to 4 */

static const uint8_t *art_at(uint16_t offset)
{
    uint8_t page = PAGE_ART + (uint8_t)(offset >> 13);

    ZXN_WRITE_MMU1(page);
    ZXN_WRITE_MMU2(page + 1);
    return (const uint8_t *)(0x2000 | (offset & 0x1FFF));
}

/* n bytes, 1 to 256 (0).
 * do *to++ ^= *from++; while (--n); */
static void xor_bytes(uint8_t *to, const uint8_t *from, uint8_t n) __naked __z88dk_callee __preserves_regs(iyl,iyh)
{
    (void)to; (void)from; (void)n;
    __asm
        pop af
        pop de
        pop hl
        pop bc
        dec sp
        push af
        ld b,c
    xor_bytes_next:
        ld a,(de)
        xor (hl)
        ld (de),a
        inc hl
        inc de
        djnz xor_bytes_next
        ret
    __endasm;
}

/* 256 colours of 9 bits to a hardware palette. red: only their brightness, in
 * shades of red. */
static void palette_put(uint16_t offset, uint8_t select, uint8_t red)
{
    const uint8_t *p = art_at(offset);
    uint8_t n = 0, v, most, c;

    ZXN_NEXTREGA(REG_PALETTE_CONTROL, select);
    ZXN_NEXTREG(REG_PALETTE_INDEX, 0);
    do {
        v = *p++;
        if (red) {
            most = v & 0xE0;
            c = v << 3;
            if ((c & 0xE0) > most)
                most = c & 0xE0;
            c = v << 6;
            if (c > most)
                most = c & 0xE0;
            ZXN_NEXTREGA(REG_PALETTE_VALUE_16, most);
            ZXN_NEXTREG(REG_PALETTE_VALUE_16, 0);
            ++p;
        } else {
            ZXN_NEXTREGA(REG_PALETTE_VALUE_16, v);
            v = *p++;
            ZXN_NEXTREGA(REG_PALETTE_VALUE_16, v);
        }
    } while (++n);
}

void colours_put(uint8_t red)
{
    palette_put(ART_L2_PALETTE + ((uint16_t)(scene % 3) << 9), 0x10, red);
    palette_put(ART_SPR_PALETTE, 0x20, red);
}

void colours_paint(uint8_t sprite_tiles)
{
    const uint8_t *p = art_at(ART_GROUPS);
    uint16_t offset = ART_TILES;
    uint8_t n;

    for (n = 0; n != PICS; ++n)
        picture_group[n] = p[n] << 4;
    for (n = 0; n != TILES_PAINTED; ++n) {
        ZXN_WRITE_MMU0(PAGE_TILES + (n >> 5));
        xor_bytes((uint8_t *)((uint16_t)(n & 31) << 8), art_at(offset), 0);
        offset += 256;
    }
    offset = ART_SPRITES;
    for (n = 0; n != sprite_tiles; ++n) {
        ZXN_WRITE_MMU0(PAGE_PEOPLE + (n >> 6));
        xor_bytes((uint8_t *)((uint16_t)(n & 63) << 7), art_at(offset), 128);
        offset += 128;
    }
}

/* The calls of the scenery bank, and the wipes. */
#include <stdint.h>
#include <string.h>
#include <arch/zxn.h>
#include "sprite/sprite.h"
#include "layer2/layer2.h"
#include "game/game.h"
#include "inside.h"

/* The original's wipe: row n waits 256 * (47 + 16 * (n / 4 + 1)) T-states of
 * its 3.5 MHz. A step is 70908 T-states, 277 times 256. */
#define STEP_PARTS 277

static uint8_t frame_before;

void *scenery_red(void)
{
    colours_put(1);
    return 0;
}

void *scenery_set(void)
{
    tiles_make();
    colours_paint(pictures_make());
    return 0;
}

/* Rows 0, 2, 4 ... of the play area, then 1, 3, 5 ...: copies them from the
 * back pages, or makes them black. */
static void wipe(uint8_t black)
{
    uint8_t n, line, page, k;
    uint16_t parts = 0;
    uint8_t *to;

    for (n = 1; n != PLAY_H + 1; ++n) {
        k = n <= PLAY_H / 2 ? (uint8_t)((n - 1) << 1) : (uint8_t)(((n - 1 - PLAY_H / 2) << 1) | 1);
        line = (uint8_t)(((uint16_t)view_y + k) % 192);
        page = line >> 5;
        to = (uint8_t *)((uint16_t)(line & 31) << 8);
        ZXN_WRITE_MMU0(PAGE_L2 + page);
        if (black)
            memset(to, INK, 256);
        else {
            ZXN_WRITE_MMU1(PAGE_BACK + page);
            memcpy(to, to + 0x2000, 256);
        }
        parts += 47 + 16 * ((n >> 2) + 1);
        while (parts >= STEP_PARTS) {
            parts -= STEP_PARTS;
            step_wait();
        }
    }
}

void *scenery_open(void)
{
    uint8_t n;

    sprites_clear();
    for (n = 0; n != 6; ++n) {
        ZXN_WRITE_MMU0(PAGE_L2 + n);
        memset((uint8_t *)0, INK, 0x2000);
    }
    sp_l2_256_clip_set(8, (uint8_t)(8 + PLAY_W - 1), 8, (uint8_t)(8 + PLAY_H - 1));
    sp_spr_clip_set(8, (uint8_t)(8 + PLAY_W - 1), 8, (uint8_t)(8 + PLAY_H - 1));
    sp_spr_transparency_set(0);
    colours_put(0);
    view_scroll();
    IO_123B = 0x02;                             /* Layer 2 visible */

    l2_page = PAGE_BACK;
    view_draw();
    sprites_paint();
    wipe(0);

    /* The same picture again, with the people in sprites. */
    sprites_plan();
    sprites_send();
    l2_page = PAGE_L2;
    view_draw();
    frame_before = frames;
    return 0;
}

void *scenery_frame(void)
{
    view_follow();
    sprites_plan();
    while (frames == frame_before)
        ;
    frame_before = frames;
    view_scroll();
    sprites_send();
    return 0;
}

void *scenery_close(void)
{
    sprites_paint();
    sp_spr_hide_all(0, 0);
    wipe(1);
    return 0;
}

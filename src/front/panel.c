/* The frame, the panel, and the wipe at the end of the photo-fit. */
#include "front/front.h"

/* Addresses of the original. */
#define SCORE_LABEL   0x6030
#define SCORE_PLACE   0x6038
#define TIME_LABEL    0x6040
#define CLOCK_PLACE   0x6047
#define TIME_UP       0x638E
#define AMMO_PLACES   0x84D4    /* low byte of a screen address, a number; for each weapon */

/* The lower third of the original's screen, for a place with a low byte only. */
#define LOWER_THIRD   0x5000

#define BAR_X    18
#define BAR_Y    18
#define BAR_W    9
#define LAMPS_X  17
#define LAMPS_Y  21

static uint16_t word_at(uint16_t address)
{
    const uint8_t *p = orig_at(address);

    return p[0] | ((uint16_t)p[1] << 8);
}

static void two_digits(uint8_t n)
{
    put('0' + n / 10);
    put('0' + n % 10);
}

static void score_draw(void)
{
    uint8_t i;

    at_screen(word_at(SCORE_PLACE));
    for (i = 0; i != 5; ++i)
        put('0' + score[i]);
}

static void clock_draw(void)
{
    uint8_t between = orig_at(CLOCK_PLACE)[3];

    at_screen(word_at(CLOCK_PLACE));
    put('0' + clock_min);
    put(between);
    two_digits(clock_sec);
}

static void ammo_draw(void)
{
    uint8_t i;

    for (i = 0; i != 4; ++i) {
        at_screen(LOWER_THIRD | orig_at(AMMO_PLACES)[i * 2]);
        two_digits(ammo[i]);
    }
}

/* Each cell of the bar has 4 units. The bar empties from the right. Its left
 * third is red, its right one green. */
static void bar_draw(void)
{
    uint8_t i, units, left = energy, pal = PAL_BAR;

    for (i = 0; i != BAR_W; ++i) {
        units = left < 4 ? left : 4;
        left -= units;
        if (i == 3 || i == 6)
            ++pal;
        cells_fill(BAR_X + i, BAR_Y, 1, 1, TILE_BAR + units * 2, pal);
        cells_fill(BAR_X + i, BAR_Y + 1, 1, 1, TILE_BAR + 1 + units * 2, pal);
    }
}

/* Four lamps of 2x2 cells: one is lit for each life after this one. */
static void lamps_draw(void)
{
    uint8_t i, n, pal;

    for (i = 0; i != 4; ++i) {
        pal = i + 1 < lives ? PAL_LAMP : PAL_DARK;
        for (n = 0; n != 4; ++n)
            cells_fill(LAMPS_X + i * 3 + (n & 1), LAMPS_Y + (n >> 1), 1, 1, TILE_LAMP + n, pal);
    }
}

void *panel_update(void)
{
    uint8_t what = panel_dirty;

    panel_dirty = 0;
    text_pal = PAL_NUMBER;
    if (what & PANEL_SCORE)
        score_draw();
    if (what & PANEL_CLOCK)
        clock_draw();
    if (what & PANEL_TIMEUP)
        print(TIME_UP, 1);
    if (what & PANEL_ENERGY)
        bar_draw();
    if (what & PANEL_AMMO)
        ammo_draw();
    if (what & PANEL_LIVES)
        lamps_draw();
    return 0;
}

/* The values come from the shared state. The play area shows what is under it. */
void *panel_new(void)
{
    frame_draw();
    text_pal = PAL_LABEL;
    print(SCORE_LABEL, 1);
    print(TIME_LABEL, 1);
    panel_dirty = PANEL_SCORE | PANEL_CLOCK | PANEL_ENERGY | PANEL_AMMO | PANEL_LIVES;
    panel_update();
    play_colours(scene == 3);
    cells_fill(1, 1, 27, 16, TILE_CLEAR, 0);
    return 0;
}

/* The end of scene 3, after its voice and points: black comes over the play area, all even rows from the
 * top down, then all odd ones. It starts fast and slows down. Row n takes
 * 63 + 16 * (n / 4) parts of a step, with WIPE_PARTS in a step. The play area
 * stays black until panel_new. */
#define WIPE_PARTS 239

void *front_wipe(void)
{
    uint8_t n = 0, half, y, row;
    uint16_t time = 0;

    panel_update();
    for (half = 0; half != 8; half += 4)
        for (y = 1; y != 17; ++y)
            for (row = half; row != half + 4; ++row) {
                cells_fill(1, y, 27, 1, TILE_WIPE + row, PAL_STEEL);
                ++n;
                time += 63 + ((n >> 2) << 4);
                while (time >= WIPE_PARTS) {
                    time -= WIPE_PARTS;
                    step_wait();
                }
            }
    l2_black();
    return 0;
}

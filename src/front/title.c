/* The screens outside play: menu, keys, high scores, start-up lines,
 * directives and ending. */
#include <string.h>
#include <z80.h>
#include <arch/zxn.h>
#include "front/front.h"

/* Addresses of the original. */
#define MENU_TEXTS    0xAEB9    /* 4 records */
#define KEYS_TEXTS    0xAE81    /* a heading, then one record for each key */
#define KEYS_ONE      0xAA58    /* 5 keys in the form of keys_table */
#define KEYS_SINCLAIR 0xAE4F
#define KEY_SIGNS     0xAE59    /* 5 characters for each half-row */
#define BOOT_TEXTS    0xD77F    /* 4 records */
#define DIRECTIVES    0xACA4    /* 5 records */
#define SCORES        0x5EC1    /* 5 records of 18 bytes */
#define ENDING_TEXTS  0x7F7D    /* 4 records */

#define LOGO_X 11
#define LOGO_Y 1

#define ROW_DIGITS 0xF7         /* the half-row with 1 to 5 */
#define ROW_SPACE  0x7F
#define ROW_ALL    0x00

#define KEYS5      10           /* bytes of five keys */

#define NAME       10
#define NAME_TYPED 8
#define DIGITS     5
#define PLACES     5

/* The table, as characters: the original's is read only. */
static uint8_t places[PLACES * (NAME + DIGITS)];

/* The player's own keys for the first choice of the menu. The original keeps
 * them in the memory of set A, so a load of that set brings the old ones back:
 * the first start of a game loads it, and so does every return from set B or C. */
static uint8_t keys_own[KEYS5];
static uint8_t keys_changed;
static uint8_t started;
uint8_t keys_lost;              /* 1: set A was loaded again */

/* --- the keyboard ----------------------------------------------------------*/

static uint8_t row_read(uint8_t row)
{
    return ~z80_inp(((uint16_t)row << 8) | 0xFE) & 0x1F;
}

static uint8_t space_down(void)
{
    return row_read(ROW_SPACE) & 1;
}

/* n steps, or none of the rest when SPACE is down. */
static void pause(uint16_t n)
{
    for (; n; --n) {
        if (space_down())
            return;
        step_wait();
    }
}

/* The key that key_get found: the half-row and all its bits that are down. */
static uint8_t key_row, key_bits;

/* The sign of the key that is down, or 0. A key counts when it is the same one
 * step later. */
static uint8_t key_get(void)
{
    uint8_t row = ROW_SPACE, bits, at = 0;

    while (!(bits = row_read(row))) {
        row = (row >> 1) | 0x80;
        if (row == 0xFF)
            return 0;
    }
    step_wait();
    if (row_read(row) != bits)
        return 0;
    key_row = row;
    key_bits = bits;
    while (row & 1) {
        row >>= 1;
        at += 5;
    }
    while (!(bits & 1)) {
        bits >>= 1;
        ++at;
    }
    return orig_at(KEY_SIGNS)[at];
}

/* Waits for a key of the half-rows, then for its release, and returns its bits.
 * 0 after 1024 steps, or at once when SPACE is down and not in the half-rows. */
static uint8_t choice_wait(uint8_t row)
{
    uint8_t n = 0, bits;

    do {
        pause(4);
        bits = row_read(row);
        if (bits) {
            while (key_get())
                ;
            return bits;
        }
    } while (--n);
    return 0;
}

/* --- the backdrop ----------------------------------------------------------*/

#define BACK_Y    18            /* cells: no text of the menu and the scores is below */
#define PAGE_BACK (SPO_PAGE_L2 + 4)

/* The roofs of a town, dark, on Layer 2 below the texts. Black when the data
 * cannot be read. */
static void backdrop_load(void)
{
    /* Black, near and far roofs, an edge, two of the light over the town, a
     * light on the river, a window. */
    static const uint8_t colours[16] = {
        0x00, 0, 0x00, 1, 0x01, 0, 0x05, 1, 0x01, 1, 0x05, 0, 0x48, 1, 0x91, 0
    };

    l2_black();
    if (art_entry(ART_BACKDROP, PAGE_BACK) != SPO_OK)
        l2_black();
    colours_set(RPC_SELECT_LAYER_2_PALETTE_0, 0, colours, 8);
    l2_window(0, 255, 0, 191);
}

/* All black, but for the backdrop. */
static void title_cls(void)
{
    cls();
    cells_fill(0, BACK_Y, 32, 24 - BACK_Y, TILE_CLEAR, 0);
}

/* --- high scores -----------------------------------------------------------*/

/* The logo, and the spoken title when there is no music. */
static void logo_draw(void)
{
    uint8_t x;

    for (x = 0; x != 10; ++x) {
        cells_fill(LOGO_X + x, LOGO_Y, 1, 1, TILE_LOGO + x * 2, PAL_LOGO);
        cells_fill(LOGO_X + x, LOGO_Y + 1, 1, 1, TILE_LOGO + 1 + x * 2, PAL_LOGO + 1);
    }
    if (!space_down() && !snd_playing())
        snd_say(SAY_ROBOCOP);
}

static uint8_t *place(uint8_t n)
{
    uint8_t *p = places;

    for (; n; --n)
        p += NAME + DIGITS;
    return p;
}

static void place_at(uint8_t n)
{
    const uint8_t *p = orig_at(SCORES) + n * (NAME + DIGITS + 3);

    at_screen(p[0] | ((uint16_t)p[1] << 8));
}

/* The place of the score in the table, or PLACES. It must be higher than the
 * entry that it moves down. */
static uint8_t place_find(void)
{
    uint8_t n, i;
    const uint8_t *digits;

    for (n = 0; n != PLACES; ++n) {
        digits = place(n) + NAME;
        for (i = 0; i != DIGITS; ++i)
            if ((uint8_t)(score[i] + '0') != digits[i])
                break;
        if (i != DIGITS && (uint8_t)(score[i] + '0') > digits[i])
            break;
    }
    return n;
}

/* Up to 8 keys, each after all keys are up. ENTER or a shift key ends it. */
static void name_type(uint8_t row)
{
    uint8_t *to = place(row);
    uint8_t n, sign;

    place_at(row);
    for (n = NAME_TYPED; n; --n) {
        rnd_wait_key();
        do
            sign = key_get();
        while (!sign);
        if (sign == CODE_ENTER) {
            sign = CODE_SPACE;
            n = 1;
        }
        *to++ = sign;
        put(sign);
    }
}

static void scores_show(void)
{
    uint8_t new = place_find(), n, i;
    uint8_t *p;

    if (new != PLACES) {
        for (n = PLACES - 1; n != new; --n)
            memcpy(place(n), place(n - 1), NAME + DIGITS);
        p = place(new);
        memset(p, CODE_SPACE, NAME);
        p += NAME;
        for (i = 0; i != DIGITS; ++i)
            *p++ = score[i] + '0';
    }
    title_cls();
    p = places;
    for (n = 0; n != PLACES; ++n) {
        place_at(n);
        for (i = 0; i != NAME + DIGITS; ++i)
            put(*p++);
    }
    logo_draw();
    if (new != PLACES)
        name_type(new);
    if (!snd_playing())
        snd_tune(TUNE_TITLE);
    choice_wait(ROW_ALL);
}

/* --- menu ------------------------------------------------------------------*/

/* Asks for right, left, down, up, fire and hold: keys_table from its end to its
 * start. A key that is already taken does not count. */
static void keys_define(void)
{
    uint16_t text;
    uint8_t *to = keys_table + sizeof(keys_table), *k;
    uint8_t n, sign, taken;

    title_cls();
    text = print(KEYS_TEXTS, 1);
    for (n = 6; n; --n) {
        text = print(text, 1);
        do {
            while (key_get())
                ;
            do
                sign = key_get();
            while (!sign);
            taken = 0;
            for (k = to; k != keys_table + sizeof(keys_table); k += 2)
                if (k[0] == key_row && k[1] == key_bits)
                    taken = 1;
        } while (taken);
        to -= 2;
        to[0] = key_row;
        to[1] = key_bits;
        at_x = 19;
        put(sign);
        steps_wait(4);
    }
    memcpy(keys_own, keys_table + 2, KEYS5);
    keys_changed = 1;
}

/* 1 when a choice starts the game, 0 for the high scores. */
static uint8_t menu_show(void)
{
    uint8_t key;

    for (;;) {
        title_cls();
        memset(score, 0, sizeof(score));
        print(MENU_TEXTS, 4);
        logo_draw();
        key = choice_wait(ROW_DIGITS);
        if (!key)
            return 0;
        if (key & 0x03) {
            if (!(key & 0x01))
                memcpy(keys_table + 2, orig_at(KEYS_SINCLAIR), KEYS5);
            else if (keys_changed)
                memcpy(keys_table + 2, keys_own, KEYS5);
            else
                memcpy(keys_table + 2, orig_at(KEYS_ONE), KEYS5);
            keys_kempston = 0;
            return 1;
        }
        if (key & 0x04) {
            keys_kempston = 1;
            return 1;
        }
        if (key & 0x08)
            keys_define();
    }
}

void *front_title(void)
{
    uint8_t n;

    if (!places[NAME])       /* the first time */
        for (n = 0; n != PLACES; ++n)
            memcpy(place(n), orig_at(SCORES) + 2 + n * (NAME + DIGITS + 3), NAME + DIGITS);
    if (keys_lost)
        keys_changed = 0;
    keys_lost = 0;
    cls();
    backdrop_load();
    do
        scores_show();
    while (!menu_show());
    return 0;
}

/* --- start and end of a game -----------------------------------------------*/

void *front_start(void)
{
    uint16_t text;
    uint8_t n, say = SAY_DIRECTIVE1;

    if (!started) {
        started = 1;
        keys_lost = 1;
    }
    snd_stop();
    cls();
    print(BOOT_TEXTS, 4);
    pause(50);
    cls();
    text = type_text(DIRECTIVES, 3, pause);
    for (n = 3; n; --n) {
        text = type_text(text, 3, pause);
        put(CODE_SPACE);
        /* A fault of the original: after a voice that SPACE skips, the next
         * line gets the voice that was skipped. */
        if (!space_down())
            snd_say(say++);
    }
    type_text(text, 3, pause);
    rnd_wait_key();
    cls();
    return 0;
}

void *front_ending(void)
{
    cls();
    print(ENDING_TEXTS, 4);
    steps_wait(256);
    return 0;
}

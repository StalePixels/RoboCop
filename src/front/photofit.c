/* Scene 3: the player makes the face of a target from six parts. */
#include <string.h>
#include <arch/zxn.h>
#include <z80.h>
#include "front/front.h"

/* Addresses of the original. */
#define CLOCK_START  0x84AA     /* for each scene: minutes, tens of seconds */
#define LIST_TEXTS   0xF82C     /* 9 records */
#define TARGET_TEXT  0xF8AB
#define WORK_TEXT    0xF8B8
#define RECORD_TEXTS 0xF8C5     /* 10 records */
#define FRIEND_TEXTS 0xF962     /* 6 records */
#define FACES_PLACE  (0x0C340UL + 0xECEC - 0xAA58)  /* in the stream: 0 is empty, 1 to 5 are the men */
#define PARTS        0xFD4F     /* 4 bytes for each part from 1 on */
#define TOP_PAGE     0xE000     /* the parts and the masks are above */

#define FACE_BYTES   480        /* the left half: 5 bytes a row */
#define FACE_W       80
#define FACE_H       96
#define FACE_Y       16
#define TARGET_X     16
#define PLAYER_X     136
#define REVEAL_ROWS  104

#define LIST_X       2          /* the box of the list that flashes */
#define LIST_Y       14
#define FLASH_FRAMES 16

#define FULL_ENERGY  36
#define FULL_AMMO    50

/* The palette of Layer 2: 7 groups of 16 for the faces, then the computer's
 * screen. The colours of its rows are those of the paper of PAL_PLAY. */
#define GROUP_EYES   5          /* 0 to 4 are the hair of each man */
#define GROUP_SKIN   6
#define FACE_COLOURS 112
#define ROW_EVEN     240
#define LINE         242
#define CORNER       243
#define GRID         16

/* Windows. The face in work is in PAGE_FACES, a pixel in each byte, 0 where there
 * is no face. */
#define SLOT0 ((uint8_t *)0x0000)
#define SLOT1 ((uint8_t *)0x2000)
#define SLOT2 ((uint8_t *)0x4000)
#define MAN_BYTES    3840       /* 4 bits a pixel */
#define DATA_COLOURS 7680       /* in the first page */

extern uint8_t keys_lost;

static uint8_t again;           /* the scene starts again after its time was over */
static uint8_t target[6], mine[6];      /* a man for each part, part 1 first */

/* The man of a part, 1 to 6, in one of the two lists. */
static uint8_t *man_of(uint8_t *list, uint8_t part)
{
    return list + (uint8_t)(part - 1);
}

/* --- faces -----------------------------------------------------------------*/

static const uint8_t *top(uint16_t address)
{
    return SLOT1 + (address - TOP_PAGE);
}

/* The painted face of a man, 1 to 5, in slot 2. */
static uint8_t *painted(uint8_t man)
{
    --man;
    ZXN_WRITE_MMU2(PAGE_FACE_ART + (man >> 1));
    return man & 1 ? SLOT2 + MAN_BYTES : SLOT2;
}

/* The data has the painted pixels XOR the original's, where a set bit is 1 and the
 * right half is the mirror of the left one. This makes them plain. */
void faces_load(void)
{
    const uint8_t *from;
    uint8_t *to, *left, *right;
    uint8_t man, y, n, i, bits;

    if (art_entry(ART_FACES, PAGE_FACE_ART) != SPO_OK)
        for (;;)
            ;
    for (man = 1; man != 6; ++man) {
        /* stream_at takes slots 1 and 2, so the picture goes to slot 0. */
        for (y = 0; y != FACE_H; ++y) {
            from = stream_at(FACES_PLACE + (uint16_t)(man * FACE_BYTES + y * 5));
            ZXN_WRITE_MMU0(PAGE_FACE_ART + ((uint8_t)(man - 1) >> 1));
            to = SLOT0 + y * (FACE_W / 2);
            if (!(man & 1))
                to += MAN_BYTES;
            left = to;
            right = to + FACE_W / 2 - 1;
            for (n = 5; n; --n) {
                bits = *from++;
                for (i = 4; i; --i) {
                    if (bits & 0x80) {
                        *left ^= 0x10;
                        *right ^= 0x01;
                    }
                    if (bits & 0x40) {
                        *left ^= 0x01;
                        *right ^= 0x10;
                    }
                    ++left;
                    --right;
                    bits <<= 2;
                }
            }
        }
    }
}

static void face_clear(void)
{
    ZXN_WRITE_MMU0(PAGE_FACES);
    memset(SLOT0, 0, FACE_W * FACE_H);
}

/* Puts a part of a man into the face in work: on the left where the part's mask
 * is, on the right in its mirror. Man 0 takes the part away. */
static void face_part(uint8_t part, uint8_t man)
{
    const uint8_t *entry, *mask, *from, *back;
    uint8_t *left, *right;
    uint8_t x, y, h, w, n, i, take, two, group;

    group = GROUP_SKIN << 4;
    if (part == 6)
        group = (uint8_t)(man - 1) << 4;
    if (part == 1)
        group = GROUP_EYES << 4;
    orig_at(TOP_PAGE);
    ZXN_WRITE_MMU0(PAGE_FACES);
    entry = top(PARTS) + (uint8_t)(part - 1) * 4;
    x = entry[0];
    y = entry[1];
    mask = top(entry[2] | ((uint16_t)entry[3] << 8));
    h = *mask++;
    w = *mask++;
    from = painted(man ? man : 1) + y * (FACE_W / 2) + x * 4;
    back = from + (FACE_W / 2 - 1) - x * 8;
    left = SLOT0 + y * FACE_W + x * 8;
    right = SLOT0 + y * FACE_W + (FACE_W - 1) - x * 8;
    for (; h; --h) {
        for (n = w; n; --n) {
            take = *mask++;
            if (!take) {
                left += 8;
                right -= 8;
                from += 4;
                back -= 4;
                continue;
            }
            for (i = 4; i; --i) {
                if (take & 0x80) {
                    two = *from >> 4;
                    *left = two && man ? two | group : 0;
                    two = *back & 15;
                    *right = two && man ? two | group : 0;
                }
                ++left;
                --right;
                if (take & 0x40) {
                    two = *from & 15;
                    *left = two && man ? two | group : 0;
                    two = *back >> 4;
                    *right = two && man ? two | group : 0;
                }
                ++left;
                --right;
                ++from;
                --back;
                take <<= 2;
            }
        }
        from += FACE_W / 2 - w * 4;
        back += FACE_W / 2 + w * 4;
        left += FACE_W - w * 8;
        right += FACE_W + w * 8;
    }
}

/* --- the computer's screen -------------------------------------------------*/

/* Rows of the screen without a face: even, odd, and a line of the grid. */
#define SCREEN_ROW 112
static uint8_t screen_rows[3 * SCREEN_ROW];

static void screen_make(void)
{
    uint8_t *to = screen_rows;
    uint8_t kind, x;

    for (kind = 0; kind != 3; ++kind)
        for (x = 0; x != SCREEN_ROW; ++x)
            *to++ = kind == 2 || !(x & (GRID - 1)) ? LINE : ROW_EVEN + kind;
}

/* n pixels of row y from x on, 96 at most. */
static void screen_copy(uint8_t *to, uint8_t x, uint8_t y, uint8_t n)
{
    const uint8_t *from = screen_rows;

    if (!(y & (GRID - 1)))
        from += 2 * SCREEN_ROW;
    else if (y & 1)
        from += SCREEN_ROW;
    memcpy(to, from + (x & (GRID - 1)), n);
}

/* A place on Layer 2, in slot 0. */
static uint8_t *l2_at(uint8_t x, uint8_t y)
{
    ZXN_WRITE_MMU0(SPO_PAGE_L2 + (y >> 5));
    return SLOT0 + (((uint16_t)(y & 31) << 8) | x);
}

/* n bytes, but not those that are 0. */
static void solid_copy(uint8_t *to, const uint8_t *from, uint16_t n) __naked __preserves_regs(iyl,iyh) __z88dk_callee
{
    (void)to;
    (void)from;
    (void)n;
__asm
    pop af                      ; the return address
    pop de                      ; de = to
    pop hl                      ; hl = from
    pop bc                      ; bc = n
    push af
    xor a
    ldirx
    ret
__endasm;
}

/*
static void solid_copy(uint8_t *to, const uint8_t *from, uint16_t n)
{
    for (; n; --n, ++to, ++from)
        if (*from)
            *to = *from;
}
*/

/* A row is put together here, so that the screen never shows it half done. */
static uint8_t line[FACE_W + 2];

/* Rows of the face in work to the screen. */
static void face_show(uint8_t x, uint8_t row, uint8_t rows)
{
    const uint8_t *from = SLOT1 + row * FACE_W;
    uint8_t y = FACE_Y + row;

    ZXN_WRITE_MMU1(PAGE_FACES);
    for (; rows; --rows, ++y) {
        screen_copy(line, x, y, FACE_W);
        solid_copy(line, from, FACE_W);
        memcpy(l2_at(x, y), line, FACE_W);
        from += FACE_W;
    }
}

static void screen_draw(void)
{
    uint8_t x, y, n;

    for (y = 0; y != 136; ++y) {
        x = 0;
        for (n = 4; n; --n) {
            screen_copy(l2_at(x, y), x, y, 64);
            x += 64;
        }
    }
}

static void corner_dot(uint8_t x, uint8_t y, uint8_t on)
{
    uint8_t *to = l2_at(x, y);

    if (on)
        *to = CORNER;
    else
        screen_copy(to, x, y, 1);
}

/* Four corners around the place of a face at x, or the screen again. */
static void corners_draw(uint8_t x, uint8_t on)
{
    uint8_t n, x2, y, y2;

    x -= 2;
    x2 = x + FACE_W + 3;
    y = FACE_Y - 3;
    y2 = FACE_Y + FACE_H + 2;
    for (n = 0; n != 8; ++n) {
        corner_dot(x + n, y, on);
        corner_dot(x2 - n, y, on);
        corner_dot(x + n, y2, on);
        corner_dot(x2 - n, y2, on);
        corner_dot(x, y + n, on);
        corner_dot(x2, y + n, on);
        corner_dot(x, y2 - n, on);
        corner_dot(x2, y2 - n, on);
    }
}

/* The player's face moves over the target, 2 pixels in 2 steps. The two are
 * the same picture, so both come from the face in work. */
static void slide(void)
{
    const uint8_t *face;
    uint8_t pass, x, y, t, over;

    for (pass = 1; pass != 57; ++pass) {
        t = steps;
        x = 128 - pass * 2;
        over = 0;               /* columns of the target under the face */
        if (x < TARGET_X + FACE_W)
            over = TARGET_X + FACE_W - x;
        ZXN_WRITE_MMU1(PAGE_FACES);
        face = SLOT1;
        for (y = FACE_Y; y != FACE_Y + FACE_H; ++y) {
            screen_copy(line, x, y, sizeof(line));
            if (over)
                solid_copy(line, face + FACE_W - over, over);
            solid_copy(line, face, FACE_W);
            memcpy(l2_at(x, y), line, sizeof(line));
            if (pass == 1)
                screen_copy(l2_at(x + sizeof(line), y), x + sizeof(line), y,
                            PLAYER_X + FACE_W - 126 - sizeof(line));
            face += FACE_W;
        }
        while ((uint8_t)(steps - t) < 2)
            ;
    }
}

/* --- the scene -------------------------------------------------------------*/

static void typed(uint16_t text, uint8_t n)
{
    while (n--) {
        text = type_text(text, 4, steps_wait);
        put(CODE_SPACE);
    }
}

static void see_through(uint8_t x, uint8_t y, uint8_t w, uint8_t h)
{
    cells_fill(x, y, w, h, TILE_CLEAR, 0);
}

/* The list of files, black under it, with the box of one of them flashing. */
static void list_show(void)
{
    uint16_t at;
    uint8_t phase = 0, now, released = 0, down;

    text_pal = PAL_PLAY;
    cells_fill(1, 1, 27, 16, TILE(CODE_SPACE), PAL_PLAY);
    typed(LIST_TEXTS, 9);
    cells_fill(LIST_X, LIST_Y, 1, 1, TILE_BOX, PAL_FLASH);
    /* As rnd_wait_key: the time of the key is the start of the random numbers. */
    at = rnd_at;
    now = frames;
    for (;;) {
        ++at;
        down = ~z80_inp(0x00FE) & 0x1F;
        if (!down)
            released = 1;
        else if (released)
            break;
        if ((uint8_t)(frames - now) >= FLASH_FRAMES) {
            now += FLASH_FRAMES;
            phase ^= 1;
            cells_fill(LIST_X, LIST_Y, 1, 1, TILE_BOX, phase ? PAL_STEEL : PAL_FLASH);
        }
    }
    rnd_at = 0x8800 | (at & 0x0FFF);
}

/* Layer 2 as the computer's screen, cut to the play area. */
static void picture_start(void)
{
    static const uint8_t screen[8] = { 0x04, 0, 0x00, 0, 0x08, 0, 0x34, 1 };

    screen_make();
    screen_draw();
    corners_draw(TARGET_X, 1);
    corners_draw(PLAYER_X, 1);
    ZXN_WRITE_MMU0(PAGE_FACE_ART);
    colours_set(RPC_SELECT_LAYER_2_PALETTE_0, 0, SLOT0 + DATA_COLOURS, FACE_COLOURS);
    colours_set(RPC_SELECT_LAYER_2_PALETTE_0, ROW_EVEN, screen, 4);
    l2_window(8, 223, 8, 135);
}

static void target_make(void)
{
    uint8_t part, man;

    face_clear();
    for (part = 6; part; --part) {
        do
            man = rnd() & 7;
        while (!man || man > 5);
        *man_of(target, part) = man;
        face_part(part, man);
    }
}

static void until(uint8_t t)
{
    while ((int8_t)(steps - t) < 0)
        ;
}

static void part_show(uint8_t part, uint8_t man)
{
    const uint8_t *entry;
    uint8_t y, h;

    face_part(part, man);
    entry = top(PARTS) + (uint8_t)(part - 1) * 4;
    y = entry[1];
    h = *top(entry[2] | ((uint16_t)entry[3] << 8));
    face_show(PLAYER_X, y, h);
}

/* The player's work, to the right face or the end of the time. */
static uint8_t work(void)
{
    uint8_t part = 6, last = steps, now, key, man;

    clock_part = 0;
    for (;;) {
        step_wait();
        now = steps;
        clock_part -= (uint8_t)(now - last);
        last = now;
        if (clock_part & 0x80) {
            clock_part += 50;
            if (clock_sec) {
                --clock_sec;
                panel_dirty |= PANEL_CLOCK;
            } else if (clock_min) {
                --clock_min;
                clock_sec = 59;
                panel_dirty |= PANEL_CLOCK;
            } else {
                energy = 0;
                panel_dirty |= PANEL_TIMEUP | PANEL_ENERGY;
            }
            panel_update();
            if (!energy)
                return END_LOST;
        }
        key = keys_read();
        man = *man_of(mine, part);
        if (key & (KEY_RIGHT | KEY_LEFT)) {
            if (key & KEY_RIGHT)
                man = man == 5 ? 1 : man + 1;
            else
                man = man < 2 ? 5 : man - 1;
            *man_of(mine, part) = man;
            part_show(part, man);
            until(now + 7);
        } else if (key & KEY_FIRE) {
            if (!memcmp(mine, target, sizeof(mine)))
                return END_WON;
            part = part == 1 ? 6 : part - 1;
            part_show(part, 0);
            until(now + 30);
            part_show(part, *man_of(mine, part));
        }
    }
}

void *photofit_scene(void)
{
    uint8_t start = orig_at(CLOCK_START)[scene], hold, row, end;

    keys_lost = 1;              /* set B is in the place of set A */
    ammo[0] = FULL_AMMO;
    ammo[1] = ammo[2] = ammo[3] = 0;
    energy = FULL_ENERGY;
    clock_min = start >> 4;
    clock_sec = (start & 15) * 10;
    panel_new();
    if (!again)
        list_show();
    picture_start();
    see_through(1, 1, 27, 16);
    target_make();

    text_pal = PAL_PLAY;
    type_text(TARGET_TEXT, 4, steps_wait);
    for (row = 0; row != REVEAL_ROWS; ++row) {
        if (row < FACE_H)
            face_show(TARGET_X, row, 1);
        step_wait();
    }
    see_through(16, 1, 12, 16);
    type_text(WORK_TEXT, 4, steps_wait);

    snd_tune(TUNE_PHOTOFIT);
    /* A fault of the original: the hold key comes back only after the right
     * face, so it is lost when the time is over. */
    hold = keys_table[0];
    keys_table[0] = 0xFF;
    face_clear();
    memset(mine, 0, sizeof(mine));
    end = work();
    if (end == END_LOST) {
        again = lives > 1;
        cells_fill(1, 1, 27, 16, TILE(CODE_SPACE), PAL_TEXT);
        l2_black();
        return (void *)END_LOST;
    }
    again = 0;
    snd_stop();
    see_through(8, 15, 15, 1);
    corners_draw(TARGET_X, 0);
    corners_draw(PLAYER_X, 0);
    slide();
    text_pal = PAL_PLAY;        /* the clock leaves the palette of the panel */
    typed(RECORD_TEXTS, 10);
    steps_wait(75);
    see_through(12, 5, 16, 12);
    typed(FRIEND_TEXTS, 6);
    steps_wait(75);
    keys_table[0] = hold;
    return (void *)END_WON;
}

/* The effects of play, and the set-up and the silence of all sound.
 *
 * An effect is the original's beeper sound on the DACs A and D, from the
 * copper. effect_make turns the two effects into lists of edges, each with its
 * place in lines and columns of the picture. effect_start gives a list to the
 * copper, all of it at once, with the lines counted from the beam's line at
 * that moment. After that the copper needs nothing from the CPU. */
#include "snd/snd.h"
#include "irq/irq.h"

#define REG_DACS     0x2D       /* A and D */
#define DAC_HIGH     0xFF       /* as far from DAC_REST as the beeper is from 0 */

/* An edge: lines after the edge before it, high byte of the copper's WAIT
 * without the line, level. EDGE_END in the first byte ends the list. */
#define EDGES     48
#define EDGE_END  0xFF
#define EDGE_LINES 200          /* the most, less than a frame at 60 Hz */
static uint8_t lists[2][EDGES * 3 + 1];

/* The lines of a frame, and the refresh bit of NextReg 0x05 that they go with. */
static uint16_t frame_lines;
static uint8_t frame_hz;

/* The copper's list, for one start. */
static uint16_t copper_line;
static const uint8_t *copper_from;

void dac_quiet(void)
{
    ZXN_WRITE_REG(0x62, 0);
    ZXN_WRITE_REG(REG_DACS, DAC_REST);
}

void *snd_quiet(void)
{
    dac_quiet();
    tune_mute();
    return 0;
}

/* The line of the beam. The two halves are read until they belong together. */
static uint16_t line_now(void)
{
    uint8_t high, low;

    do {
        high = ZXN_READ_REG(0x1E);
        low = ZXN_READ_REG(0x1F);
    } while (high != ZXN_READ_REG(0x1E));
    return ((uint16_t)(high & 1) << 8) | low;
}

/* Counts the lines of a frame, by the last one before the count starts again.
 * Takes up to one frame. */
static void lines_measure(void)
{
    uint16_t now, last = 0;

    frame_hz = ZXN_READ_REG(0x05) & 0x04;
    while ((now = line_now()) >= last)
        last = now;
    frame_lines = last + 1;
}

/* --- the lists -------------------------------------------------------------
 *
 * The times are T of the original, 228 to a line of the picture. */

#define LINE_T        228
#define COLUMN_LAST   50        /* every video timing has it */
#define PASS_LINES    933       /* 3 frames, from draw to draw */
#define PASS_OFF      702       /* the next pass writes 0 to the port here */

#define PASS_COLUMNS  14
#define T_FIRST       424
#define T_STEP        622
#define T_COLUMN      122
#define T_TOGGLE      47

static uint8_t *put;
static uint16_t put_line;       /* of the last edge */
static uint8_t port;            /* the level at the last edge */
static uint16_t line, line_t;   /* the time now */

static void time_add(uint16_t t)
{
    line_t += t;
    while (line_t >= LINE_T) {
        line_t -= LINE_T;
        ++line;
    }
}

static void put_edge(uint8_t lines, uint8_t column)
{
    *put++ = lines;
    *put++ = 0x80 | (column << 1);
    *put++ = port ? DAC_HIGH : DAC_REST;
}

/* An edge now, when the level is not the port's. The copper knows a line only
 * within one frame, so a long wait gets edges that change nothing. */
static void level_set(uint8_t level)
{
    uint16_t lines = line - put_line;
    uint8_t column = (uint8_t)line_t >> 2;

    if (level == port)
        return;
    for (; lines > EDGE_LINES; lines -= EDGE_LINES)
        put_edge(EDGE_LINES, 0);
    port = level;
    put_edge((uint8_t)lines, column > COLUMN_LAST ? COLUMN_LAST : column);
    put_line = line;
}

/* One effect: the drawing passes of docs/sound.md, until its data ends. */
static void list_make(uint8_t *to, const uint8_t *data)
{
    uint8_t column, n, left, level = 0;
    uint16_t pass = 0;

    put = to;
    put_line = 0;
    port = 0;
    while (*data != 0xFF) {
        line = pass;
        line_t = 0;
        time_add(T_FIRST);
        left = *data;
        for (column = 0; column != PASS_COLUMNS; ++column) {
            if (column)
                time_add(T_COLUMN);
            for (n = 8; n; --n) {
                time_add(T_STEP);
                if (--left == 0) {
                    level ^= 1;
                    level_set(level);
                    time_add(T_TOGGLE);
                    left = *++data;
                }
            }
        }
        line = pass + PASS_OFF;
        line_t = 0;
        level_set(0);
        pass += PASS_LINES;
    }
    *put = EDGE_END;
}

void *snd_setup(void)
{
    uint8_t chip;

    ZXN_WRITE_REG(0x08, ZXN_READ_REG(0x08) | 0x0A);     /* DACs, three AYs */
    ZXN_WRITE_REG(0x85, ZXN_READ_REG(0x85) | 0x08);     /* the ports of the CTC */
    ZXN_WRITE_REG(0x2C, DAC_REST);
    ZXN_WRITE_REG(0x2E, DAC_REST);
    for (chip = 0xFD; chip; ++chip) {
        IO_AY_REG = chip;
        IO_AY_REG = 7;
        IO_AY_DAT = 0x3F;
        IO_AY_REG = 8;
        IO_AY_DAT = 0;
        IO_AY_REG = 9;
        IO_AY_DAT = 0;
        IO_AY_REG = 10;
        IO_AY_DAT = 0;
    }
    tune_reset();
    snd_quiet();
    lines_measure();
    list_make(lists[0], orig_at(0x664C));
    list_make(lists[1], orig_at(0x666B));
    return 0;
}

/* --- the start -------------------------------------------------------------*/

/* Writes the list at copper_from to the copper's memory, for a beam at
 * copper_line, and starts it. The copper is stopped before. */
static void copper_send(void) __naked __preserves_regs(iyl,iyh)
{
__asm
    nextreg 0x61,0
    ld bc,(_frame_lines)
    ld de,(_copper_line)
    ld hl,(_copper_from)
copper_edge:
    ld a,(hl)
    inc a
    jr z,copper_end
    dec a
    inc hl
    add de,a                    ; de = the line of this edge
    ex de,hl
    or a,a
    sbc hl,bc
    jr nc,copper_wrapped        ; it is in the next frame
    add hl,bc
copper_wrapped:
    ex de,hl
    ld a,(hl)
    inc hl
    or a,d
    nextreg 0x63,a              ; WAIT
    ld a,e
    nextreg 0x63,a
    nextreg 0x63,REG_DACS       ; MOVE
    ld a,(hl)
    inc hl
    nextreg 0x63,a
    jr copper_edge
copper_end:
    nextreg 0x63,0xFF           ; HALT
    nextreg 0x63,0xFF
    nextreg 0x62,0x40           ; from the first instruction on, once
    ret
__endasm;
}
/* The same in C:
static void copper_send(void)
{
    const uint8_t *p = copper_from;
    uint16_t at = copper_line;

    ZXN_WRITE_REG(0x61, 0);
    while (*p != EDGE_END) {
        at += *p++;
        if (at >= frame_lines)
            at -= frame_lines;
        ZXN_WRITE_REG(0x63, *p++ | (uint8_t)(at >> 8));
        ZXN_WRITE_REG(0x63, (uint8_t)at);
        ZXN_WRITE_REG(0x63, REG_DACS);
        ZXN_WRITE_REG(0x63, *p++);
    }
    ZXN_WRITE_REG(0x63, 0xFF);
    ZXN_WRITE_REG(0x63, 0xFF);
    ZXN_WRITE_REG(0x62, 0x40);
}
 */

/* The newest effect replaces the one that plays. Interrupts are off from the
 * reading of the line until the copper runs: the first edge is 27 lines away. */
void *effect_start(void *fx)
{
    uint8_t ints;

    if ((ZXN_READ_REG(0x05) & 0x04) != frame_hz)
        lines_measure();
    copper_from = (uint8_t)(uint16_t)fx == FX_SHOT ? lists[0] : lists[1];
    dac_quiet();
    ints = sp_irq_save();
    copper_line = line_now();
    copper_send();
    sp_irq_restore(ints);
    return 0;
}

/* The player of the tunes, in the format of docs/sound.md, on AY 1.
 *
 * tune_tick runs in the interrupt. It has the data of the tunes in slot 7 for
 * its time and puts the slot back. One state serves all tunes: a start sets
 * only what docs/sound.md names. */
#include "snd/snd.h"

#define TUNES     TUNE_PTR(0xC7D3)
#define TUNE_ROW  7
#define PERIODS   TUNE_PTR(0xC481)
#define ARPEGGIOS TUNE_PTR(0xC541)
#define ENVELOPES TUNE_PTR(0xC58D)

#define WORD(p) (*(const uint16_t *)(p))

#define VIB_ON   0x01
#define VIB_HALF 0x02           /* moves on every second tick */
#define VIB_UP   0x04

#define CLICK_ON  0x01          /* at the start of each row */
#define CLICK_NOW 0x02

typedef struct {
    uint8_t mask;               /* the channel's two bits of R7 */

    /* the list and the pattern */
    const uint8_t *list;        /* the first word */
    const uint8_t *next;        /* the next entry */
    const uint8_t *again;       /* the pattern that plays `repeat` times */
    uint8_t repeat;
    uint8_t transpose;
    const uint8_t *row;         /* the next row */
    uint8_t length, left;       /* steps: of a row, of this row */

    /* the note */
    uint8_t note;
    uint8_t glide;              /* added at each further step */
    uint8_t has_noise;          /* the note is the noise period too */
    uint8_t odd;                /* changes on each tick of the row */
    uint8_t alternates;
    uint8_t click;

    const uint8_t *arp, *arp_at;

    const uint8_t *env, *env_at;
    uint8_t env_on, env_speed, env_left;
    uint8_t volume;

    uint8_t vib, vib_step, vib_depth, vib_at;

    uint8_t slides, slide_wait;
    int8_t slide;
    int16_t slide_sum;
} channel_t;

static channel_t channels[3];
static uint8_t transpose_all;
static uint8_t speed, speed_left;   /* ticks: of a step, of this step */
static uint8_t mixer;               /* R7 as the commands set it */
static uint8_t noise;               /* the noise period of the last note */
static uint8_t ay[11];              /* R0 to R10 of this tick */

/* An arpeggio of no change. As an envelope it is silence. */
static const uint8_t none[2] = { 0x80, 0x80 };

/* Writes ay to R0 to R10 of AY 1. */
static void ay_send(void) __naked __preserves_regs(iyl,iyh)
{
__asm
    ld bc,0xFFFD
    ld a,0xFF
    out (c),a                   ; AY 1, both sides
    ld hl,_ay
    ld de,0x000B                ; d = register, e = count
ay_send_next:
    ld b,0xFF
    out (c),d
    ld a,(hl)
    ld b,0xBF
    out (c),a
    inc hl
    inc d
    dec e
    jr nz,ay_send_next
    ret
__endasm;
}
/* The same in C:
static void ay_send(void)
{
    uint8_t n;

    IO_AY_REG = 0xFF;
    for (n = 0; n != 11; ++n) {
        IO_AY_REG = n;
        IO_AY_DAT = ay[n];
    }
}
 */

void ay_mute(void)
{
    ay[7] = 0x3F;
    ay[8] = ay[9] = ay[10] = 0;
    ay_send();
}

/* Silence, for the tune's state too: a tune can start with a hold. */
void tune_mute(void)
{
    channels[0].volume = channels[1].volume = channels[2].volume = 0;
    ay_mute();
}

/* Once, before the first start. */
void tune_reset(void)
{
    uint8_t n;
    channel_t *c = channels;

    for (n = 0; n != 3; ++n) {
        c->mask = 0x09 << n;
        c->arp = c->arp_at = c->env = c->env_at = none;
        ++c;
    }
    mixer = 0x38;
}

/* The next pattern of the channel's list. */
static const uint8_t *pattern_next(channel_t *c)
{
    const uint8_t *p;
    uint16_t word;

    if (c->repeat && --c->repeat)
        return c->again;
    c->transpose = 0;
    p = c->next;
    for (;;) {
        word = WORD(p);
        p += 2;
        if (word == 0) {
            p = c->list;
        } else if (word == 1) {
            c->transpose = *p++;
        } else {
            if (word == 2) {
                c->repeat = *p++;
                word = WORD(p);
                p += 2;
                c->again = TUNE_PTR(word);
            }
            c->next = p;
            return TUNE_PTR(word);
        }
    }
}

/* One step of a channel. Returns 0 when the tune ends. */
static uint8_t step(channel_t *c)
{
    const uint8_t *p;
    const uint8_t *q;
    uint8_t b;

    if (--c->left) {
        c->note += c->glide;
        return 1;
    }
    c->alternates = c->slides = c->env_on = c->odd = c->glide = 0;
    p = c->row;
    for (;;) {
        b = *p++;
        if (b < 0x80) {
            c->note = b + c->transpose;
            if (c->has_noise)
                noise = c->note;
            c->arp_at = c->arp;
            c->env_at = c->env;
            c->volume = *c->env;
            c->env_left = c->env_speed;
            c->env_on = 1;
            break;
        }
        if (b >= 0xE0) {
            c->length = b - 0xDF;
            continue;
        }
        if (b >= 0xD0) {
            q = ENVELOPES + (uint8_t)((b - 0xD0) << 1);
            q = TUNE_PTR(WORD(q));
            c->env = q;
            c->env_speed = q[-1];
            continue;
        }
        if (b >= 0xC0) {
            q = ARPEGGIOS + (uint8_t)(b - 0xC0);
            q += *q;
            c->arp = c->arp_at = q;
            continue;
        }
        if (b >= 0xB8) {
            speed = b - 0xB7;
            continue;
        }
        if (b == 0x80) {
            c->volume = 0;
            break;
        }
        if (b == 0x8F)
            break;
        switch (b) {
        case 0x81:
            c->vib = 0;
            break;
        case 0x82:
            c->vib = VIB_ON;
            break;
        case 0x83:
            c->vib = VIB_ON | VIB_HALF;
            break;
        case 0x84:
            c->slide = (int8_t)*p++;
            c->slide_wait = *p++;
            c->slide_sum = 0;
            c->slides = 1;
            break;
        case 0x85:
            c->glide = 0xFF;
            break;
        case 0x86:
            c->glide = 1;
            break;
        case 0x87:
            p = pattern_next(c);
            break;
        case 0x88:
            c->vib_step = *p++;
            c->vib_depth = c->vib_at = *p++;
            break;
        case 0x89:
            transpose_all = *p++;
            break;
        case 0x8A:
            mixer = (mixer & ~c->mask) | (c->mask & 0x38);
            c->has_noise = 0;
            break;
        case 0x8B:
            mixer = (mixer & ~c->mask) | (c->mask & 0x07);
            c->has_noise = 1;
            break;
        case 0x8C:
            mixer &= ~c->mask;
            c->has_noise = 1;
            break;
        case 0x8D:
            c->alternates = 1;
            break;
        case 0x8E:
            return 0;
        case 0x90:
            c->click = CLICK_ON;
            break;
        case 0x91:
            c->click = 0;
        }
    }
    c->row = p;
    c->left = c->length;
    if (c->click)
        c->click = CLICK_ON | CLICK_NOW;
    return 1;
}

/* The place of the vibrato moves between 0 and twice the depth. */
static void vibrato_move(channel_t *c)
{
    uint8_t top = c->vib_depth << 1;

    if (c->vib & VIB_UP) {
        c->vib_at += c->vib_step;
        if (c->vib_at >= top) {
            c->vib_at = top;
            c->vib &= ~VIB_UP;
        }
    } else if (c->vib_at < c->vib_step) {
        c->vib_at = 0;
        c->vib |= VIB_UP;
    } else {
        c->vib_at -= c->vib_step;
    }
}

/* One tick of a channel: its volume, its bits of R7 and, when it sets it, R6.
 * Returns the period. */
static uint16_t voice(channel_t *c)
{
    uint8_t b, k, bits;
    uint16_t period;
    int16_t offset;

    if (c->env_on && c->env_left-- == 0) {
        c->env_left = c->env_speed;
        b = c->env_at[1];
        if (b < 0x80) {
            ++c->env_at;
            c->volume = b;
        }
    }

    b = *c->arp_at++;
    if (b & 0x80) {
        c->arp_at = c->arp;
        b &= 0x7F;
    }
    k = (uint8_t)(transpose_all + c->note + b) << 1;
    period = WORD(PERIODS + k);

    if (c->vib) {
        if (!(c->vib & VIB_HALF) || !c->odd)
            vibrato_move(c);
        offset = (int16_t)c->vib_at - c->vib_depth;
        for (; k < 0x60; k += 0x18)
            offset <<= 1;
        period += offset;
    }
    c->odd ^= 1;

    if (c->slides && --c->slide_wait == 0) {
        c->slide_wait = 1;
        c->slide_sum += c->slide;
        period += c->slide_sum;
    }

    bits = mixer;
    if (c->alternates && c->odd) {
        ay[6] = noise ^ 8;
        bits = 0x07;
    }
    bits &= c->mask;
    if (c->click & CLICK_NOW) {
        c->click = CLICK_ON;
        bits &= 0x07;
        ay[6] = 0x41;
    }
    ay[7] |= bits;
    return period;
}

static void data_open(void)
{
    ZXN_WRITE_MMU7(PAGE_TUNES);
}

void *tune_start(void *tune)
{
    uint8_t n, slot = ZXN_READ_MMU7();
    channel_t *c = channels;
    const uint8_t *p;

    data_open();
    p = TUNES;
    for (n = (uint8_t)(uint16_t)tune; n; --n)
        p += TUNE_ROW;
    speed = *p++;
    speed_left = 1;
    transpose_all = 0;
    for (n = 3; n; --n) {
        c->list = TUNE_PTR(WORD(p));
        p += 2;
        c->row = TUNE_PTR(WORD(c->list));
        c->next = c->list + 2;
        c->repeat = c->transpose = 0;
        c->left = 1;
        c->alternates = c->slides = c->env_on = c->odd = c->glide = 0;
        c->vib = c->click = 0;
        ++c;
    }
    ZXN_WRITE_MMU7(slot);
    return 0;
}

void *tune_tick(void)
{
    uint8_t n, slot = ZXN_READ_MMU7();
    uint8_t *r = ay;
    channel_t *c;
    uint16_t period;

    data_open();
    ay[6] = noise;                  /* a new noise note is heard from the next tick on */
    ay[7] = 0;
    if (--speed_left == 0) {
        c = channels;
        for (n = 3; n; --n) {
            if (!step(c)) {
                snd_on = 0;
                tune_mute();
                ZXN_WRITE_MMU7(slot);
                return 0;
            }
            ++c;
        }
        speed_left = speed;
    }
    c = channels;
    for (n = 0; n != 3; ++n) {
        period = voice(c);
        *r++ = (uint8_t)period;
        *r++ = (uint8_t)(period >> 8);
        ay[8 + n] = c->volume;
        ++c;
    }
    ay_send();
    ZXN_WRITE_MMU7(slot);
    return 0;
}

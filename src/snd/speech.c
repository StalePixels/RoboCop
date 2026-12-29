/* The speech: 4-bit samples of the original on the DACs.
 *
 * The CPU does nothing else, with interrupts off. Channel 0 of the CTC keeps
 * the rate, so the time does not depend on what the memory costs the CPU. */
#include "snd/snd.h"
#include "irq/irq.h"

#define CTC_PORT 0x183B
__sfr __banked __at CTC_PORT ctc;

/* The places in the stream, in the order of SAY_. */
static const uint16_t places[5] = {
    0x1C00 + 0x0600, 0x1C00 + 0x1B00, 0x1C00 + 0x2CCA,  /* bank 1 */
    0x5C00 + 0x0D80, 0x5C00 + 0x171E                    /* bank 3 */
};

/* The DAC's level for each volume of an AY: a measured curve, with volume 8,
 * where the speech rests, at DAC_REST. */
static const uint8_t levels[16] = {
    101, 103, 104, 105, 108, 111, 114, 122, 127, 142, 155, 170, 189, 207, 232, 255
};

/* Sixteenths of the 28 MHz clock in a sample, for each video timing of
 * NextReg 0x11: the clock changes with it. The original sends a sample every
 * 455.5 T of 3.5469 MHz. 0 is 256, the most that there is. */
static const uint8_t periods[8] = { 225, 229, 236, 241, 249, 0, 0, 217 };

static uint8_t sample_page;

/* Plays n bytes from `from`, in slot 7, with sample_page there. */
static void samples_send(const uint8_t *from, uint16_t n) __naked __z88dk_callee __preserves_regs(iyl,iyh)
{
    (void)from;
    (void)n;
__asm
    pop de
    pop hl                      ; hl = from
    exx
    pop bc                      ; bc of the other set = bytes left
    exx
    push de
    ld bc,CTC_PORT
    in d,(c)                    ; d = the last count that was read
samples_byte:
    ld a,(hl)
    and a,0x0F
    call samples_one
    ld a,(hl)
    swapnib
    and a,0x0F
    call samples_one
    inc l
    jr nz,samples_same
    inc h
    jr nz,samples_same
    ld a,(_sample_page)         ; the end of slot 7: the next page
    inc a
    ld (_sample_page),a
    nextreg __REG_MMU7,a
    ld h,0xE0
samples_same:
    exx
    dec bc
    ld a,b
    or a,c
    exx
    jr nz,samples_byte
    ld e,DAC_REST
    jr samples_wait

samples_one:
    push hl
    ld hl,_levels
    add hl,a
    ld e,(hl)
    pop hl
samples_wait:                   ; the count goes down, and up at each new period
    in a,(c)
    cp a,d
    ld d,a
    jr c,samples_wait
    jr z,samples_wait
    ld a,e
    nextreg 0x2D,a
    ret
__endasm;
}
/* The same in C:
static void sample_out(uint8_t level)
{
    static uint8_t last;
    uint8_t now;

    for (;;) {
        now = ctc;
        if (now > last)
            break;
        last = now;
    }
    last = now;
    ZXN_WRITE_REG(0x2D, level);
}

static void samples_send(const uint8_t *from, uint16_t n)
{
    do {
        sample_out(levels[*from & 15]);
        sample_out(levels[*from >> 4]);
        if (++from == 0) {
            ZXN_WRITE_MMU7(++sample_page);
            from = (const uint8_t *)0xE000;
        }
    } while (--n);
    sample_out(DAC_REST);
}
 */

void *speech_play(void *sample)
{
    uint16_t place = places[(uint8_t)(uint16_t)sample];
    uint8_t slot = ZXN_READ_MMU7();
    uint8_t ints = sp_irq_save();
    const uint8_t *p = (const uint8_t *)(0xE000 | place);

    dac_quiet();
    ay_mute();
    sample_page = PAGE_STREAM + (uint8_t)(place >> 13);
    ZXN_WRITE_MMU7(sample_page);
    ctc = 0x03;                 /* reset, whatever it waits for */
    ctc = 0x03;
    ctc = 0x07;                 /* a timer of clock / 16; its period follows */
    ctc = periods[ZXN_READ_REG(0x11) & 7];
    samples_send(p + 2, *(const uint16_t *)p);
    ctc = 0x03;
    ZXN_WRITE_MMU7(slot);
    sp_irq_restore(ints);
    return 0;
}

/* The clock, the controls, the random numbers and the shared state. */
#include <stdint.h>
#include <arch/zxn.h>
#include <z80.h>
#include "irq/irq.h"
#include "game.h"

volatile uint8_t frames;
volatile uint8_t steps;

uint8_t keys_table[12] = {
    0xFD, 0x02, 0x7F, 0x01, 0xFB, 0x01, 0xFD, 0x01, 0xBF, 0x04, 0xBF, 0x02
};
uint8_t keys_kempston;
uint16_t rnd_at = 0x8800;

uint8_t scene;
uint8_t lives;
uint8_t score[5];
uint8_t ammo[4];
uint8_t energy;
uint8_t damage_double;
uint8_t clock_min, clock_sec, clock_part;
uint8_t panel_dirty;

static uint8_t sixth;

/* The frame interrupt. */
void game_interrupt(void)
{
    ++frames;
    if ((ZXN_READ_REG(REG_PERIPHERAL_1) & 0x04) && ++sixth == 6) {
        sixth = 0;                  /* 60 Hz: every sixth frame has no step */
        return;
    }
    ++steps;
    snd_interrupt();
}

void step_wait(void)
{
    uint8_t now = steps;

    while (steps == now)
        ;
}

void steps_wait(uint16_t n)
{
    while (n--)
        step_wait();
}

uint8_t keys_read(void)
{
    uint8_t n, bits = 0;
    const uint8_t *k = keys_table;

    for (n = 6; n; --n) {
        bits <<= 1;
        if (!(z80_inp(((uint16_t)k[0] << 8) | 0xFE) & k[1]))
            bits |= 1;
        k += 2;
    }
    if (keys_kempston)
        bits = (bits & KEY_HOLD) | (z80_inp(0x1F) & 0x1F);
    return bits;
}

uint8_t rnd(void)
{
    ++rnd_at;
    return *orig_at(rnd_at);
}

void rnd_wait_key(void)
{
    uint16_t at = rnd_at;

    do
        ++at;
    while (~z80_inp(0x00FE) & 0x1F);
    do
        ++at;
    while (!(~z80_inp(0x00FE) & 0x1F));
    rnd_at = 0x8800 | (at & 0x0FFF);
}

void score_add(uint8_t hundreds, uint8_t tens)
{
    uint8_t n;

    score[3] += tens;
    score[2] += hundreds;
    for (n = 3; n; --n)
        while (score[n] > 9) {
            score[n] -= 10;
            if (++score[n - 1] == 2 && n == 1) {
                ++lives;
                panel_dirty |= PANEL_LIVES;
            }
        }
    if (score[0] > 9)
        score[0] -= 10;
    panel_dirty |= PANEL_SCORE;
}

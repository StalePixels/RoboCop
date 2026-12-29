/* Start-up, then the game. */
#include <stdint.h>
#include <arch/zxn.h>
#include <intrinsic.h>
#include <string.h>

#include "mem/mem.h"
#include "irq/irq.h"
#include "spooge.h"
#include "game/game.h"

void game_interrupt(void);

static uint8_t vectors[64];                 /* 32 bytes of it, on a boundary of 32 */

#define FRONT(fn) ((uint8_t)(uint16_t)sp_far16(fn, SP_BANK16(BANK_FRONT)))
#define PLAY(fn)  ((uint8_t)(uint16_t)sp_far16(fn, SP_BANK16(BANK_PLAY)))

/* The points of a finished scene: 500 for each scene up to it. */
static void score_scene(void)
{
    uint8_t n = scene + 1;

    while (n--)
        score_add(5, 0);
}

static void game_run(void)
{
    uint8_t end;

    lives = 3;
    scene = 0;
    damage_double = 0;
    FRONT(front_start);
    set_load(scene / 3);
    for (;;) {
        end = scene == 3 ? FRONT(photofit_scene) : PLAY(play_scene);
        if (end == END_WON) {
            if (scene == 3)
                snd_say(SAY_ROBOCOP);   /* play_scene says it before its wipe */
            score_scene();
            if (scene == 3)
                FRONT(front_wipe);
            snd_stop();
            if (++scene == 9) {
                FRONT(front_ending);
                scene = 0;
                damage_double = 1;
            }
        } else {
            snd_stop();
            if (!--lives)
                return;
        }
        set_load(scene / 3);
    }
}

int main(void)
{
    intrinsic_di();
    ZXN_NEXTREG(REG_TURBO_MODE, 0x03);      /* 28 MHz */
    sp_far8(boot_run, SPO_PAGE_BOOT);
    if (stream_load() != SPO_OK)
        for (;;)
            ;
    set_load(SET_A);
    snd_init();
    FRONT(front_init);
    sp_irq_im2_on((void *)(((uint16_t)vectors + 31) & 0xFFE0), game_interrupt);
    for (;;) {
        set_load(SET_A);
        FRONT(front_title);
        game_run();
    }
}

/* The calls of the sound, in main memory. The work is in PAGE_SND.
 *
 * snd_on is 0 while the main program changes the state of the tune or the AY,
 * so the interrupt leaves both alone and no call has to stop interrupts for
 * them. */
#include "snd/snd.h"

volatile uint8_t snd_on;

void snd_init(void)
{
    sp_far8(snd_setup, PAGE_SND);
}

void snd_tune(uint8_t tune)
{
    snd_on = 0;
    sp_far8_ptr(tune_start, (void *)(uint16_t)tune, PAGE_SND);
    snd_on = 1;
}

void snd_stop(void)
{
    snd_on = 0;
    sp_far8(snd_quiet, PAGE_SND);
}

uint8_t snd_playing(void)
{
    return snd_on;
}

void snd_say(uint8_t sample)
{
    sp_far8_ptr(speech_play, (void *)(uint16_t)sample, PAGE_SND);
}

void snd_effect(uint8_t fx)
{
    sp_far8_ptr(effect_start, (void *)(uint16_t)fx, PAGE_SND);
}

void snd_interrupt(void)
{
    if (snd_on)
        sp_far8(tune_tick, PAGE_SND);
}

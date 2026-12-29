/* What the files of the sound share. Only src/snd includes this. */
#ifndef SND_H
#define SND_H

#include <stdint.h>
#include <arch/zxn.h>
#include "mem/mem.h"
#include "game/game.h"

/* Bank 3 of the original in the stream. All the data of the tunes is in one
 * page of it, which the player reads at 0xE000. TUNE_PTR makes a pointer of an
 * address in that data. */
#define PAGE_TUNES (PAGE_STREAM + 3)
#define TUNE_PTR(address) ((const uint8_t *)((uint16_t)(address) + 0x1C00))

#define DAC_REST 0x80           /* the level of silence, in the middle */

/* In main memory: 1 while a tune plays. Only then does the interrupt touch
 * the AY. */
extern volatile uint8_t snd_on;

/* In PAGE_SND, for sp_far8 and sp_far8_ptr. A number comes as the pointer. */
void *snd_setup(void);
void *snd_quiet(void);          /* AY, DAC and copper silent. With snd_on at 0 */
void *tune_start(void *tune);   /* with snd_on at 0 */
void *tune_tick(void);
void *speech_play(void *sample);
void *effect_start(void *fx);

/* Between the files of PAGE_SND. */
void tune_reset(void);
void effect_make(void);
void ay_mute(void);             /* the music's AY is silent until the next tick */
void tune_mute(void);           /* ay_mute, and the tune's volumes are 0 */
void dac_quiet(void);           /* stops the copper, and the DACs rest */

#endif

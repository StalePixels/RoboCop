/* What all parts of the game share: the page plan, the original's data, the
 * clock, the controls and the state that goes from part to part.
 * docs/engine.md explains it. */
#ifndef GAME_H
#define GAME_H

#include <stdint.h>
#include <arch/zxn.h>
#include "mem/mem.h"
#include "spooge.h"

/* --- pages and banks -------------------------------------------------------*/

#define BANK_PLAY    16         /* pages 32, 33: the rules of the action scenes */
#define BANK_SCENERY 17         /* pages 34, 35: scroll, sprites, their pictures */
#define BANK_FRONT   18         /* pages 36, 37: panel, texts, menu, photo-fit */
#define PAGE_SND     38         /* page 38: the sound */

#define PAGE_STREAM  48         /* 48 to 61: tracks 3 to 23 of the disk */
#define PAGE_IMAGE   62         /* 62 to 67: the original's memory, 0x4000 on */
#define PAGE_TILES   68         /* 68 to 70: the tiles of the set */
#define PAGE_FACES   71         /* 71: free for the photo-fit */
#define PAGE_PEOPLE  72         /* 72 to 79: the tiles of the sprites */
                                /* 80 to 85: Layer 2 before a wipe */
#define PAGE_ART     86         /* 86 to 92: the colours of the set */

/* --- the original's data ---------------------------------------------------
 *
 * The program keeps the disk's data in RAM as the original has it. An address
 * of the original is good in every pointer of its data. Nothing writes here
 * but set_load.
 *
 * Slots 0, 1 and 2 of the MMU are windows for data. orig_at and stream_at use
 * slots 1 and 2, so 8K and more can be read from the pointer on. Slot 0 is for
 * the caller. windows_close puts the ROM and the system variables back; call
 * it before any function of disk.h. An interrupt handler keeps away from
 * these slots. */
#define SET_A 0
#define SET_B 1
#define SET_C 2

uint8_t stream_load(void);                  /* once, after boot_run. SPO_OK or SPO_READ */
void set_load(uint8_t set);                 /* SET_*; does nothing when it is there */
const uint8_t *orig_at(uint16_t address);   /* 0x5B00 to 0xFFFF */
const uint8_t *stream_at(uint32_t place);   /* a place in the stream, as in docs/map.md */
void windows_close(void);

/* --- the colours of a set --------------------------------------------------
 *
 * tools/art/art.py has the order. The tiles and the sprites are the difference
 * from the original's pictures. art_load reads those of a set from the NEX to
 * PAGE_ART, and does nothing when they are there. No tune may play. */
#define ART_L2_PALETTE  0           /* three, one for each scene of the set */
#define ART_SPR_PALETTE 1536
#define ART_GROUPS      2048        /* one byte for each picture */
#define ART_TILES       2200        /* 82 of 256 bytes */
#define ART_SPRITES     23192       /* of 128 bytes each */
uint8_t art_load(uint8_t set);              /* SPO_OK or SPO_PROGRAM */

/* --- time ------------------------------------------------------------------
 *
 * The interrupt counts frames, and steps of 1/50 s: at 60 Hz five steps in six
 * frames. Everything of the original counts in steps. */
extern volatile uint8_t frames;
extern volatile uint8_t steps;

void step_wait(void);                       /* until the next step */
void steps_wait(uint16_t n);

/* --- controls --------------------------------------------------------------
 *
 * The bits are those of the original. keys_table has the six keys in the
 * order hold, fire, up, down, left, right: high byte of the port, bit mask. */
#define KEY_RIGHT 0x01
#define KEY_LEFT  0x02
#define KEY_DOWN  0x04
#define KEY_UP    0x08
#define KEY_FIRE  0x10
#define KEY_HOLD  0x20

extern uint8_t keys_table[12];
extern uint8_t keys_kempston;               /* 1: the joystick, and hold from the keyboard */

uint8_t keys_read(void);

/* --- random numbers --------------------------------------------------------
 *
 * The original reads its own code as random numbers. rnd_at is its pointer. */
extern uint16_t rnd_at;
uint8_t rnd(void);
void rnd_wait_key(void);                    /* all keys up, then any key down */

/* --- the state from scene to scene -----------------------------------------*/

extern uint8_t scene;                       /* 0 to 8 */
extern uint8_t lives;
extern uint8_t score[5];                    /* digits 0 to 9, the first is the highest */
/* Adds to the hundreds and the tens. A life at each 20000. */
void score_add(uint8_t hundreds, uint8_t tens);
extern uint8_t ammo[4];                     /* weapons 1 to 4, 0 to 99 */
extern uint8_t energy;                      /* units left, 36 is full */
extern uint8_t damage_double;               /* 1 after the ending */
extern uint8_t clock_min, clock_sec;
extern uint8_t clock_part;                  /* interrupts to the next second */

/* Tells the panel what changed. The rules set bits, panel_update clears them. */
#define PANEL_SCORE  0x01
#define PANEL_CLOCK  0x02
#define PANEL_ENERGY 0x04
#define PANEL_AMMO   0x08
#define PANEL_LIVES  0x10
#define PANEL_TIMEUP 0x20
extern uint8_t panel_dirty;

/* What a scene returns. */
#define END_WON      1
#define END_LOST     2

/* --- the parts: call each with sp_far16 and its bank, or sp_far8 -----------*/

void *play_scene(void);                     /* BANK_PLAY: every scene but 3. END_* */

void *front_init(void);                     /* BANK_FRONT: tilemap, font, palettes */
void *front_title(void);                    /* menu and high scores, to a choice */
void *front_start(void);                    /* the start-up lines and the directives */
void *front_ending(void);
void *panel_new(void);                      /* the frame and the panel, all of it */
void *panel_update(void);                   /* what panel_dirty says */
void *photofit_scene(void);                 /* scene 3. END_* */
void *front_wipe(void);                     /* the end of scene 3, after its points */

/* The sound. Sound code is in PAGE_SND; these are in main memory and can be
 * called from anywhere. */
#define TUNE_PLAY     0
#define TUNE_TITLE    1
#define TUNE_PHOTOFIT 2
#define SAY_DIRECTIVE1 0
#define SAY_DIRECTIVE2 1
#define SAY_DIRECTIVE3 2
#define SAY_ROBOCOP    3
#define SAY_DEATH      4
#define FX_SHOT 1
#define FX_HIT  2

void snd_init(void);                        /* once, after stream_load */
void snd_tune(uint8_t tune);
void snd_stop(void);
uint8_t snd_playing(void);                  /* 1 while a tune plays */
void snd_say(uint8_t sample);               /* returns when it is over */
void snd_effect(uint8_t fx);
void snd_interrupt(void);                   /* from the interrupt, once for each step */

#endif

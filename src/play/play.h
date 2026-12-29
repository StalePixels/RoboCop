/* The rules of the action and hostage scenes. docs/map.md has them in words.
 * The rules change this state once in a pass and never touch the screen. */
#ifndef PLAY_RULES_H
#define PLAY_RULES_H

#include <stdint.h>
#include "game/game.h"
#include "scenery/scenery.h"

#define LEFT 0x80               /* in a pose, in legs and in a person's pictures */

/* RoboCop */
enum { ST_FREE, ST_NONE, ST_STAIRS_R, ST_STAIRS_L, ST_LIFT, ST_PUNCH, ST_HIT,
       ST_DYING, ST_HOME, ST_LEAVE };

typedef struct {
    uint8_t state;
    uint8_t moving;             /* ST_STAIRS_*, ST_LIFT or ST_FREE: what the keys do */
    uint8_t body, legs;         /* 9CC3, 9CC4 of the map */
    uint8_t y, hand;
    uint8_t weapon;             /* 0 to 4, 5 in the hostage scenes */
    uint8_t wait, held, burst;  /* fire */
    uint8_t count;              /* passes left in a punch, a hit, a death */
    int8_t dx, dy;              /* the scroll of this pass */
    uint8_t no_right, no_left;
    uint8_t rise;               /* 1: stairs and lifts change y. 0: they scroll */
    uint8_t lift;               /* passes up, less passes down */
} robocop_t;

extern robocop_t robo;

/* People */
enum { P_WALK_R, P_WALK_L, P_SHOOT, P_REST, P_WINDOW, P_RUN_R, P_JUMP_R, P_RUN_L,
       P_JUMP_L, P_SAW_R, P_SAW_L, P_SAW_CUT, P_BIKE_L, P_BIKE_R, P_ED209,
       P_ARREST, P_FALL, P_VANISH, P_TAKER, P_HOSTAGE,
       P_BLAST, P_GUNNER, P_BEAM, P_DROP, P_GONE };

typedef struct {
    uint8_t legs, body;         /* 0xFF in body: no person */
    uint8_t x, y;
    uint8_t top;
    uint8_t hits;
    uint8_t act;
    uint8_t count, time, type;
    uint8_t keep_legs, keep_body;   /* during the flash of a hit */
    uint8_t was_x, was_y;       /* before the pass */
    uint8_t fresh;              /* 1: no place before the pass */
} person_t;

#define PEOPLE 5
extern person_t people[PEOPLE];

/* Bullets. dir 0xFF: none. */
typedef struct { uint8_t dir, x, y; } bullet_t;
#define SHOTS 6
#define THEIRS 12
extern bullet_t shots[SHOTS];
extern bullet_t theirs[THEIRS];
#define SHOT_NONE  0xFF
#define SHOT_PUNCH 0xFE
#define SHOT_BEAM  0xFD
#define SHOT_BURST 0x40
#define SHOT_NEW   0x80         /* fired in this pass, still at the gun */

extern uint8_t pass_no;            /* counts passes */
/* The text over scene 5: an address of the original, or 0. */
#define TEXT_ARREST    0x726B
#define TEXT_DIRECTIVE 0x7279
extern uint16_t arrest_text;

extern uint8_t play_end;        /* END_*, or 0 */
extern uint8_t near_end;        /* 1: mark 0x0F was in view */
extern int8_t near_sum;         /* the scroll since then */
extern uint8_t home_right;      /* the way back to the door */
extern uint8_t map_fill;        /* the tile where an item was */
extern uint8_t lift_cage;       /* 1: the cage is at lift_x */
extern int16_t lift_x;          /* pixel of the map */
extern uint16_t map_start;       /* the original's address of cell 0 */
extern uint16_t people_next;    /* the original's address of the next group */

uint8_t orig_byte(uint16_t address);
uint16_t cell_under(void);      /* the place of `under` in map_cells */

void weapon_pick(void);
void ammo_add(uint8_t n, uint8_t count);
void robo_stun(uint8_t units);
void robo_hit(uint8_t units);
void robo_keys(uint8_t keys);
void robo_fire(uint8_t keys);
void shots_move(void);
/* The beam of the man with the big gun: a column of 8 pixels, as docs/map.md
 * counts them, and his y. 0xFF: none. */
extern uint8_t beam_col, beam_y;
uint8_t coin(void);
void tile_put(uint16_t at, uint8_t tile, uint8_t n);
void people_group(void);
void people_move(void);
void theirs_move(void);
void hostage_fire(void);
void hostage_sight(uint8_t keys);
void hostage_move(person_t *p);
void bullets_clear(void);

#endif

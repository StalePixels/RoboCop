/* The picture of a scene: the background in Layer 2 and the people and shots
 * in sprites. The state is in main memory; the functions are in BANK_SCENERY.
 *
 * Places are pixels of the play area, which has 216 x 128. The background's
 * places are pixels of the map, tile (0, 0) at (0, 0). */
#ifndef SCENERY_H
#define SCENERY_H

#include <stdint.h>

#define PLAY_W 216
#define PLAY_H 128

/* --- the map of the scene, a copy that the rules change --------------------*/
#define MAP_CELLS 1312
extern uint8_t map_cells[MAP_CELLS];
extern uint8_t map_w, map_h;
extern uint8_t map_blank;               /* the tile for every cell below 0x10 */
extern int16_t view_x, view_y;          /* the map's pixel at the top left */

/* --- what stands in front --------------------------------------------------
 *
 * The first thing is on top. A picture has a number:
 *   PIC_BODY + n    record n of 0x9CCE      PIC_LEGS + n  record n of 0x9CF2
 *   PIC_SHOT + n    0 to 3 flight (level, down to the left, upright, down to
 *                   the right), 4 burst, 5 beam
 *   PIC_PEOPLE + n  record n of 0xAF00
 * x and y are the point that the record's offsets count from. Shots have no
 * offsets: x and y are their top left. */
#define PIC_BODY   0
#define PIC_LEGS   9
#define PIC_SHOT   35
#define PIC_PEOPLE 41
#define PICS       (PIC_PEOPLE + 104)

#define THING_FLIP 0x08                 /* the mirror bit of a sprite */

typedef struct {
    uint8_t pic;
    uint8_t flags;
    int16_t x, y;
} thing_t;

#define THINGS 32
extern thing_t things[THINGS];
extern uint8_t thing_count;

/* The cross-hair, in pixels of the play area. sight_on 0: none. */
extern uint8_t sight_on;
extern uint8_t sight_x, sight_y;

/* A cell of the map that has changed and must be drawn again. 0xFFFF: none. */
extern uint16_t map_changed[4];

/* --- the calls: sp_far16(fn, SP_BANK16(BANK_SCENERY)) ----------------------*/
extern uint16_t burst_table;            /* the original's words for PIC_SHOT + 4 */

void *scenery_set(void);                /* after set_load and art_load: tiles and pictures */
void *scenery_open(void);               /* a new scene: draws all, with the wipe */
void *scenery_frame(void);              /* the next picture, at the next frame */
void *scenery_red(void);                /* the picture in shades of red, to the next open */
void *scenery_close(void);              /* the wipe to black; no sprites after it */

#endif

/* Inside the scenery bank. */
#ifndef SCENERY_INSIDE_H
#define SCENERY_INSIDE_H

#include <stdint.h>
#include "scenery/scenery.h"

#define PAGE_L2   18
#define PAGE_BACK 80            /* 80 to 85: Layer 2 before a wipe */

#define INK   0                 /* a plain tile, before its colours */
#define PAPER 1
#define SPR_INK   1             /* a plain picture; 0 is transparent */
#define SPR_PAPER 2
#define L2_SPRITES 128          /* from here Layer 2 has the sprites' colours */

/* A picture: its record, and its cells of 16 x 16 pixels. */
typedef struct {
    int8_t xo;                  /* pixels */
    uint8_t yo;
    uint8_t w, h;
    uint8_t first;              /* in picture_cells[] */
    uint8_t n;
} picture_t;

typedef struct {
    uint8_t dx, dy;
    uint8_t tile;               /* 128 bytes each, from PAGE_PEOPLE on */
} cell_t;

extern picture_t pictures[PICS];
extern cell_t picture_cells[256];

void tiles_make(void);
uint8_t pictures_make(void);    /* returns how many tiles they have */

extern uint8_t picture_group[PICS];
void colours_paint(uint8_t sprite_tiles);
void colours_put(uint8_t red);

extern uint8_t l2_page;         /* where tiles go: PAGE_L2 or PAGE_BACK */
void view_draw(void);           /* every tile in view */
void view_follow(void);         /* the tiles that came into view, and map_changed */
void view_scroll(void);         /* the scroll registers */

void sprites_clear(void);
void sprites_plan(void);        /* things[] to attributes, and what to upload */
void sprites_send(void);        /* while the beam is below the play area */
void sprites_paint(void);       /* things[] as pixels into l2_page */

#endif

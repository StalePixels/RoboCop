/* Inside the front bank: the tilemap, its tiles and its palettes. */
#ifndef FRONT_H
#define FRONT_H

#include <stdint.h>
#include "game/game.h"

/* --- own data --------------------------------------------------------------
 *
 * Entries of the data in the NEX, after the three sets. tools/art/front.py and
 * tools/art/faces.py describe them. */
#define ART_FRONT    3          /* palettes, cells and tiles */
#define ART_FACES    4          /* three pages */
#define ART_BACKDROP 5          /* rows 128 to 191 of Layer 2 */

uint8_t art_entry(uint8_t n, uint8_t page);     /* game/art.c. SPO_OK or SPO_PROGRAM */

#define PAGE_FACE_ART 93        /* 93 to 95: two men in a page */

/* --- tiles -----------------------------------------------------------------
 *
 * 4 bits a pixel, at 0x6C00. The first ones are the characters of the
 * original's font, by code less CODE_FIRST. */
#define CODE_FIRST   0x2E
#define CODE_LAST    0x5A
#define CODE_CURSOR  0x3D
#define CODE_ENTER   0x3F       /* the sign of ENTER and the shift keys */
#define CODE_SPACE   0x40
#define CODE_BOX     0x6C       /* before each file in the list of the photo-fit */

#define TILE(code)   ((uint8_t)((code) - CODE_FIRST))
#define TILE_CLEAR   (CODE_LAST - CODE_FIRST + 1)       /* shows what is under the tilemap */
#define TILE_BAR     (TILE_CLEAR + 1)   /* the energy bar with 0 to 4 units: upper, lower */
#define TILE_WIPE    (TILE_BAR + 10)    /* 1 to 8 rows black, even rows first */
#define TILE_LOGO    (TILE_WIPE + 8)    /* two for each column */
#define TILE_LAMP    (TILE_LOGO + 20)   /* 2 x 2 cells */
#define TILE_BOX     (TILE_LAMP + 4)
/* Then those of the panel and the frame. 160 tiles at most. */

/* --- palettes of 16 colours ------------------------------------------------
 *
 * Entry 15 is transparent in all of them. A character of the font has a pair of
 * entries for each row, paper and then ink; rows 0 and 2 have the same pair. So
 * one palette colours all letters by rows. */
#define PAL_STEEL    0          /* plate and frame. Entry 0 is black */
#define PAL_DARK     1          /* all black */
#define PAL_TEXT     2          /* the screens outside play */
#define PAL_LABEL    3          /* words in the panel */
#define PAL_PLAY     4          /* over a picture: a screen in the photo-fit, amber in the scenes */
#define PAL_FLASH    5          /* PAL_STEEL in red */
#define PAL_NUMBER   6          /* numbers in the panel */
#define PAL_LAMP     9
#define PAL_BAR      10         /* and 11, 12: a third of the bar each */
#define PAL_LOGO     13         /* upper cells, and 14 lower cells */
#define PAL_OVER     15         /* in the data: the colours of PAL_PLAY for the scenes */
#define CLEAR        15

extern uint8_t text_pal;        /* PAL_* of the characters */

/* The place of the next character, in the cells of the original's screen. */
extern uint8_t at_x, at_y;

void put(uint8_t code);                 /* moves on, and to the next row after column 31 */
void at_screen(uint16_t address);       /* an address of the original's screen */
void cells_fill(uint8_t x, uint8_t y, uint8_t w, uint8_t h, uint8_t tile, uint8_t pal);
void cls(void);                         /* all of the 40x32 cells black */
void frame_draw(void);                  /* the panel and the frame around the play area */
void play_colours(uint8_t screen);      /* PAL_PLAY: 1 for the photo-fit, 0 for a scene */

/* A record is a screen address, the characters and a 0. These print n of them
 * and return the address of the next. */
uint16_t print(uint16_t address, uint8_t n);
/* Typed: the cursor follows, and stays at the end. pause gets the steps after
 * each character. */
uint16_t type_text(uint16_t address, uint8_t wait, void (*pause)(uint16_t));

/* n colours of 2 bytes to a hardware palette, an RPC_SELECT_* value. */
void colours_set(uint8_t palette, uint8_t first, const uint8_t *from, uint8_t n);

/* Layer 2 at its first place, with its first palette and the clip window. */
void l2_window(uint8_t x1, uint8_t x2, uint8_t y1, uint8_t y2);
void l2_fill(uint8_t colour);           /* 256x192, through slot 0 */
void l2_black(void);

void faces_load(void);                  /* once, at the start */

#endif

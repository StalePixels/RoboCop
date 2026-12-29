/* Texts over the play area. In main memory: any bank can call these. */
#ifndef FRONT_TEXT_H
#define FRONT_TEXT_H

#include <stdint.h>

/* Prints the characters of the record at an address of the original, in the
 * colours of the scene's play area, from the cell (x, y) of the original's
 * screen on. The record's own screen address is not used. The cells hide the
 * sprites and Layer 2. Changes slots 1 and 2. */
void text_show(uint16_t address, uint8_t x, uint8_t y);

/* Shows again what is under the text of that record. Changes slots 1 and 2. */
void text_clear(uint16_t address, uint8_t x, uint8_t y);

/* What the two functions give to the front bank. */
typedef struct {
    uint16_t address;
    uint8_t x, y;
} text_at_t;

extern text_at_t text_at;

void *text_show_far(void);
void *text_clear_far(void);

#endif

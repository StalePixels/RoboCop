/* The way from any bank to the texts of the front bank. In main memory. */
#include "game/game.h"
#include "front/text.h"

text_at_t text_at;

void text_show(uint16_t address, uint8_t x, uint8_t y)
{
    text_at.address = address;
    text_at.x = x;
    text_at.y = y;
    sp_far16(text_show_far, SP_BANK16(BANK_FRONT));
}

void text_clear(uint16_t address, uint8_t x, uint8_t y)
{
    text_at.address = address;
    text_at.x = x;
    text_at.y = y;
    sp_far16(text_clear_far, SP_BANK16(BANK_FRONT));
}

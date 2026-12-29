/* The state that the rules and the scenery share, in main memory. */
#include "scenery/scenery.h"

uint8_t map_cells[MAP_CELLS];
uint8_t map_w, map_h, map_blank;
int16_t view_x, view_y;
thing_t things[THINGS];
uint8_t thing_count;
uint8_t sight_on, sight_x, sight_y;
uint16_t map_changed[4];
uint16_t burst_table;

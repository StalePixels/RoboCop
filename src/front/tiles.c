/* The tilemap: tiles, palettes, characters and texts. */
#include <string.h>
#include <arch/zxn.h>
#include "front/front.h"
#include "front/text.h"

#define MAP     ((uint8_t *)0x6000)
#define DEFS    ((uint8_t *)0x6C00)
#define COLS    40
#define ROWS    32
#define SIDE    4               /* cells around the original's screen */

/* Addresses of the original. */
#define GLYPHS        0x5B00
#define LOGO          0xADAF    /* columns of two cells */

/* The entry ART_FRONT, in slot 0. */
#define DATA        ((const uint8_t *)0)
#define DATA_CELLS  (DATA + 512)
#define DATA_TILES  (DATA_CELLS + CELL_BYTES)   /* how many, then a source and 32 bytes each */
#define CELL_BYTES  576         /* panel 7 x 32, top border 32, left and right border 16 each */
#define SOURCE_LOGO 0xA0        /* this and the number of a cell; less is a character */

uint8_t text_pal;
uint8_t at_x, at_y;

static uint8_t frame_cells[CELL_BYTES];
static uint8_t play_pals[64];           /* PAL_PLAY for the photo-fit, then for the scenes */

/* --- colours ---------------------------------------------------------------*/

void colours_set(uint8_t palette, uint8_t first, const uint8_t *from, uint8_t n)
{
    uint8_t control = ZXN_READ_REG(REG_PALETTE_CONTROL);

    ZXN_NEXTREGA(REG_PALETTE_CONTROL, (control & 0x0F) | palette);
    ZXN_NEXTREGA(REG_PALETTE_INDEX, first);
    for (; n; --n) {
        ZXN_NEXTREGA(REG_PALETTE_VALUE_16, *from++);
        ZXN_NEXTREGA(REG_PALETTE_VALUE_16, *from++);
    }
    ZXN_NEXTREGA(REG_PALETTE_CONTROL, control);
}

void play_colours(uint8_t screen)
{
    const uint8_t *from = play_pals;

    if (!screen)
        from += 32;
    colours_set(RPC_SELECT_TILEMAP_PALETTE_0, PAL_PLAY << 4, from, 16);
}

/* --- tiles -----------------------------------------------------------------*/

/* The tiles: the painted ones are in the data XOR their source, a character of
 * the original or a cell of its logo. A set bit of the source is the number 1. */
static void tiles_make(void)
{
    const uint8_t *from = DATA_TILES, *rows;
    uint8_t *to = DEFS;
    uint8_t n = *from++, y, x, bits, source, two;

    for (; n; --n) {
        source = *from++;
        if (source >= SOURCE_LOGO)
            rows = orig_at(LOGO) + (uint16_t)(source - SOURCE_LOGO) * 8;
        else
            rows = orig_at(GLYPHS) + (uint16_t)(source - CODE_FIRST) * 8;
        for (y = 8; y; --y) {
            bits = *rows++;
            for (x = 4; x; --x) {
                two = 0;
                if (bits & 0x80)
                    two = 0x10;
                if (bits & 0x40)
                    two |= 0x01;
                *to++ = two ^ *from++;
                bits <<= 2;
            }
        }
    }
}

/* --- cells -----------------------------------------------------------------*/

static uint8_t *cell(uint8_t x, uint8_t y)
{
    return MAP + ((uint16_t)(uint8_t)(y + SIDE) * COLS + (uint8_t)(x + SIDE)) * 2;
}

void cells_fill(uint8_t x, uint8_t y, uint8_t w, uint8_t h, uint8_t tile, uint8_t pal)
{
    uint8_t *to;
    uint8_t n;

    pal <<= 4;
    while (h--) {
        to = cell(x, y++);
        for (n = w; n; --n) {
            *to++ = tile;
            *to++ = pal;
        }
    }
}

static void map_fill(uint8_t tile, uint8_t pal)
{
    cells_fill((uint8_t)-SIDE, (uint8_t)-SIDE, COLS, ROWS, tile, pal);
}

void cls(void)
{
    text_pal = PAL_TEXT;
    map_fill(TILE(CODE_SPACE), PAL_TEXT);
}

void put(uint8_t code)
{
    uint8_t *to = cell(at_x, at_y);

    if (code == CODE_BOX) {
        *to++ = TILE_BOX;
        *to = PAL_STEEL << 4;
    } else {
        *to++ = TILE(code);
        *to = text_pal << 4;
    }
    if (++at_x == 32) {
        at_x = 0;
        ++at_y;
    }
}

void at_screen(uint16_t address)
{
    uint8_t low = (uint8_t)address;

    at_x = low & 31;
    at_y = ((uint8_t)(address >> 8) & 0x18) | (low >> 5);
}

/* The last three cells of the panel stay black, as in the original. */
void frame_draw(void)
{
    const uint8_t *from = frame_cells;
    uint8_t y;

    for (y = 17; y != 24; ++y) {
        memcpy(cell(0, y), from, 64);
        from += 64;
    }
    memcpy(cell(0, 0), from, 64);
    from += 64;
    for (y = 1; y != 17; ++y) {
        memcpy(cell(0, y), from, 2);
        memcpy(cell(28, y), from + 32, 2);
        from += 2;
    }
    cells_fill(29, 1, 3, 16, TILE(CODE_SPACE), PAL_TEXT);
}

/* --- texts -----------------------------------------------------------------*/

/* Sets the place of a record and returns its first character. */
static const uint8_t *record(uint16_t address)
{
    const uint8_t *p = orig_at(address);

    at_screen(p[0] | ((uint16_t)p[1] << 8));
    return p + 2;
}

uint16_t print(uint16_t address, uint8_t n)
{
    const uint8_t *p;
    uint16_t length;

    while (n--) {
        length = 3;
        for (p = record(address); *p; ++p) {
            put(*p);
            ++length;
        }
        address += length;
    }
    return address;
}

uint16_t type_text(uint16_t address, uint8_t wait, void (*pause)(uint16_t))
{
    const uint8_t *p = record(address);

    address += 3;
    for (; *p; ++p) {
        put(*p);
        put(CODE_CURSOR);
        --at_x;
        ++address;
        pause(wait);
    }
    return address;
}

void *text_show_far(void)
{
    const uint8_t *p = orig_at(text_at.address) + 2;

    text_pal = PAL_PLAY;
    at_x = text_at.x;
    at_y = text_at.y;
    while (*p)
        put(*p++);
    return 0;
}

void *text_clear_far(void)
{
    uint8_t n = strlen((const char *)orig_at(text_at.address) + 2);

    cells_fill(text_at.x, text_at.y, n, 1, TILE_CLEAR, 0);
    return 0;
}

/* --- Layer 2 ---------------------------------------------------------------*/

void l2_fill(uint8_t colour)
{
    uint8_t page;

    for (page = SPO_PAGE_L2; page != SPO_PAGE_L2 + 6; ++page) {
        ZXN_WRITE_MMU0(page);
        memset((void *)0, colour, 0x2000);
    }
}

void l2_black(void)
{
    static const uint8_t black[2] = { 0, 0 };

    l2_fill(0);
    colours_set(RPC_SELECT_LAYER_2_PALETTE_0, 0, black, 1);
}

void l2_window(uint8_t x1, uint8_t x2, uint8_t y1, uint8_t y2)
{
    ZXN_WRITE_REG(REG_PALETTE_CONTROL, ZXN_READ_REG(REG_PALETTE_CONTROL) & 0xFB);
    ZXN_NEXTREG(REG_LAYER_2_CONTROL, 0);
    ZXN_NEXTREG(REG_LAYER_2_OFFSET_X, 0);
    ZXN_WRITE_REG(0x71, 0);                 /* the high bit of the same */
    ZXN_NEXTREG(REG_LAYER_2_OFFSET_Y, 0);
    ZXN_NEXTREGA(REG_CLIP_WINDOW_CONTROL, 0x01);
    ZXN_NEXTREGA(REG_CLIP_WINDOW_LAYER_2, x1);
    ZXN_NEXTREGA(REG_CLIP_WINDOW_LAYER_2, x2);
    ZXN_NEXTREGA(REG_CLIP_WINDOW_LAYER_2, y1);
    ZXN_NEXTREGA(REG_CLIP_WINDOW_LAYER_2, y2);
}

/* --- start -----------------------------------------------------------------*/

/* The work page of the photo-fit has the data while this runs. When the data
 * cannot be read there is no panel and no text: the program file is damaged. */
static void data_use(void)
{
    if (art_entry(ART_FRONT, PAGE_FACES) != SPO_OK)
        for (;;)
            ;
    ZXN_WRITE_MMU0(PAGE_FACES);
    colours_set(RPC_SELECT_TILEMAP_PALETTE_0, 0, DATA, 240);
    memcpy(play_pals, DATA + PAL_PLAY * 32, 32);
    memcpy(play_pals + 32, DATA + PAL_OVER * 32, 32);
    memcpy(frame_cells, DATA_CELLS, CELL_BYTES);
    tiles_make();
}

/* The tilemap shows nothing at first, so the loading screen stays. */
void *front_init(void)
{
    ZXN_NEXTREG(REG_TILEMAP_CONTROL, 0);
    ZXN_NEXTREGA(REG_ULA_CONTROL, 0x80);                /* the ULA screen off */
    ZXN_NEXTREG(REG_FALLBACK_COLOR, 0);
    ZXN_NEXTREGA(REG_TILEMAP_TRANSPARENCY_INDEX, CLEAR);
    /* Tilemap, sprites, Layer 2. The other bits belong to the sprites. */
    ZXN_WRITE_REG(REG_SPRITE_LAYER_SYSTEM,
                  (ZXN_READ_REG(REG_SPRITE_LAYER_SYSTEM) & 0xE3) | (4 << 2));

    data_use();
    faces_load();
    map_fill(TILE_CLEAR, 0);

    ZXN_NEXTREGA(REG_TILEMAP_BASE_ADDRESS, 0x20);
    ZXN_NEXTREGA(REG_TILE_DEFINITIONS_BASE_ADDRESS, 0x2C);
    ZXN_NEXTREGA(REG_TILEMAP_CONTROL, RTC_ENABLE_TILEMAP | RTC_FORCE_TILEMAP_OVER_ULA);
    return 0;
}

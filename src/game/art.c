/* The colours of the game, from the data after the program in the NEX. */
#include <stdint.h>
#include <arch/zxn.h>
#include "file/file.h"
#include "game.h"

#define ENTRIES 6UL             /* the table at the end of the data: three sets, then
                                   the entries of front/front.h */
#define WINDOW ((uint8_t *)0x6000)
#define PAGE_TILEMAP 11         /* what slot 3 has for everybody else */

static struct { uint32_t place, length; } entry;    /* place: from the end, negative */

/* Loads an entry of the table to the pages from `page` on. SPO_OK or SPO_PROGRAM.
 * Closes the windows, and changes slot 3 while it runs. */
uint8_t art_entry(uint8_t n, uint8_t page)
{
    uint8_t r = SPO_PROGRAM;
    uint16_t part;

    windows_close();
    if (sp_nex_data_seek(0UL - (ENTRIES << 3) + ((uint32_t)n << 3))
        || sp_nex_data_read(&entry, 8) != 8
        || sp_nex_data_seek(entry.place))
        return SPO_PROGRAM;
    while (entry.length) {
        part = entry.length > 0x2000 ? 0x2000 : (uint16_t)entry.length;
        ZXN_WRITE_MMU3(page);
        r = sp_nex_data_read(WINDOW, part) == part ? SPO_OK : SPO_PROGRAM;
        if (r != SPO_OK)
            break;
        entry.length -= part;
        ++page;
    }
    ZXN_WRITE_MMU3(PAGE_TILEMAP);
    return r;
}

uint8_t art_load(uint8_t set)
{
    static uint8_t art_now = 0xFF;
    uint8_t r;

    if (set == art_now)
        return SPO_OK;
    art_now = 0xFF;
    r = art_entry(set, PAGE_ART);
    if (r == SPO_OK)
        art_now = set;
    return r;
}

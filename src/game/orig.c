/* The original's data in RAM: the stream of the disk's sectors, and the
 * memory of the running game that comes from it. */
#include <stdint.h>
#include <string.h>
#include "game.h"

#define TRACK_FIRST   3
#define TRACKS        21
#define SECTOR        1024
#define TRACK_IN_FILE 5376UL    /* a header of 256 bytes and five sectors */
#define TRACK3        0x3E00UL

#define WINDOW ((uint8_t *)0x2000)

/* The sectors 1 to 5 of a track, as their places in the image. */
static const uint8_t place_of[5] = { 0, 2, 4, 1, 3 };

static orig_read_t request;
static uint8_t set_now = 0xFF;

uint8_t stream_load(void)
{
    uint8_t t, s, n = 0;

    request.file = 0;
    request.len = SECTOR;
    for (t = 0; t != TRACKS; ++t)
        for (s = 0; s != 5; ++s) {
            request.pos = TRACK3 + 256 + t * TRACK_IN_FILE + (uint16_t)place_of[s] * SECTOR;
            request.page = PAGE_STREAM + (n >> 3);
            request.off = (uint16_t)(n & 7) * SECTOR;
            if ((uint8_t)(uint16_t)sp_far8_ptr(orig_read, &request, SPO_PAGE_DISK) != SPO_OK)
                return SPO_READ;
            ++n;
        }
    return SPO_OK;
}

const uint8_t *orig_at(uint16_t address)
{
    uint8_t page = PAGE_IMAGE - 2 + (uint8_t)(address >> 13);

    ZXN_WRITE_MMU1(page);
    ZXN_WRITE_MMU2(page + 1);
    return WINDOW + (address & 0x1FFF);
}

const uint8_t *stream_at(uint32_t place)
{
    uint8_t page = PAGE_STREAM + (uint8_t)(place >> 13);

    ZXN_WRITE_MMU1(page);
    ZXN_WRITE_MMU2(page + 1);
    return WINDOW + ((uint16_t)place & 0x1FFF);
}

void windows_close(void)
{
    ZXN_WRITE_MMU0(0xFF);
    ZXN_WRITE_MMU1(0xFF);
    ZXN_WRITE_MMU2(10);
}

/* From the stream to the image, through slot 0. */
static void to_image(uint32_t from, uint16_t to, uint16_t n)
{
    uint16_t part;
    const uint8_t *src;

    while (n) {
        part = 0x2000 - (to & 0x1FFF);
        if (part > n)
            part = n;
        src = stream_at(from);
        ZXN_WRITE_MMU0(PAGE_IMAGE - 2 + (uint8_t)(to >> 13));
        memcpy((uint8_t *)(to & 0x1FFF), src, part);
        from += part;
        to += part;
        n -= part;
    }
}

void set_load(uint8_t set)
{
    if (set == set_now)
        return;
    if (set_now == 0xFF) {
        to_image(0x15C02UL, 0x8000, 0x2A58);
        to_image(0x1865AUL, 0x5B00, 0x0BFB);
    }
    set_now = set;
    switch (set) {
    case SET_A:
        to_image(0x07C40UL, 0xAA58, 0x46A8);
        to_image(0x07C40UL + 0x2DA8, 0x6700, 0x18FF);
        break;
    case SET_B:
        to_image(0x0C340UL, 0xAA58, 0x55A8);
        to_image(0x0C340UL + 0x2DA8, 0x6700, 0x18FF);
        break;
    default:
        /* Bank 7 ends 0x42C0 after the start, and bank 1 goes on. */
        to_image(0x11940UL, 0xAA58, 0x42C0);
        to_image(0x01C00UL, 0xED18, 0x03E8);
        to_image(0x11940UL + 0x2DA8, 0x6700, 0x1518);
        to_image(0x01C00UL, 0x7C18, 0x03E7);
    }
}

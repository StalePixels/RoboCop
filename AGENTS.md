# RoboCop

A NEX program for the ZX Spectrum Next, written in C for z88dk with zsdcc. It uses
the framework at `lib/gitinit2gameshit` (the `sp_` functions).

## Where to read

- The framework's `README.md`, then `docs/tools.md` and `docs/getting-started.md`.
- One doc per library folder in the framework's `docs/`. Read a folder's doc
  before you call its functions: it gives each function's arguments, the MMU
  slots and registers it changes, the library functions it calls, and where it
  may be linked.

## How this project is built

- `Makefile` is the hand-written build. It includes `banks.mk`.
- `banks.mk` belongs to `sp.py`. Do not edit it; run `sp.py` to change it.
- `src/main.lst` lists the files compiled into main memory. Each bank has
  `src/<bank>/<bank>.lst`. Paths in a `.lst` are relative to the `.lst`.
  A line `@path.lst` takes in another list; `sp.py lib add` writes one for a
  library function with a list of its own (the framework's docs/tools.md).
- `make` builds `build/debug/RoboCop.nex`. `make release` builds `build/release/RoboCop.nex`,
  with zsdcc's slower, deeper register allocator search. Each type builds only
  what changed in its own folder: change type without `make clean`.

## Use sp.py, not hand edits

`sp.py` is `lib/gitinit2gameshit/tools/sp.py`. Run it from this directory.

- `sp.py bank add NAME NUMBER` makes a 16K bank and adds it to `banks.mk`.
  `sp.py bank add NAME PAGE --page` makes an 8K page instead.
- `sp.py bank list` shows main memory and the banks, with their files.
- `sp.py lib add FUNCTION BANK` adds a library function, and every library
  function it calls, to a list. `BANK` is a bank name, a bank number, a page
  name, or `main`. Read its warnings: they quote the doc rules about where the
  function may be linked.
- `sp.py core set VERSION` states the core version the project requires, for
  example 3.03.03. A framework folder that needs a newer core stops the build.
- `sp.py check` compiles every framework file.
- `sp.py size` lists the bytes that each bank and page uses and has free, after
  a build. With a bank or page name, or `main`, it lists what is in it.
- `sp.py trk compile SONG.spm --out FILE` compiles a song for the music player,
  the framework's `tracker` folder (`docs/tracker.md`).

Your own `.c` files go in the `.lst` of the bank, or of main memory, where they
belong. Code in a bank runs at 0xC000; call it from main memory with `sp_far16`
or `sp_far16_ptr`. Code in a page runs at 0xC000 too; call it with `sp_far8` or
`sp_far8_ptr` (see the framework's `docs/mem.md`).

## The original game

The program reads its graphics and data from the original files on the SD card.

**Nothing of the original goes into git, the NEX or a release zip**: no code, no
data, no picture made from it. `.gitignore` covers the original files and the
finished PNGs. Masks and palettes are tracked.

- `game.cfg` has the original files, their size and CRC32, the server, the
  start-up screen's text and colours, and the place of the loading screen.
  `tools/config.py` checks it and writes `src/config.h`.
- A `.z80` file is unpacked to RAM at start-up, from its `page` in `game.cfg` on.
  A place in it is a place in the unpacked memory, in every table, tool and call.
  `tools/originals.py` gives the tools those bytes.
- `src/spooge.h` has the memory plan, the results and the start-up.
- `src/disk/disk.h` is the interface for the game: load a group of pictures and
  its data, load a palette, find a picture, read any bytes of an original file.
- `gfx/pictures.json` has the tables of the pictures and the data.
  `tools/pack.py` writes `src/disk/pics.h` and `src/disk/regions.h` from it.
  `gfx/README.md` describes the tables, the masks and `tools/masks.py`.
- `spooge.mk` has the build rules for all of these. The `Makefile` includes it.

Do not edit `src/config.h`, `src/disk/pics.h` or `src/disk/regions.h`: `make`
writes them. A change to the tables can change the numbers in them.

The pages `boot` (40) and `disk` (41) run at 0xC000. Main memory calls them with
`sp_far8` and `sp_far8_ptr`, and a request or a file name for them is in main
memory. The start-up runs with interrupts off. `src/boot/net.lst` has the
network functions, and `make` leaves it out when no file has an `nbn_path`.

RAM from page 48 up is the game's. The page table is in `docs/engine.md`, and
`src/game/game.h` has the names. `src/spooge.h` has the pages below 48.
`gfx/pictures.json` has no groups: the disk is one stream in pages 48 to 61, and
`src/game/orig.c` makes the memory of each set from it.

## This game

Read these before a change:

| Doc | What |
|---|---|
| `docs/map.md` | the disk, the memory sets, and the rules of play |
| `docs/screens.md` | photo-fit, texts, font, panel, menu, high scores, ending |
| `docs/sound.md` | tunes, speech, effects |
| `docs/engine.md` | how this program does all of that: parts, screen, pages, time |
| `test/README.md` | how to compare a scene with the original |

- **Banks.** play (16) has the rules, scenery (17) the background and the
  sprites, front (18) every other screen, and page snd (38) the sound. Main
  memory has the flow (`src/main.c`), the data of the original and the interrupt.
- **Time.** A pass of the rules is 3 steps of 1/50 s at 50 and at 60 Hz. The rules
  run once in a pass and never touch the screen. The pictures between two passes
  come from the place before and the place after.
- **Same game.** The rules keep the timing and the faults of the original, and
  `docs/map.md` names the faults. After a change to `src/play/`, compare the
  scenes that it touches from start to end.
- **The original's addresses.** Code names an address of `docs/map.md` and reads it
  with `orig_at` or `stream_at`. No text, table or picture of the original is in
  the source. `tools/map/map.json` has the place of each item in the disk, and
  `tools/map/check.py` decodes them all.
- **Windows.** Slots 0 to 2 are windows for data. Call `windows_close()` before
  every call of `disk.h`. What the interrupt calls uses slots 6 and 7 only.
- **The copper and CTC channel 0 are the sound's.** No other part writes them.

## The colours

The painted pictures are in `gfx/art/` as the difference from the original's, and
`gfx/art/art.bin` is all of them for the NEX. It is in git, so the build does not
need the original. `tools/art/art.py` says at its top how to see, change and pack
them. The scripts `people.py`, `tiles_a.py`, `tiles_b.py`, `tiles_c.py`, `front.py`
and `faces.py` in the same folder paint them, and `loading.py` paints the loading
screen. After a change: `art.py make GROUP`, `art.py check`, `art.py pack`, `make`.

## Faults of the compiler

A place where the code is shaped around a fault in z88dk has a comment that
starts with `WORKAROUND(z88dk`. When a version fixes it, write the plain form and
remove the comment.

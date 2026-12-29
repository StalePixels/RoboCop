# The engine

How this game works on the Next. What the original does is in [map.md](map.md), [sound.md](sound.md) and [screens.md](screens.md). `src/game/game.h` is the contract between the parts.

## Parts

| Part | Folder | Where it runs | What it does |
|---|---|---|---|
| core | `src/main.c`, `src/game/` | main memory | the flow from scene to scene, the original's data, the clock, the controls |
| play | `src/play/` | bank 16 | the rules of every scene but the photo-fit |
| scenery | `src/scenery/` | bank 17 | the background, the sprites and their pictures |
| front | `src/front/` | bank 18 | frame, panel, texts, menu, high scores, directives, photo-fit, ending |
| snd | `src/snd/` | page 38, with its calls in main memory | music, speech, effects |

Main memory calls a bank with `sp_far16`, and page 38 with `sp_far8`. A bank calls another bank through a function in main memory.

## Screen

| Layer | What it has |
|---|---|
| Tilemap, 40x32 cells of 8x8, on top | frame, panel and every text. The cell (x, y) of the original is (x + 4, y + 4) here |
| Sprites | people, bullets, cross-hair |
| Layer 2, 256x192, bank 9 | the background of the scene, cut to the play area by the clip window |

The play area is x 8 to 223, y 8 to 135 of the 256x192 screen. The ULA screen is off.

In a scene, Layer 2 is a ring in both directions: the scroll registers move it, and only tiles that come into view are drawn. The photo-fit draws with the scroll at 0. A part that uses Layer 2 or the sprites sets the scroll, the clip window and the palettes that it needs at its start, and leaves the sprites hidden and Layer 2 black at its end.

## Memory

| Pages | What |
|---|---|
| 4, 5 | main memory at 0x8000 |
| 10 | NextZXOS variables. Must be in slot 2 for a file call |
| 11 | tilemap 0x6000, its tiles 0x6C00 to 0x7FFF: 160 tiles of 4 bits |
| 18 to 23 | Layer 2 |
| 28, 29, 40 to 42 | SPO/OGE |
| 32 to 37 | banks play, scenery, front |
| 38 | page snd |
| 39 | free |
| 48 to 61 | the stream of the disk |
| 62 to 67 | the image: the original's memory from 0x4000 on, with the set of the scene |
| 68 to 70 | tiles of the set, in colour |
| 71 | photo-fit |
| 72 to 79 | sprite tiles of the set |
| 80 to 85 | the second Layer 2 picture |
| 86 to 92 | the colours of the set, from `art.bin` |
| 93 to 95 | the faces of the photo-fit |

The game stays in 1 MB. Nothing loads from the card during play.

`orig_at(address)` gives a pointer to any byte of the original by its own address. `stream_at(place)` does the same for a place in the stream, for data that is in no set, such as bank 3 with the tunes. Both use slots 1 and 2. Slot 0 is free for the caller, as a window to write through. `windows_close()` goes before every call of `disk.h`.

The image is read only. A map that the player changes is a copy in the bank of play.

## Time

A step is 1/50 s. The interrupt counts frames in `frames` and steps in `steps`; at 60 Hz five of six frames have a step. The music runs once in each step.

A pass of the rules is 3 steps. The rules change the state once in a pass, and the picture between two passes is worked out from the place before and the place after.

## Sound

`src/snd/snd_main.c` has the `snd_` calls, in main memory. The rest is in page 38: `tune.c`, `speech.c` and `effect.c`.

| Sound | Plays on | What drives it |
|---|---|---|
| music | AY 1 | `tune_tick`, from the interrupt, once in each step |
| speech | DACs A and D | the CPU, with interrupts off, at the rate of CTC channel 0 |
| effects | DACs A and D | the copper |

**The copper and CTC channel 0 belong to the sound.** No other part may write NextRegs 0x60 to 0x64, or port 0x183B. The sound does not use the zxnDMA. The DACs rest at 0x80.

- **Music.** The player reads the tunes where the stream has them, in page 51, through slot 7. It puts slot 7 back before it returns. There is one state for all tunes. `snd_on` is 0 while the main program changes the state or the AY, and the interrupt then does nothing.
- **Speech.** `snd_say` stops the effect that plays and silences the AY. The tune goes on from the same tick at the next step. A table turns the AY's volumes into even DAC levels. The period of the CTC comes from the video timing in NextReg 0x11, because the 28 MHz clock changes with it. On VGA setting 6 the speech is 3.5% fast, because the period does not fit the CTC.
- **Effects.** `snd_init` works out the edges of `shot` and `hit` from the original's data, as lines and columns of the picture. `snd_effect` writes all edges of one effect to the copper as `WAIT` and `MOVE` pairs, from the line of the beam on. After that an effect takes no CPU time. Interrupts are off during the write. A new effect replaces the one that plays.
- **Refresh rate.** The lines of the copper depend on the number of lines in a frame. `snd_init` counts them, and `snd_effect` counts them again after a change between 50 and 60 Hz. That count takes up to one frame.
- Each effect starts from level 0. The original keeps the level from effect to effect, so its second `hit` is upside down.

## Front

| File in `src/front/` | What |
|---|---|
| `tiles.c` | the start of the tilemap, tiles, palettes, characters, records |
| `panel.c` | frame, panel, the wipe at the end of scene 3 |
| `title.c` | menu, define keys, high scores, start-up lines, directives, ending |
| `photofit.c` | scene 3 |
| `text_far.c` | the text functions for other banks, in main memory. `text_main.lst` puts it there |

`front_init` turns the tilemap on with every cell transparent, so the loading screen stays until `front_title`. It sets bits 2 to 4 of NextReg 0x15, the layer order, and keeps the other bits for the sprites.

### Own data

The entries 3 to 5 of `gfx/art/art.bin` belong to the front part. `art_entry` of `src/game/art.c` loads an entry to pages.

| Entry | From | What | Where it goes |
|---|---|---|---|
| `ART_FRONT` | `gfx/art/front.msk`, by `tools/art/front.py make` | palettes, tiles, the cells of panel and frame | tile memory and bank 18, through page 71 at the start |
| `ART_FACES` | `gfx/art/faces.msk`, by `tools/art/faces.py make` | the faces of the five men | pages 93 to 95, at the start |
| `ART_BACKDROP` | `tools/art/front.py` | the town below the menu and the high scores | Layer 2, rows 128 to 191, each time the title comes |

After a change: run the tool's `make`, then `tools/art/art.py pack`. `tools/art/loading.py` paints the loading screen into `art/loading/screen.png`; then `tools/masks.py palette loading art/loading/screen.png` and `tools/masks.py make loading`.

### Tiles

A tile in the data is the painted one XOR its source: a character of the original, or a cell of its logo. `tiles_make` puts the two together. First come the characters of the font, by code less 0x2E, then the tiles that `front.h` names, then those of the panel and the frame. All 160 tiles are in use. Entry 15 is transparent in every palette, and paper is solid, so a text hides what is under it.

- **Font.** Each row of a letter has its own pair of entries, paper and ink. A palette therefore colours all letters by rows: `PAL_TEXT` outside play, `PAL_LABEL` and `PAL_NUMBER` in the panel, `PAL_PLAY` over a picture. `play_colours` gives `PAL_PLAY` the green of the police computer or the amber of the scenes.
- **Panel and frame.** `front.py` paints them as one picture and cuts it into tiles, each with one palette. `frame_draw` copies the cells. A new detail in the picture can need a new tile, and then another one must go.

### Panel

`panel_new` draws everything from the shared state and makes the play area transparent. It does not change the state: a scene that starts with new ammunition and energy sets them first. `panel_update` draws the parts in `panel_dirty` and clears it. The energy bar has a red, an amber and a green third. A cell of it is one tile, so its palette gives the colour.

`front_wipe` is the wipe at the end of scene 3; `scenery_close` has the one of the other scenes. It draws what `panel_dirty` says, then covers the play area with black tiles in the original's order and time. It leaves Layer 2 black, and the play area stays covered until `panel_new`.

### Texts over the play area

`text_show` and `text_clear` of `front/text.h` are in main memory. `text_show` takes the address of a record and a cell of the original's screen. A record that the original shows between two cell rows goes to a whole row here.

### Keys and high scores

`front_title` keeps the high scores in its own table. Keys that the player defines go into choice 1 until set A is loaded again: at the first start of a game, and after a game that reached scene 3.

### Photo-fit

A painted face is 80x96 pixels of 4 bits, both halves, so that the light comes from one side. `faces_load` takes the original's pixels out of the data once. `face_part` puts a part of a man into the face in work, in page 71, with a byte for each pixel and 0 where there is no face. `face_show` copies its rows to Layer 2 over the computer's screen.

The Layer 2 palette has groups of 16 colours: 0 to 4 for the hair of each man, 5 for the eyes, 6 for all other parts. Entries 1 to 7 are the skin and are the same in every group, so parts of different men join. Entries 240 to 243 are the computer's screen; the rows have the colours of the paper of `PAL_PLAY`.

`photofit_scene` sets its own ammunition, energy and clock. The clock counts steps from the start of tune 2. After a right face it leaves the picture on Layer 2, for the voice and the wipe that follow. After the time is over it leaves Layer 2 black. The next call then has no list of files, if a life is left.

## Interrupt

The handler is `game_interrupt` in main memory. It can run while any bank and any window is mapped, so what it calls uses slots 6 and 7 through `sp_far8` only, and never slots 0 to 2. It does not use the zxnDMA: the main program does.

## The original's texts and data

No text, number table or picture of the original is in the source. Code names an address of the map, and reads it with `orig_at`.

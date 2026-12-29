# The sound of the original

The data is in `tools/map/sound.json`, and `tools/map/sound.py` decodes it. Times are in T-states (T) at 3.54690 MHz. A frame is 70908 T, 50.02 a second.

## All sounds

| Sound | How | When | Length |
|---|---|---|---|
| Tune 1 | AY | title, after the "robocop" speech | loops |
| Tune 0 | AY | play in every scene except 3, from the end of the opening wipe | loops |
| Tune 2 | AY | scene 3, photo-fit, from when the player gets control | 2000 ticks (40 s), then silence. The clock of the scene runs out at the same moment |
| Tunes 3 and 4 | AY | no code starts them | 147 and 160 ticks |
| Speech `directive1`, `2`, `3` | 4-bit samples | start of a game, one after each directive is typed | 1.381, 1.170, 1.124 s |
| Speech `directive2` again | 4-bit samples | the hostage is hit, scenes with the cross-hair | 1.170 s |
| Speech `robocop` | 4-bit samples | title and high-score page; end of a scene | 0.632 s |
| Speech `death` | 4-bit samples | the player dies | 0.596 s |
| `shot` | beeper | the player fires, any weapon | 2 drawing passes |
| `hit` | beeper | an enemy's bullet hits the player; also from 0x73DA in scenes 6 to 8 | 1 drawing pass |

There are no other sounds. Dead enemies, enemies' shots, contact damage, pick-ups, typed text, keys and the clock are silent.

- **No AY effects.** Bank 3 has code for them at 0xC6B2, but nothing calls it and its table is empty.
- **The wipe is silent.** 0x62E7 writes port 0xFE 32768 times, but its toggle value is 0, so it always writes 0. The writes only pace it: 3.371 s.
- **0x9C4C to 0x9C83 is not sound.** It copies memory from bank to bank when a scene set is loaded.
- 0x9BDC and 0x9BE7 are the speech player.

## What starts and stops them

| Address | What it does |
|---|---|
| 0x614F | tune 0, end of the scene set-up 0x6126 |
| 0xABBE | tune 1, only when 0x7FFF is 0xFF (no tune plays) |
| 0xFA7B | tune 2, scene 3 (from bank 6, 0xF760) |
| 0xAC28 | stop, start of a game |
| 0x652B | stop, after the wipe at the end of a scene or a life |
| 0xFAC6 | stop, photo-fit solved |
| 0xAC5D | speech in bank 1, three times. The address starts at 0xC600 and each sample leaves it at the next one |
| 0xAD33 | speech `robocop`, title and high-score page |
| 0x623F | speech `robocop`, scene finished |
| 0x64F4 | speech `death` |
| 0x731E (scenes 0 to 2), 0x731B (6 to 8) | speech `directive2`. A counter of hits on each target decides: the hostage's gives this speech, a new text and damage 8 (4 in scenes 6 to 8), the enemy's ends the scene at 0x623A |
| 0x95F3 | `shot`: puts 0x664C in 0x93AF |
| 0x9A68, and 0x73DA in scenes 6 to 8 | `hit`: puts 0x666B in 0x93AF |

0x6158 pages bank 3 in and calls HL. HL=0xC000 starts tune A, HL=0xC1A6 stops, HL=0xC0D6 is one tick. 0x7FFF has the tune's number, or 0xFF after a stop.

**Order at death:** `death` with the picture still, the silent wipe, stop, then the scene starts again with tune 0 from its beginning after the opening wipe. Losing scene 3 by the clock has no speech.

**After the last scene:** the text page is silent, then the game goes on at scene 0.

**Title:** `robocop` first, then tune 1 at once. While a tune plays, or SPACE is held, 0x9BDC skips the speech.

## The clock of the music

One tick is one frame's worth of music, but the game does not always make it from the interrupt.

- Bit 7 of register R switches the interrupt's tick (0xD7D7): 0 is on, 1 is off.
- Title and photo-fit: one tick for each interrupt.
- Play: one pass of the main loop takes 3 frames. It makes three ticks: one from the interrupt and two from calls at 0x856E and 0x8577. They are not evenly spaced (about 6000, 100000 and 106000 T apart), and together they are 50 a second. 
- Wipes and speech: no ticks. The tune waits and goes on where it was.



## Tunes

All in bank 3.

| Address | Length | What |
|---|---|---|
| 0xC7D3 | 35 | 7 bytes for each tune: speed, then the address of the list of channels A, B and C |
| 0xC481 | 192 | 96 note periods, words |
| 0xC541 | 76 | 11 arpeggios |
| 0xC58D | 174 | 11 volume envelopes |
| 0xC7F6 | 567 | tune 0, speed 3 |
| 0xCA2D | 453 | tune 1, speed 5 |
| 0xCBF2 | 208 | tune 2, speed 5 |
| 0xCCC2 | 71 | tune 3, speed 3 |
| 0xCD09 | 61 | tune 4, speed 5. Channel C uses a pattern of tune 0 |

Speed: ticks for each step. A tune's first tick is also its first step.

### List of a channel

Words. The first is always a pattern's address.

| Word | Meaning |
|---|---|
| address | play this pattern once, with transposition 0 unless a 1 came just before |
| 1, then a byte | transposition of the next entry, with sign, 8 bits |
| 2, then a byte n and a word | play the pattern at the word n times. A transposition before it holds for all n |
| 0 | back to the first word, transposition 0 |

### Pattern

Bytes, read at each step when the channel's length has run out. Reading goes on until a byte that ends the row. At the start of each row the slide, the glide, the alternation and the running envelope are off.

| Byte | Meaning | Ends the row |
|---|---|---|
| 0x00-0x7F | note, plus the transposition. Starts the arpeggio and the envelope. If the channel has noise, the note is also the noise period | yes |
| 0x80 | rest: volume 0 | yes |
| 0x81 | vibrato off | |
| 0x82 | vibrato on | |
| 0x83 | vibrato on, moving on every second tick | |
| 0x84 s d | slide: from tick d of the row on, add s (with sign) to the offset of the period, each tick | |
| 0x85, 0x86 | glide: the note goes down (0x85) or up (0x86) by 1 at each further step of the row | |
| 0x87 | end of the pattern: next entry of the list | |
| 0x88 s d | vibrato step s, depth d; position = d | |
| 0x89 t | transposition of all channels | |
| 0x8A | tone only | |
| 0x8B | noise only | |
| 0x8C | tone and noise | |
| 0x8D | alternation for this row | |
| 0x8E | the tune ends at once: all registers 0, all channels off | |
| 0x8F | hold: the note and its volume stay, the envelope stops | yes |
| 0x90, 0x91 | click at the start of each row: on, off | |
| 0xB8-0xBF | speed = byte - 0xB7 | |
| 0xC0-0xCA | arpeggio 0 to 10. It starts at once | |
| 0xD0-0xDA | envelope 0 to 10. It starts at the next note | |
| 0xE0-0xFF | length = byte - 0xDF steps, for this row and the next ones | |

Tone, noise and click settings, vibrato, arpeggio, envelope and length stay until they change.

- **Arpeggio i:** at 0xC541 + i is an offset, counted from that byte itself. Then one byte for each tick, added to the note. Bit 7 marks the last one, which counts too. Then it starts again.
- **Envelope i:** word at 0xC58D + 2i. The byte before that address is the speed v. Then volumes, one for each v + 1 ticks. A byte with bit 7 ends it: the last volume stays.

### One tick of a channel

1. Envelope: count down, and take the next volume when the count goes below 0.
2. Index i = 2 * (transposition of all + note + arpeggio), 8 bits. Period = word at 0xC481 + i.
3. Vibrato: the position moves by the step between 0 and 2d, and turns at the ends. Offset = position - d. The offset doubles once for each 0x18 that must be added to i + 0xA0 to pass 0xFF. Add it to the period.
4. Slide: add the slide's offset.
5. Mixer bits of the channel: as set by 0x8A to 0x8C. With alternation, ticks 1, 3, 5 of the row have noise only, with period = noise period XOR 8.
6. Click: on the first tick of a row, noise is on as well and the noise period is 0x41 (the AY uses 5 bits: 1).

The channels go in the order A, B, C, and the last that sets the noise period wins. A tick without 5 or 6 uses the noise period of the last note on a noise channel. Then R11 down to R0 are written. R12 and R13 are never used: all volumes come from software.

The mixer settings of the three channels are one shared byte. In `tools/map/sound.py` that is `Player.mix`.

### State goes from one tune to the next

A start sets only the lists, the transpositions and the counters, and turns vibrato and click off. Everything else stays as the last tune left it. This can be heard: **channel B of tune 0 sets no arpeggio in its first 768 ticks**, so it plays with the one it had. After the title tune or tune 2 that is arpeggio 0, which is no change. After a death in the middle of tune 0 it can be arpeggio 3 or 4. Keep one state for all tunes. In the file the state is all 0, and a channel without an arpeggio would read the ROM; the title tune prevents that.

### Loops

- Tune 0: 5376 ticks, 107.5 s. The first 768 ticks differ in the first round, for the reason above.
- Tune 1: 9600 ticks, 192 s. The first 2600 ticks differ in the first round.

## Speech

| Name | Bank, address | Length with header | Samples |
|---|---|---|---|
| `directive1` | 1, 0xC600 | 5376 | 10748 |
| `directive2` | 1, 0xDB00 | 4554 | 9104 |
| `directive3` | 1, 0xECCA | 4377 | 8750 |
| `robocop` | 3, 0xCD80 | 2462 | 4920 |
| `death` | 3, 0xD71E | 2322 | 4640 |

- **Format:** a word with the number of bytes, then two samples in each byte, low half first. A sample is a 4-bit AY volume.
- **Rate:** 911 T for two samples: 7787 a second. The two are 437 and 474 T apart.
- **Player:** it sets R7 = 0x38 and R6 to R0 = 0, then writes each sample to R8, R9 and R10. At the end it sets R7 to R0 the same way. The last sample stays in the volumes until the next tick of a tune.
- **On a DAC:** use a table for the AY's volume steps. The one in `tools/map/sound.py` is a usual measured table, not data of the game.
- **The game waits.** Interrupts are off, nothing moves, no key stops a sample, and the tune waits.
- Length in T from the call: 1730 + 911 * bytes.

A fault: when SPACE skips a directive's speech, the address does not move on. The next directive then speaks the skipped sample.

## Beeper effects

The background drawer 0x9362 makes them. It is one routine for the picture and the sound, so an effect is heard only while the background is drawn, once in each pass of 3 frames.

- **Data:** in resident memory, `shot` 0x664C (31 bytes), `hit` 0x666B (8 bytes). Each byte is a number of drawing steps until the next toggle. 0xFF ends it: a pass has only 112 steps, so 0xFF never runs out.
- **Toggle:** bits 3 and 4 of port 0xFE. The border stays black.
- **A pass:** 14 columns of 8 steps. The place in the data is kept from pass to pass. The count inside a byte is not: a byte that was cut by the end of the pass starts again in full.

Time of a toggle, from the start of 0x9362:

```
424 + S * steps so far + 122 * column changes so far + 47 * toggles before this one
```

S is 622 when (0x9CCB) and 14 is 0 (scenes 0, 1, 2, 5, 8), and 618 when it is 2 (scenes 4, 6, 7). Memory contention adds 0 to 14 T to each gap.

| Effect | Toggles | From the start of the draw |
|---|---|---|
| `shot` | 25 in the first pass, 5 in the second | first 6144 T, last 72802 T; second pass 2290 to 15162 T |
| `hit` | 7 in one pass | 6766 to 62504 T |

`shot` is over about 228000 T (64 ms) after its first draw starts, and `hit` 17.6 ms. `tools/map/sound.py beeper NAME` prints every toggle.

**Level:** the game keeps the level in memory (0x93A0), but each pass starts with a write of 0 to the port (0x84E6), about 145000 to 175000 T after the last draw started. After `hit` the kept level is the other way round, because it has an odd number of toggles. So a second `hit` is upside down, and its first toggle may change nothing on the port.

**Priority:** none. The newest start replaces the pointer.

- `shot` starts before the draw of its pass, so it is heard in the same pass.
- `hit` starts after the draw, so it is heard in the next pass. If the player fires in that next pass, `shot` replaces it and `hit` is lost.
- `hit` cuts the second pass of a `shot`.

The game does not wait for either. The tune goes on under them.

## Bank 3 in the file and in memory

The differences between the file and a dump of bank 3 are the player's own variables: 0xC066 to 0xC0D5, 0xC102, 0xC433, 0xC468 to 0xC472, 0xC6B0 and 0xC7CF to 0xC7D2. No sound data is changed after the load.


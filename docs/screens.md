# Photo-fit, texts, font, panel and the screens outside play

Addresses are those of the running game. "Interrupt" is 1/50 s. Colour bytes are ZX attributes. `tools/map/screens.json` has the place of each item in the file.

## Font and the print routine

- Font: 0x5B00, 101 characters of 8x8, 8 bytes each, plain, top row first. Codes 0x2E to 0x92. Glyph = 0x5B00 + 8 * (code - 0x2E).
- 0x40 is the space, 0x3D the cursor, 0x3F the sign for ENTER and the shift keys. Letters and digits have their ASCII codes. Codes from 0x5B on are the pieces of the panel and the frame.
- 0x9B90 prints code A at the address in 0x9BA1 and moves it one cell right. After column 31 it goes to the next row, also from one third of the screen to the next.
- Codes from 0x5B on also set the attribute of the cell, from the table at 0x5E89 (one byte for each code from 0x5B to 0x92). Codes below 0x5B leave the attribute alone.
- The address in 0x9BA1 can also be in the buffer at 0xF000. Then the text is in the play picture.

## Texts

A record is a screen address (word), the characters, and a 0. The next record follows at once. 0x61CF prints one record; 0x61C9 prints B records.

Two typed forms exist. Both print the character and then the cursor after it, which the next character replaces.

| Routine | Wait after each character, spaces too | At the end |
|---|---|---|
| 0xAC80 directives | 3 interrupts; no wait while SPACE is down | the caller prints a space over the cursor for records 2 to 4; the cursor stays after 1 and 5 |
| 0xFBDD photo-fit, one record | 4 interrupts, no skip | the cursor stays |
| 0xFC00 photo-fit, B records | 4 interrupts, no skip | a space replaces the cursor |

All texts, with column and row of the first character in cells:

| Address | Set | Records: column, row | Purpose |
|---|---|---|---|
| 0x5F2D | resident | 0,17 | the whole panel, 221 characters, rows 17 to 23; the last three cells of the screen are not printed |
| 0x600D | resident | 0,0 | top border, 32 characters |
| 0x6030 | resident | 11,18 | score label |
| 0x6038 | resident | 11,19 | five score digits, 0x603A-0x603E, ASCII, changed by the game |
| 0x6040 | resident | 11,21 | time label |
| 0x6047 | resident | 11,22 | clock, 0x6049-0x604C, changed by the game |
| 0x638E | resident | 11,22 | shown over the clock when time is over |
| 0xAEB9 | A | 10,8; 10,10; 10,12; 10,14 | menu: four choices |
| 0xAE81 | A | 10,5; then column 11, rows 7, 9, 11, 13, 15, 17 | define keys: heading, right, left, down, up, fire, hold |
| 0xD77F | A | column 1, rows 16, 17, 18, 19 | four start-up lines before the directives; the last ends in a cursor |
| 0xACA4 | A | 4,8; then column 1, rows 11, 13, 15, 17 | directives: heading and four lines |
| 0x5EC1 | resident | column 8, rows 8, 10, 12, 14, 16 | high-score table, see "High scores" |
| 0xF82C | B | 2,2; column 2, rows 5, 8, 11, 14; column 19, rows 5, 8, 11, 14 | photo-fit: heading and the list of eight files |
| 0xF8AB | B | 9,15 | photo-fit: while the target is shown |
| 0xF8B8 | B | 9,15 | photo-fit: while the player works |
| 0xF8C5 | B | 12,2; 13,3; column 12, rows 5, 7, 8, 9, 10, 11, 13; 13,14 | the man's record, ten lines |
| 0xF962 | B | 12,5; column 13, rows 7, 9, 11, 13; 16,14 | his friends, six lines |
| 0x726B | B | pixel 16,29 | scene 5, blinks in the play area |
| 0x7279 | B | pixel 16,29 | scene 5, later message, same place |
| 0x7F7D | C | 3,8; 2,10; 2,12; 5,14 | the ending, four lines |
| 0x7122, 0x712F | A | pixel 32,15 | scene 1, two messages: **never shown** |
| 0x7122, 0x712F | C | pixel 32,12 and 32,15 | scene 8, two messages: **never shown** |
| 0x9C83, 0x9C8D, 0x9C97, 0x9CA7 | resident | | tape loader's messages; never on this disk |
| 0x81D7, 0x81EA | resident | | loader's messages; never on this disk |

Colours: after 0x620B (clear) the whole screen is 0x47. The menu, boot lines, directives, high scores and ending are all in that colour. There is no text for game over.

### Texts in the play area

0x94A6 has the address of the record. 0x94A4 is the switch: 0xC9 shows nothing. 0xC8 shows the text while bit 3 of the pass counter 0x94A1 is 1, so 8 passes on and 8 passes off. The text goes into the buffer, so its background is solid. A buffer address becomes a screen place like this: x = 8 * (address & 31), y = 8 + 16 * ((address & 0xFF) >> 5) + ((address >> 8) & 15).

Each scene start (0x60C6) closes the switch. Scene 5 opens it. Scenes 1 and 8 try to, but they write to the wrong address, because HL has changed by then. So their messages never appear. In scene 5, 0x7915 changes to the second message and 0x7930 closes the switch.

## Panel



The panel is made only of font characters from the record at 0x5F2D. Its colours come from the font's colour table.

| Part | Place in cells (column, row) |
|---|---|
| Top border | 0-31, row 0; columns 29 to 31 are black |
| Side borders, code 0x74 | columns 0 and 28, rows 1 to 16 |
| Black columns, code 0x5B | columns 29 to 31, rows 1 to 16 |
| Play area | columns 1 to 27, rows 1 to 16: 216x128 pixels |
| Weapon 1 icon, codes 0x7E 0x7F and 0x86 below | 1-2, 18; 1, 19 |
| Weapon 2 icon, 0x6D 0x6E and 0x77 below | 6-7, 18; 6, 19 |
| Weapon 3 icon, 0x80 0x81 and 0x87 0x88 below | 1-2, 21; 1-2, 22 |
| Weapon 4 icon, 0x68 0x69 and 0x75 below | 6-7, 21; 6, 22 |
| Ammo numbers, two digits | weapon 1: 3,19; 2: 8,19; 3: 3,22; 4: 8,22 |
| Score | 11,19, five digits |
| Clock | 11,22, m:ss |
| Energy bar | columns 18 to 26, rows 18 and 19 |
| Lives | four lamps of 2x2 cells at columns 17, 20, 23, 26, rows 21 and 22 |

The pixels in columns 29 to 31, rows 0 to 16, are not empty during play. The game keeps map marks there (below). Their attributes are black on black.

- **Ammo**: 0x84D4, 2 bytes for each weapon: low byte of the screen address, number in BCD. A new panel sets 50, 0, 0, 0. It stops at 99. The current weapon (0x9CBC) is the highest one that has ammo.
- **Pick-ups** (0x654D): map codes 0x5D to 0x61. All give 250 points. 0x5D gives energy; 0x5E to 0x61 give weapon 1 to 4 ammo: 25, 20, 15, 10.
- **Lives**: 0x9CCC, 3 at the start. Lamps lit = lives - 1, at most 4. A lit lamp has 0x07 in three cells and 0x45 in the lower left cell; a dark one is black on black. The picture is always there.
- **Energy bar**: nine cells, columns 26 down to 18. Each cell is six pixel rows high: rows 5 to 7 of row 18 and rows 0 to 2 of row 19. State: 0x9CC0 = 0x40 + the cell's low address (0x5A full, down to 0x52), 0x9CC1 = its pattern (0xFF full).
  - One unit of damage shifts the pattern left by 2 and shows it AND 0xEE. So a cell has 4 units and the bar 36.
  - When a cell is empty, the next one to the left starts at 0xFF. When the last is empty, 0x9A72 becomes negative: dead.
  - Energy pick-up: fills up to three cells, from the current one to the right, never past column 26.
  - After the ending, each unit shifts by 4. That is double damage until a new game starts.
- **New panel** (0x6255: ammo 50, 0, 0, 0; full bar): after each lost life, and at the start of scenes 0, 2, 3, 4 and 7. Scenes 1, 5, 6 and 8 keep ammo and energy from the scene before.
- **Play colours**: 0x84C9, one byte for each scene, for all cells of the play area: 78 70 78 68 68 78 78 68 78 (hex).

### Clock

 0x84AA has the start for each scene, high digit minutes, low digit tens of seconds: 4:00, 0:30, 4:00, 0:40, 4:00, 2:00, 4:00, 4:00, 1:00.

0x6395 counts down; when it goes below 0 it gets 50 more and the clock goes down one second. In play, each pass takes 2 and each served interrupt 1. In the photo-fit only the interrupts count, so a second is 50 interrupts. After 0:00 there is one more step: then 0x638E is shown and the damage is 131 units, which always empties the bar.

### Score

 0x603A, five ASCII digits. 0x6396 adds E to the tens and D to the hundreds. The units digit is always 0. When a carry makes the first digit 2, the player gets a life. So a life comes at 20000. Past 99990 the score starts again from 0, and 20000 then gives a life again.

A finished scene gives 500 * (number of the scene, from 1).

## Photo-fit, scene 3

### What the player does

One face is the target, on the left. The player makes the same face on the right from six parts. Each part comes from one of five men. The part in hand changes with fire.

### Pictures

 

- Faces: 0xECEC, six pictures of 480 bytes, 5 bytes wide, 96 rows, plain, top row first. Number 0 is empty; 1 to 5 are the men. Each is the **left half** of a face. The plotter makes the right half as a mirror image, so a face is 80x96 pixels.
- Parts: table 0xFD4F, 4 bytes for each part 1 to 6: x in bytes, y, address of the mask. A mask has height, width in bytes, then rows of plain bytes. A 1 takes the pixel of the face; a 0 keeps the screen.

| Part | What | x, y in the half face | Mask | Size |
|---|---|---|---|---|
| 6 | hair and top of the head | 0, 0 | 0xFD67 | 40x64 |
| 5 | chin | 16, 80 | 0xFF13 | 24x16 |
| 4 | ear and cheek | 0, 46 | 0xFF45 | 24x34 |
| 3 | nose | 16, 52 | 0xFFAD | 24x15 |
| 2 | mouth | 16, 67 | 0xFEEA | 24x13 |
| 1 | eyes | 16, 37 | 0xFEA9 | 24x21 |

- The masks do not overlap, so the order does not matter. Some pixels in rows 46 to 95 are in no mask and stay empty.
- The right-hand face is at pixel 136, 16. The target ends at pixel 16, 16.
- **Fault:** the table of reversed bytes at 0x8000 is wrong for 0x3A. It gives 0x4C, not 0x5C. So one pixel is missing in the right half of the face. It shows in part 3 of man 5, part 2 of man 3, and part 6 of men 2 and 4. An engine that mirrors with this table from the disk gets the same result. All mirrored pictures of the game that use this table lose that pixel too.

### Flow

State names: target 0xECE0-0xECE5, player's face 0xECE6-0xECEB, both for part 6 first; part in hand 0xFD4D.

1. New panel (below). Clear the play area.
2. Only at the first entry since set B was loaded: the list 0xF82C is typed, in colour 0x47. The cell at column 2, row 14 (the photo entry's box) becomes 0xD7, which flashes. Wait for a key: all keys up, then any key of the keyboard down. A Kempston button does not count. The game knows a first entry by lives < the byte at 0xFD4E, which is 30 in the disk's data. Then it stores lives - 1 there.
3. Clear. The play area gets 0x68, and columns 16 to 27, rows 1 to 14, get 0x6D: ink and paper equal, so the drawing cannot be seen.
4. Six random numbers, 1 to 5, one for each part from 6 to 1. Each is a byte from 0x61A2 AND 7, and 0, 6 and 7 are drawn again. Every part is free, so there are 15625 faces and the target can mix men.
5. The text 0xF8AB is typed. Then the target appears on the left, one pixel row for each interrupt, 104 rows from y = 16.
6. The right side is cleared and gets 0x68. The text 0xF8B8 is typed over the other. Tune 2 starts, and so does the clock: 40 seconds. All parts of the player's face are 0, part 6 is in hand.
7. The loop runs once for each interrupt:
   - right: next man, after 5 comes 1. Then 7 interrupts of wait, so 8 for each step while the key is down.
   - left: the man before; after 1, and from 0, comes 5. Same wait.
   - fire: compare all six parts. All equal: step 8. If not: the next part, in the order 6, 5, 4, 3, 2, 1, 6. The new part is drawn empty for 30 interrupts, then as it was.
   - Right is tested first, then left, then fire. Up and down do nothing. **Hold does not work in this scene.**
   - A wrong face costs nothing but the time.
8. Right: the music stops. The bottom text is cleared. The player's face slides over the target from the right, 2 pixels for each pass, 56 passes, from pixel 128 to 16 (pixels are ORed). A pass takes 2 interrupts, 2.25 s in all.
9. The text 0xF8C5 is typed, then 75 interrupts. Columns 12 to 27, rows 5 to 16, are cleared, the text 0xF962 is typed, then 75 interrupts.
10. The spoken sample of a finished scene, 2000 points, and scene 4.

**Time over:** the text at 0x638E, one life less, no sound of its own. With a life left the photo-fit starts again at step 1 without the list, with a new target and a new 40 seconds. With no life: "Death and game over".

**Fault:** the game puts 0xFF over the first byte of the hold key (0x9B7B) at step 6, and puts it back only at step 10. After time over the hold key is lost for the rest of the session, until the player defines keys again.

**Random numbers** (0x61A2): the pointer at 0x61A3 moves on by one and the byte there is the number. The bytes are the game's own code. Each wait for a key (0x61AB) moves the pointer while it waits, then sets its high byte to 0x88 + (high & 15). So the time of the key press is the seed.

## Menu and high scores

### Order of the screens

 After loading, the first screen is the high-score table, not the menu. Then the two take turns.

| Screen | Leaves after | Key |
|---|---|---|
| Menu 0xAA62 | 1024 interrupts, to the high scores | 1 to 4 below; 5 draws the menu again; SPACE goes to the high scores at once |
| High scores 0xAB1E | 1024 interrupts, to the menu | any key, when it is up again; SPACE too |

Both have the logo: 0xADAF, 160 bytes, 10 cells wide, 2 high, at pixel 88, 8. The bytes are 8 for each cell, upper cell, lower cell, then the next column.

Each time one of the two screens is drawn, 0xAD2E plays the spoken title, but only if no music plays (0x7FFF = 0xFF) and SPACE is up. Then the high-score screen starts tune 1 if no music plays. So the voice comes once, and the music goes on through both screens. The score goes to 0 each time the menu is drawn.

### Choices

Number keys on the row 1 to 5. If more than one is down, the lowest wins.

| Key | Controls |
|---|---|
| 1 | keyboard: the ten bytes at 0xAA58. Q up, A down, K left, L right, SPACE fire |
| 2 | Sinclair: the ten bytes at 0xAE4F. 9 up, 8 down, 6 left, 7 right, 0 fire |
| 3 | Kempston, port 0x1F. The byte of the port replaces the state of the keys. The hold key still works, because the game tests it first |
| 4 | define keys, then back to the menu |

A key is two bytes: high byte of the port, bit mask. 0x9B7B has the six keys in use: hold, fire, up, down, left, right. The state goes to 0x86A9: bit 0 right, 1 left, 2 down, 3 up, 4 fire, 5 hold. Hold is S at the start.

**Hold** (0x6178): the game stops until all keys are up and any key goes down.

**Define keys**: right, left, down, up, fire, hold. The label is printed, the game waits for a key and then for its release. A key that is already taken is ignored. The key's sign is printed in column 19 of the same row, then 4 interrupts. The key's sign comes from the table at 0xAE59 (8 half-rows of 5). ENTER and both shift keys show 0x3F, SPACE shows an empty cell.

**What stays:** the five new keys go into choice 1, at 0xAA58, but that address is in set A. Each load of set A brings the old keys back. The first game after power-up always loads it. So the new keys are good for that game, and at the next menu choice 1 has Q, A, K, L, SPACE again. If only set A was used since the last load, they stay. The hold key is outside the set and always stays.

### High scores

- Table 0x5EC1, five records of 18 bytes: screen address, 10 characters of name, 5 digits, 0. The start values are in the disk's data: 50000, 40000, 30000, 20000, 10000. The game does not save them.
- A score goes in when it is **higher** than an entry; an equal score goes below it, and it needs to be higher than the fifth to get in at all. The entries below move down.
- Name: the table is shown with the new score and an empty name. The game takes up to 8 keys, each one after all keys are up. ENTER or a shift key ends it. SPACE is a space. There is no delete. No time limit.

### Start of a game

 Choice made, then:

1. Music stops, lives 3, scene 0.
2. The four boot lines, 50 interrupts. SPACE skips.
3. The directives are typed. After each of lines 1, 2 and 3 a voice reads it (samples in bank 1; about 1.38, 1.17 and 1.12 s, nothing else runs). SPACE down skips a voice. Line 4 has none.
4. Wait for a key, as in the photo-fit. Clear, new panel, scene 0.

## Death and game over

 When the energy is negative the player falls (0x64C0, 0x64EA). Then a voice (bank 3, 0xD71E, 0.6 s), and the play area gets 0x50, black on bright red. The buffer is filled with 1 bits, so the wipe makes the play area black. Lives go down by one.

- A life left: the same scene again from its start, with a new panel. Score stays.
- None: there is no game-over screen. Set A is loaded if needed, then the high-score screen, with name entry if the score is good enough. The title voice plays first, because the music has stopped.

## End of a scene, and the ending

 0x623A: voice (bank 3, 0xCD80, 0.63 s), points, scene + 1, the play area is wiped to black (all pixels set, and ink is black in all scenes), next scene.

After scene 8 (0x7F55): 6 bytes copied from 0x71DA to 0x8421, clear, the four lines of the ending at once, 256 interrupts, no key is read. Then set A is loaded and scene 0 starts, without the menu or the directives. Lives and score stay. Damage is double from then on, until a new game starts. The first scene also gives 500 points again.

**The wipe** (0x62E7) copies the buffer to the play area: all even pixel rows from top to bottom, then all odd ones. Row n of 128, from 1, waits 256 times (47 + 16 * (n/4 + 1)) T-states. It starts fast and slows down, 3.4 s in all. It makes no sound.

## Other things on the screen

- Map marks: at the start of a scene (0x6422) the game keeps each changed map byte and its address in three bytes at columns 29, 30 and 31, eight for each cell row from row 0. At the end of a scene it puts them back (0x6511). A new engine does not need this.
- Loading screen: STREAM 0x00000, 6912 bytes, screen order.


# The map of the original

The sound is in [sound.md](sound.md), and the photo-fit, the texts, the panel, the menu and the ending in [screens.md](screens.md).

Where each thing is in `Robocop.dsk`, how it is stored, and how the game behaves. Addresses are those of the running game. The items with their places in the file are in `tools/map/map.json`.

## The disk

Track 0 has the protected loader. Tracks 1 and 2 are filler. From track 3 on, each track has 5 sectors of 1024 bytes, read in the order of their numbers; in the image they are stored as 1, 4, 2, 5, 3. The bytes are plain. Joined in that order they are one stream:

| Stream | Length | What | Goes to |
|---|---|---|---|
| 0x00000 | 6912 | loading screen | 0x4000 |
| 0x01C00 | 16384 | bank 1 | |
| 0x05C00 | 16384 | bank 3, with the music player | the last 4K load at 0x4000, then move to 0xF000 |
| 0x09C00 | 16384 | bank 4 | |
| 0x0DC00 | 16384 | bank 6 | |
| 0x11C00 | 16384 | bank 7 | |
| 0x15C00 | 0x3800 | resident code and data | 0x7FFE |

The game runs in 48K, with the resident part always there: 0x8000 to 0xAA57 from the stream at 0x15C02, and 0x5B00 to 0x66FA from the stream at 0x1865A. The rest is one of three sets. A set is one run of bytes through the banks in the order 3, 4, 6, 7, 1. It goes to 0xAA58 on, and then 0xD800 to 0xF0FE moves to 0x6700.

| Set | Scenes | Starts at | Stream | Length |
|---|---|---|---|---|
| A | 0, 1, 2, the menu | bank 3, 0xE040 | 0x07C40 | 0x46A8 |
| B | 3, 4, 5 | bank 4, 0xE740 | 0x0C340 | 0x55A8 |
| C | 6, 7, 8 | bank 6, 0xFD40 | 0x11940, and after bank 7 on from 0x01C00 | 0x46A8 |

The rest of the disk is code, the tables and variables that the code uses, headers, and empty places. `tools/map/check.py` lists each of those ranges with what it is. This engine reads the tables among them by their address. The loader in track 0 and the filler in tracks 1 and 2 have nothing of the game.

## Time

One pass of the main loop (0x84DE) is 3 interrupts of 1/50 s: one interrupt, and two more calls of the music player in the loop with interrupts off. The clock counts 50 of them for a second. All speeds below are for one pass. A horizontal unit is 2 pixels, a vertical unit is 1 pixel.

## Scenes

The scene number is at 0x9CCD. After scene 8 the game starts again at scene 0.

| Scene | What | Set | Descriptor | Map | Time |
|---|---|---|---|---|---|
| 0 | street | A | 0x750D | 146 x 8 | 4:00 |
| 1 | hostage | A | 0x7483 | 15 x 8 | 0:30 |
| 2 | street with bikers | A | 0x7AA6 | 140 x 8 | 4:00 |
| 3 | photo-fit | B | | | 0:40 |
| 4 | factory | B | 0x7287 | 49 x 26 | 4:00 |
| 5 | arrest | B | 0x7122 | 37 x 8 | 2:00 |
| 6 | offices with lifts | C | 0x7ADC | 34 x 22 | 4:00 |
| 7 | building site | C | 0x74EC | 82 x 16 | 4:00 |
| 8 | last hostage | C | 0x7462 | 15 x 8 | 1:00 |

### Descriptor, map and people

A descriptor has: the tile to put in place of an item that was taken, the tile to draw for a mark, the address of the view at the start (2 bytes, one row above the first visible row), the width, the rows. The map follows, one byte for each tile, row by row.

After the map comes the list of people, in groups. A group has 4 bytes for each person and ends with a 0: x in units on the screen, y, energy or time, type. The groups are used one after the other. A new group starts when a tile 0 of the map comes into view.

| Map byte | Meaning |
|---|---|
| 0 | the next group of people starts here |
| 1 to 6 | acts by the height of the player |
| 7 to 0x0E | marks for the people and the lifts; 0x09 and 0x0A give a shot from a window its place |
| 0x0F | the end of the way in this direction |
| 0x10 to 0x5C | a tile |
| 0x31 | a wall: the player and the people stop |
| 0x3F, 0x40, 0x41 and 0x45, 0x46 | the ends of stairs |
| 0x4A | a lift |
| 0x5D | energy: up to 3 cells of the bar |
| 0x5E to 0x61 | 25, 20, 15 or 10 rounds for weapon 1 to 4 |

When the player leaves the scene, all items that were taken come back.

A tile is 16x16, plain, two bytes for each row, at 0x6500 + 32 x number. Each set has its own.

## Pictures of people

A picture starts with its height and its width in bytes. Then each byte of the picture has two: a mask (AND) and the pixels (OR). The first row goes from left to right, the next from right to left, and so on in turn. Pixels to the left are drawn by mirroring.

A picture is used through a record of 4 bytes: what to take from y, what to take from x in bytes, and the address.

| Table | What |
|---|---|
| 0x9CCE | RoboCop's upper body, by pose |
| 0x9CF2 | RoboCop's legs. 0 to 7 walk, 24 crouch |
| 0xAF00 | the people, by (type of picture + (x and 3)). The four are the same picture moved by 2 pixels |

The people's records run to 95 in set A, 83 in set B and 103 in set C. RoboCop's pictures on stairs (0x7955 to 0x7BA4) and in some poses (0xAA58 to 0xAEB1) are in set B only.

## RoboCop

He stays in the middle of the play area and the world scrolls. He walks 2 pixels in a pass. The legs have 8 pictures for 32 pixels, chosen by his place before the step: a quarter of the pixels inside the tile, plus 4 in an odd column. The height at 0x9CBE is 0x7E on the ground.

The keys are bits of 0x86A9: right 1, left 2, down 4, up 8, fire 16, pause 32. The low four choose the state from the table at 0x84B3:

| Keys | Does |
|---|---|
| right, left | walks |
| up | aims straight up |
| down | crouches |
| up or down with right or left | aims at a slant and walks; at the end of stairs, goes on the stairs |
| up or down at a lift (tile 0x4A in the middle) | goes with it |

Pose of the upper body at 0x9CC3: 0 straight, 1 slant up, 2 slant down, 3 up, 4 slant up the other way, 5 punch, 7 hit. Bit 7: to the left.

On stairs he moves 2 pixels across and 2 up or down in every second pass, with the legs 8 to 15 going up to the right. A flight goes between the heights 126 and 46.

### Weapons

The ammunition is in decimal digits: the pistol at 0x84D5, then the others at 0x84D7, 0x84D9 and 0x84DB. RoboCop always uses the last weapon that has ammunition (0x62CF), and its number is at 0x9CBC. A shot takes one round, also when it is three bullets. The pistol has 50 rounds at the start.

Fire works in bursts: one press gives at most 3 shots, with a wait between them. After he lets go, he must wait one pass more than the number of shots in the burst.

| Number | Weapon | Passes from shot to shot | Shot |
|---|---|---|---|
| 0 | none | 6 | a punch. It is there for 5 passes at x 128, or 120 to the left, 16 above the hand's height |
| 1 | pistol | 2 | one bullet |
| 2 | fast gun | 6 | one bullet with twice the speed, which goes on after a hit |
| 3 | three-way gun | 7 | three bullets: the direction of the aim, and one step to each side of it |
| 4 | big gun, set C | 8 | a beam. It flies as a bullet of the fast gun does, but goes through everybody. Its direction is kept in one place, 0x9904, for all beams |

At most 6 bullets are in the air. A bullet has a direction, x and y in 3 bytes at 0x843D. Bit 0 of the direction is on for the fast gun, 0xFE is the punch and 0xFD the beam. A bullet's x is in pixels, with 8 added; a person's x is in units of 2 pixels.

A bullet moves by the pair for its direction at 0x842D: x and y in pixels.

| Direction | 0 | 2 | 4 | 6 | 8 | 0x0A | 0x0C | 0x0E |
|---|---|---|---|---|---|---|---|---|
| | left | left and up | up | right and up | right | right and down | down | left and down |

It is 8 pixels in a pass straight and 6 and 6 at a slant. Up and down are 8. While RoboCop walks, the world and all bullets move against him.

The first place of a bullet depends on the pose of the upper body, from 4 bytes for each pose at 0x5E69: direction, x and what to add to the hand's height at 0x9CBF. The table has the poses to the right first. A pose to the left is 5 entries later.

### Energy

0x9A72 holds the bar, 0x78 at the start. 0x9A71 takes C steps from it. While he is hit he stands for 4 x C passes. When the bar is empty the scene is lost.

| Hit | Steps |
|---|---|
| bullet | 1 |
| jump or fall of a person on him | 3 |
| chainsaw | 4 |
| biker | 3 |
| shot in the hostage scenes | 1 or 2 |

## People

Five places of 11 bytes at 0x8473: legs, upper body, x, y, the address of the picture's record, the routine, a count, energy or time, and the type. An upper body of 0xFF means that the place is free. A person that goes outside the range -32 to 160 across is taken away.

The type gives the first picture, the change of height and the routine, from the table at 0x65EC:

| Type | Does |
|---|---|
| 0 to 3, 7 | walks to the right, stops at walls |
| 4 to 6, 8 | walks to the left |
| 9 | stands at a window and shoots |
| 10, 11 | runs, then jumps on RoboCop from the right or left side |
| 12 | ED-209, who is in the tiles of the map. The person is only what can be hit, and his gun. When he is dead the next group comes at once: his pieces |
| 13 | the man of the arrest scene |
| 14, 15 | a piece of ED-209 in flames. When one goes out, the way to the right is open |
| 16, 17 | the man with the hostage of scene 1 |
| 18, 19 | the man with the chainsaw |
| 20 | the biker, who comes back from the other side |
| 21, 22 | the man with the hostage of scene 8 |
| 23 | the man with the big gun, in scene 7. Below 0 his time takes him to the left, above 0 to the right. At 0 he fires: a beam of 16 pixels goes 16 pixels in a pass over the screen and costs 4 steps. Then he turns and walks 20 passes. When he is dead, his gun jumps up, falls 27 pixels and gives 10 rounds |

A person walks 1 unit in a pass and changes the legs every 3 passes. When the time runs out, he looks where RoboCop is, turns, and shoots or waits 0x18, 0x20 or another time by the distance. His bullets are in 12 places of 3 bytes at 0x844F.

A person who is hit falls: he drops faster by one pixel in each pass and is taken away at height 0x86. A kill is 5 points, a hit 1 point.

## The hostage scenes

RoboCop stands in front and the keys move a sight, in steps of 1 tile unit: x from 1 to 0x1B, y from 1 to 15, in cells of 8 pixels. The man moves by a random step of -2, 0 or 2 units, for 4 to 11 double passes, between 0x1C and 0x63. A shot on the hostage costs energy, and gives points as one on the man does. The burst at the sight counts as a bullet too, so each hit gives 10 points more. A shot on the man counts; after enough of them the scene is won.

## Random numbers

0x61A2 reads the next byte of the program's own code, from 0x8800 on. The place starts from the time that the player took to press a key.

## The rules in detail

Names here are those of the engine: x of a person in units of 2 pixels, so that his picture's zero column is at 2x - 16 of the play area; y in pixels, the ground of his feet; `fine` the pixels of the view inside a tile, 0 to 15; `under` the map cell under RoboCop: column (view_x / 16) + 6, row (view_y / 16) + ((y / 2 + 1) / 8) - 1.

### Marks in the map

A mark acts when its cell comes into view. It is drawn as the empty tile and stays in the map, except 0, which becomes the empty tile for good.

| Mark | Acts |
|---|---|
| 0 | the next group of people comes |
| 1 | the same as 0 when RoboCop's y is below 0x40, and only then |
| 2 to 6 | the same as 0 when his y is 0x40 to 0x7F, and only then |
| 7, 8 | the lift's cage: looks for the tile 0x4A in the 12 cells to the left (7) or right (8) of `under`, and puts the cage there, or takes it away |
| 9, 0x0A | he cannot walk to the left any more; he can again |
| 0x0B, 0x0C | he cannot walk to the right any more; he can again |
| 0x0D | stairs and lifts now change his y |
| 0x0E | stairs and lifts now scroll the view |
| 0x0F | the end of the scene is near. In scene 6 only when his y is below 0x40 |

**The end of a scene.** After mark 0x0F the game adds up the scroll from that moment. When no person is left and the sum is not 0, RoboCop walks by himself, against the sum, until it is 0. Then he has no weapon, turns once in 8 passes and goes 3 pixels up each time. Below y 0x70 the scene is won.

**Items** (0x5D to 0x60) are drawn with their own tile for 8 passes and as the empty tile for 8. An item gives 250 points, and he cannot fire for 12 passes. When a cell with an item at its right comes into view, the count of passes becomes 7: that changes who shoots in even passes.

### RoboCop's states

- **Turning** takes one pass: the picture turns and he does not move.
- **Walking to the right** with fine = 8: takes the item in the cell to the right of `under`; the tile 0x31 two cells to the right stops him. **To the left** with fine = 0: takes the item in `under`; 0x31 one cell to the left stops him.
- **Crouching**: legs 0x18.
- **Stairs that go up to the right** have the cells 0x3F to 0x41, those that go up to the left 0x45 and 0x46. He enters when fine is 8: up to the right by the cell 2 to the right of `under`; down to the left by the cell below and to the right of `under`; up to the left by `under`; down to the right by the cell below and to the right of `under`. On the stairs he moves in every second pass, 2 across and 2 up or down, and the check at fine = 8 says whether they go on. Legs: 8 + fine / 2 up to the right, 0x90 + fine / 2 down to the left, 0x8F - fine / 2 up to the left, 0x17 xor fine / 2 down to the right.
- **Lift**: with up or down, fine = 0 and `under` = 0x4A. It goes 2 pixels in a pass. At each multiple of 8 passes it needs the tile 0x4A three rows higher (up) or one row lower (down). He leaves it to the side only at a multiple of 40 passes from where he got on.
- **Punch**: 5 passes. **Hit**: pose 7, 4 passes for each unit of damage, and more hits add to it.
- **Dead**: he crouches for 8 passes, then the life is lost.

### People

Each person has: legs, upper body, x, y, the top of his picture, a hit count, a routine, a count, a time and his type.

- A bullet hits when x / 2 is in his 14 units and its y is between his top and his y. The hit adds 1 to his hit count for the pistol and the three-way gun, 3 for the fast gun and the punch, 10 for the beam, and the same number to the tens of the score. When the count passes 255 he is dead. It starts at 0xFE for most.
- A bullet hits everybody that it is in at that moment. In its first pass, still at the gun, a hit is a punch: 3 instead of 1, and the round comes back.
- Odd numbers of the upper body cannot be hit.
- **Faults to keep.** A bullet to the left (direction 0) hits only the first person that it is in. For a person left of the screen the wall test looks 256 cells further on in the map. When RoboCop is higher, a person goes to the right almost always (see `decide`).
- **Walk** (types 0 to 8 and all after a decision): 1 unit in a pass, legs every 3 passes. At each change of legs, the tile 0x31 in the next cell stops him: outside the screen he goes away, on it he decides. When his time is over he shoots.
- **Shoot**: in even passes. Pose and bullet come from the 5 bytes at 0x5E28 + 5 x type: upper body, legs, y and x of the bullet from him, direction. Three bullets, then 8 passes of wait, then he decides.
- **Decide**: on RoboCop's level (within 20 pixels) he walks towards him for the distance less 32 units, and aims straight or low by a random bit. Nearer than 32 units he walks away for 24 and decides again. On another level he goes to where a slanted shot can hit.

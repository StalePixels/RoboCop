# RoboCop

A new engine for the ZX Spectrum Next that plays your own copy of the Spectrum +3 disk of RoboCop, by Ocean Software. It reads the levels, the pictures, the texts and the sound from your disk image, and shows them in colour, with smooth scrolling and hardware sprites. The rules, the timing and the controls are those of the original, in every scene.

Nothing of the original is in this program. You need the disk image.

![RoboCop against ED-209](docs/screenshots/1.png)
![The street](docs/screenshots/2.png)
![The building site](docs/screenshots/3.png)

## Play

1. Put `RoboCop.nex` in a folder on the SD card.
2. Put `Robocop.dsk` in the same folder. If it is not there, the program downloads it through WiFi.
3. Start `RoboCop.nex` from the NextZXOS browser.

At the menu, choose the controls with 1, 2 or 3. Key 4 defines your own keys. The game starts when you choose.

| Choice | Up | Down | Left | Right | Fire |
|---|---|---|---|---|---|
| 1, keyboard | Q | A | K | L | SPACE |
| 2, Sinclair joystick | 9 | 8 | 6 | 7 | 0 |
| 3, Kempston joystick | up | down | left | right | fire |

S holds the game. Any key goes on.

Up and down also aim the gun, and move you on a lift. At the end of stairs, hold up or down together with left or right. In the scenes with a hostage, the directions move the sight. In the photo-fit, left and right change the part of the face, and fire goes to the next part. The face is finished when all parts are right.

## What is new

- Colour for every picture, without the Spectrum's colour clash
- A picture for every frame, where the original moves in steps
- The title, the panel, the faces and the loading screen are painted again

## Build

You need Docker, git and Python 3.9 or later. After a clone, get the framework:

```
git submodule update --init
```

```
make            build/debug/RoboCop.nex
make release    build/release/RoboCop.nex
```

The build does not need the original. The tools that show or paint its pictures do: put `Robocop.dsk` in `original/`, which git ignores.

[docs/engine.md](docs/engine.md) says how the program works, [docs/map.md](docs/map.md) how the original does. The tests are in [test/README.md](test/README.md).

## Licence

The framework in the program, Git Init to Games Hit, is Copyright (c) 2026 Xalior/Stale Pixels, under the [MIT licence](https://github.com/StalePixels/gitinit2gameshit/blob/main/LICENSE).

# RoboCop

A new engine for the ZX Spectrum Next that plays your own copy of the Spectrum +3 disk of RoboCop, by Ocean Software. It reads the levels, the pictures, the texts and the sound from your disk image, and shows them in colour, with smooth scrolling and hardware sprites. The rules, the timing and the controls are those of the original, in every scene.

It is made with [SPO/OGE](https://github.com/StalePixels/SPOOGE). Nothing of the original is in this program. You need the disk image.

<img src="docs/screenshots/ed209.png" width="256" height="192" alt="RoboCop fires at ED-209 in an office"> <img src="docs/screenshots/street.png" width="256" height="192" alt="RoboCop in the street, with gunmen in the windows and a man with a chainsaw"> <img src="docs/screenshots/building.png" width="256" height="192" alt="RoboCop on a building site, and a man with a big gun">

## Get the game

The game is on SPUN, the Next's package manager: [RoboCop Enhancer](https://spun.nextbestnetwork.com/catalogue/9vvgwc). On a Next with SPUN:

```
.spun get 9vvgwc
```

Or download the [zip](https://spun.nextbestnetwork.com/catalogue/9vvgwc/download) and copy its files to a folder on the SD card. The game's page is [www.stalepixels.com/dev/spooge/robocop](https://www.stalepixels.com/dev/spooge/robocop/).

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

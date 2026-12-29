# Tests

They play the same keys in the original and in this game, on emulated machines, and compare the state of the two after each pass of the rules. All of them read memory, not pictures.

## What they need

| Variable | What |
|---|---|
| `ROBO_ORIGINAL` | the folder with `Robocop.dsk`. Without it, `original/` in the project |
| `PINESY` | the Pinesy emulator, with the ROMs of the Spectrum +3 and of the Next |
| `PINESY_HARNESS` | the folder of the pinesy harness, which starts the NEX from NextZXOS on a copy of an SD card image |

A script names the variable that is missing. All runs are without sound and without a window.

## Compare a scene

```
ROBO_SCENE=0 ROBO_SAFE=3 test/original.sh 290
ROBO_SCENE=0 ROBO_SAFE=3 ROBO_RND=40960 ROBO_PASSES=9999 \
    ROBO_KEYFILE=$PWD/build/test/original0/keys.txt test/run.sh 260
python3 test/compare.py build/test/original0/original.txt build/test/run/pass.txt
```

The number is the emulated seconds of the run. `original.sh` plays the scene by itself and writes the keys to `keys.txt`. `ROBO_SEED` makes it play in another way. `run.sh` then plays those keys in this game. Both games use the same place in the table of random numbers, and the second source of chance, the R register, is always 0.

`ROBO_SAFE` helps the player in both games: 1 fills the energy, 2 also the ammunition, and with 3 nothing hurts him and the clock stands. Use the same value for both.

`compare.py` prints the first pass where each value is different. Two differences are there by the way the logs are made: the last pass of a scene, and passes that `probe.lua` logs while a voice speaks.

`keys.txt` has short lists of keys for each scene, for `ROBO_KEYS`.

## Play a whole game

Put a key file for each scene but the photo-fit in one folder, as `keys0.txt` to `keys8.txt`. They are the `keys.txt` files that `original.sh` writes.

```
ROBO_BUILD=release ROBO_GAME=/folder/of/keys ROBO_RND=40960 test/run.sh 2400
```

`probe.lua` goes from the menu through every scene, solves the photo-fit, sees the ending, loses the next game, writes a name into the high scores and starts a new game. `game.txt` has a line for each scene. Its last line is `a new game`. `ROBO_HZ=60` does it at 60 Hz.

## The files

| File | What |
|---|---|
| `original.sh`, `original.lua` | play the original on the +3 |
| `run.sh`, `probe.lua` | play this game on the Next. `ROBO_BUILD=release` takes the release |
| `compare.py` | compares the two logs |
| `image.py` | compares the original's memory in the Next's RAM with the disk |
| `pace.py` | counts the pictures and the frames of a run, the sprites and the new patterns |

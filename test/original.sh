#!/bin/sh
# Plays the original on an emulated Spectrum +3, and writes its state for each
# pass to OUT/original.txt.
#   PINESY         the emulator               ROBO_ORIGINAL  folder of Robocop.dsk
#   ROBO_NAME      a name for the run         ROBO_SCENE     the scene, 0 to 8
# original.lua has the other variables. usage: test/original.sh SECONDS
set -e
here=$(cd "$(dirname "$0")/.." && pwd)
: "${PINESY:?is the emulator, with the ROMs of the +3}"
: "${ROBO_SCENE:?is the scene to play}"
: "${ROBO_ORIGINAL:=$here/original}"
name=${ROBO_NAME:-original$ROBO_SCENE}
export ROBO_OUT="${ROBO_OUT:-$here/build/test/$name}"
mkdir -p "$ROBO_OUT"
cp "$ROBO_ORIGINAL/Robocop.dsk" "$ROBO_OUT/Robocop.dsk"
SDL_VIDEODRIVER=dummy exec "$PINESY" -- specpls3 -flop1 "$ROBO_OUT/Robocop.dsk" \
    -video none -sound none -nothrottle -seconds_to_run "$1" -skip_gameinfo -noplugins \
    -autoboot_delay 0 -autoboot_script "$here/test/original.lua" \
    -cfg_directory "$ROBO_OUT/cfg" -nvram_directory "$ROBO_OUT/nvram" -snapshot_directory "$ROBO_OUT/snap"

#!/bin/sh
# Plays the game on an emulated Next with the pinesy harness, and writes its
# state for each pass to OUT/pass.txt.
#   PINESY_HARNESS  the harness's folder      ROBO_ORIGINAL  folder of Robocop.dsk
#   ROBO_BUILD      debug or release          ROBO_NAME      a name for the run
# probe.lua has the other variables. usage: test/run.sh SECONDS
set -e
here=$(cd "$(dirname "$0")/.." && pwd)
: "${PINESY_HARNESS:?is the folder of the pinesy harness}"
: "${ROBO_ORIGINAL:=$here/original}"
build=${ROBO_BUILD:-debug}
name=${ROBO_NAME:-run}
export ROBO_OUT="${ROBO_OUT:-$here/build/test/$name}"
export ROBO_MAP="${ROBO_MAP:-$here/build/$build/tmp/RoboCop.map}"
mkdir -p "$ROBO_OUT"
cat > "$ROBO_OUT/$name.scn" <<END
no-network
put ${ROBO_NEX:-$here/build/$build/RoboCop.nex} /robo/RoboCop.nex
put $ROBO_ORIGINAL/Robocop.dsk /robo/Robocop.dsk
autostart CD "/robo"
autostart .nexload RoboCop.nex
seconds $1
snap ${ROBO_SNAP:-$1}
mame -nothrottle
END
cd "$PINESY_HARNESS"
PINESY_HARNESS_PROBE="$here/test/probe.lua" python3 run.py "$ROBO_OUT/$name.scn"

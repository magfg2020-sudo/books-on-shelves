#!/bin/bash
# Builds the zip and runs the tests in both Blender versions, side by side. Each run has its own user folder. K="ops" for one part only
cd "$(dirname "$0")/.."; mkdir -p out; V=$(grep '^version' books_on_shelves/blender_manifest.toml | cut -d'"' -f2); Z=$(cygpath -m "$PWD/release/books_on_shelves-$V.zip"); rm -rf books_on_shelves/__pycache__
"/e/programs 3/blender.exe" --command extension build --source-dir books_on_shelves --output-dir release 2>&1 | grep -i "created\|error"
A=$(ls /e/blender42test/*/blender.exe | head -1); B="/e/programs 3/blender.exe"
one() { D=$PWD/out/$1-$3; rm -rf "$D"; mkdir -p "$D/user"; W=$(cygpath -m "$D"); export BLENDER_USER_RESOURCES="$W/user"; echo "== $1 $3"
  case $3 in plan) "$2" -b --factory-startup -t 1 -P test/plan.py > "$D/log" 2>&1; echo "exit $?";;
  ops) "$2" -b --factory-startup -t 1 -P test/ops.py -- "$Z" > "$D/log" 2>&1; echo "exit $?";;
  clicks) timeout 90 "$2" --factory-startup -t 1 --enable-event-simulate -p 50 50 1100 750 -P test/click.py -- "$W" > "$D/log" 2>&1; echo "exit $?"; cat "$D/click.txt"; grep -i "error\|Traceback" "$D/log"; return;; esac
  grep -v "^Info\|^$\|^STATUS\|TBB\|Saved\|^Blender\|^Read" "$D/log" | tail -${N:-30}; }
for k in ${K:-ops clicks}; do one 4.2 "$A" $k > out/r4.2-$k.txt 2>&1 & one 5.2 "$B" $k > out/r5.2-$k.txt 2>&1 & done; [ -z "$K" ] && one 4.2 "$A" plan > out/r-plan.txt; wait; for k in ${K:-ops clicks}; do cat out/r4.2-$k.txt out/r5.2-$k.txt; done; [ -z "$K" ] && cat out/r-plan.txt

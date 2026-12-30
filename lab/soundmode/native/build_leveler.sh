#!/bin/bash
# Builds MemLeveler.dll for the app on Linux (needs gcc-mingw-w64-x86-64). Same source as build_leveler.cmd; the same compiler gives the same file.
set -euo pipefail
cd "$(dirname "$0")"; out=${1:-../../../app/sound/MemLeveler.dll}
printf 'EXPORTS\n VSTPluginMain\n main=main_plugin\n' > /tmp/leveler.def
x86_64-w64-mingw32-gcc -O2 -Wall -shared -static -s -Wl,--no-insert-timestamp -o "$out" leveler.c /tmp/leveler.def -lm
sha256sum "$out"

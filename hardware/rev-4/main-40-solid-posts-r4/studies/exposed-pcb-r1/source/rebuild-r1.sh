#!/usr/bin/env bash
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
repo=$(git -C "$src" rev-parse --show-toplevel)
r4="$repo/hardware/rev-4"
pcb="$r4/main-40-solid-posts-r4/layout/LAB-40-solid-posts-r4.kicad_pcb"
out=${1:?Pass a new directory for the review render}
mkdir "$out"
temp=$(mktemp -d)
python3 "$r4/main-40-m2-r3/source/camera-post-review-r1/extract-r1.py" "$pcb" "$temp/geom.json"
kicad-cli pcb export glb --subst-models --include-pads --include-silkscreen --include-soldermask --user-origin 101x78.8mm -o "$temp/host-r4.glb" "$pcb"
blender -b -t 14 -P "$src/render-r1.py" -- "$temp" "$repo"
python3 "$src/compose-r1.py" "$temp" "$out/LAB-40-exposed-PCB-front-and-rear-r1.jpg"

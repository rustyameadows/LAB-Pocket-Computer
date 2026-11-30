#!/usr/bin/env bash
# Run inside a checkout with KiCad, Blender and Pillow installed.
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
repo=$(git -C "$src" rev-parse --show-toplevel)
revision="$repo/hardware/rev-4/main-40-m2-r3"
pcb="$revision/layout/LAB-40-M2-r3.kicad_pcb"
dest=${1:?Pass a new output directory for the two PNGs}
mkdir "$dest"
tempdir=$(mktemp -d)
echo "Render intermediates: $tempdir"
/usr/bin/python3 "$src/extract-r1.py" "$pcb" "$tempdir/geom.json"
kicad-cli pcb export glb --subst-models --include-pads --include-silkscreen --include-soldermask --user-origin 101x78.8mm -o "$tempdir/host-r3.glb" "$pcb"
blender -b -t 14 -P "$src/render-r1.py" -- "$tempdir" "$repo"
/usr/bin/python3 "$src/compose-r1.py" "$tempdir" "$dest"

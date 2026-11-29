# Rebuilding the cartridge

Use the committed R6 Jauch print meshes as the dimensional input. From the repository root, set these paths to a fresh output directory. The archived output folders contain the actual checked STLs and PCB. Rebuild in a scratch directory to preserve delivered revisions.

```bash
REV4=hardware/rev-4
SRC=$REV4/battery-cartridge-r7/source
R6=$REV4/battery-cartridge-r4/studies/jauch-lower-seam-r6
OUT=/tmp/lab-cartridge-r7-rebuild
mkdir -p "$OUT"/{mechanical,electrical,validation,review} "$OUT/png"
python3 "$SRC/geometry-r7.py" "$R6" "$OUT"
python3 "$SRC/depth-sections-r7.py" "$R6" "$OUT"
python3 "$SRC/harness-r7.py" "$OUT"
python3 "$SRC/fasteners-r7.py" "$OUT"
/usr/bin/python3 "$SRC/terminal-r7.py" "$REV4" "$OUT"
/usr/bin/python3 "$SRC/audit-host-r7.py" "$REV4" "$OUT"
kicad-cli pcb drc --format json --schematic-parity --exit-code-violations -o "$OUT/validation/terminal-parity-r7.json" "$OUT/electrical/LAB-40-pack-terminal-r7.kicad_pcb"
kicad-cli sch erc --format json --exit-code-violations -o "$OUT/validation/terminal-erc-r7.json" "$OUT/electrical/LAB-40-pack-terminal-r7.kicad_sch"
blender -b -P "$SRC/render-r7.py" -- "$OUT" "$OUT/png"
python3 "$SRC/review-sheets-r7.py" "$OUT/png" "$OUT"
blender -b "$REV4/battery-cartridge-r4/mechanical/LAB-40-installed-v4.blend" -P "$SRC/installed-view-r7.py" -- "$OUT" "$OUT/png"
```

Geometry and harness use numpy, trimesh and manifold3d. The KiCad scripts use KiCad 10 pcbnew in the system Python. The review sheets use Pillow and DejaVu Sans. The installed views reuse the cartridge-host mechanical scene and render six Harwin springs at the R7 positions. Fine foil details, strain-relief tape, and commercial housing features are simplified envelopes in the review model. The manufacturing and print sources live under electrical and mechanical respectively.

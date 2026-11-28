# Ladybug game films

Poppy Post runs for 428 frames (14.27 s). The first and fourth postal routes show five letter pickups and two deliveries. Polka Parade runs for 448 frames (14.93 s). The first and last gardens show six pickups and two homecomings. Both films are silent 1080 × 1350 H.264 at 30 fps.

The released four-inch R4 camera rig supplies the assembly, the 720 × 720 emissive LCD and twenty front key lenses. The films use different camera edits, recorded D-pad input, and the games' actual RGB565 display callback and RGB888 key-light callback. The ambient exposure settles during the opening. All optical highlights and red spill are drawn on the hardware geometry.

## Reproduce

Build the r2 games in their individual directories with tools/bake.py and tools/build.py. Run tools/check_rules.py in Polka Parade to produce its route plan. Poppy Post generates its plan in tools/build.py. Extract each device ZIP into its own import directory.

Prepare the lighting references using source/rig/prepare_cad.py, Blender and hardware/rev-4/s31-r4/blender/LAB-Pocket-S31-40-r4.blend. The neutral welcome-film camera cache also works. The scene-independent camera crops and edits live in source/render.py.

For each game, run the following after setting GAME to poppy-post or polka-parade, PKG to its extracted device directory, PLAN to its cache/solutions.json, and CACHE to the camera reference directory. The MicroPython build needs framebuf and deflate.

```sh
mkdir -p take proof
MICROPYPATH="$PKG" micropython -X heapsize=12000000 source/record.py "$GAME" "$PKG" "$PLAN" take
python3 source/render.py "$GAME" take "$CACHE" film.mp4
python3 source/check_film.py "$GAME" take "$CACHE" film.mp4 proof
```

The checker decodes every frame, verifies frame timing and silence, compares projected display samples with native pixels, and measures red and white drive on visible lenses. The proof JSON files contain the event timeline with zero-based front key indices. source/check_key_lights.py compares each recorded key against the corresponding exported Studio cartridge. source/check_bus.py checks RGB bus addressing and cleanup on exit.

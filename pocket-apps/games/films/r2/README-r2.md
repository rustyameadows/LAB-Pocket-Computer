# Ladybug game films with synchronized front and rear LEDs

Poppy Post runs for 428 frames (14.27 s). Polka Parade runs for 448 frames (14.93 s). Both are silent 1080 × 1350 H.264 films. The four-inch R4 assembly carries a 720 × 720 LCD, twelve down-facing emitters along the side rails and twenty front key LEDs. Both banks receive one 32-pixel frame per lighting update. Front and rear share the same pickup envelope and the delayed white finish crest.

The recorder samples actual r3 game packages and physical key edges at 30 Hz. The renderer reads each native RGB565 framebuffer and its RGB888 lighting frame. LED1–12 run down the left rail and up the right rail. LED13–32 follow the front keys in row-major order. The shader uses the actual rear diffuser triangles, underside geometry and the measured CAD package positions. A five-point visibility bake accounts for obstruction when projecting each rear emitter onto the table. Emission and spill intensity are render settings.

## Reproduce

Build each r3 game using its tools/bake.py and tools/build.py. Polka Parade also uses tools/check_rules.py to generate its route plan. Extract the matching device ZIP to its own directory. In Blender, load the R4 four-inch assembly and use source/rig/prepare_cad.py to bake the camera references and extract both optical banks. Next use source/rig/bake_transport.py to bake the twelve floor-irradiance tiles.

    blender -b "$CAD" -P source/rig/prepare_cad.py -- "$CACHE"
    blender -b -P source/rig/bake_transport.py -- "$CACHE"

Set GAME to poppy-post or polka-parade, PKG to the extracted package, and PLAN to that game's cache/solutions.json. Use Unix MicroPython with framebuf and deflate, Python with Pillow and NumPy, surfaceless EGL and GStreamer.

    mkdir -p take proof
    MICROPYPATH="$PKG" micropython -X heapsize=12000000 source/record.py "$GAME" "$PKG" "$PLAN" take
    python3 source/render.py "$GAME" take "$CACHE" film.mp4
    python3 source/check_film.py "$GAME" take "$CACHE" film.mp4 proof

The film check decodes every frame, checks LCD alignment, front wave and silence. At pickup and finish checkpoints it compares the encoded frame with two matching reference renders, one using the recorded rear drives and one with those lamps at idle. The proof files report how many decoded pixels show a measurable rear-light change and the errors for both references. source/check_key_lights.py compares all 32 captured channels to the saved Studio cartridge throughout the first garden. source/check_bus.py checks one latch per update for both supported R4 bindings.

# Polka Parade

Lead a daisy-flower parade across three gardens. Steer the mother ladybug to each hatchling marked with red rays. Each one joins the end of the moving line. After the last hatchling, a daisy opens. Bring the head of the parade to the flower to finish the garden. There are four, five and six hatchlings in the three gardens.

Use the Pocket D-pad, browser arrow keys, swipes or on-screen direction buttons. Choose a direction to begin each garden. The parade then marches continuously. It can turn at the next grid crossing and can remember two turns. Avoid the garden edge, black burrs and the moving line. The tail's departing square is safe. A or Start pauses, resumes, retries the current garden or advances a result card. Reloading starts a new session.

## Play and build

Open the standalone HTML in dist for the illustrated version. The editable LAB Studio cartridge uses Studio's 160 × 160 logical canvas. The device ZIP contains separate art banks for 480 × 480 and 720 × 720 square panels. All three editions run the same 30 Hz game rules.

The device kit requires MicroPython with framebuf, json, deflate and a PSRAM-backed heap. Extract it on the Pocket, add the directory to sys.path, and call the following with an initialized PocketPort.
    
    from pocket import run
    run(board, '/sd/polka-parade')

The port provides size, read_keys() and present_native_rgb565(buffer, width, height). The adapter uses two full-frame buffers and a sprite cache. At 720 × 720 the two buffers together occupy about 2 MiB. Actual panel throughput depends on the board driver.

To rebuild locally, run python3 tools/bake.py and python3 tools/build.py. The art build uses Pillow, NumPy, Lato and URW Bookman. The original concept cover and transparent game sprite atlas are in art. src/rules.py and src/draw.py drive all three editions. src/studio.py implements the Studio drawing primitives.

## Key lights

A pickup sends a red ring across the twenty front keys from the pickup's position. A delivery or homecoming adds a soft white ring behind the red. Idle lights distinguish the controls in white and red. The browser's four-by-five light display and LAB Studio use the same color samples as the device.

For the four-inch R4, pass an initialized 32-pixel bus with the board's RGB pixel order configured:
    
    from pocket import run, r4_key_leds
    run(board, '/sd/polka-parade', write_leds=r4_key_leds(pixels))

The adapter updates LED13 through LED32 and preserves the twelve perimeter pixels. A custom port can implement write_key_leds(frame) for a tuple of twenty RGB888 triples in row-major order. The lights are released on exit.

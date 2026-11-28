# Poppy Post

Pepper is a ladybug who delivers letters. Hop between neighboring flowers, collect each sealed envelope, then land on the cottage. A red poppy folds when Pepper takes off. A white daisy or the postbox can be revisited. Each of the six routes has a shortest solution. Deliver in that number of hops to earn a first-class route on the final receipt.

The D-pad makes one hop per press. B undoes a hop. Start pauses; B on the pause card restarts the current route. A or Start advances the cover, instructions and delivery receipts. In the browser, use the arrow keys, X to undo, and Enter to start or pause. You can also tap neighboring flowers, swipe in a direction, and use the buttons below the game. Progress is local to the current play session.

## Editions

The standalone HTML embeds the artwork and shared rules and runs offline. The Pocket package includes both native square panel resolutions and the same rules. The Studio cartridge is editable and uses the existing 160 × 160 LAB Python v0 engine. Its compact ink-run sprites are sampled from the production sheets.

## Running on Pocket

Unpack the device ZIP on a MicroPython device with framebuf, json and deflate. Keep the modules on the import path. Pass the asset directory and the initialized PocketPort to the entry point.

```python
from pocket import run
run(board, '/sd/poppy-post')
```

The board must expose its 480 or 720 square size, a debounced 20-key mask through read_keys(), and a synchronous present_native_rgb565(buffer, width, height) full-frame display binding. The app composites native RGB565 sprites on its own framebuffer, caches the current backdrop, and skips duplicate frames while waiting for input. The 720 edition needs a PSRAM-backed heap for the two full-frame buffers (about 2 MiB together), sprite cache and interpreter. Board-specific panel drivers and physical timing require hardware testing.

## Artwork and builds

The art directory holds the two original transparent ImageGen sheets, the three-way concept illustration and its prompts. Courier cells, left to right, are idle, crouch, rise, glide, land and delivery. Garden cells are poppy, daisy, folded bud, postbox, cottage and envelope. Source sheets are 1536 × 1024 with three columns and two rows.

Run `python3 tools/bake.py` followed by `python3 tools/build.py`. The build uses Pillow, NumPy, Lato and URW Bookman. Python rules in `src/rules.py` drive all editions. The native display list and browser share `src/draw_full.py`. The Studio draw implementation is in `src/draw_studio.py`. The breadth-first search in `tools/check_routes.py` computes the shortest routes used by the receipts.

## Key lights

A pickup sends a red ring across the twenty front keys from the pickup's position. A delivery or homecoming adds a soft white ring behind the red. Idle lights distinguish the controls in white and red. The browser's four-by-five light display and LAB Studio use the same color samples as the device.

For the four-inch R4, pass an initialized 32-pixel bus with the board's RGB pixel order configured:
    
    from pocket import run, r4_key_leds
    run(board, '/sd/poppy-post', write_leds=r4_key_leds(pixels))

The adapter updates LED13 through LED32 and preserves the twelve perimeter pixels. A custom port can implement write_key_leds(frame) for a tuple of twenty RGB888 triples in row-major order. The lights are released on exit.

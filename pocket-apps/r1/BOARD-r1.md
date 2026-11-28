# Pocket Suite r1 on MicroPython

Both device archives run the playground’s app modules on a 480 × 480 or 720 × 720 RGB565 display. Each display has its own antialiased font atlas. The canvas renders glyphs, lines and images in physical panel coordinates. Both full-frame and strip modes produce the same native pixels.

## Install on a board

1. Extract one device archive into an empty directory on your computer. Copy its application modules and entire `type/` directory into a new directory such as `/pocket_apps_r1` on the MicroPython filesystem. The layout of `type/` relative to the modules matters. Keep the board’s existing startup script and drivers.
2. The firmware needs the standard MicroPython modules including `framebuf`, `json` and `deflate` (or compatible `zlib.decompress`). On boards with limited flash, keep the license and the two type files matching the installed panel size. Use source on a compatible MicroPython port, or use the smaller-to-load bytecode modules with a compatible bytecode ABI. This version was built and tested with MicroPython 1.26.1. Check `sys.implementation` at the target’s REPL.
3. Initialize the panel and keypad using the board’s own support package. Bind the resulting driver callbacks through `pocket_config_example.py` or directly in the REPL. The example below assumes that `keypad` and `display` have already been initialized.

```python
import sys
sys.path.insert(0, "/pocket_apps_r1")
from board_port import PocketPort
from board_runtime import run

board = PocketPort(size=720, read_keys=keypad.read_pressed_mask,
                   present=display.present_rgb565)
run(board)
```

`run()` opens the launcher. The arrows select an app and A opens it. Select + Start returns to the launcher. Ctrl+C interrupts the REPL loop. The same setup may be called from the board's own startup sequence after verifying input and display.

## Memory and transport

Use the default full-frame path with a board that can allocate the entire display buffer. The `present` callback receives a single native frame. The alternate `write_row` callback sends native rows synchronously and can swap byte order. When full-frame allocation is impractical, specify a physical strip height and `write_row`.

```python
board = PocketPort(size=480, read_keys=keypad.read_pressed_mask,
                   write_row=display.write_rgb565_row, big_endian=True,
                   strip_height=32)
run(board)
```

| Native display | Full RGB565 buffer | 32-row strip | Optional byte-swap buffer |
| --- | ---: | ---: | ---: |
| 480 × 480 | 460,800 bytes | 30,720 bytes | 960 bytes |
| 720 × 720 | 1,036,800 bytes | 46,080 bytes | 1,440 bytes |

With the packaged release on MicroPython's Unix port, the integration tests use a 1 MiB heap for a full 480 frame and 1.5 MiB for a full 720 frame. Both panel sizes also run on 320 KiB with 32-row strips. These are repeatable host test budgets. Reserve additional memory for actual drivers and their buffers.

The full-frame path draws a scene once. The strip path draws each visible band in turn and can use any height from 1 through the panel height minus one. Sensor values and the camera frame are sampled once per display refresh. A driver must keep a preview buffer stable until that refresh is complete. Smaller strips leave more RAM available but repeat more layout work. Both modes need additional heap for code, fonts, services and drivers. The refresh interval requests redraws as fast as every 33 ms during games and camera use. Physical frame rate depends on panel transfer and drawing speed.

## Peripheral callbacks

| Port argument | Contract |
| --- | --- |
| `size` | Physical square panel width, 480 or 720. |
| `read_keys()` | Return a pressed-key bitmask. Bits 0–19 correspond to physical keys 1–20 in Studio row-major order. The independent key debounce defaults to 12 ms. Set `debounce_ms=0` for hardware that supplies debounced values. |
| `present(pixels, width, height)` | Consume a physical RGB565 buffer of `width × height × 2` bytes. This is little-endian on ESP/RP targets. The driver owns transfer order and must finish using the buffer before allowing the next draw to overwrite it. |
| `write_row(y, data)` | Consume one complete physical RGB565 row before returning. Set `big_endian=True` to emit high byte first. Choose one of `write_row` or `present`. |
| `clock()` | Optional local-time tuple matching `time.localtime()`, with a Monday-zero weekday at index 6. This defaults to the board RTC. The board firmware or companion must set wall time. |
| `uart` | Optional binary link exposing `any()`, `read(n)` and `write(data)`. The adapter reads up to 512 available bytes per poll. Configure the UART or dedicated USB stream and use matching framing and baud at both ends. |
| `battery()` | Optional dictionary with measured `percent` (0–100) and optional `mv`, boolean `charging` and `history`. Return `None` for an unavailable reading. The adapter caches reads for a second and collects up to 90 charge observations at 30-second intervals when the app requests data and the driver omits history. |
| `camera_preview()` | Optional tuple `(width, height, grayscale_bytes)`, one byte per pixel in row-major order, or `None`. The sensor driver converts its own source format. |
| `camera_capture()` | Optional shutter/storage hook. After successfully saving, return `(identifier, (width, height, grayscale_review))`. Keep review pixels stable until replaced. Return `None` or raise `OSError` on failure. |
| `capture_dir` | When preview is available, a writable directory such as `/sd/photos` enables the included PGM writer. The parent must exist. The writer saves sensor-resolution pixels via a temporary file, chooses a unique name and returns a private review image. `review_size=(320, 240)` bounds the review by default. Lower that bound on memory-constrained boards. |

Weather, notifications and communications use the companion protocol. Hardware-specific panel setup, pin assignments and sensor initialization belong to the board-support package for the actual revision.

## Build and verify

Run `python3 build_device.py OUTPUT_DIRECTORY` to build the source archive. Add `--mpy-cross /path/to/mpy-cross` to build bytecode as well. The builder fixes member order, timestamps and embedded source filenames. Each package includes the font data and its license.

To reproduce the device tests, unpack an archive and set the Unix MicroPython port's `MICROPYPATH` to that absolute directory. The port must include `framebuf` and `deflate` or a compatible `zlib`. Run the matching interpreter on these files from the release source. Use a new photo directory path for each invocation.

```text
micropython -X heapsize=3145728 tests/check_board_port.py NEW_PHOTO_DIRECTORY 720 0
micropython -X heapsize=3145728 tests/check_native_bands.py 720 0
micropython -X heapsize=327680 tests/check_native_bands.py 720 32
```

The first script exercises the apps, both RGB565 byte orders, independent key debounce, bounded UART reads, battery caching, and full-image saving with independent review memory. The second prints per-scene SHA-256 digests over every native output byte. Full-frame and strip runs for the same size must match, including the last partial strip. Repeat at 480 and 720. Hardware performance and electrical integration require a physical unit.

For the full matrix, run `python3 tests/verify_device_archives.py OUTPUT_DIRECTORY /path/to/micropython`. It extracts both archives, runs the tests at both physical sizes with full frames and two different strip heights, and compares the outputs. Use `--json FILE` to retain all hashes and heap measurements.

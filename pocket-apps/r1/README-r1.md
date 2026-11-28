# LAB Pocket applications · r1

Twelve apps share the Pocket launcher and twenty physical inputs. Choose **480 × 480** or **720 × 720** for your display. Each app draws directly into the selected panel’s RGB565 pixels, using native-size type, anti-aliased instrument markings and the camera frame’s available detail. Both panels use the same square layout and controls. The Linux playground runs the same app modules as the MicroPython board runtime.

## Open the playground

From the project root, launch the app index in a Linux graphical session. The remaining commands in this guide run from the `r1` directory.

```sh
cd pocket-apps/r1
/usr/bin/python3 playground.py
```

Use system Python 3 with PyGObject, GTK 4, Graphene introspection and Pillow. On Debian or Ubuntu, the corresponding packages are `python3-gi`, `gir1.2-gtk-4.0`, `gir1.2-graphene-1.0` and `python3-pil`. To add **LAB Pocket Playground** to your desktop app menu, run `/usr/bin/python3 install_playground.py` from this checkout.

Select an app in the sidebar, or use **↑/↓** on the Pocket app index to move one item, **←/→** to move one page, and **A** or **Start** to open. On hardware, press **Start + Select together** to return to the index. On the desktop, **Esc** or **App index** does the same.

| Pocket input | Physical key | Desktop keyboard |
|---|---:|---|
| Up / Down | 02 / 07 | ↑ / ↓ |
| Left / Right | 06 / 08 | ← / → |
| A / B | 10 / 09 | Z / X |
| Start / Select | 05 / 04 | Enter / Shift |

The on-screen keypad accepts all twenty positions. Hold a single direction to repeat. Use **1:1** to inspect the panel’s pixels at actual size. The window scrolls if the screen is larger than the preview. **Save PNG** captures the selected physical panel size, even if the preview window has been resized. The default capture folder is `$XDG_DATA_HOME/lab-pocket-playground/captures`, or `~/.local/share/lab-pocket-playground/captures`.

```sh
/usr/bin/python3 playground.py --panel 720 --app clock --capture-dir ./captures
/usr/bin/python3 playground.py --panel 480 --app camera --offline
```

## Apps and controls

| App | What to try |
|---|---|
| **Clock** | Use **←/→** for the digital face with a seconds scale, the analog dial with a date panel, and the 24-hour day grid. **A** toggles 12/24-hour time. The playground uses the host clock. |
| **Weather** | Use **←/→** to switch between current conditions and the forecast. **A** changes °C/°F. **↑/↓** scrolls forecast days. The feed includes its location and update time. |
| **Notifications** | **↑/↓** selects a notice. **A** opens it and marks it read. In the detail view, **↑/↓** scrolls, **A** marks it unread, **→** dismisses it and **B** returns. In the list, **B** toggles the unread filter. |
| **Comms** | **A** opens preset replies and a custom keyboard. Select a preset with **A**, then confirm the send with **A**. In custom text, navigate with the arrows and use **A** to press a key, including **SP**, **DEL** and **OK**. **↑/↓** browses message history. **←/→** pages through long messages. **B** opens link diagnostics from the thread. |
| **Battery** | **←/→** or **A** switches between the gauge and recorded history. The app shows the supplied battery percentage, millivolts and charging state. |
| **Camera** | **←/→** toggles the framing guide. **A** captures an image and opens review. **B** switches between the saved preview and the viewfinder. The viewfinder fits the complete sensor frame and preserves its aspect ratio. The playground shutter saves its 640 × 350 grayscale test chart as a PNG. The board camera adapter owns image capture and storage. |
| **Color Explorer** | **↑/↓** selects red, green or blue. **←/→** adjusts that channel. **A** switches between steps of 1 and 16. **B** cycles presets. Compare the RGB888 hex code with the packed RGB565 value shown below the swatch. |
| **Chronograph** | **←/→** switches between the stopwatch and countdown. **A** starts or pauses. Press **B** during a running stopwatch to take a lap. **B** resets a paused stopwatch or the countdown. Set a stopped countdown from 1 to 99 minutes with **↑/↓**. |
| **Calculator** | Move around the calculator keypad with the arrows and press **A** to enter. **B** deletes. Try `480 × 1.5 =` for `720`. The keypad also has clear, sign and percent. |
| **Key Matrix** | Press physical switches or click the on-screen keypad. Each cell shows its held state and whether it has been tested. The readout shows the last switch and the number of distinct keys tested. |
| **Orbit Pong** | **A** serves, **↑/↓** moves the paddle, and **B** pauses or resumes. The first side to five wins. **A** starts the next match. |
| **Grid Snake** | **A** starts, the arrows steer, and **B** pauses or resumes. Each food pickup adds 100 points. Avoid the walls and your tail. After a collision, **A** starts a new game. |

## Demo inputs, offline use and hardware

**Demo inputs** supplies sample weather, notifications, a simulated battery and an optical test chart. Comms uses a local echo peer. To try it, open Comms and press **A** three times to choose the first preset, confirm it and send. Watch the delivery acknowledgment and echo reply.

**No peripherals** opens an independent session with an empty inbox, disconnected messaging and unavailable sensor feeds. The apps that use local time, buttons or computation still run. App settings and histories are held in session memory. PNG files saved by the playground remain on disk.

The release directory contains the ready-to-copy [source package](release/LAB-Pocket-Apps-device-source-r1.zip) and [MicroPython bytecode package](release/LAB-Pocket-Apps-device-mpy-r1.zip).

The board runs the app source through `board_runtime.py`. Its adapter supplies physical key states and presents frames to the display. Additional callbacks provide RTC time, battery readings, camera preview/capture and companion serial I/O. Use the adapter and pin map for your assembled board’s display and keypad. [Board setup and capability contract](BOARD-r1.md)

## Real weather and companion messages

The optional host weather helper retrieves current conditions and a five-day forecast for explicit latitude/longitude coordinates. Here is an example for Zürich. Save the resulting frame and open it in the playground’s Weather app. Run the helper again for an updated snapshot. Weather data is provided by [Open-Meteo](https://open-meteo.com/). [Forecast API](https://open-meteo.com/en/docs) · [Attribution and usage terms](https://open-meteo.com/en/terms)

```sh
/usr/bin/python3 weather_fetch.py 47.38 8.54 --place Zurich > weather.json
/usr/bin/python3 playground.py --app weather --feed weather.json
```

For physical delivery, the board must expose a dedicated serial endpoint wired to its Companion read/write callbacks. Choose the port for that endpoint and the baud rate set by the board. The Linux helper defaults to 115200 baud. It waits for a handshake and prints the Pocket’s acknowledgment after successful delivery. The example serial path below is a placeholder for your connected board.

```sh
/usr/bin/python3 host_companion.py --port /dev/ttyACM0 weather weather.json
/usr/bin/python3 host_companion.py --port /dev/ttyACM0 notice "Field desk" "Survey ready"
/usr/bin/python3 host_companion.py --port /dev/ttyACM0 send "Ready at the trailhead"
/usr/bin/python3 host_companion.py --port /dev/ttyACM0 listen --seconds 30
```

During `listen`, compose a reply on the Pocket. The host prints each received frame and returns its receipt. For another port speed, place `--baud 921600` before the subcommand. Run the host helper while using the device’s Comms app for two-way exchange.

## Screens and design review

Generate deterministic PNGs at both physical sizes and a contact sheet. The review records the layout changes made after inspecting captures. [Screen design review](design/review-r1.md)

```sh
/usr/bin/python3 capture_screens.py ./screen-review
```

To compare every native RGB565 pixel at both panel sizes with the MicroPython renderer, add `--micropython /path/to/micropython`. This check needs a Unix MicroPython build with `framebuf` and `json`.

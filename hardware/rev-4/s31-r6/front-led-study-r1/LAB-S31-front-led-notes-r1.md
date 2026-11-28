# LAB Pocket front LED study, R1

Open **LAB-S31-front-led-gallery-r1.html** locally. Select either display and mount, then use Placement to see the existing key indicators in amber and the proposed additions in mint. Color wave, Key ripple and Twinkle run the same animation on all four layouts. Click any physical key or choose its number to set the ripple origin. The phase slider freezes all four at the same instant. The lower section of each front is shown at first. Choose Full board to see it with the display.

## What each layout buys

| Layout | Added | Front total | Geometry and use | Estimated added full-white LED drive at 5 V |
|---|---:|---:|---|---:|
| Aligned grid | 25 | 45 | A 9 × 5 matrix. The original indicators occupy alternate columns in the first four rows. Simple row scans, columns and sequencer steps. | 375 mA |
| Woven grid | 49 | 69 | The complete aligned grid plus six staggered points in each of four intermediate rows. Diagonals and expanding rings get four extra vertical steps. | 735 mA |
| Star field | 40 | 60 | Reproducible irregular spacing, extending into the side margins and below the keys. Good for slow twinkles and drifting light. | 600 mA |
| Key triads | 40 | 60 | The original upper indicator plus two lower side lights per switch. Individual key presses can have three-part feedback. | 600 mA |

For animation I would prototype the **woven grid**. The entire 45-pixel aligned grid is a subset, so firmware can switch to that visual layout by extinguishing the staggered rows. For a calmer, constellation-like face, I would choose the **star field**.

## Placement and drive

All additions use the existing 1.10 × 1.10 mm SK6805-EC10-000 package. The host is the S31 R5 PCB under the R6 independent display carrier. The accessory crosses the board edges beside the screen on both sizes. The study uses exposed PCB below its lowest edge, at KiCad Y 114.574 mm on the 3.4-inch and 111.749 mm on the 4-inch. The frame has no electronics or wiring.

The JSON contains front-view KiCad X/Y centres in millimetres for both boards. Existing entries follow LED13 through LED32. Entries under each layout are additions in geometric order. A native-board check reserves each added footprint's full 1.66 mm square envelope, checks front components and silkscreen, rear pads that reach the front, front-layer rule areas including the antenna, board margins, and the carrier/accessory extent. The closest checked separation across the eight maps is 0.473 mm after reserving the footprint envelope. These are placement and emission simulations. Routing, bypass placement, power and physical brightness still need validation for the chosen board.

The netlist already chains twelve rear pixels into the twenty key indicators. LED32 has a free DOUT on pad 4. Extending that output preserves the existing data order and provides a path with no additional processor pin. For the largest option the resulting 81-pixel chain takes about 2.43 ms to shift at 800 kbit/s, plus the reset interval required by the chain. That timing leaves room for 60 Hz animation.

The table uses 5 mA per color at full white as a planning estimate. Controller idle current is approximately 0.3 mA per additional pixel, about 15 mA for the 49-pixel option. The current estimates exclude the existing 32 LEDs and DC conversion losses. Set a total LED current budget in firmware and check the existing TPS61023 switched 5 V supply, its inductor, bypassing and voltage drop with the full board running on battery. Sparse ripples and twinkles can use a small fraction of the full-white current. Preview brightness is illustrative.

## Project references

- Native hosts in `hardware/rev-4/s31-r5/{34,40}`. LED package and timing in `hardware/rev-4/s31-r5/datasheets/SK6805-EC10-000.pdf`, pages 5–8 of the manufacturer drawing.
- Installed carrier and squiggle meshes in `hardware/rev-4/s31-r6/source`. Gallery backplates use the matching front renders in `hardware/rev-4/s31-r6/review`.
- Study sources in `hardware/rev-4/s31-r6/front-led-study-r1/source`. Run `placements-r1.py` with KiCad's Python bindings to regenerate the maps. `build-gallery-r1.py` bundles the maps, photos and controls. `capture-r1.cjs` drives the offline gallery with Playwright to exercise the controls and export comparison frames.

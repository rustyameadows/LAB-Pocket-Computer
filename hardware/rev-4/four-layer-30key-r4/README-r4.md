# Four-inch R4 • four-layer routing trial

The working keypad has **six columns, five rows and 30 tactile switches**. This KiCad project uses the tight-spacing front fit and the four-inch Adafruit #5795 panel. It is a routing prototype. **Fabrication is on hold.**

[KiCad project](layout/LAB-40-30key-4L-r4.kicad_pro) · [Native PCB](layout/LAB-40-30key-4L-r4.kicad_pcb) · [Board render](review/LAB-40-four-layer-front-rear-r4.jpg) · [Prior eight-layer placement and mounting models](../main-40-solid-posts-r4/README-r4.md)

## Measured on the saved board

| Check | Result |
|---|---|
| Switch → isolation diode → scan row and switch → column → pull-up | 30 of 30 complete |
| Front indicator data, LED13 through LED42 | 29 of 29 adjacent links complete |
| Host SDA / SCL to the PCA9555 | Connected / Connected |
| 3V3 regulator output to PCA9555 VDD | Connected |
| Host RGB output to the level shifter | Connected |
| ERC / PCB-to-schematic parity issues | 0 / 0 |
| Remaining KiCad open connections | 168 |
| Other DRC findings | 0 |
| Routed signal layers | Front, In2.Cu (L3), rear. In1.Cu (L2) is reserved for the ground plane. |

KiCad connectivity was checked on the saved and reloaded project. The open-connections report and per-net pad islands identify the unfinished circuits, including the display, camera, processor memory and power distribution. The four-layer trial does not establish compliance with USB, RF, memory timing, regulator transient or thermal requirements. Order files have not been released.

[DRC with schematic parity](validation/drc-r4.json) · [Per-key copper and outstanding nets](validation/connectivity-r4.json) · [Keypad control and power paths](validation/keypad-control-and-power-r4.json) · [ERC](validation/key-matrix-erc-r4.json)

## Front placement

All 30 centers match the fit-print coordinates. Pitch is 12.386 × 13.50 mm. The numbered keys run left to right, then top to bottom. SW1–SW20 serve keys 01–20. SW22–SW31 serve keys 21–30 because SW21 is the existing top-edge power control. Each key uses the original TL3301NF160QG switch, a BAS316 diode and a SK6805-EC10-000 indicator. The twelve rear LEDs bring the device total to 42. The existing PCA9555 supplies IO1_6 for column 5 and IO1_7 for row 4 (both zero-based). Port 1 now mixes inputs, the fifth scan-row output and camera control. Firmware must preserve the other output and direction bits during scanning.

The RP2350B stayed on the front and moved 0.40 mm left and 3.35 mm toward the top in the KiCad front view. The rear contact field, dock keepouts, USB-C connector, camera/display connectors, speakers, external controls and mounting datums retain their prior locations. All 220 checked front support-body outlines fall inside the nominal physical panel outline. Y2 previously extended 2.10 mm past the glass. Its current nearest lower glass edge is 1.00 mm away. The smallest margin anywhere across those 220 checked bodies is 0.45 mm. These are plan-view margins. The physical fit test covers Z height, tolerances, adhesive and flex assembly.

[Same-scale before/after screen edge](review/LAB-40-RP2350-screen-clearance-r4.png) · [Panel envelope audit](validation/panel-coverage-r4.json) · [Mechanical datum checks](validation/visible-datums-r4.json)

## RP2350B bypass

Across the fifteen 100 nF bypasses, minimum-total-distance pairing of supply pins with unique capacitors on the same rail yields a median pad-center distance of 6.045 mm on the prior eight-layer placement and 1.814 mm on the four-layer trial. The longest pairing drops from 15.702 mm to 6.000 mm. Pin 32 and C126 remain the longest pairing. The [local regulator and bypass audit](validation/rp-local-copper-r4.json) checks the pin-to-cap copper islands and the VIN, switching-node, filtered analog supply and feedback connections. A short supply stub, a close ground return, the core-feedback loop and the regulator's high-current loop all require review. Each bypass has a through-via centered on its ground land. Specify filled and copper-capped via-in-pad construction with the assembler. The four-layer count alone does not establish a standard-cost process. A distance measurement alone cannot establish supply impedance. [Per-pin results](validation/rp-decoupling-r4.json) · [Raspberry Pi hardware design guide, power section](../s31-r2/datasheets/RP2350-hardware-guidelines.pdf)

## Test evidence

An ideal-diode scan of the exported electrical netlist exercised 30 individual keys, all 435 two-key chords, all 4,060 three-key chords and one all-keys-down case. All decoded as expected. The board has not been fabricated or powered. [Logical test results](validation/matrix-chord-test-r4.json) · [Bench and pre-order test plan](validation/bench-test-r4.md)

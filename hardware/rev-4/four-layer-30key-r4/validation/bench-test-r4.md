# Four-inch R4 four-layer prototype test plan

## Gates before an order

1. Refill the native board, run ERC, then run full PCB DRC with schematic parity. Require zero opens, shorts, clearance errors and unexplained dangling copper. Check that the production stack, drill diameters, annular rings, filled and capped vias, and component acquisition are accepted by the assembler.
2. Trace all thirty switches to their individual diodes, through the diode to its scan row and from the other contact to its column and pull-up. Check U4 power, reset state and host I²C access. Trace the LED chain from the host through its level shifter, all twelve rear LEDs and all thirty front LEDs. Check power at the driver and at both ends of each string.
3. Review the switching-current loop around U2 pins 62–65 against Raspberry Pi's reference. Check each supply pin, its bypass, the ground via, and the exposed pad as a local current loop. Check the buck inductor, VIN bulk capacitor and core feedback path separately. Confirm a continuous return plane below the host RF and clock routes. Confirm the chosen JLC stack and impedance with its field solver for the actual USB and RF geometries. Inspect the display pixel-clock and camera sample-clock return paths and the longest data traces against their timing budgets.
4. Overlay the actual LCD, carrier, compressed adhesive and flex. Check height at the newly placed parts and use the manufacturing tolerance stack for glass registration. Verify the lens center, camera cable, dock datum, pack lands and side ports against the prior fit prototype.

## First assembled unit

| Test | Procedure | Evidence for passing |
|---|---|---|
| Rails, boot and reset | With the battery disconnected, check for shorts and bring up on a current-limited supply. Probe converter startup and the RP2350 core and 3V3 pins using a short ground spring. Repeat with cold starts, resets and both processors busy. | Correct startup sequence and rail limits from each device's datasheet. Record scope captures at the pins. Both processors boot consistently. |
| Keypad | Preserve unrelated expander bits. Pull one row low at a time, leave the other rows high impedance, then read the six pulled-up columns. Exercise each physical key from both ends of each row. Try same-column pairs, same-row pairs, rectangle triples and long holds. | Exactly the intended keys register. Releases clear, holding keys produces no ghosts or stuck events, debounce handles switch bounce, and camera/LED enable bits remain correct. |
| RGB and peak load | Walk a single color pixel across all 42 LEDs, then animate across the front at the intended refresh rate. Start at low brightness. Step up within the board's verified supply budget while probing the farthest pixel and CPU rails. | Correct position and color through the rear-to-front transition, no resets or spurious pixels, stable power and acceptable regulator temperature at the supported brightness. |
| Concurrent traffic | Run display timing and backlight, stream camera frames, exercise both SD slots, USB and the user processor together. Exercise audio and radio during LED step loads. | Log frame/line errors, SD readback mismatches, USB reconnects, audio noise, CPU resets and supply droop. Verify USB at the intended speed through both the receptacle and the dock. |
| Mechanical fit | Seat the actual screen and camera flex, install the carrier and battery pack, then dock the unit and press the outer keys. Inspect the lower-right glass edge face-on and at an angle. | Glass sits flat, no component or flex is pinched, keys clear the carrier, and the dock and battery seat at their original datums. |

The per-key netlist simulation covers ideal diode behavior. The assembled-unit checks establish contact behavior, timing, electrical margin and physical clearances.

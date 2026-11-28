# Dense front LED layouts · R2

The woven grid and star field both have **341 front pixels** on each panel size. Each design uses the 20 existing key indicators plus 321 SK6805-EC10-000 devices. The original R1 pixel locations are included. The display works on its independent carrier and all LEDs sit on exposed PCB with either mount installed.

| Face | R1 front total | R2 front total | Added since R1 |
|---|---:|---:|---:|
| Woven grid | 69 | 341 | 272 |
| Star field | 60 | 341 | 281 |

The weave puts eight passes in each 17 mm switch-row pitch. Its meandering strands pass through the narrow lanes between switches. Crosswise bands double the sampling across the exposed strips between switch rows. The star field fills the same surface with seeded, irregularly spaced points. Equal counts make it possible to compare the character of each pattern under the same animation.

Open the offline gallery to select the 3.4-inch or 4-inch panel, mount, animation and ripple origin. **Compare with R1** reveals both earlier arrangements alongside their extensions. The preview uses physical package size and illustrative glow.

## KiCad handoff

Extract the entire archive and open the desired `.kicad_pcb` from its `boards` directory. The four placement boards include both host sizes, both patterns, the project footprint libraries, custom STEP models and the host design-rule settings. Standard KiCad models come from the local KiCad installation.

Each added LED is a real board-only footprint. LED33 through LED353 follow the proposed serpentine data order. LED32 DOUT feeds LED33 DIN. The JSON arrays `weave2` and `stars2` are ordered the same way, with front-view KiCad coordinates in millimetres. The originals remain at their previous hardware addresses. Data order can be revised during routing.

The geometry check includes switch bodies, number legends, front-side pads, the RF keepout, both display mounts and board margins. Across both sizes the woven layout has at least 0.82 mm to host obstacles and at least 0.44 mm between LED footprint envelopes. The star field has at least 0.352 mm and 0.465 mm respectively. KiCad reloaded all four boards and each supply, ground and serial data connection was verified. All four returned zero error-severity DRC violations apart from the separately reported unrouted connections. Schematic integration, copper routing and physical tests are outstanding.

## Power and timing

At 800 kbit/s a 353-pixel chain, including the twelve rear pixels, takes 10.59 ms for its color data plus the reset interval. A 60 Hz frame is 16.67 ms. This leaves enough wire time for the previewed effects.

At the part's nominal 5 mA per color, the 321 added LEDs alone would draw roughly **4.82 A of LED drive at full white**. Allow approximately another **96 mA** of typical controller current whenever the LED rail is powered. That makes about **4.91 A at 5 V** before the original pixels and regulator losses. The previews are light-pattern simulations with no electrical brightness cap.

A portable implementation needs a measured whole-board current budget and an aggregate brightness limit. For scale, twelve of the new pixels at full white with the others dark would use roughly 276 mA for the added field, including typical controller idle current. The existing TPS61023 circuit has not been qualified for this field. Confirm power distribution, bypassing, startup and battery-load behaviour before ordering.

The existing manufacturer datasheet is in `hardware/rev-4/s31-r5/datasheets/SK6805-EC10-000.pdf`. The native study sources and gallery sources are in `hardware/rev-4/s31-r6/front-led-study-r2/source`.

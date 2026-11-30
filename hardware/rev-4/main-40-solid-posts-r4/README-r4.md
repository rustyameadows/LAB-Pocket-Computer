# LAB Pocket 4-inch main board R4

R4 is the active 4-inch ESP32-S31 hardware design. Five Würth 97730256330R closed-bottom surface-mount posts carry the display tray and battery cartridge. A separate solder land on the component face supports each post. FR-4 continues beneath every one. [KiCad project](layout/LAB-40-solid-posts-r4.kicad_pro) · [Board renders](review/LAB-40-solid-posts-board-r4.jpg) · [Würth dimensional drawing](references/Wurth-97730256330R-v2.pdf)

## Mounting hardware

| Location | Qty | Board-mounted part | Mating screw and nominal fit |
|---|---:|---|---|
| Screen carrier, H41–H43 | 3 | Würth 97730256330R, M1.6, 2.50 mm high | Finished M1.6 × 1.60 mm small countersunk head. Engagement 1.10 mm, blind-tip margin 0.40 mm. |
| Standard cartridge, H901 and H902 | 2 | Same Würth post | M1.6 × 9 mm, 90° head to match the existing seat. Engagement 1.20 mm, tip margin 0.30 mm. Fits Jauch and Adafruit #328 bases with the standard pocketed shells. |
| Slim cartridge, H901 and H902 | 2 | Same Würth post | M1.6 × 7 mm, matching head. Engagement 0.95 mm, tip margin 0.55 mm. Fits the BatterySpace base and slim pocketed shells. |

Reflow all five posts with the PCBA. Each has a 4.00 mm solder land and four stencil openings. Würth specifies 120 µm minimum paste thickness and a maximum post tightening torque of 0.10 N·m. The carrier and printed pack require a separately validated assembly torque. JLC lists the exact post as C20598615 and returned zero assembly inventory on November 30, 2026. DigiKey listed 22,697 in stock. Request external sourcing of the exact part or arrange separate reflow before ordering. A pegged cross-reference would require a different PCB. [JLC stock record](validation/post-stock-r4.json) · [DigiKey post](https://www.digikey.com/en/products/detail/w%C3%BCrth-elektronik/97730256330R/10056363)

## Screen carrier

The display back sits 3.15 mm above the front PCB, with 0.15 mm of bond thickness between the panel and the carrier. The three locating pockets accommodate the taller closed posts inside the carrier. The screw heads sit flush with the carrier rail. Both existing frame accessories clear it. The PCB camera socket, flex path, keypad, mounting centers and pack springs retain their R3 placements. [Carrier in assembly coordinates](mechanical/screen-carrier-installed-r4.stl) · [Carrier oriented for a fit print](mechanical/screen-carrier-print-r4.stl)

The prototype uses three length-controlled screws. Start with NBK SNZF-M1.6-2-TZB, a 2.00 mm screw with a 2.40 mm diameter, 0.50 mm high head. Have the ends finished off-board to 1.60 ±0.05 mm overall, deburr and gauge them before assembly. An unmodified 2.00 mm screw consumes the entire nominal blind depth. The screws are installed before bonding the panel. Verify clamp-up, a flush head and clearance with an actual panel after reflow. The carrier geometry and screw fits have been checked digitally. [Finished screw drawing](references/front-fastener-r4.svg) · [NBK dimensional data](https://www.nbk1560.com/en-US/products/specialscrew/nedzicom/miniaturescrew/SNZF-TZB/SNZF-M1.6-TZB/) · [Nominal fit checks](validation/mechanical-fit-r4.json)

## Cartridge

The three R7 contact bases, R10 Hills/Dunes and R12 Triple Reed shells, and the R10 pill insert match the restored rear posts. The versioned files in the mechanical folder link directly to those meshes. The two underside case closure screws are M2 × 6. The six existing spring contacts carry power, ground, temperature, charge-rate selection, SDA and SCL. The electrical connection forms as the two mounting screws bring the mated lands to their original 1.50 mm plane. [Current mechanical parts](mechanical/) · [Six-contact positions and nets](../battery-cartridge-r7/validation/contact-datums-r7.json)

## Board verification

All 394 footprint positions, rotations, faces and numbered-pad net assignments match R3. Comparing exported Excellon files removed exactly five 3.00 mm drills. The other twelve drill hits match. KiCad reported zero geometric DRC violations, zero schematic parity errors and zero ERC violations across 29 sheets. This resolves the prior drill under the camera connector. The eight-layer host is at placement stage, with 1,069 open connections and zero tracks or vias. Routing and physical fit verification remain before fabrication. [Mount and drill audit](validation/mount-and-drill-check-r4.json) · [PCB report](validation/drc-r4.json) · [Populated BOM](validation/populated-footprints-r4.csv)

The board views use the native PCB, its post STEP model and footprint positions. Components missing a production 3D model use the preceding review’s package or flex envelopes.

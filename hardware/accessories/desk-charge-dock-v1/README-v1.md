# Pocket 4-inch desk charging dock · V1

A USB-C cable stays plugged into the back of the base. The Pocket slides down two short edge guides until its bottom PCB edge sits on two stops. Two spring contacts in the front lip press against exposed gold lands below the keypad. The weight lands on the PCB edge. The battery shell hangs free.

[Illustrated two-page fit sheet](review/LAB-40-desk-charge-dock-fit-v1.pdf) · [Seated](review/LAB-40-dock-installed-v1.jpg) · [Rear](review/LAB-40-dock-rear-v1.jpg) · [Empty dock](review/LAB-40-dock-empty-v1.jpg) · [Contact lands](review/LAB-40-dock-lands-v1.jpg) · [Unpowered fit body, STL in mm](mechanical/LAB-40-desk-dock-fit-body-v1.stl)

## Mechanical interface

| Feature | V1 nominal geometry |
|---|---|
| Base | 94 × 72 mm, 8.27 mm deck. Device leans back 12° from vertical. |
| Board seat | Bottom board edge 16 mm above the desk. Front guide stops 10.5 mm above that edge, side guides about 12 mm. |
| Location | Two edge stops support the board. A pair of outside guides centers it laterally. The springs seat the PCB against two narrow rear bearing strips. The 2.0 mm front-to-back guide gap accommodates the nominal 1.6 mm board. |
| Battery | Both released smooth covers have a 63.4 × 98 mm outline and an 11.3 mm rear projection. Their lower edge is 20 mm above the board bottom. A hypothetical 18 mm projection on that same outline also cleared. |
| Contact pair | Front face, ground left and +5 V right. Centerlines 16 mm from the respective board edges, 48 mm apart. Both lands are 4 mm wide. Measured upward from the bottom, ground spans 1.75–7.25 mm and power 2.75–7.25 mm. Ground has a nominal 1 mm head start on straight insertion. |
| Dock contacts | Two Harwin S1791-42R contacts on an upright strip, closed bend toward the opening. The proposed travel takes a 4 mm free spring to its 3 mm working height. The two windows expose the contact tips. |
| Rear USB-C | 10.1 × 4.5 mm shell opening, with space underneath for a small USB-C power board and a two-wire run to the contact strip. The render represents the socket envelope. |

The model swept the first 22 mm of insertion against the bare PCB envelope, both covered pack configurations, the deeper shell envelope, both SD socket/card envelopes with 4 mm card projection, and the native USB-C. Each swept solid had zero modeled intersection with the dock body. The released PCB also has clear back-face footprint strips at the two bearing ribs. CAD accounts for nominal rigid geometry. Guide play, assembly tolerances, insertion force, desk stability during keypad presses, and the effects of a connected cable still need physical checks. Spring supports and loaded depth must be checked with a real strip. [Mechanical checks](validation/fit-checks-v1.json) · [Board checks](validation/board-interface-v1.json)

The CAD includes a bottom electronics bay and contact-strip slot. The STL is ready for an **unpowered mechanical fit test**. The electrical insert, its fastening and bottom closure still need detailed design. For a thicker or differently shaped future pack, keep its lower edge at or above 20 mm and check the new envelope. [Harwin contact](https://www.harwin.com/products/S1791-42R) · [Manufacturer drawing](references/Harwin-S1791-42R-drawing-v1.pdf)

## Lower corner and host-board changes

The lower-left corner as seen from the keypad holds the Johanson 2.4 GHz antenna. Its routed board keepout is 7.05 × 7.05 mm. The left land starts 6.95 mm horizontally beyond it. The contact strip ends outside the antenna keepout. Guide plastic is close to the antenna. Compare RF performance while docked and undocked with the cable attached. The GNSS module is at the opposite end of the board. Both SD sockets keep their current locations. [Johanson antenna](https://www.johansontechnology.com/part/2450AT18A0100001E/)

The current released Pocket lacks both charge lands and an isolated dock input. This is a proposal for the next PCB revision. A matching **KiCad footprint** is provided with exposed front copper and mask openings, no paste, and no through-holes. Place its origin at native (101.00, 192.00) mm on F.Cu, orientation 0°. Pin 1 at native x = 77 is GND and pin 2 at x = 125 is DOCK_5V. The reserved ground target is clear of existing front tracks, vias and pads. The power target intersects two front traces, CC2 and VBUS_OK_N. Reroute them, refill copper zones and run full-board DRC when integrating the ECO. [Front contact footprint](electrical/LAB-Dock-v1.pretty/LAB-Dock-front-lands-v1.kicad_mod) · [Release-specific pad audit](validation/board-interface-v1.json)

## Power path

The base presents protected 5 V. Battery charging, system load sharing, charge termination and temperature supervision stay on the Pocket. A dual-input power mux prevents the base and the native USB cable from feeding each other. No software interaction is required to dock.

| Power available | Proposed behavior |
|---|---|
| Neither cable | Pocket runs from its pack; the dock receives no battery power. |
| Powered dock only, Type-C source advertises 1.5 A or 3 A at 5 V | Base enables its current-limited output. The Pocket uses the dock input and its existing resistor-limited charge mode. |
| Dock powered by a default-current source | Base leaves its output disabled. Use a USB-C wall adapter and C-to-C cable whose source advertises at least 1.5 A at 5 V. |
| Pocket USB-C only | Existing USB current advertisement selects the permitted charger input mode. USB data stays on the Pocket port. |
| Both qualified dock and native USB present | The Pocket gives its native USB input priority. The native port's own advertised current determines the charging limit. |

**Base circuit proposal.** A rear GCT USB4110-GF-A feeds a TUSB320LAI sink controller in GPIO mode and a TPS2552DBVR active-low, current-limited high-side switch. A small 3.3 V control supply provides the open-drain pull-up. Use the TUSB320LAI dead-battery sink termination as specified. OUT1 qualifies a 1.5 A or 3 A source; default or detached keeps the switch disabled. Ensure EN is held off through power-up before qualification. At 20.0 kΩ ±1% on ILIM, the TPS2552 data-sheet bounds give roughly 1.19–1.39 A. Include input/output bypass, connector and exposed-contact ESD protection, fault/thermal handling and a qualified startup sequence in the schematic. When powered by a qualified adapter, the vacant contacts may be live. Recess and current-limit them. [Type-C controller](https://www.ti.com/product/TUSB320LAI) · [Current-limited switch](https://www.ti.com/product/TPS2552) · [GCT connector](https://gct.co/connector/usb4110)

**Pocket circuit proposal.** Assign native USB VBUS to TPS2116 VIN1 and DOCK_5V to VIN2, configure voltage-qualified VIN1 priority, and feed the common CHARGE_IN rail from VOUT. Keep the USB connector, CC circuitry, native-VBUS sense and their bypass on the connector side. Move U11 BQ24074 pin 13 and C18 to CHARGE_IN. Move the temperature comparator's supply, its bypass and its R34 pull-up to the charger-side supply after reviewing their domains. Preserve the native USB data path. Retain the pack socket, protected pouch, pack temperature sensing, charge-enable path and charge-current programming. Avoid back-power through logic or status pins. [TPS2116 data sheet](references/TI-TPS2116-v1.pdf) · [BQ24074](https://www.ti.com/product/BQ24074)

**Charger current selection.** Use the mux's open-drain source indication to select the charger-mode signal from the *active* input. A valid native input selects its own USB_HIGH_CURRENT signal. Dock-only selects the local resistor-limited mode after DOCK_5V qualifies. Default and transition states fall back to low current. Do not parallel two actively driven outputs. Native R27 (1.50 kΩ) gives about 1.07 A input limit typical; R26 (1.00 kΩ) gives about 0.89 A programmed cell current typical. Operating the Pocket uses some of the input power, and temperature and system load can reduce actual battery current. The battery-safety limits apply separately to each supported pack.

## Before a powered release

1. Fit an inert Pocket into a printed body with both covers and the SD slots empty and loaded. Check thumb access, wobble, tip resistance, and that reverse insertion cannot reach either energized contact. Repeat with worst-case board thickness and angular insertion.
2. Fit sample Harwin leaves. Check preload, contact sequence, wipe/wear, contact resistance and temperature under load. Confirm the PCB land finish with the fabricator for the intended swap life. Check partial seating, reversed insertion and conductive debris before energizing an unrestricted source.
3. Complete dock electronics and host schematic/layout, including reverse/ESD behavior at the exposed lands, under-voltage switching threshold, current-mode selection, startup and brownout. Re-run ERC, DRC, source-isolation and charge/temperature tests. Measure no backfeed with either or both cables connected and during insertion/removal.
4. Compare 2.4 GHz link performance while docked and undocked. Check GPS operation with the base cable and switching electronics active.

## Rebuilding the study

Use system Python with KiCad pcbnew for source/prepare-render-v1.py and source/check-board-v1.py. The former takes a scratch directory and exports copper/silkscreen geometry plus component position changes. Run source/cradle-v1.py with the same scratch directory using Python with manifold3d, trimesh and NumPy. Run Blender with the repository's battery-cartridge-r4/mechanical/LAB-40-installed-v4.blend as input, source/render-v1.py as the Python script, and the scratch directory as its final argument. Run source/fit-sheet-v1.py with ReportLab and Pillow to regenerate the sheet and comparison. These scripts target the V1 review paths.

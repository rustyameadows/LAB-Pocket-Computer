# LAB Pocket battery pack V2

Two end screws attach a closed battery cartridge to either revised Pocket board. Two separate diagonal screws hold the lid to the tray. Removing the end screws lets the closed cartridge lift straight off. All cell wiring, including the Adafruit factory plug, stays inside.

## Mechanical interface

| Part | Size or part number | Function |
|---|---|---|
| Two board screws | M1.6 × 3 mm Phillips pan head, Accu SIP-M1.6-3-A2 | Clamp the end tabs to the Pocket. Screws remain accessible with the lid on. |
| Two board mounts | Würth 97730256330R, rear SMT, blind M1.6 | 2.50 mm tall. No locating peg or through-hole. The 1.70 mm tab leaves 1.30 mm nominal thread engagement and 0.20 mm nominal bottom clearance. |
| Two lid screws | BelMetric MSP2X4CLZ, M2 × 4 mm Phillips pan head | Close the case against its perimeter rim. Nominal screw tip ends inside the boss and outside the cell footprint. |
| Two captive nuts | BelMetric NR2SS, M2 hex | Slide into internal side-entry pockets before closing the lid. The molded bridges retain the nuts. |
| Enclosure | Two printable solids per cell | Edge relief clears the side-mounted audio jack. Long-side locating lips register the lid. The closed lid has two internal posts that retain the contact board. |

All three cartridges measure **63.40 × 98.00 mm** in plan. V2 adds 8 mm to the earlier 90 mm cartridge length to make room for protected end tabs, captive nuts and the internal connection. The Pocket outline is inherited from each R8 panel design. Mount centers in native KiCad coordinates are (95.0, 88.7) and (101.0, 180.5) mm. The offset keys their orientation. The local CAD origin is native (101.0, 134.5) mm. Local X and Y point opposite their corresponding KiCad axes in rear view.

| Protected cell | Capacity | Cell envelope used, W × L × T | PCB to closed lid | PCB to highest screw head, nominal max profile |
|---|---:|---|---:|---:|
| Jauch 246524 | 4820 mAh typical | 59.5 × 78.5 × 7.9 mm, includes cycled thickness | 14.75 mm | 16.35 mm |
| Adafruit 328, PKCell 785060 | 2500 mAh | 50.5 × 62.5 × 8.1 mm | 15.50 mm | 17.10 mm |
| Adafruit 258, PKCell 503562 | 1200 mAh | 35.3 × 62.3 × 5.3 mm | 12.55 mm | 14.15 mm |

Z is measured from Pocket rear copper. The loose pack starts 1.20 mm above that datum when mounted. The Jauch lead ends terminate on its internal PCB. The assembly drawing uses approximately 24 mm finished insulated leads. Have the pack or harness assembler prepare the protected output leads to length. The other two versions accept the factory two-pin plug in an internal S2B-PH-SM4-TB header. Their side bays store the approximately 100 mm leads. Their rendered cell shapes are dimensional envelopes with illustrative markings. The Jauch render uses the earlier Pocket assembly's detailed pouch artwork.

The floor supports the pouch on its broad face. A thin strip of 3M 9495LE can restrain it on the laminate body. Keep adhesive, the two terminal-board posts, all four screw paths and both nuts clear of the pouch fold and seal. Locate the thin-film temperature sensor against the body and retain it with 3M 5413. The upper clearance is 0.95, 1.50 and 1.35 mm respectively above the maximum modeled pouch before tape and sensor. Check actual cell thickness and swelling allowance at the chosen production temperature and life. The lid closes mechanically. An environmental seal has not been qualified.

## Electrical connection

The old J6 cable socket has been removed from the two V2 host board files. J901–J904 are four individual Harwin S7121-42R spring contacts soldered directly to the Pocket rear copper. The internal pack board is 0.80 mm thick. Four 2.25 × 3.25 mm flat contacts on its underside face the springs through a recessed opening in the plastic. Rigid screw tabs establish the contact height. Installation needs no cable handling.

| Pocket contact | Native KiCad center, mm | Pack land | Connection |
|---|---|---|---|
| J901 | 105.8, 174.2 | K1 | Protected cell positive to BQ24074 BAT |
| J902 | 102.6, 174.2 | K2 | Body-mounted Semitec 103JT-025, 10 kΩ at 25 °C |
| J903 | 99.4, 174.2 | K3 | Cell negative and sensor return |
| J904 | 96.2, 174.2 | K4 | Charge-rate selector. Grounded on Jauch and 328. Isolated on 258. |

Nominal contact pitch is 3.20 mm. Harwin specifies 1.70 mm free height, 1.50 mm working height, 1.20 mm minimum working height and at least 1.2 N per spring at the recommended height. The assembled nominal displacement is 0.20 mm. Four loaded contacts apply at least 4.8 N at 1.50 mm. The two lid posts allow 0.02 mm nominal lift before supporting the terminal PCB. Target the **finished plated wipe surfaces** when gauging installed height. Keep the spring land, contact finishes and wear areas clear of solder on the pack side. Specify selective hard gold over nickel on K1–K4, a minimum 0.76 µm gold target and full pad coverage. Obtain the fabricator's plating-bus and finish approval before releasing panels. Ordinary ENIG prototype boards can be used to check geometry. They do not establish service-life performance.

The Jauch board takes protected positive on W1 and negative on W4. RT1 lands on W2/W3. The two Adafruit boards use internal header pin 1 positive and pin 2 ground, with W2/W3 for RT1. Verify received pack plug polarity before installation. On all three boards the wiring ends above the internal PCB.

R26 is 2.21 kΩ from CHG_ISET to ground. R901 is 1.82 kΩ from CHG_ISET to K4 through J904. With K4 open the nominal charge setting is 403 mA. With K4 grounded the parallel combination gives 892 mA. Including 1% resistors and the TI current-factor maximum of 975 AΩ gives upper settings of approximately 446 mA and 987 mA. The slim setting stays under Adafruit's 500 mA recommendation. R8's existing hardware temperature interlock and charge timer remain part of the system. A short between K4 and ground would select fast charge on a slim pack. Inspect for shorts and verify this fault and contamination behavior before releasing a live pack. The external contacts can be energized when the closed pack is off the board.

## What is verified

The validation directory contains KiCad reports for each board, schematic-to-pad checks, a connectivity walk across physical tracks and vias for the battery interface, STL manifold checks and Blender assembly intersections. Both full Pocket host boards still report the 499 unrouted items already present in their R8 donors. The dedicated internal PCBs have zero unconnected items. The new host spring circuits have copper paths to the charger as recorded in system-check-v2.json. The deliverable is a prototype design.

A first physical fit check should use the matching inert dummy, empty pack and unpowered PCB. Check screw bottoming, lid-post capture, driver access, SD extraction, USB plug access and pad witness marks with the tabs seated. Establish actual clamp torque without bending the bare Pocket PCB. Before connecting a pouch, use a current-limited battery simulator and temperature resistors to verify contact polarity, charge rate on each version and temperature inhibit for open, short, cold and hot. Measure voltage drop and peak current against the installed cell rating under the display, LEDs, speakers and expansion loads. Full-system load margin, vibration/drop, thermal rise, swelling, assembly tolerances, cycle life and physical charging remain untested.

## Files and sources

Each panel folder under electrical contains the complete V2 host schematic and board. The three internal-terminal projects at its root are separate two-layer pack PCBs. The mechanical directory contains editable Blender assemblies for both Pocket sizes, tray and lid STLs and inert cell gauges. The OpenSCAD master uses the seated assembly coordinate system. Place each STL on the print bed in the slicer. For a fit print, use the lid's broad outer face against the bed and the tray cavity facing up. Inspect the underside contact recess and nut traps after removing supports. Optical renders show the probe contacts in their free or loaded shape according to assembly state.

Baseline project libraries are shared with hardware/rev-4/s31-r8. Rebuild mechanical geometry with build-mechanical-v2.py and OpenSCAD. Use KiCad's Python interpreter for electronics-v2.py, pack-schematics-v2.py and verify-system-v2.py, in that order. Run render-system-v2.py on the corresponding R8 .blend with LAB_PACK set to jauch, adafruit or slim. It uses the generated board copper and mask as well as the actual R8 device components.

Component drawings are archived under references. Manufacturer product pages for the two smaller cells also specify their application charge limits. [Adafruit 328](https://www.adafruit.com/product/328) · [Adafruit 258](https://www.adafruit.com/product/258) · [DigiKey 258](https://www.digikey.com/en/products/detail/adafruit-industries-llc/258/5054544) · [Adafruit plug pinout](https://cdn-learn.adafruit.com/downloads/pdf/circuit-playground-lesson-number-0.pdf) · [Mount screw](https://www.accu.co.uk/phillips-pan-head-screws/65361-SIP-M1-6-3-A2)

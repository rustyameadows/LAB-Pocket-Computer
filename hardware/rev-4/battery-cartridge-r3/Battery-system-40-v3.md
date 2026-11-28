# LAB Pocket 4-inch · Battery pack V3

The 4-inch Adafruit 5795 and Seeed OV5640 autofocus camera retain their optical registration. The camera, flex slot and display connector use the V2 geometry. The installed Blender scene measures the lens pupil against the center of the illuminated 71.93 mm square. Both centers project to the same point on the board, at native KiCad (101.000, 68.235) mm.

## Rear layout

Both speakers moved 6.50 mm toward the top edge. LS1 and LS2 sit 18.00 mm either side of the vertical centerline at native Y = 50.50 mm, the same row as LED1 and LED12. The line-in socket moved up one bay. Its center lies halfway between the first two LED rows, at Y = 62.50 mm. The power slider operates from the upper-right edge when looking at the rear. The camera head has 1.265 mm nominal plan clearance to the top of the cartridge using the reserved optical-head envelope. The two expansion sockets remain accessible at the top. Both microSD sockets and USB-C remain at the bottom.

The 63.40 × 98.00 mm pack moved 11.50 mm toward the speakers. A flat 1.30 mm perimeter rim seats directly on the rear solder mask. Its underside is relieved by 3.10 mm inside the rim for populated components. The outward face rolls into the sidewalls on a 2.40 mm radius. The two through-screw columns carry mounting force around the pouch. Both screw axes are on the longitudinal centerline. There are no external wires or open screw channels.

| Protected cell | Nominal capacity | Modeled cell envelope, mm | Projection from rear solder mask | Top mounting screws |
|---|---:|---|---:|---|
| Jauch 246524 | 4820 mAh | 59.5 × 78.5 × 7.9 | 15.25 mm | 2 × M1.6 × 14 |
| Adafruit 328 / PKCell 785060 | 2500 mAh | 50.5 × 62.5 × 8.1 | 15.25 mm | 2 × M1.6 × 14 |
| Adafruit 258 / PKCell 503562 | 1200 mAh | 35.3 × 62.3 × 5.3 | 13.25 mm | 2 × M1.6 × 12 |

The installed heights include the lid and the top fasteners. They exclude the PCB, display and front controls. The Adafruit 2500 mAh cell saves area but needs the same enclosure depth as the Jauch. Above the modeled maximum envelopes, the nominal central lid clearances are respectively 1.50, 1.48 and 2.10 mm before sensor, adhesive and assembly tolerances.

## How it goes together

1. Put the contact board into the tray with its gold lands facing the underside window. The Jauch's protected leads terminate on its internal board. Both Adafruit packs plug into their internal PH socket. Secure the film thermistor against the pouch body and keep the leads in the molded cavity. Use the corresponding cell-specific lid and tray as a pair.
2. Slide the two M2 nuts into the lid's internal pockets, then close the lid. Two M2 × 8 mm DIN 965 screws enter from the underside. Their heads are recessed 0.31 mm above the PCB seating plane. They keep the cartridge closed when it is off the device.
3. With the Pocket unpowered, place the cartridge's contact end toward USB-C. Align the four recessed lands with the four spring fingers. Two M1.6 DIN 965 screws enter from the rounded outward face and thread into rear-soldered Würth 97730256330R blind standoffs. The heads sit 0.05 mm below the lid's flat face. Nominal thread engagement is 1.25 mm with 0.25 mm to the blind bottom. Use the length for the specific case. The two head diameters assumed are 3.0 mm for M1.6 and 3.8 mm for M2, with a 90° seat.
4. At full seating the pack's finished lands sit 1.50 mm above rear copper. They compress each 1.70 mm free-height Harwin S7121-42R spring by 0.20 mm. The four contacts are protected positive, temperature, ground and charge-rate select. Removing the two long mounting screws lifts the closed assembly as a unit. The two underside screws are only accessible once it is off the host.

Use the contact end as the assembly orientation reference. The two mounting screws alone do not enforce orientation. The case is screw-closed. An ingress rating has not been established.

## Electrical and mechanical status

The KiCad host is a local prototype layout. The battery circuitry has continuous copper paths through the contacts to the charger. The two expansion signals detoured around the line-in mounting peg also pass a physical copper connectivity check. The error-severity DRC has zero physical violations and **499 inherited unconnected items**. Additional routing is required before ordering the full board. Each small internal terminal PCB is the corresponding validated V2 electrical design.

All nine exported meshes are closed, single solids. Solid intersections between the tray, lid and maximum cell gauge measure zero volume for all three variants. A separate check compares both shells against the populated Blender assembly, including modeled leads and optical alignment. Fit a printed inert cell and an unpowered PCB first. Confirm screw bottom clearance, rail seating, actual pouch and harness clearance, and four contact witness marks. The SMT post strength, allowed installation torque, charge interlock, spring resistance and thermal performance still require physical verification. The exposed lands of a detached live pack can supply current. Use a current-limited simulator for the initial electrical check.

## Review files

The review directory contains the orthographic rear, pack removed, underside, profile, upper controls and lid-off photographs. The installed Jauch assembly is an editable, packed Blender scene. The mechanical directory contains the three cell-specific pairs of STLs and their inert gauges in millimeters. The OpenSCAD master uses the assembled board datum. Drop each individual part to the print bed in the slicer.

The repository build uses the four-inch R8 populated Blender scene and V2 host as inputs. Build the PCB with KiCad's Python interpreter and source/board-v3.py. Run source/build-mechanical-v3.py with OpenSCAD, then source/check-meshes-v3.py and source/check-mating-v3.py. Run an error-severity JSON KiCad DRC into validation/board-drc-v3.json before source/check-board-v3.py. Run Blender on the donor file with source/render-v3.py and set LAB_PACK to jauch, adafruit or slim. The other panel size stays on its earlier revision.

The host library and its component datasheets are in electrical. Cell, sensor, spring, standoff, nut and fastener drawings are in references. Mounting screw length is measured over the head. Verify maximum head diameter and length on the purchased screws before a live fit. [M1.6 × 14 screw](https://www.accu.co.uk/phillips-countersunk-screws/411129-SIK-M1-6-14-A2-BL) · [M1.6 × 12 screw](https://www.accu.co.uk/phillips-countersunk-screws/65870-SIK-M1-6-12-A2) · [DIN 965 fastener drawing](https://www.aspenfasteners.com/content/pdf/Metric_DIN_965_spec.pdf)

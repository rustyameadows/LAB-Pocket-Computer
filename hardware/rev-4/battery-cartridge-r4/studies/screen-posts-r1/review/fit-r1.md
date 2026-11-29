# Four-inch screen carrier with locating posts · R1

The 4-inch Adafruit 5795 panel sits on its existing side strips. Three steel posts solder to the front of the PCB. Recesses on the underside of the carrier engage the posts before the screws go in. All three screw tabs project into the space under the panel. The sculpted and flat accessories still attach independently.

## Try the printed parts

Open the two-object P1S project. It contains the revised PCB front half and the carrier. Use the previous printed rear half, registration pins and screen dummy. The previous printed front has no posts. The carrier is already oriented with its panel-bonding face on the plate.

1. Put the printed board face up with the keypad toward you. Turn the carrier over after removing it from the build plate. Its open rail faces the keypad and clears the display ribbon.
2. Set the upper pair of pockets over the posts, then lower the left-hand pocket. The carrier should settle under finger pressure. The underside has a round locating pocket, a short horizontal slot, and a looser third pocket. Three small rests around the rails have 0.08 mm nominal relief below them to limit rocking and local flex.
3. Dry-fit the dummy first. To test fastening, start three M1.6 × 3 mm, 90° flat-head screws, then snug them lightly. Ø1.32 mm pilots in the printed posts serve a single fit trial. The device uses threaded steel. Verify each head sits below the rail face with a straightedge before placing any glass.
4. On the device, fasten the carrier, route and connect the display ribbon, then bond the panel back to the two side rails with four die-cut strips. The screws are under the bonded panel, so servicing the carrier requires releasing that bond. Make the bond last.

## Stack in millimetres

| Feature | From the rear face of the PCB | Above the front face of the PCB |
| --- | ---: | ---: |
| PCB front | 1.60 | 0.00 |
| Top of metal post and pocket seat | 3.60 | 2.00 |
| Top of selected screw, nominal envelope | 4.44 | 2.84 |
| Carrier panel-bonding face | 4.60 | 3.00 |
| Panel underside, including 0.15 mm bond allowance | 4.75 | 3.15 |
| Cover glass top | 6.21 | 4.61 |

The rail keeps the previous 72.33 × 76.48 mm outline and 0.82 mm section. Three inward tabs give the carrier local clamping thickness. At nominal dimensions each screw head sits 0.16 mm below the rail and 0.31 mm below the panel back. Its tip enters the PCB hole by 0.16 mm. The spacer's Ø1.9 mm locating peg enters that hole by 0.70 mm. The screw and peg both stop inside the board. The commercial spacer has ±0.10 mm height tolerance. Measure actual stand-off, panel bond thickness, head seating, and printed pocket fit on a sample. The visual screw and post models use simplified thread envelopes.

## Parts and layout

| Quantity | Item | Reference |
| ---: | --- | --- |
| 3 | Würth 9774020633R, M1.6 × 2.0 mm steel SMT spacer with locating peg | [Manufacturer drawing](../references/Wurth-9774020633R-r1.pdf) |
| 3 | Aspen ME122-016035X3, M1.6 × 3 mm 90° flat head, PZ0 | [Screw drawing](../references/Aspen-ME122-016035X3-r1.pdf) |
| 4 | LCD bond strips, 2 × 12 mm each | Existing panel mounting system, 0.15 mm modeled installed allowance |

The KiCad board variant places H41 at (84.5, 36.5), H42 at (134, 36.5) and H43 at (69.5, 98.0), in native board coordinates. The lower-right region carries circuitry and the upper-left region overlaps the rear power switch. Offsetting the tabs avoids moving components. The right-side rest uses the established bearing area and requires no pad or hole.

## Checks

- The watertight carrier fits the revised printed front after flipping it off the plate, with zero modeled interference. The assembled carrier also clears the latest flat R2 and sculpted R5 frame meshes.
- Blender checked the carrier against 391 objects whose bounds overlap its bounds in the populated board assembly, including the folded display ribbon. No intersections were detected.
- Bambu Studio sliced both parts on one P1S plate using a 0.4 mm nozzle, Generic PLA, textured PEI, and 0.12 mm layers. The estimate was 1 h 9 min and 18.5 g.
- This is a mechanical trial on the existing placement board. Baseline and revised KiCad error-level reports each count 499 unconnected items. The revision introduces three hole-clearance flags, one inside each Würth footprint. Its recommended Ø4.0 mm annulus ends directly at its own Ø2.1 mm unplated hole. The project asks for 0.20 mm copper clearance from holes. No other new error-level geometrical violations appeared. Confirm the annular pad and hole treatment with the board manufacturer before releasing production files.

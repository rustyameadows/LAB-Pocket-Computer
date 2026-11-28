# LAB Pocket S31 R6 · Independent display carrier

The black carrier is part of the device. It holds the panel on the R5 host PCB during normal use. The coral squiggle is a separate, passive accessory. Each Blender assembly opens with the accessory hidden and the display, ribbon, battery, and carrier installed. Enable collection **07 · Optional squiggle accessory** to see the trim.

[Matched front, rear, and angled views](review/LAB-S31-split-display-gallery-r6.html) · [3.4-inch assembly](blender/LAB-S31-34-independent-display-r6.blend) · [4-inch assembly](blender/LAB-S31-40-independent-display-r6.blend)

## Assembly

1. Fit the LCD to the **carrier alone**. Slide the glass face down into the open upper end and guide the LCD ribbon between the lower stops. The front rim overlaps 0.82 mm of the inactive glass perimeter. The four rear rail ledges capture the panel chassis. Two short strips of the project's 3M 5413 tape across the upper lands and metal LCD back close the entry end.
2. Connect the ribbon at J601 and close the latch. Align the carrier post with the R5 PCB cutout. Seat the four carrier hooks on the board. The carrier, panel and electrical connection now form the complete display installation. The 3.4-inch visible area retains its 6.76 mm optical inset. The 4-inch panel is the non-touch Adafruit 5795.
3. To add the squiggle, lower it straight over the display and press at its four side catches. Its feet bear on the carrier. The face underside clears the glass by 1.34 mm and the lowest accessory feature is 0.82 mm above the front PCB surface.
4. To remove it, ease the **coral** catches outward at the sides while lifting the trim. Leave the black PCB hooks seated. The carrier, both tape tabs, screen and connected ribbon stay in place.

## P1S print files

Each job prints one part at 100% scale. The sliced files use a P1S, 0.4 mm nozzle, Generic PLA, textured PEI plate, 0.20 mm first layer and 0.12 mm subsequent layers. Both colors in the renders are for identification. The files use one filament per print. Clean any brim and support from the rails and catches before fitting.

| Part | Ready to print | Editable Bambu Studio project | Standalone mesh | Studio estimate |
| --- | --- | --- | --- | --- |
| 3.4-inch carrier | [Sliced plate](print/LAB-S31-34-lcd-carrier-P1S-r6.gcode.3mf) | [Project](print/LAB-S31-34-lcd-carrier-P1S-r6.3mf) | [STL](print/LAB-S31-34-lcd-carrier-print-r6.stl) | 19 min · 1.78 g |
| 3.4-inch squiggle | [Sliced plate](print/LAB-S31-34-squiggle-accessory-P1S-r6.gcode.3mf) | [Project](print/LAB-S31-34-squiggle-accessory-P1S-r6.3mf) | [STL](print/LAB-S31-34-squiggle-accessory-print-r6.stl) | 18 min · 3.72 g |
| 4-inch carrier | [Sliced plate](print/LAB-S31-40-lcd-carrier-P1S-r6.gcode.3mf) | [Project](print/LAB-S31-40-lcd-carrier-P1S-r6.3mf) | [STL](print/LAB-S31-40-lcd-carrier-print-r6.stl) | 20 min · 1.99 g |
| 4-inch squiggle | [Sliced plate](print/LAB-S31-40-squiggle-accessory-P1S-r6.gcode.3mf) | [Project](print/LAB-S31-40-squiggle-accessory-P1S-r6.3mf) | [STL](print/LAB-S31-40-squiggle-accessory-print-r6.stl) | 16 min · 3.25 g |

## Verification

Both carriers retain the R5 PCB seating and alignment. The existing R5 printed PCB sections and LCD blanks fit these datums. Checks on the bare carrier cover the LCD insertion path, its folded ribbon, positive retention across both faces and sides, and the lower stops. The upper tape closes the slide-in direction. Separate checks cover interference against both populated host assemblies, the accessory latch engagement and the accessory lift path with the catches deflected. The four print meshes are closed solids. Bambu Studio reopened and sliced each one individually and the archived G-code checksums passed. Clip force, wear, and electrical operation still require a physical build. The R5 electrical layout is the host for this mechanical revision.

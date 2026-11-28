# LAB Pocket S31 R5 · Integrated display frames

[Mounted comparison and seven views](review/LAB-S31-squiggle-gallery-r5.html) · [3.4-inch KiCad board](34/LAB-Pocket-S31-34-r5.kicad_pcb) · [4-inch KiCad board](40/LAB-Pocket-S31-40-r5.kicad_pcb) · [3.4-inch Blender assembly](blender/LAB-Pocket-S31-34-r5.blend) · [4-inch Blender assembly](blender/LAB-Pocket-S31-40-r5.blend)

## Optical placement

The square aperture and four repeated waves share the center of the active pixels. The wave follows the two-swells-per-edge profile of the project's display fit study. Both panels are non-touch. The 4-inch carrier fits the Adafruit 5795 LCD and its 1.46 mm body.

| Nominal dimension | 3.4-inch · 5825 | 4-inch · 5795 |
| --- | ---: | ---: |
| PCB width × height | 74 × 154.295 mm | 80 × 163.765 mm |
| Active pixels, physical width | 60.48 mm | 71.93 mm |
| Frame opening | 61.18 mm | 72.63 mm |
| Maximum frame width and height | 79.74 mm | 87.03 mm |
| Maximum extension beyond each PCB side | 2.87 mm | 3.52 mm |
| Active-image inset from left, right and top PCB edges | 6.76 mm | 4.035 mm |
| Wave width, narrowest to widest on each side | 7.94–9.28 mm | 5.86–7.20 mm |
| Bezel face above front PCB surface | 6.60 mm | 6.17 mm |

On the 3.4-inch board, the panel and its connector move 1.055 mm right and 1.085 mm toward the keys. Four nearby parts move by 0.25–0.50 mm to clear the connector courtyard. The keypad, battery, rear camera and its flex retain their R4 positions. The smaller panel's new optical center is 1.51 mm diagonally from the rear lens axis. On the 4-inch board the optical center already sits on the board centerline and the rear lens axis. The 0.35 mm window allowance surrounds all four edges of both active images. The four-sided optical inset uses the square display region at the top of the PCB. The separate gap to the keypad follows the established key placement.

## Mount and service

[Rear view and mounting sections](review/LAB-S31-carrier-sections-r5.png)

Each printed bezel carries the LCD in four short slide rails. Two stops straddle the ribbon exit. Two approximately 4 × 7 mm strips of the project's [3M 5413 polyimide tape](datasheets/3M-5413.pdf) bridge the upper carrier lands and metal LCD back. They secure the open entry end and peel away for panel replacement.

Four integral hooks capture the 1.60 mm PCB at its sides. Separate fixed seats set the installed height and leave the spring arms free to flex. Each catch reaches 0.55 mm under the PCB. A tapered 1.70 mm indexing post enters a 2.30 mm unplated circular cutout under the upper left of the assembly. It controls sliding along the board. The front shows a continuous coral face with rounded edges and a straight square window. The carrier maintains the R4 nominal 3.15 mm gap under the panel.

1. Place the bezel face down. Slide the LCD, glass down, through the open upper end. Guide its ribbon through the gap between the lower stops. Seat the chassis against the stops.
2. Bridge each upper land to the metal back with tape. Seat the ribbon in J601 and close the latch while the assembly is tilted. Align the post with the board cutout, then ease the four edge catches over the PCB.
3. To remove the module, release the catches and lift only far enough to reach J601. Open the latch and withdraw the flex before lifting the module away.

The host cutout and four PCB contact lands are part of R5. The existing R4 solid hand model has a fixed screen. Use the R5 fit gauges for a physical trial. KiCad User.1 displays the trim perimeter and User.2 displays the four front seats.

## P1S fit trial

[Two editable frames on one plate](print/LAB-S31-integrated-frames-P1S-r5.3mf) · [Pre-sliced white PLA plate](print/LAB-S31-integrated-frames-P1S-white-r5.gcode.3mf) · [Matching LCD blanks and PCB fit sections](print/LAB-S31-frame-fit-gauges-P1S-r5.3mf)

The frames print face down at 100% scale on a textured PEI plate with a P1S 0.4 mm nozzle. The project uses Generic PLA, 0.12 mm layers, four walls and removable supports. Bambu Studio estimates **37 minutes and 8.06 g for both frames together**. Clear the brims and support from the rails, locating post and edge catches before fitting the blanks. On the separate gauge plate the two PCB sections are 1.60 mm thick, with the R5 cutouts and the original camera pass-through. Each LCD blank matches its chassis thickness and has a shallow recess marking the pixels.

Both frame STLs are closed solids. Nominal fit checks cover the LCD and ribbon insertion path, PCB thickness, populated assembly and copper-pad clearance at the seats. The smallest measured distance from a landing to a pad bounding box is 0.75 mm on both hosts. Both KiCad designs pass electrical rules, placement DRC and schematic parity. The boards still need routing. Printed clip force and fatigue, fit with actual panels, ribbon access and tape retention still need a physical trial.

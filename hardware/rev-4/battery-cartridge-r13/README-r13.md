# LAB Pocket 4-inch · Dunes battery cartridge R13

The flat base carries both board-mount sleeves and both shell-closure nut holders. All four grow upward in the print. The lid lifts straight off and has only shallow seats beneath the two pill pockets. The board screws clamp through the sleeves. The cross screws hold the pack together even when it is off the Pocket.

![Lid and base interiors](review/LAB-40-Dunes-open-r13.jpg)

## Choose a pair

| Cell | R13 base STL | R13 Dunes lid STL | Depth | Board screws |
| --- | --- | --- | ---: | --- |
| Adafruit #328 | adafruit328-contact-base-r13 | standard-dunes-lid-r13 | 13.55 mm | 2 × M1.6 × 9 |
| Jauch | jauch-contact-base-r13 | standard-dunes-lid-r13 | 13.55 mm | 2 × M1.6 × 9 |
| BatterySpace 325085 | batteryspace-contact-base-r13 | slim-dunes-lid-r13 | 11.80 mm | 2 × M1.6 × 7 |

Use the R13 lid and R13 base together. All versions take the same two R10 pill inserts and mate with the six existing contacts and two M1.6 posts on the R4 Pocket. The pack retains its established thickness and Dunes exterior.

## First assembly with a dummy cell

1. Place the appropriate inert dummy in the tray and check that it seats between the printed features. On a populated pack the terminal board and harness live in the tray.
2. Drop two M1.6 DIN 934 hex nuts into the open slots. Each nut stands on edge with its threaded hole facing the opening in the shell wall. The printed flats keep it from turning.
3. Lower the lid straight down. Insert two **M1.6 × 4 mm DIN 965 countersunk screws** through the walls and into the nuts. On the standard lid one enters each short end. On the slim lid the lower screw enters the long side to clear the longer pouch. Screw length includes the head.
4. Place the closed pack on the board. Insert the two board screws listed above through the pill pockets into the existing Würth posts. Fit the pill inserts after checking assembly and removal.

[Closure cross-section](review/LAB-40-Dunes-closure-section-r13.png) · [Closed shell](review/LAB-40-Dunes-closed-r13.jpg) · [Closure screw drawing](references/Aspen-M1p6x4-closure-r13.pdf) · [Nut drawing](references/Aspen-DIN934-hex-nut-r13.pdf)

## Print and fit checks

The editable and pre-sliced P1S plates contain the **Adafruit base and standard Dunes lid**. The base prints flat, the lid leans 65° on its short edge, and manual tree supports touch the lid only. The plate uses Generic PLA, a 0.4 mm nozzle, 0.16 mm layers, the earlier short-edge plate's speeds, and no brim. Bambu Studio estimates 2 h 7 min and 36.4 g.

The exported toolpaths have zero base support extrusions and zero brim extrusions. The sliced project reports zero mesh repairs. CAD checks cover the R4 board, screw and nut insertion, shell removal, cell and harness space, terminal PCB, contacts and screw lengths. The tightest housing clearance is on the BatterySpace version. Its lower lug clears the modeled cell by 0.80 mm, and its worst-case modeled screw tip clears the cell by 1.68 mm. Print tolerances, nut seating, clamp strength and how cleanly the supports release still need a first physical fit with the dummy.

[CAD fit results](validation/fit-r13.json) · [Sliced plate checks](validation/plate-check-r13.json)

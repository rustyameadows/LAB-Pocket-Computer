# 4-inch Pocket · interchangeable display frames R1

Both accessories fit the hidden bonded tray and Adafruit 5795 on the 4-inch V4 board. The display, tray and display cable form a complete working assembly before a frame is fitted. Four small steel tabs beside the glass provide the shared interface. Either printed frame drops over them. To remove it, hold the board and lift both sides of the rim evenly with your fingertips.

| | Flat squiggle | Sculpted wave |
|---|---:|---:|
| Parent design | 4-inch R6 squiggle face | Original Opal outline used for the printed frosted wave |
| Outside width × length | 87.03 × 87.03 mm | 88.26 × 93.19 mm |
| Highest point above glass | 1.85 mm | 5.89 mm |
| Opening | 72.63 mm square | 72.93 mm square |
| Front-facing active display | 71.93 mm square | 71.93 mm square |
| Closest lip above glass | 0.65 mm | 0.65 mm |
| Print orientation | Visible face down | Crown up |
| P1S estimate, including preparation | 21 min, 4.1 g | 51 min, 14.1 g |

The flat face preserves the original profile. The sculpted version follows the printed wave's lobes, with height and section varying around the perimeter. A skirt follows the asymmetric display package, with a local tunnel and an outer wall across the lower flex. Both accessories are passive. The render colors identify the two shapes. Both print projects select white Generic PLA.

## Hardware

| Item | Quantity | Specification |
|---|---:|---|
| Axially magnetized discs | 4 per frame, 8 for the pair | Supermagnete S-03-02-N, Ø3 × 2 mm, nickel plated, N48. See [manufacturer sheet](references/S-03-02-N-r1.pdf). |
| Steel tabs | 4 per board | Custom, magnetic low-carbon sheet, nominal 2.00 × 6.00 × 0.50 mm. AISI 1008 or 1010. Deburr both faces. See [1:1 DXF blank](cad/steel-tab-2x6-r1.dxf). |
| Pressure-sensitive adhesive film | 4 per board | 3M 9495LE, nominal 0.17 mm. Trim within the tab outline. See [technical data](references/3M-9495LE-r1.pdf). |
| Magnet retainer | Small amount per pocket | Prototype choice 3M DP100 Plus Clear. See [technical data](references/3M-DP100-Plus-Clear-r1.pdf). Test its bond to the actual filament and magnet finish. |

## Assembly

1. Open the appropriate 3MF in Bambu Studio. Both use the P1S with a 0.4 mm nozzle, 0.12 mm layers and the textured PEI plate. The flat part prints face down without support. The sculpted part uses removable, build-plate support under its overhangs. Clear the slot mouths and seats. Dry-fit a disc before bonding anything.
2. With the accessory off the board, feed each magnet flat into its **inward-facing slot**, toward the outside of the rim. Seat it at the blind outer end, apply adhesive to retain it, and keep the bearing surfaces clean. The room-temperature adhesive cures with the whole accessory off the device. Check all four discs are captive before fitting. A 0.48 mm printed floor separates each magnet from its steel tab.
3. Bond the four steel tabs to the bare PCB side strips. Their long edges run along the device. Tab centers are **1.25 mm in from either PCB side** and **26.265 mm or 65.265 mm down from the top PCB edge**. The tab's outside edge lands 0.25 mm inside the board. Transfer placement can use the flat frame's four seats to hold the tabs with the protective liners still on. Dry-align the clear opening with the active display and check all four coordinates. Remove the liners, press over the four seats, then allow the adhesive bond to build before swapping. Support the board while seating the tabs.
4. Lower either frame squarely onto the four tabs. The shallow seats locate the frame laterally and carry the downward load. The upper and lower pair have different distances to the aperture centre. Maintain the illustrated orientation. Lift the two side rims together to swap. All four tabs stay on the board.

## Fit and physical verification

Each delivered STL is a single watertight volume. The CAD test checks the glass from seated position through a continuous vertical removal sweep, plus front-on pixel clearance, the PCB solid, and the eight mating solids for the installed configuration. The assembled Blender check tests the populated V4 model, including the bonded carrier, panel and flex. The KiCad check verifies the four steel footprints against front components and pads, drilled pads, vias, board cuts and rule areas. See [nominal fit](checks/nominal-fit-r1.json), [host mesh check](checks/populated-host-r1.json), [steel landing check](checks/board-sites-r1.json) and [Bambu Studio slices](checks/P1S-slices-r1.json).

The first physical print should establish pocket fit, sideways play and lift force, particularly with the heavier sculpted rim. The thin and offset steel tabs plus the plastic gap change magnetic force. The catalog pull rating does not predict this joint. Check that repeated removal leaves the tabs bonded, the glass clear and the smaller magnets captive, and compare autofocus and speaker operation with the frame on and off. Drop retention, pocket wear and magnetic effects on the assembled electronics remain unmeasured.

## Rebuild

Run `build-frames-r1.py` with Python, numpy, manifold3d, trimesh and Shapely. For populated verification or images, open `../../mechanical/LAB-40-installed-v4.blend` in headless Blender and run `render-and-check-r1.py -- OUTPUT check` or `photos` as its arguments. The render script reuses the local hidden-tray study. Run `check-landings-r1.py` with KiCad's Python bindings. Run `pair-views-r1.py OUTPUT` and `mount-section-r1.py OUTPUT` for comparison sheets and the section. `pack-project-r1.py` adds the oriented part thumbnail to a native Bambu Studio project. Installed meshes in `cad/` use front-view coordinates about the active display centre. Use `print/` for print-oriented files.

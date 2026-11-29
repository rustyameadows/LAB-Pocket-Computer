# Pocket 4-inch desk dock V3

V3 starts from the V1 base. One short crossbar joins the two marked rear supports into the plinth. The reliefs on the inside give the rear components and card sockets room to slide. The PCB bottom sits on the original stops. The shoulder behind the PCB takes rearward pressure. The battery cover floats above the dock.

[Before and after](review/LAB-40-dock-low-support-comparison-v3.jpg) · [Fit sheet](review/LAB-40-desk-charge-dock-fit-v3.pdf) · [Contact close-up](review/LAB-40-dock-lands-v3.jpg) · [Unpowered fit STL in mm](mechanical/LAB-40-desk-dock-fit-body-v3.stl)

The bridge is 83.6 mm wide and rises 7.8 mm from the bottom PCB edge. The two original V1 rear ribs reached 11.33 mm. The shell's lower edge starts at 20 mm, giving 12.2 mm separation along the board from the new bridge. Both covers and a deeper 18 mm test envelope cleared. The footprint is 94 × 72 mm, with the V1 12° lean and the same board-edge guides. The modeled direct rear bearing area grows from about 24 to 82 mm² using the same measurement on both solids. These figures describe nominal geometry. Stability and flex under keypad pressure still need physical testing.

The two gold contacts use the same 5.90 × 4.50 mm rounded rectangle and 0.25 mm corner radius. Center on SW17 and SW19, at native x = 87.5 and 114.5 mm; y = 187 mm for both. Width is the full outside-to-outside copper-land span on each switch. The left pad is ground. The right pad is DOCK_5V. A nominal 0.60 mm offset of the ground spring provides sequencing in the dock. Actual sequencing depends on contact and insertion tolerances. The left pad is 16.50 mm horizontally clear of the antenna keepout.

The release needs an electrical revision before powered use. The proposed right reservation intersects CC2, CC_3V3 and VBUS_OK_N, plus ground vias. The proposed left reservation intersects two ground vias. Move or qualify vias outside the contact wipe. Use the isolated dual-input charger design in V1 and qualify both cable paths, reverse insertion, spring load, RF and pad wear on physical hardware. The low rail covers the rear components when seated; both SD card bodies clear the insertion path. Lift the Pocket for card access.

[Audited copper and dimensions](validation/board-interface-v3.json) · [Solid fit checks](validation/fit-checks-v3.json) · [Loadable KiCad land pair](electrical/LAB-Dock-v3.pretty/LAB-Dock-front-lands-v3.kicad_mod) · [V1 power path and references](../desk-charge-dock-v1/README-v1.md)

To regenerate, run source/board-interface-v3.py with KiCad pcbnew. Run source/cradle-v3.py with a scratch directory using Python with manifold3d and trimesh. Use V1's source/prepare-render-v1.py to generate the released board GLB and offsets there. Run Blender on the battery-cartridge-r4 installed scene with source/render-v3.py and the scratch directory. Run source/review-v3.py using Pillow and ReportLab.

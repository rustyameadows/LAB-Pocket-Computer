# Pocket 4-inch display frames R2

The flat squiggle has four **R0.75 mm internal corners**. The opening spans 72.85 mm across its straight sides, 0.11 mm farther out on each side than R1. This keeps the active pixels visible through the corner radii, including at the modeled ±0.22 mm seat play in both axes. The full face sits 1.85 mm above the glass.

The sculpted wave rolls from the crown down to the **nominal front face of the PCB**. The lower edge follows the board sides and arches around the four steel seats. The outer wall continues across the display-flex tunnel at the keypad end. The installed design gap at the hem is 0.00 mm. The upper lip clears the glass by 0.65 mm; the tallest crest rises 5.89 mm above it. The steel-tab stack, printed flatness and PCB flatness determine the actual seam on a physical device.

Both frames use the same four bonded tabs as R1. The independent display tray holds the panel when either accessory is lifted off. The [R1 hardware list and installation guide](../swap-frames-r1/README-r1.md) gives the tab dimensions, adhesive and magnet specifications.

| Print project | Orientation | P1S slice estimate |
|---|---|---|
| [Flat squiggle](print/LAB-40-flat-P1S-r2.3mf) | Face down, support-free | 21 min · 4.0 g |
| [Sculpted wave](print/LAB-40-sculpted-P1S-r2.3mf) | Crown up, build-plate supports | 45 min · 14.8 g |

Both projects use 0.12 mm layers, a 0.4 mm nozzle, Generic PLA and the textured PEI plate. The print-oriented STLs sit next to the projects. Each STL is a single watertight solid. The [CAD checks](checks/nominal-fit-r2.json) cover the active pixels, glass during vertical removal, PCB, glued steel tabs and maximum-size magnets during insertion. The [populated-host test](checks/populated-host-r2.json) checks the installed frame against the modeled components, hidden tray and folded display cable. Bambu Studio reopened and sliced both delivered projects. See the [slice results](checks/P1S-slices-r2.json) for timings, material and file checksums. Validation is digital; assembled fit and release force still need a physical trial.

[Installed pair](../../review/swap-frames-r2/LAB-40-two-frames-installed-r2.jpg) · [Detail pair](../../review/swap-frames-r2/LAB-40-two-frames-detail-r2.jpg) · [Matching edge views](../../review/swap-frames-r2/LAB-40-two-frames-edge-r2.jpg)

# Four-inch Pocket keypad spacing study

The six-column option aligns the outside tangent of each outer 10.00 mm coral button with the corresponding edge of the 71.93 mm lit display. The active R4 board supplies the 20 measured switch positions. The R4 clear-clamshell cap supplies the 10.00 mm crown and 12.16 mm retaining flange. All three layouts share the current keypad midpoint. The compact rows move the first and last switch centers inward by 4.20 mm vertically.

The current five-column layout has 13.50 mm horizontal and 17.00 mm vertical pitch. The compact five uses 13.50 × 14.20 mm. The six uses 12.386 × 14.20 mm. It has 24 switches, a visible horizontal cap gap of 2.386 mm and exact edge alignment on both sides. For a sixth scan column, the R4 KiCad board shows U4 PCA9555 pin 19 (P1.6) free. P1.5 already enables the camera. A PCB revision would need four switches, diodes and key pixels, a column pull-up, wiring and new firmware mapping. The accepted single rear-left haptic location carries forward independently. [Haptic placement](../rear-haptic-kotl-r1/README-r1.md)

The clear game faceplate concept rocks over positions 02, 07, 09 and 14. A case-supported pivot would bridge 08 with clearance underneath. The calculator faceplate exposes all 24 switches. The paper study checks planar keypad courtyards against other front footprints. A physical prototype still needs to establish capture, guiding, rocker travel, clearances under tilt, adjacent accidental presses, and hand feel. Two adjacent original cap flanges would have 0.226 mm of horizontal clearance, so evaluate narrower shoulders on the new faceplates. Keep the dock lands at the existing dock coordinates if the keypad is adopted. The R4 host files and case hardware are separate from this study.

[Actual-size US Letter, two pages](review/LAB-40-keypad-spacing-actual-size-r2.pdf) · [Grid comparison](review/LAB-40-keypad-comparison-r2.png) · [Faceplates](review/LAB-40-keypad-faceplates-r2.png) · [Placement measurements](review/LAB-40-keypad-spacing-measures-r2.json)

## Rebuild

Run `compare-r2.py REPO REVIEW_DIR` with ReportLab and the Lato fonts. Use `pdftoppm -r 165 -png` to render the resulting letter sheet to a temporary prefix, then run `previews-r2.py PREFIX REVIEW_DIR` with Pillow.

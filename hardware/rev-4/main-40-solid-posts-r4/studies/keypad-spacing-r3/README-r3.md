# Four- and five-row keypad study

[Combined keypad and faceplate handoff](review/LAB-40-keypad-options-and-faceplates-r3.pdf)

Page 1 shows all options at a common scale. Pages 2–4 print at 1:1 on US Letter landscape. The current five-column arrangement and compact alternative share the R4 horizontal switch coordinates. The six-column studies register the two outside cap edges to the 71.93 mm active display. The 10 mm cap and 12.16 mm flange come from the printed clamshell R4 design.

The five-row candidates use 13.50 mm vertical pitch and have 9.10 mm from the outside cap edges to the glass and PCB bottom. At 14.20 mm vertical pitch the centered 6 × 5 lower-row switch lands overlap the V4 dock's power contact area in plan. The 13.50 mm pitch gives at least 1.25 mm of planar separation. The study uses the rotated native SW1 pad bounds and the V4 contact layout at its released datums. Existing switch neighbors and courtyard positions are included in the planar checks. Case-to-stand fit and printed rocker operation still need physical verification.

The game sketch uses a case-supported rocker over switch 14 on the 6 × 5 layout. Its four plungers actuate 08, 13, 15 and 20. The case places L/R on 02 and 05 and the menu buttons on 27 and 28. The calculator uses all 30 contact stations. The existing 12.16 mm cap flanges would leave just 0.226 mm between neighbors across six columns. Allow for new guides, slimmer retaining flanges, a mechanical stop and an independent pivot during case development.

The single rear-left haptic placement is the accepted direction. This standalone study records keypad options for review. Adopting the 6 × 5 would add a scan row and column, ten switches, ten key LEDs and ten switch diodes to the original matrix; U4 has two spare I/O, P1.6 and P1.7. The scan code would need to drive the added row on its assigned port.

Run `compare-r3.py HARDWARE_REPO V4_INTERFACE_JSON REVIEW_DIR` with Lato, ReportLab and pypdf. The V4 input is `hardware/accessories/desk-data-dock-v4/validation/interface-v4.json` in the data dock repository. Render the gallery intermediate with `pdftoppm -singlefile -r 145 -png`; the combined review includes the same gallery on its first page. [Measurements](review/LAB-40-keypad-layout-measurements-r3.json)

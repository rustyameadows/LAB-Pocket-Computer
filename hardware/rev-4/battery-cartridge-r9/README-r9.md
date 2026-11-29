# R9 · Recessed starter insert

The Hills and Dunes shells each have a pill pocket centered over each existing outward-facing mounting screw, parallel to the short edge. Both pockets are cut directly into the original R7 surface. The two external screw axes, base and sculpted outline retain their R7 positions.

| Feature | Dimension |
|---|---|
| Straight-wall pocket | 19.90 × 4.30 mm, 0.60 mm deep from the local nominal face |
| Starter insert | 19.60 × 4.00 × 0.48 mm |
| Fit allowance | 0.15 mm per side |
| Nominal installed face | 0.08 mm below the original local surface with a 0.04 mm adhesive layer |

![Hills and Dunes, with the same recess shown open and filled](review/LAB-40-pill-recess-review-r9.jpg)

The insert is 70% of the previous length. Both ends use the same part. The flat wings of the recess receive adhesive. Keep the screw drive clear. For a dry trial without adhesive, the insert sits 0.12 mm down from the nominal face. This revision studies the pocket and insert on the present sculpt.

**For a fit print**, select one shell and print two starter inserts with their broad bottom faces on the bed. The standard shell fits the R7 Jauch and Adafruit #328 bases. The slim shell fits the R7 protected BatterySpace base. Use 0.12 mm layers for the 0.48 mm insert, including its first layer if testing thickness. The lower of the two perimeter chamfers and the flat adhesive face are already oriented downward in the STL.

**For a mounted assembly**, the two external M1.6 countersunk screws seat 1 mm deeper to clear the thin insert. Use **M1.6 × 9 mm for standard** or **M1.6 × 7 mm for slim**, measured including the head. The 90-degree seat accepts the existing 3.0 mm nominal head envelope. The shorter lengths preserve the prior engagement and tip margin in the blind posts. The two underside closure screws retain their R7 specification. Check fit with the actual screws and an inert gauge before gluing. The common fastener drawing is archived in battery-cartridge-r7/references/Aspen-DIN965-v3.pdf. [9 mm screw listing](https://www.superneer.com/home/detail/index/MF9PM1609S) · [7 mm screw listing](https://www.hardwarespecialty.com/Product/906178)

The CAD check compares each finished STL with its R7 input. The outer bounds match to 0.001 mm. It also checks that the change is confined to the two cuts, the insert fits, the screw bears around its circumference, and the blind tip clears. The sampled web under the pocket beside the screw boss measures 0.59 mm. Physical fit has not been tested. [Fit checks](validation/recess-fit-r9.json) · [Installed on the Pocket](review/LAB-40-mounted-inserts-r9.jpg)

The geometry generator takes the R7, R8 and new output directories as arguments. It loads the R7 solids and reuses the R8 capsule and STL export helpers.

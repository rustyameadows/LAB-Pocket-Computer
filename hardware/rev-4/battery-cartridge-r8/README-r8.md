# R8 · Pill feet for the four-inch battery cartridge

Two matching inserts cover the two board-mounting screws on the outward face of Hills and Dunes. Each insert runs parallel to the short edge. Both pockets sit on the original screw centerlines. The R7 bases, cartridges, internal wiring and mounting screws fit the new shells.

![Hills and Dunes with coral feet and a lifted insert over its pocket](review/LAB-40-pill-feet-review-r8.jpg)

## Pick the shell

| R7 base | R8 shell to print | Board-mount screws | Closed depth with feet |
|---|---|---|---|
| Jauch or Adafruit #328 | One **standard Hills** or **standard Dunes** | Two M1.6 × 10 mm countersunk | 14.10 mm |
| Protected BatterySpace #1244 | One **slim Hills** or **slim Dunes** | Two M1.6 × 8 mm countersunk | 12.35 mm |

Print two copies of the **same universal pill foot** for any shell. The insert is 28.00 × 5.00 × 2.85 mm with rounded shoulders and a flat desk-contact face. The two top faces share a plane. That plane clears the sculpt by 0.69 mm on Hills and 0.55 mm on Dunes. Depth in the table runs from the board-facing surface of the cartridge to the desk-contact face.

## Fit and assembly

1. Print the case in its R7 orientation, with the seam down and support under the internal roof as needed. Print the two inserts with the adhesive side down and the flat, rounded-shoulder desk face up. PLA is suitable for testing shape and color. TPU or molded rubber can be tested later for grip and compression.
2. Close the pack with the two existing underside M2 × 6 screws. Seat it on the board and tighten the normal M1.6 screws. Each countersunk head finishes flush with the floor of its oval pocket. A shallow blended rim defines the pocket while preserving screw engagement and blind-hole clearance.
3. Dry-fit both feet. The pocket has 0.18 mm nominal side clearance. A small relief on the underside of the foot leaves 0.32 mm above the screw. For the glued assembly, place a small amount of compatible adhesive in each of the two shallow end wells. Seat the foot against the hard lands. Keep the central screw and its drive clear.
4. Lift or replace the glued inserts to reach the mounting screws for service. Desk clearance is a CAD dimension before soft material compression. Check the chosen print, adhesive and foot material on the physical pack.

[STL kit](LAB-40-pill-feet-kit-r8.zip) · [Individual foot](mechanical/LAB-40-universal-pill-foot-r8.stl) · [Screw pocket and side profile](review/LAB-40-screw-pocket-profile-r8.jpg) · [Mounted on the Pocket](review/LAB-40-mounted-pill-feet-r8.jpg)

## Verification and rebuilding

All five STL files reloaded as single closed solids. The checked volumes cover the original conical screw seats, screw-head clearance, the vertical insert removal path and the change outside the two local pockets. Every R7 loaded base, cell and dressed harness cleared the matched shell at eight sampled heights during removal. The modeled floor below each end adhesive well measures 1.03 mm at the sampled points. Each pocket's top rim is at least 0.47 mm wide in the CAD. The outermost point of the other rear hardware, the camera front element, sits below the foot planes on both pack sizes. The complete-device render uses the six-contact host mechanical concept from R7. [Shell checks](validation/pill-fit-r8.json) · [Loaded cartridge checks](validation/loaded-fit-r8.json) · [Desk-plane check](validation/host-desk-r8.json)

To rebuild, run source/geometry-r8.py with the R7 delivery directory and a fresh output directory. The generator reuses the R7 manifold3d/trimesh geometry functions and loads the archived R7 shell meshes. Run source/pack-views-r8.py in Blender background mode with the R7 directory, R8 directory and a temporary image directory after the double dash. Run source/review-r8.py using that image directory and the R8 directory. For the installed view, open battery-cartridge-r4/mechanical/LAB-40-installed-v4.blend in Blender background mode and run source/mounted-r8.py with the R7 and R8 directories.

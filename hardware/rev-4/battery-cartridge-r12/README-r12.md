# R12 · Wrapped Triple Reed battery shell

The 4-inch Pocket pack carries the screen frame’s three-reed section down its length. There are 31 crowns at 2 mm pitch. Each crown rolls down both short ends. The outermost rows continue over the shoulders and run along both long walls. The corner connects the two directions. The relief tapers into a 0.50 mm smooth strip immediately above the underplate seam.

![Shell and return around the corner](review/LAB-40-triple-reed-wrap-review-r12.jpg)

The side crests extend up to 0.90 mm beyond the plain wall. The maximum plan envelope is 65.20 × 99.80 mm. The underplate footprint is 63.40 × 98.00 mm. Peak-to-valley relief across the flat face is 1.26 mm, using the Polaroid Triple Reed frame’s side and top section. Both 6 × 3 mm screw recesses accept the existing R10 pill insert, with 0.60 mm of rise above the local shell at the screw.

| Shell | Existing underplate | Assembled depth to crest |
|---|---|---:|
| Standard | R7 Jauch or Adafruit #328 | 12.51 mm |
| Slim | R7 protected BatterySpace | 10.76 mm |

Both shell STLs are in millimetres in their installed coordinates. The mount screws, pill inserts, and underplates come from the existing pack system. The render uses the standard shell, terracotta to match the frame, and graphite feet.

CAD checks on the exported STLs cover all four walls, both screw seats and inserts, the three underplates and cell gauges, internal terminal board and sensor, and the installed position in the populated host review scene. This revision has not been physically fitted.

[Board view](review/LAB-40-triple-reed-mounted-r12.jpg) · [Long-wall view](review/LAB-40-triple-reed-long-side-r12.jpg) · [Fit checks](validation/triple-reed-fit-r12.json) · [Wall sections](validation/edge-probes-r12.json) · [Mounted clearances](validation/host-fit-r12.json)

## Rebuild

Run `geometry-r12.py REV4 OUT SCRATCH` with the path to the repository’s hardware/rev-4 directory. Geometry uses OpenSCAD, manifold3d, trimesh, and NumPy. Set OPENSCAD to select the executable. Run the Blender render and host check scripts in the R4 installed pack scene with REV4 and OUT after the double dash. The review script takes OUT. Use a new output directory for subsequent revisions.

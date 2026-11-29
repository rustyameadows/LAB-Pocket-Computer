# R10 · Rounded pill foot

The complete visible pocket is a 6.00 × 3.00 mm horizontal pill, centered over the mounting screw at each short edge. The shell is cut straight down from the R7 sculpt. The coral insert has continuously rounded shoulders and ends, with a flat underside for glue.

![Hills and Dunes with both feet installed, alongside the open pocket and the filled pocket at the same magnification](review/LAB-40-pill-recess-review-r10.jpg)

| Feature | CAD dimension |
|---|---:|
| Recess length × width × depth | 6.00 × 3.00 × 0.48 mm |
| Rounded foot length × width × total height | 5.80 × 2.80 × 1.04 mm |
| Crown above the surrounding shell at the screw | 0.60 mm with 0.04 mm adhesive |
| Side clearance at the widest ring | 0.10 mm per side |

The foot size uses the local surface around each screw as its reference. Both ends, shell textures and battery depths use the same foot. For a fit test print two copies, broad adhesive face down. The bottom has about 6.5 mm² of supported area shared by the two ends. Apply small adhesive dots to the ends after checking fit and keep the screw drive accessible under the center.

Choose a **standard Hills or Dunes** shell for the R7 Jauch or Adafruit #328 base, or a **slim** shell for the R7 protected BatterySpace #1244 base. The external screws are the R9 M1.6 × 9 mm standard or M1.6 × 7 mm slim 90° countersunk screws. The two underside closure screws remain M2 × 6 mm. The 3.00 mm pocket mouth is the same width as the maximum DIN 965 M1.6 head. The CAD insertion check uses a 2.90 mm head. Dry-fit the actual screws through the printed opening before installing the battery or gluing the feet. [Fastener dimensional drawing](https://www.aspenfasteners.com/content/pdf/Metric_DIN_965_spec.pdf)

Verified on all four shell meshes: the new cuts stay within the two pockets, the original shell bounds match, the inserts clear the shell and cover the heads, and the domes rise 0.60 mm above the local sculpt. These are CAD measurements. The physical print and adhesive bond still need testing. [Fit checks](validation/recess-fit-r10.json) · [Mounted view](review/LAB-40-mounted-inserts-r10.jpg) · [Printable set](LAB-40-rounded-pill-kit-r10.zip)

The geometry script takes the R7 and R8 source directories followed by an R10 output directory. It loads the original R7 exterior and uses the R8 capsule and mesh-export helpers.

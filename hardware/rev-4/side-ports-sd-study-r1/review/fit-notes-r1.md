# Four-inch LAB Pocket · side ports and SD cartridge R1

The full-size card pulls straight out of the upper-left corner as seen from the back. The chosen grip is 6.35 mm, one quarter inch. Both ten-pin harnesses plug in from the sides. The internal microSD installs under the display during assembly. The original routed board is the fabrication baseline. This independent KiCad file is an eight-layer placement study.

[Rear view and front cutaway](LAB-40-side-SD-fit-r1.png) · [Editable KiCad placement](../layout/LAB-40-side-SD-placement-r1.kicad_pcb)

## What has to move

All XY values below are millimetres rightward and downward from the **upper-left corner when viewing the rear**. The PCB measures 80 × 163.765 mm. The first pair of numbers describes the locked host. The second describes this study.

| Part | Previous XY | Proposed XY | Reason |
| --- | --- | --- | --- |
| Expansion A / J801 | 16.00, 3.30 | 3.30, 59.265 | Faces left between LED11 and LED10 |
| Expansion B / J802 | 64.00, 3.30 | 76.70, 59.265 | Faces right between LED2 and LED3 |
| External SD / J4 | Bottom-left microSD | 18.40, 4.65 at the new mouth | The SD-102 drawing gives 11 mm between the mouth and the seated card edge. Moving the mouth 4.65 mm inboard leaves the requested 6.35 mm exposed. |
| Internal microSD / J3 | Bottom-right, on the rear | 66.00, 58.50 on the front | The compact Molex socket opens toward the left when looking at the **front**. |
| Left speaker / LS2 | 22.00, 22.265 | 42.80, 24.40 | The card takes its old location. Directly below the socket, the camera ribbon crosses the original speaker column. |
| Right speaker / LS1 | 58.00, 22.265 | 63.30, 24.40 | Shares a centerline with LS2, with room between the two speaker bodies. |
| Line input / J5 | 78.50, 34.265 | 78.50, 36.75 | A 2.485 mm downward shift preserves its right-side opening and gives the right speaker clearance. |
| Top-left microphone / MK2 | 5.00, 15.865 | 3.20, 15.865 | The microphone and its sound hole move toward the edge to clear the shield. |
| Upper-left perimeter LED / LED12 | 3.50, 22.265 | 2.80, 28.30 | The LED fits beside the narrower end of the stamped shield. This introduces a visible offset relative to the upper-right LED. |

The original speaker centers were 36 mm apart. They are now 20.5 mm apart and the pair sits to the right of board center. The lens stays at (40, 40), aligned with the display. The upper two microphones remain 71.8 mm apart after the left mic shift, compared with 70 mm before. Both lower card footprints and their ejection corridors are vacated. The keypad, USB-C and lower RF antenna retain their positions.

## Fit and assembly

- **Side cables.** Both sockets sit exactly midway between the existing second and third LEDs. The model checks a 13.5 mm wide plug with a 15 mm straight approach on either side. At socket height, the nearest R7 base is 1.675 mm from the conservative socket box. The tightest of the four R10 covers gives 1.308 mm lateral clearance. Both standard and slim covers clear. The measurements cover the specified plug envelope. Oversize grips and cable strain reliefs depend on the harness.
- **Cartridge.** The SD-102 is push-pull. The full-size card slides 21 mm into the socket and the rear of the shell extends beyond the card's contact end. Use 3.05 mm for the connector height when checking the assembly, per the drawing. The new shell approaches the GPS courtyard to 0.08 mm and the top-left LED courtyard to 0.11 mm. These are spacings between placement boundaries. The closest SD copper land lies 3.55 mm from the GPS antenna keepout. The measured antenna keepout stays clear. Satellite acquisition time and signal level still need comparison with the cartridge absent, inserted and doing continuous reads.
- **Internal storage.** The Molex body is 11.95 × 11.40 × 1.42 mm. Its placement envelope uses about 36% less board area than the inherited Hirose socket, using the KiCad courtyard bounding boxes. At 3.15 mm from front PCB to panel underside, nominal socket clearance is 1.73 mm. A conservative 1.77 mm seated-card height still leaves 1.38 mm to the nominal panel. The card ends 1.715 mm inside the glass outline. The seated envelope clears the existing carrier mesh, its posts and its screws. Fit and test this card **before bonding the glass**. Field service requires releasing the display bond.
- **Display post.** The full-size shield sits over the H42 locating hole. The post peg ends 0.90 mm inside the PCB from the rear face, and the nearest socket solder land clears the hole edge by 0.45 mm. KiCad reports one geometric error for this hole inside the socket courtyard. Retain the flag until a real socket and post have been checked together, including the shell underside, paste and production tolerances. Both card registration holes are included in the study and clear the opposite-face components.
- **Battery and dock.** The compatibility check uses the three R7 base meshes and four R10 shell meshes. The locked routed PCB predates the six-contact cartridge and the later data dock. Their interfaces are separate project revisions. The next routed host needs to select and merge the intended battery and dock interfaces explicitly.

[Mesh intersection and gap results](../validation/mesh-fit-r1.json) · [Placement checks](../validation/fit-check-r1.json)

## Sockets and electrical handoff

JLC assembly inventory checked November 30, 2026. Prices are component prices at quantity one. JLC flags the external socket for an assembly support fixture. Its listing does not establish the fixture charge for this board.

| Function | Manufacturer part | JLC part | Available | Unit price |
| --- | --- | --- | ---: | ---: |
| External, full-size SD, push-pull | Xunpu SD-102 | C266602 | 1,844 | $0.2768 |
| Internal, microSD, push-pull | Molex 104031-0811 | C585350 | 41,011 | $0.6793 |

[Xunpu drawing](../references/Xunpu-SD-102-drawing-r1.pdf) · [JLC full-size socket](https://jlcpcb.com/partdetail/Xunpu-SD102/C266602) · [Molex drawing](../references/Molex-104031-0811-drawing-r1.pdf) · [JLC microSD socket](https://jlcpcb.com/partdetail/Molex-1040310811/C585350) · [Inventory snapshot](../references/JLC-availability-r1.json)

The shared SPI bus, both chip selects, card-detect inputs and the independent expansion-port power rails retain their assignments. The external socket requires the **full-size SD pin order**. J4 pin 1 is CS/DAT3, 2 MOSI/CMD, 3 GND, 4 3V3, 5 CLK, 6 GND, 7 MISO/DAT0, 8 DAT1 and 9 DAT2. The grounded shell supplies the common contact. Pin 11 closes to ground when a card is seated. Pin 10 senses the physical write-protect slider and is open on this study PCB. Firmware would need a routed input to honor that slider. J3 pins 1–8 retain their microSD signals with detect between 9 and 10. The supported Molex drawing specifies a normally open detect switch that closes on insertion.

C5 and C6 follow the new sockets. The boost converter and its feedback network move as a group. The switch matrix diodes move in banks to clear the revised speakers. Before release, verify the external socket's custom land pattern, particularly the inferred signal-land length, using the JLC production footprint or an actual part. Update both schematic symbols and BOM, route the storage buses and relocated support circuitry, and review bus stubs, exposed-card ESD and card inrush during hot insertion. The placement-board DRC counts 499 open connections and the single H42 mechanical finding. No fabrication package is issued for R1.

[KiCad geometric findings](../validation/drc-summary-r1.json) · [Quectel L96 hardware design, section 4.3](https://quectel.com/content/uploads/2024/02/Quectel_L96_Hardware_Design_V1.4-4.pdf)

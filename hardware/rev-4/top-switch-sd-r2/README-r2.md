# LAB Pocket 4-inch · top-edge power switch R2

![Rear assembly, top edge and dock-end comparison](review/LAB-40-top-switch-layout-r2.png)

The [editable KiCad project](layout/LAB-40-top-switch-r2.kicad_pro) pairs the 4-inch side-port and SD study with a matching schematic. R2 removes the Quectel L96 receiver, brings the power slider to the top edge and concentrates rear electronics above the battery and USB-C. The board is 80 × 163.765 mm. Coordinates below are in millimetres, looking at the back, measured rightward and downward from the upper-left corner.

## Controls and storage

| Feature | Rear position or dimension | Placement |
| --- | --- | --- |
| Power switch SW21 | (65.00, 1.82) | The C&K JS102011SAQN opens through the top. Its housing ends 10.5 mm before the right corner. Its actuator projects 1.98 mm beyond the PCB and slides left to right. |
| User SD J4 | (22.00, 2.75) | The full-size SD-102 moves 3.6 mm toward the center and 1.90 mm upward. A seated card projects 8.25 mm above the top edge, up from 6.35 mm in R1. This clears the existing carrier hole and makes room for the left LED and camera flex. |
| Audio J5 | (77.00, 11.40) | The jack stays on the right, in the upper bay. Its mouth sits 1.5 mm inboard. Check plug seating with the actual plug body during a dry fit. |
| Speakers LS2 and LS1 | (21.0, 37.3) and (59.0, 37.3) | The 38 mm center spacing is symmetric about the optical axis. |
| Camera | Lens at (40.0, 40.0) | The rear flex runs vertically between the speakers. LED12 returns to (3.5, 22.265), opposite LED1. |
| Internal storage and expansion | J3 under LCD, J801/J802 on the side edges | The internal microSD is installed before the LCD. Both side expansion ports remain accessible with the pack fitted. |

The schematic and [parts list](validation/parts-r2.csv) omit U701, R701–R703 and C701–C704. RP2350B GPIO4 and GPIO5 are explicitly unused. J4 retains card detect and both SD ground contacts. Its write-protect switch is unused.

## Rear of the dock end

The eight USB-current indication and charge-enable control parts Q1, U15, C43, R24, R25, R35, R38 and R39 moved to the upper rear cluster. Sixteen charger, fuel-gauge and USB support components occupy 20.67 × 10.17 mm above J1. The same sixteen spanned 50.09 mm of width in R1. D22 stays beside the USB data pins. The radio antenna and its matching network stay in the lower-right RF area.

On the front, the four V4 dock contact locations are reserved mechanically. The reservation is a placement keepout. A powered data dock still needs its host interface and routing. The V3 stand's backward-insertion check relied on interference with the old bottom microSD housings. Both have moved since that check. Provide a new mechanical key and test reversed and tilted insertion before a powered fit test.

## Camera assembly

Pass the free camera terminal through the 14.5 × 4 mm slot with the lens loose. The slot center is at (43.75, 13.0), offset from the optical axis to clear the SD socket. After threading, slide the 6 mm neck to x = 40, locate the lens, seat the terminal in J501 on the display side, and then install the carrier and LCD. At a modeled 1.5 mm bend radius, the nominal centerline path is 63.45 mm. The SD lands clear the carrier hole by 0.58 mm and the maximum-width installed flex by 0.55 mm. Verify the fold and seating with a real Seeed flex before fabrication.

## Validation and release status

KiCad 10.0.6 checked 29 sheets and 387 footprints. ERC reported zero violations. PCB DRC reported zero rule violations and zero schematic parity issues. There are **499 unrouted connections**. Routing, signal and power verification, and fabrication outputs are pending. The 20 front switch LEDs and 12 rear LEDs remain in the project. [KiCad results](validation/kicad-checks-r2.json)

The nominal component envelopes showed zero overlap against the Jauch, Adafruit and BatterySpace R7 bases, the four standard/slim R10 lids, and the display carrier, posts and screws. The checked lower-rear parts also showed zero overlap through the straight insertion path into the V4 dock body. These are mesh and envelope checks. They do not measure physical tolerances, card grip, switch feel, plug fit or electrical contact. [Mechanical results](validation/mechanical-fit-r2.json)

The parent placement is in `hardware/rev-4/side-ports-sd-study-r1`. The symbol and footprint libraries are shared with `hardware/rev-4/locked-40-r1`. The two replacement SD socket drawings are included in `references/`.

# LAB Pocket S31 · Rear expansion R7

The 3.4-inch and 4-inch boards each have one rear-mounted breadboard socket at the top edge. Looking at the back with the speakers at the top, J801 sits 24 mm to the left of the centered Quectel GPS. The cable leaves straight over the top. R7 uses the R5 electrical hosts and the R6 independent display carrier. The optional front LED patterns remain separate placement studies.

[3.4-inch KiCad project](34/LAB-Pocket-S31-34-r7.kicad_pro) · [4-inch KiCad project](40/LAB-Pocket-S31-40-r7.kicad_pro) · [3.4-inch rear detail](review/LAB-S31-34-rear-top-detail-r7.jpg) · [4-inch rear detail](review/LAB-S31-40-rear-top-detail-r7.jpg)

## Cable

J801 is a JST SM10B-SRSS-TB(LF)(SN), JLC C160409. Use a matching 10-position crimp housing such as SHR-10V-S and fan it out to individually labeled male breadboard leads. The pin numbers below follow JST circuit numbering. Viewed from the rear with the top edge up, the pads read from left to right as pin 10 through pin 1. The rear silkscreen identifies the power and ground ends. The cable is specified as an accessory.

| JST pin | Signal | Example use |
| --- | --- | --- |
| 1 | GND | Breadboard ground |
| 2 | GP40 / ADC0 | SPI1 RX |
| 3 | GP41 / ADC1 | SPI1 CSn |
| 4 | GP42 / ADC2 | SPI1 SCK |
| 5 | GP43 / ADC3 | SPI1 TX |
| 6 | GP44 / ADC4 | UART0 TX |
| 7 | GP45 / ADC5 | UART0 RX |
| 8 | GP46 / ADC6 | I²C1 SDA |
| 9 | GP47 / ADC7 | I²C1 SCL |
| 10 | 3.3 V output | Power for small external circuits |

All eight signal lines run directly to the existing user RP2350B. Use 3.3 V logic. The 3.3 V **output** passes through U801, a TI TPS2553DBVR, JLC C55266. EN and ILIM follow the system rail. TI specifies a 50–100 mA limiting threshold with ILIM tied high, typically 75 mA. Use 40 mA as the provisional accessory design budget until rail and short-recovery tests on a populated unit. Input C801 is 100 nF and output C802 is 1 µF. Their manufacturer part numbers are in the schematic. [JST housing and header drawing](datasheets/JST-SH-10-r7.pdf) · [TI current-limit specifications](datasheets/TI-TPS2553-r7.pdf)

## Verification

Both new boards pass ERC and schematic parity. All eight GPIOs have continuous routed copper from connector to processor. A separate connectivity check follows tracks and vias through the supply, bypass and ground connections. The two R7 boards retain the positions and rotations of all 380 original components and the same board edges. Both return zero geometric DRC violations. KiCad reports 499 unconnected items elsewhere in each placement board, the same reported count as R5. These are development boards pending whole-board routing.

The connector mouth sits 0.725 mm inboard. The fit check used a 13.5 mm wide, 3.45 mm tall clearance envelope for the plug, swept from 15 mm outside the edge. That includes the 13 mm wide tabbed housing. The socket and straight insertion corridor clear the installed R6 carrier and optional trim on both models. The corridor clears the GNSS footprint antenna keepout by 13.6 mm. Mechanical verification is in CAD. Check the first physical cable for insertion, latching and removal, then compare GPS reception with a cable attached and GPIO active. [Measured fit and copper continuity](validation/port-fit-and-continuity-r7.json)

## Optional second socket

A mirrored socket would place the two plug centerlines 48 mm apart. The opposite housing and straight cable corridor fit on both sizes. The mirrored socket body courtyard clears existing rear footprints by at least 2.63 mm on the smaller board and 2.75 mm on the larger one. A mirrored copy of the power-protection circuit would overlap GPS supply capacitor C701. Place that second circuit farther inboard if this option advances. R7 implements one socket. Two interchangeable sockets would require reallocating the eight ADC-capable GPIOs and updating the pin legend and cable specification.

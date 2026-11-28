# LAB Pocket S31 · Dual breadboard ports R8

Viewed from the rear with the speakers up, port A is on the left and port B is on the right. Both sockets open over the top edge. Their centers sit 24 mm to either side of the GPS centerline. The power switch and its two capacitors sit directly inboard of each socket. Both sizes use the same connector positions relative to the GPS and the same cable.

| Design | KiCad | Full rear | Top edge | Blender |
| --- | --- | --- | --- | --- |
| 3.4 inch | [Project](34/LAB-Pocket-S31-34-r8.kicad_pro) | [Rear](review/LAB-S31-34-rear-r8.jpg) | [Close-up](review/LAB-S31-34-rear-top-detail-r8.jpg) | [Assembly](blender/LAB-S31-34-dual-rear-ports-r8.blend) |
| 4 inch | [Project](40/LAB-Pocket-S31-40-r8.kicad_pro) | [Rear](review/LAB-S31-40-rear-r8.jpg) | [Close-up](review/LAB-S31-40-rear-top-detail-r8.jpg) | [Assembly](blender/LAB-S31-40-dual-rear-ports-r8.blend) |

## One cable pinout

Use the JST SM10B-SRSS-TB(LF)(SN) socket and a matching SHR-10V-S or tabbed SHR-10V-S-B housing. A straight-through cable can fan out to ten individually marked male breadboard pins. Each socket uses JST circuit 1 for ground and circuit 10 for supply. On the board, the small end markings read **3V3** and **G**. Each of the eight signal leads can operate as a 3.3 V GPIO. A0 through A3 also accept analog signals. The A0–A3 names describe cable positions on each port. [JST housing, contact and socket drawings](datasheets/JST-SH-10-r7.pdf)

| JST pin | Cable label | Port A / J801 | Port B / J802 | Peripheral available at this position |
| --- | --- | --- | --- | --- |
| 1 | GND | Ground | Ground | Common return |
| 2 | D0 | GP8 | GP12 | SPI1 RX / MISO |
| 3 | D1 | GP9 | GP13 | SPI1 CSn |
| 4 | D2 | GP10 | GP14 | SPI1 SCK |
| 5 | D3 | GP11 | GP15 | SPI1 TX / MOSI |
| 6 | A0 | GP40 / ADC0 | GP46 / ADC6 | I²C SDA |
| 7 | A1 | GP41 / ADC1 | GP47 / ADC7 | I²C SCL |
| 8 | A2 | GP42 / ADC2 | GP44 / ADC4 | Analog or digital |
| 9 | A3 | GP43 / ADC3 | GP45 / ADC5 | Analog or digital |
| 10 | 3V3 | U801 output | U802 output | Separate current-limited outputs |

Port A exposes hardware I²C0 and port B exposes hardware I²C1 on the same cable positions. The two buses can run concurrently, including with identical sensor addresses. Provide I²C pull-ups on each accessory bus. D0–D3 have matching hardware SPI roles on either connector. Both pin groups use SPI1, so simultaneous independent SPI buses would need a firmware PIO implementation for one port. Both ports share the RP2350B's ADC converter, which samples the selected input in turn. The existing GPS UART and S31 host SPI remain assigned to their original pins. R7 accessories that used pins 2–5 as analog inputs need their analog leads reassigned for R8. [RP2350B GPIO functions and ADC](datasheets/RP2350B.pdf)

## Accessory power and assembly

Each TPS2553DBVR connects its IN, EN and ILIM to the system 3.3 V rail. Each output feeds its own socket. The expected current-limit threshold is 50–100 mA, typically 75 mA. Use 40 mA per port as the provisional accessory budget. The host supply still needs bench validation at simultaneous load. Treat pin 10 as an output and keep the two supplies separate on the breadboard. Current limiting applies to the supply pin. [TI electrical characteristics](datasheets/TI-TPS2553-r7.pdf)

| Parts per board | Quantity | Manufacturer part |
| --- | --- | --- |
| J801, J802 | 2 | JST SM10B-SRSS-TB(LF)(SN), JLC C160409 |
| U801, U802 | 2 | TI TPS2553DBVR, JLC C55266 |
| C801, C803 | 2 | [KEMET C0603C104K5RACTU, 100 nF](datasheets/C0603C104K5RACTU.pdf) |
| C802, C804 | 2 | [KEMET C0603C105K8PACTU, 1 µF](datasheets/C0603C105K8PACTU.pdf) |

## Verification and build status

Each board passes schematic ERC, geometric DRC and PCB-to-schematic parity. A separate check follows actual track and via endpoints from both connectors to 16 distinct processor package pads and checks each supply branch and common ground. The R5 host outline and all 380 original footprints retain their locations and orientations. KiCad reports 499 unconnected items elsewhere in each host board, the same reported count as R7. Whole-board routing remains open.

The fit model uses a conservative 13.5 mm wide by 3.45 mm high plug envelope extending 15 mm past the top edge. Both plugs can approach at once, with 34.5 mm between their envelopes. Each envelope clears the GPS antenna keepout by 13.6 mm and clears the installed R6 display carrier and optional trim. The socket mouths sit 0.725 mm inboard. Physical cable fit, short recovery and GPS reception during active accessory traffic remain first-article checks. [Fit and copper-continuity results](validation/port-fit-and-continuity-r8.json)

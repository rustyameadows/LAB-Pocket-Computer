# LAB Pocket · S31 layout R3

[3.4-inch project](34/LAB-Pocket-S31-34-r3.kicad_pro) · [4-inch project](40/LAB-Pocket-S31-40-r3.kicad_pro) · [Full-scale fit sheet](review/LAB-Pocket-S31-panel-fit-letter-r3.pdf) · [Screen-off sheet](review/LAB-Pocket-S31-screen-off-letter-r3.pdf)

| Mechanical datum | 3.4-inch | 4-inch |
| --- | ---: | ---: |
| Board width × height, mm | 74 × 154.295 | 80 × 163.765 |
| Camera slot center below its R2 position, mm | 28.915 | 32.000 |
| Camera slot center below top edge, mm | 35.915 | 40.000 |
| L96 body inset from top edge, mm | 1.150 | 1.150 |
| Both speakers’ downward shift, mm | 2.500 | 2.500 |

The rear lens stays centered on the active image. Its ribbon now runs horizontally to a vertical 4 × 14 mm slot and returns to J501 beneath the panel. The 12.5 ± 0.1 mm terminal passes through the 14 mm length. The model preserves the nominal 63.45 mm developed length from connector mouth to optical axis using a 1.5 mm static bend radius. The camera head and connector rotate together. Firmware needs a quarter-turn compensation to present an upright image. Confirm the insertion path, seating depth, bend radius, latch access and panel standoff on hardware. The bonded pack, both cards, audio jack, USB-C, microphones and visible front controls retain their R2 positions.

The two rear strips beside the pack carry all twenty key-isolation diodes, eleven service pads, four lower microphone filter parts, and seven parts of the battery temperature-sense circuit. The GNSS bypass capacitors and antenna resistor stay local to the module.

## GPS

U701 is the Quectel L96-M33, JLC C5197298, with its integrated antenna facing the top edge. The shared supply powers VCC and V_BCKP. Allow for the 150 mA peak supply requirement. The receiver cold-starts after a full shutdown. R701 joins RF_OUT to RF_IN with two short rear copper runs. The module’s 2.8 V UART transmits to RP2350B GP5. GP4 drives GPS RX through a 1 kΩ / 4.7 kΩ divider. The default is 9600 baud, 8N1. The RP firmware needs to forward fixes to the S31 over the existing SPI link. The bundled 3D model represents the nominal 14 × 9.6 × 2 mm mechanical envelope.

The antenna rule area excludes tracks, vias, pads and copper pours through all eight copper layers. Its footprint clears the placed parts on both faces. The front display glass projects over part of this area. The conductive backing outline and installed spacing have yet to be verified. Test cold-start time and satellite signal levels with the panel on and off and with the device held. [Quectel L96 hardware design, v1.4, §§3–6](datasheets/L96-M33-hardware-design-v1.4.pdf) · [JLC catalog](https://jlcpcb.com/partdetail/Quectel-L96M33/C5197298)

## Verification

Both native projects pass ERC, placement DRC and schematic parity. KiCad’s full connectivity count is 1,049 remaining connections per board. Routing, RF and power bring-up, and a physical camera-flex fit are pending. [Independent geometry and net checks](validation/LAB-Pocket-S31-geometry-and-nets-r3.txt)

The source directory contains the schematic, placement, verification and drawing scripts. The first uses the R1 drawing helpers and R2 project sources. Export fresh R3 KiCad XML netlists before running the placer. Run the verifier on the saved boards using R2 and R3 netlists. Print the sheets on landscape US Letter at 100%.

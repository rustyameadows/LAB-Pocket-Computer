# LAB Key Deck R2

A fully assembled, programmable keypad in the outline of the locked 4-inch Pocket. The front has twenty tactile keys, twenty addressable indicators, two dock contacts, and the display area marked in white. The rear has the Pocket USB-C socket, six perimeter LEDs, the RP2040 circuit and one BOOT button. The three screen carrier locations have unpopulated lands and bores. A screen, battery and separate controller module are outside this assembly.

![Both faces of the assembled board](review/LAB-Key-Deck-front-rear-r2.jpg)

[Rotate the 3D model](review/LAB-Key-Deck-r2.glb) · [Watch the firmware animation](review/LAB-Key-Deck-dock-wave-r2.gif) · [Open the KiCad 10 project](electrical/LAB-Key-Deck-r2.kicad_pro)

## Ordering from JLCPCB

1. Upload **LAB-Key-Deck-Gerbers-r2.zip** from the fabrication folder. Select two copper layers, 1.6 mm FR-4, 1 oz outer copper, black mask, white legend and ENIG for the exposed contact pads. The artwork includes separate plated and nonplated drill files.
2. Select PCB assembly on **both sides**, using Standard PCBA if the Economic service offers only one side. Upload **LAB-Key-Deck-JLC-BOM-r2.csv** and **LAB-Key-Deck-JLC-CPL-r2.csv**. The files agree on 130 unique designators, 40 top and 90 bottom. J2 and the three carrier lands are PCB features.
3. In JLC's placement preview, check J1 opens through the lower edge and SW21 sits on the back. Verify the orientation of the QFN, flash, two Schottky diodes, matrix diodes and both LED packages against the KiCad file before checkout. The CPL contains KiCad placement angles. JLC machine-library rotation and paste review are still factory checks.
4. The BOM uses the exact E-Switch drawing at listing **C273527**. Its catalog name includes the vendor drawing suffix **/P010515**. Twenty go on the front and one serves as BOOT. All 25 order lines had sufficient public assembly stock for ten units with listed minimums and loss quantities on November 29, 2026. Inventory can change. [BOM stock snapshot](validation/JLC-stock-r2.csv) · [E-Switch assembly listing](https://jlcpcb.com/partdetail/C273527)

The snapshot works out to approximately **$14.68 in components per board** at each SKU’s first listed unit tier. PCB fabrication, assembly, feeder minimums, attrition charges, freight and tax are additional. A live cart and a physical first article are pending.

## First power and programming

Use a USB-C data cable to a computer. Take the board off the dock for the first load so unplugging USB removes all power.

1. Hold the rear **BOOT** button while plugging the cable into the bottom USB-C socket. Release BOOT when **RPI-RP2** appears.
2. Drag **CircuitPython-RP2040-16MB-10.3.2-r2.uf2** from the firmware folder onto **RPI-RP2**. The board restarts and presents **CIRCUITPY**.
3. Copy **deck.py**, then **code.py**, onto the root of **CIRCUITPY**. Edit and save these files with an ordinary text editor to change behavior. All the Python modules used by the example are built into the included runtime.

The binary uses the upstream RP2040-Plus 16 MB firmware profile. It declares the W25Q128JV flash family fitted here and exposes GP0–GP10 by their physical GPIO names. The upstream USB product name may appear on the computer. This profile is a software download. Every electronic part belongs to this PCB’s JLC order. [Upstream image](https://circuitpython.org/board/waveshare_rp2040_plus_16mb/) · [Flash configuration](https://github.com/adafruit/circuitpython/blob/10.3.2/ports/raspberrypi/boards/waveshare_rp2040_plus_16mb/mpconfigboard.mk)

## Keys, LEDs and docking

Every key lights its own indicator when pressed. Key **18** also replays the starting wave. The animation climbs from the lowest row through the other three rows and up the rear edges. The simulator runs the same frame-generation function as the board. The actual LEDs’ optical brightness will depend on the assembled parts.

| Function | RP2040 connection |
| --- | --- |
| Rows, top to bottom | GP0–GP3 |
| Columns, left to right | GP4–GP8 |
| Pixel data | GP9 through a 5 V logic buffer and series resistor |
| Dock power detection | GP10 through a divider from the positive dock land |
| USB full-speed device | Dedicated USB_DP and USB_DM, 27-ohm series resistors, connector-side ESD |
| Program storage | 16 MB Winbond W25Q128JVSIQ on the dedicated QSPI pins |

The front pads accept 5 V and ground from a powered dock. From the front, ground is under key 17 and +5 V is under key 19. The same footprint and wipe areas come from the two-contact dock. The contacts power the deck and signal insertion. USB program uploads use the actual bottom USB-C socket. A plain printed stand supplies no power and cannot signal insertion by itself. Cable access while seated depends on the particular stand.

D30 and D31 isolate dock and USB power. A 3.3 V LDO feeds the MCU and flash. The animation uses a software LED-emission budget of 28 mA over USB and 8 mA while docked. MCU consumption, LED idle current, and regulator losses are additional. Measure total draw and cold-start behavior on the first sample before increasing brightness or relying on the dock’s lowest current setting.

## Checks and sources

KiCad 10 reports zero ERC violations, zero DRC violations, zero open connections and zero schematic parity issues. The mechanical audit compares the native files pad by pad for the USB socket and all twenty front keys and indicators. It also checks the routed outline, six perimeter positions and carrier bores. The firmware test covers all twenty key mappings, wave direction, idle behavior and the brightness budgets. USB enumeration, button feel, optical brightness and the physical fit in the dock still need a fabricated board.

[Fit audit](validation/Pocket-fit-r2.json) · [DRC](validation/DRC-r2.rpt) · [ERC](validation/ERC-r2.rpt) · [Firmware checks](validation/Animation-r2.txt) · [Raspberry Pi reference design](https://www.raspberrypi.com/documentation/microcontrollers/microcontroller-chips.html) · [JLC RP2040 listing](https://jlcpcb.com/partdetail/C2040)

The references folder includes component datasheets, the original Raspberry Pi minimal-board design and its license. The crystal, QSPI escape and chip-side USB routing reuse the two-layer reference geometry, reflected onto the rear face. To regenerate the CAD inside the Pocket repository, run source/schematic-r2.py, then run source/board-r2.py with KiCad’s Python interpreter and supply a scratch directory and source/LAB-Key-Deck-route-r2.ses as arguments. Run source/finish-r2.py to apply the manufacturing stack.

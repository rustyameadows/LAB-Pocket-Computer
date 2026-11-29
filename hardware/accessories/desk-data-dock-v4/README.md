# 4-inch Pocket USB data and charging dock · V4

V4 adds a USB data pair below key 18. The existing ground and 5 V lands align with keys 17 and 19. A computer connects to the back of the stand with an ordinary USB data cable. Sliding in a compatible Pocket makes the four connections. A wall adapter can supply power through the same inlet. The intended data service is the S31 application's USB CDC port for LAB Studio. [Pocket Link protocol](../../../studio/r3/DEVICE-LINK-r3.md)

![Four lands beneath the lowest row of keys](review/LAB-40-dock-keypad-contacts-v4.jpg)

| Design | What is ready |
| --- | --- |
| Dock USB-C board | 28 × 16 × 1 mm, four copper layers, port, ESD, Type-C current detection, current limiter and harness pads. Fully routed. [KiCad board](electrical/LAB-dock-usb-entry-v4.kicad_pcb) · [Schematic](electrical/LAB-dock-usb-entry-v4.kicad_sch) |
| Upright spring board | Four Harwin S1791-42R contacts and a hand-soldered four-wire tail. Fully routed. [KiCad board](electrical/LAB-dock-contact-strip-v4.kicad_pcb) · [Schematic](electrical/LAB-dock-contact-strip-v4.kicad_sch) |
| 4-inch Pocket | New complete schematic, including native USB, the S31, battery charger, temperature comparator and RP2350 controls. The mainboard copper still needs placement and routing against this schematic. [KiCad project](pocket/LAB-40-data-dock-v4.kicad_pro) · [USB and power sheet](pocket/LAB-40-data-dock-v4-interface.kicad_sch) |
| Stand | V3 base and low back support with four spring windows and more room for their solder feet. The new STL is an unpowered fit tester. Electronics retention, bottom closure and plug insertion depth need physical checks. [V4 body](mechanical/LAB-40-desk-data-dock-fit-body-v4.stl) · [Previous V3 tester](../desk-charge-dock-v3/print/stand-tester-r1/) |

## What the user should experience

| Connection | Designed behavior |
| --- | --- |
| Dock connected to a computer, Pocket port empty | S31 USB data and current-limited power through the dock. USB CDC requires the Pocket Link firmware. |
| Dock connected to a wall adapter | Charge according to the adapter's Type-C current advertisement and the Pocket's own charger and temperature limits. |
| Pocket's USB-C and the dock both powered | A valid native USB-C supply takes priority for power and data. Plugging a wall charger directly into the Pocket therefore also takes the dock's data link offline. Source changes require the USB software to detach and enumerate again. |
| Pocket removed | Both upstream power sources have reverse-current blocking in the proposed circuit. The powered stand has an exposed, current-limited 5 V spring. Check offset insertion and shorts before a powered fit test. |

The dock targets about **64 mA** at the spring supply on a default-current USB source and **435 mA** on a source advertising 1.5 A or 3 A. Those are typical switch-output limits. The dock electronics consume additional current at the cable. The Pocket's running load shares that budget with its battery. A lit display can use the whole default budget and the battery can continue discharging during a data session. This first revision keeps the default limit after enumeration. The four contacts carry no separate current-negotiation signal. [Current-limit circuit](electrical/LAB-dock-usb-entry-v4.kicad_sch) · [MAX4995C data sheet](references/ADI-MAX4995C-r4.pdf)

## Where the four contacts land

Coordinates are in millimetres, viewed from the keypad. X is relative to the centre of key 18. Height is above the lower PCB edge. Read the electrical pin numbers when assembling the harness, since facing the upright strip reverses the apparent left-to-right order.

| Pin | Function | Key | X | Land width × height | Land centre height |
| --- | --- | --- | ---: | ---: | ---: |
| 1 | GND | 17 | −13.50 | 5.90 × 4.50 | 5.000 |
| 2 | USB D− | 18 | −2.55 | 4.25 × 2.75 | 4.125 |
| 3 | USB D+ | 18 | +2.55 | 4.25 × 2.75 | 4.125 |
| 4 | Current-limited 5 V | 19 | +13.50 | 5.90 × 4.50 | 5.000 |

The lands share a lower edge. The centre pair leaves 0.455 mm nominal copper-to-hole clearance at the original USB-C locating holes. The calculated lateral margin is 0.10 mm at the assumed worst offset, including 0.40 mm of slot play, 0.20 mm of strip placement and 0.15 mm of print error. Real contact force, wipe, tilt and print tolerances need a coupon test. Nominal insertion brings in ground, then both data lines, then power, at 0.9 mm intervals. Modelled rear support is 7.8 mm high and clears the current battery cover by 12.2 mm. The spring board uses the manufacturer's recommended 3.0 × 7.5 mm solder land. [Geometry audit](validation/interface-v4.json) · [Mechanical checks](validation/mechanical-v4.json) · [Harwin drawing](../desk-charge-dock-v1/references/Harwin-S1791-42R-drawing-v1.pdf)

![Four independent Harwin spring positions inside the dock](review/LAB-40-dock-four-springs-v4.jpg)

## Electrical implementation

The rear receptacle joins its two D+ pins and its two D− pins. A low-capacitance clamp protects the pair. W1 carries ground, D−, D+ and power to the spring board. Use a short USB-rated twisted data pair with its ground return through the 7 mm race. Both PCBs reserve the inner layer below the primary pair for ground. Main run lengths are 7.80 mm per leg on the rear board and 14.56 mm per leg on the strip. The complete channel includes the cable, harness transitions, springs, Pocket traces and mux. Confirm the stackups with the PCB vendor and measure the assembled channel before claiming 480 Mb/s. [Rear routing](validation/entry-pair-v4.json) · [Strip routing](validation/strip-route-v4.json)

A TUSB320LAI reads the source's CC advertisement. Its integrated dead-battery pull-downs allow the source to turn on VBUS. A MAX4995C uses 453 kΩ for the default limit and switches 75 kΩ in parallel for the higher limit. The continuous current-limit variant and its footprint require sourcing and land-pattern sign-off before ordering. Measure start-up into a discharged pack for both limits. [Type-C controller](../../rev-4/locked-40-r1/datasheets/TUSB320LAI.pdf) · [Limiter data sheet](references/ADI-MAX4995C-r4.pdf)

On the Pocket, the TPS2116 selects the input feeding the BQ24074 and its pack temperature comparator. The native USB-C controller stays powered from its own connector. The TPS2116 status selects the same source on the TS3USB221A. The S31 receives data at U1 pins 44 and 45. The native port retains its current-advertisement logic. In dock mode the charger uses its USB500 input-voltage regulation, allowing it to reduce load when dock voltage sags. The BQ24074 still controls battery charging and monitors pack temperature. The divider targets native-source priority at about 4.24 V nominal. [Pocket interface](pocket/LAB-40-data-dock-v4-interface.kicad_sch) · [Power mux](../desk-charge-dock-v1/references/TI-TPS2116-v1.pdf) · [USB mux](references/TI-TS3USB221A-r4.pdf) · [Charger](../../rev-4/locked-40-r1/datasheets/BQ24074.pdf)

The schematic assigns three previously unused RP2350B signals. GPIO20 requests dock charger suspend, GPIO21 reads native selection active-low and GPIO22 reads dock voltage present active-low. The open-drain sensing interfaces keep external power domains off sleeping RP pins. Firmware still needs to relay USB suspend and resume, gate attachment on valid VBUS, handle source changes and expose Pocket Link. Loss of an upstream bus requires detach even if the Pocket remains battery-powered. The S31 ROM Serial/JTAG pins serve the display on this board. Dock bootloader recovery and file storage have not been implemented. [Integrated pin checks](validation/system-v4.json) · [Charge-mode switch](references/TI-SN74LVC1G3157-v4.pdf)

## Verification and next build

- KiCad reports **zero DRC violations, zero unconnected pads and zero schematic parity issues on both dock PCBs**. Both dock schematics pass ERC. The integrated Pocket schematic has zero ERC errors and twelve inherited WS2812B symbol-library warnings. [USB board DRC](validation/entry-drc-v4.rpt) · [Strip DRC](validation/strip-drc-v4.rpt) · [Pocket ERC](validation/pocket-erc-v4.json)
- Fresh KiCad netlists preserve all 396 existing Pocket component values. Sixteen original pin assignments change, including the three previously free RP pins. The validation script traces polarity through both orientations of both USB-C ports, the four contact pins, and the mux to the S31. Run it with KiCad's system Python. [Verification source](source/validate-system-v4.py) · [Results and steady-state truth table](validation/system-v4.json)
- **Pocket layout comes next.** Place the four-land footprint at (101, 192) on the front copper at 0°. Move the exact listed traces and vias away from its lands. Place the USB mux close to the port and pad fanout, return the S31 pair to its locked route, place the charger controls and rerun full-board DRC and schematic parity. The earlier Pocket Gerbers still describe the original USB-only board. [Copper conflicts by net and UUID](validation/interface-v4.json)
- Before a powered build, fit both dock inserts, USB shell, harness and lower closure together. Check the spring contacts at both side stops, reversed and tilted insertion, both battery covers, and actual plug engagement. Check antenna performance with the dock cable attached. A replaceable/durable contact finish requires a fabricator quote if repeated docking is intended.
- Power a coupon first from a bench-limited 5 V supply. Verify both current limits with an electronic load, short protection, temperature and total USB inrush. Test both sources together for reverse current, then attach, bounce, undock, suspend and resume with a laptop. Verify the battery-temperature inhibit still blocks charging. Confirm the negotiated USB speed and repeated transfers on the assembled Pocket. No assembled hardware measurements are included in this revision.

The electrical projects and STL are in this folder. The review images were generated with the existing installed Pocket Blender scene and the locked board mesh. The published JPGs can be viewed directly.

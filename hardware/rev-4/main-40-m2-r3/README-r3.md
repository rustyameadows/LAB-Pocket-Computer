# LAB Pocket 4-inch · main board R3

[Open the KiCad project](layout/LAB-40-M2-r3.kicad_pro) · [Open the PCB](layout/LAB-40-M2-r3.kicad_pcb) · [Front, rear and cartridge contact section](review/LAB-40-mounts-and-contacts-r3.png)

R3 continues the 80 × 163.765 mm four-inch S31 layout from top-switch R2. It keeps the top-edge switch, full-size external SD, internal microSD under the display, mirrored side expansion, centered rear camera, and 20 front and 12 rear LEDs. The GPS was removed in R2. The changes in R3 are the five common SMT mounting posts, matching carrier and cartridge mechanics, and the six-contact pack interface in the main board schematic and PCB.

## Battery connection

The pouch leads and any factory plug are enclosed in the cartridge. A small two-layer board retained in the pack base exposes six gold lands on its underside. Six Harwin S7121-42R springs on the Pocket mate with them. Tightening the two pack screws brings the lands to a nominal 1.50 mm above the rear PCB. Each spring compresses 0.20 mm from its free height. The screws provide mechanical retention. Removing the sealed pack separates all six electrical connections in one motion. [Spring drawing](references/Harwin-S7121R-r3.pdf) · [Routed mating terminal board](../battery-cartridge-r7/electrical/LAB-40-pack-terminal-r7.kicad_pcb)

| Pocket spring | Signal | Destination |
|---|---|---|
| J901 | Battery positive | Charger BAT and fuel gauge |
| J903 | Ground | Pocket return |
| J902 | Battery temperature | Pack thermistor to charger TS |
| J904 | Charge-rate selection | R901 to charger ISET |
| J915 | SDA | RP2350B GPIO6, pin 3 |
| J916 | SCL | RP2350B GPIO7, pin 4 |

SDA and SCL have 4.7 kΩ pull-ups to 3.3 V and two-channel ESD protection. The passive packs leave the data bus idle. R26 is 3.40 kΩ. The slim pack leaves RATE open for about 0.26 A nominal. The two larger packs ground RATE, placing 1.43 kΩ in parallel for about 0.88 A nominal. Confirm both charge currents, TS thresholds and charger timeout on a simulator before using a live pouch. The cell-specific retention, protection and internal harnesses are documented in [R7 cartridge assembly](../battery-cartridge-r7/README-r7.md).

## Mounts and shells

| Site | Count | Post and screw | Nominal fit |
|---|---:|---|---|
| Display carrier H41–H43 | 3 | Sinhoo SMTWE2020MTJ, NBK SNZFS-M2-3 | 2.16 mm screw insertion into post, 0.31 mm from screw head to glass |
| Standard pack H901/H902 | 2 | Same post, NBK SNZFS-M2-10 | 1.80 mm insertion, screw tip 0.20 mm above rear PCB |
| Slim pack H901/H902 | 2 | Same post, NBK SNZFS-M2-8 | 1.55 mm insertion, screw tip 0.45 mm above rear PCB |

JLC listed 2,040 Sinhoo posts at $0.0586 each on 2026-11-30. Five cost $0.293 before assembly fees, screws, freight and tax. The body is 2.00 mm tall and 4.35 mm in diameter. The precision flat-head screws have a 3.00 mm head. Ordinary wider M2 flat heads need a different recess. Confirm screw head, seat, tolerance and usable thread engagement on samples. [JLC post](https://jlcpcb.com/partdetail/Sinhoo-SMTWE2020MTJ/C2928177) · [Post drawing](references/Sinhoo-SMTWE2020MTJ-r3.pdf) · [NBK drawing](references/SNZFS-small-head-screws-r3.pdf) · [Price snapshot](validation/post-stock-r3.json)

The two battery screw centers and the land plane remain on the previous cartridge datums. Each lid has two 6.0 × 3.2 mm pill pockets and takes the included rounded insert. The 0.2 mm extra pocket width accommodates the M2 head. The new base and lid are a matched M2 pair. The two separate bottom closure screws stay M2 × 6. The standard size takes the Jauch or Adafruit #328 base. Slim takes the BatterySpace base. The latter has 0.30 mm nominal lateral clearance between its protected-cell envelope and the nearest M2 shank. Verify the actual cell and allowed lifetime growth before putting a real cell in that pack. [Three bases, six lids, pill and carrier](mechanical/)

The front carrier uses one round locating recess, one horizontally relieved recess and one clearance recess. One hidden post, H42, moved 0.60 mm to clear the full-size SD footprint. The glass remains 3.15 mm above the front PCB face. The removable flat and sculpted frames clear the revised carrier. Mesh checks cover all three cell gauges, all six shells, post diameter at its upper limit, screw paths, and the two frames. [Mechanical checks](validation/mechanical-fit-r3.json)

## Fit exception and electrical status

The upper rear post H901 lies beneath the plastic housing of camera flex socket J501 on the opposite face. The locating pilot stops 0.20 mm inside a nominal 1.60 mm PCB. A maximum 1.50 mm pilot on a minimum 1.44 mm board can protrude 0.06 mm before allowing for solder standoff. The socket drawing gives no guaranteed relief at this point. The KiCad courtyard error remains visible. Before ordering this combination, obtain assembly acceptance of at least 0.05 mm clearance between the pilot and the front PCB surface at H901, or revise this site. The camera center, ribbon run and pack screw center retain their R2 positions. [Camera connector drawing](datasheets/Jushuo-AFC01-S24FCC-00.pdf) · [JLC thickness tolerance](https://jlcpcb.com/capabilities/pcb-capabilities)

KiCad 10.0.6 reports zero ERC and zero schematic/PCB parity issues. The board has 394 footprints, eight copper layers and zero routed copper tracks or vias. The connectivity engine counts **1,069 unrouted connections**. The default DRC report lists 499 missing connections and the separate H901 courtyard error. The cartridge terminal PCB already has routing. Routing the host, validating the contact assembly under load and final assembly checks are still open. The R2 dock reservation and its reverse-insertion issue also carry forward. [Host checks](validation/host-check-r3.json) · [Footprint inventory](validation/populated-footprints-r3.csv) · [KiCad DRC](validation/drc-r3.json)

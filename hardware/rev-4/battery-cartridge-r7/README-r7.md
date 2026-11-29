# LAB Pocket 4-inch battery cartridge R7

R7 puts the complete battery assembly on a thin, removable base. The bonded cell, its factory protection, its insulated harness, the case temperature sensor and the six-contact terminal board stay together when the lid lifts. The two R6 textures are available at each of two heights. The existing post centers and lower seam locate the pack on the Pocket. The pack terminal PCB is routed. Integration into the full Pocket PCB and physical validation remain open.

![Jauch, Adafruit and BatterySpace loaded bases](review/LAB-40-loaded-bases-r7.jpg)

## Fit and thickness

Depth runs from the outside of the board-facing plate to the highest point of the finished lid. The board itself is additional. The 63.4 × 98 mm base retains the R6 footprint. The sculpted shell can overhang the base in plan as it did on R6. Heights and clearances below come from CAD, in mm.

| Cell and base | Protected envelope W × L × H | Lid pair | Hills | Dunes | Saving vs printed Jauch R6 |
|---|---|---|---:|---:|---:|
| Original printed Jauch R6 | 59.5 × 78.5 × 7.9 | R6 | 15.41 | 15.55 | — |
| Jauch 246524, 4800 mAh min | 59.5 × 78.5 × 7.9 after cycling | R7 standard | 13.41 | 13.55 | 2.00 |
| Adafruit #328, 2500 mAh typical | 50.5 × 62.5 × 8.1 drawing maximum | R7 standard | 13.41 | 13.55 | 2.00 |
| BatterySpace #1244, PL-325085-2C, 1500 mAh min | 51 × 87 × 4.5 listed assembly | R7 slim | 11.66 | 11.80 | 3.75 |

The old floor was 2.65 mm. The new plate has a 0.96 mm skin under the main bay. Jauch and Adafruit sit on a 0.20 mm adhesive stack above it. The long BatterySpace pack overlaps the end hardware in plan. Three broad rails raise its supporting surface to 2.80 mm above the lower face. The two shorter, inward-open mount columns give it 0.50 mm nominal lateral clearance to the nearest screw shafts. Its own enclosure screws sit outboard. BatterySpace gives a listed size without maximum aged dimensions, so this is a fit-study margin. An assembled sample and its permitted growth determine the final depth. The Adafruit has a smaller footprint than the Jauch and a slightly greater maximum thickness.

The upper R6 mesh moves down as one piece. The lower lip and 1.60 mm seam stay on their original datums. The transition loses height through its near-vertical band. A 13 × 23 sample grid across each crown measured zero change in its profile after subtracting this translation. Each enclosure is a matched R7 base and lid assembly. [Depth cross-sections](review/LAB-40-depth-sections-r7.jpg) · [Mesh checks](validation/mechanical-fit-r7.json)

![R7 Hills, Dunes, open pack and contact face](review/LAB-40-shell-and-contacts-r7.jpg)

[Print-fit kit with three bases, four shells and three inert gauges](LAB-40-cartridge-fit-STLs-r7.zip)

## Load the base

1. Trial fit with the inert gauge. Use the base named for the protected cell and the height in the table. Import the STLs in millimetres as individual objects. Put the flat board-facing side of the base on the bed. Place the shell with its seam down and allow removable supports inside where needed. The gauge prints broad face down. Keep the contact board model for mechanical reference.
2. The 0.60 mm two-layer terminal PCB has its six gold lands facing the board through separate openings. Lower the card 1.15 mm forward of the working position and slide it back under the four retaining lips. The lips react spring force. Bond the two unpopulated underside ears in their shallow pockets to prevent the card sliding out. Keep adhesive clear of the windows. The installed land plane is 1.50 mm above the Pocket rear PCB. Selectively hard-gold plate the six wipe surfaces and supply solderable lands on the interior. The fabricator must approve its process and any removable plating connections before an order. [Terminal board](electrical/LAB-40-pack-terminal-r7.kicad_pcb)
3. Prepare the terminal board and harness on the bench. Each factory-protected pack connects positive to W1 and negative to W3. Verify polarity at the actual plug before mating. The two larger packs also bridge W4 to W8 for charge-rate selection. Leave W4 open on the slim pack. The case temperature sensor is a Semitec 103JT-025 between W2 and W8. The base can now be continuity-tested independently using a battery simulator and temperature substitution.
4. Retain the pack on smooth, burr-free lands with cell-supplier-approved, insulating adhesive. The CAD reserves 0.20 mm. 3M 9495LE is the reference thickness only. Fit the sensor flat on the broad face under a thin insulating patch. Strain-relieve the insulated leads to fixed parts of the base. Keep solder joints, wire crossings, screw points and the adhesive seam off the pouch. All connections stay inside the cartridge. Compare delivered lead exits, insulation diameter, connector size and bend radii to the dressed routes in the render before closing it. [Routed harness checks](validation/harness-r7.json)
5. Slide two M2 hex nuts into the inward-facing lid pockets before the lid is fitted. Lower the empty shell vertically over the loaded base. Two flush **M2 × 6** countersunk screws enter from the board-facing side to close it. Two separate flush **M1.6** screws enter from the outer textured face into the Pocket’s existing blind Würth posts. Use **10 mm** length with standard lids and **8 mm** with slim lids. Nominal thread engagement is 1.20 / 0.95 mm and blind-tip clearance is 0.30 / 0.55 mm respectively. Verify with the actual screw head standard, printed seat and standoff before applying torque. [Fastener checks](validation/fasteners-r7.json) · [Nut drawing](references/BelMetric-NR2SS-r7.pdf)
6. Power down and remove external power before loosening the two mounting screws. Lifting the complete pack opens its electrical connection to the Pocket. The pack contacts remain live. On an insulated work surface, remove the two underside screws to open the case. No wire crosses the seam.

## Cell-specific assembly

| Pack | Inside the case | Check on the physical sample |
|---|---|---|
| Jauch 246524 / LP735977JH | Factory protection with two 70 ± 3 mm AWG20 leads. Specify a pack-assembler-prepared direct harness. Modeled finished positive/negative paths are 25.4 / 25.1 mm plus termination allowance. The drawing lists an internal NTC and illustrates two external wires. Use the independent case sensor. | Require insulated terminations and strain relief. Leave the sealed cell tabs to the pack manufacturer. The 7.9 mm height in the CAD includes Jauch’s published cycling growth. [Jauch drawing](references/Jauch-246524-2025-r1.pdf) |
| Adafruit #328 / LP785060 | Keep the factory two-pin PH plug. The plug mates to the appropriate half of an Adafruit #1131 extension inside the end bay. Two routed lanes accommodate about 96–97 mm of the original 100 ± 5 mm lead pair, excluding insertion. The mating adapter goes to W1/W3. | Confirm the actual housing, plug polarity, slack and routing with the pack you receive. Use 1.2 A as the seller’s charge ceiling and 1.5 A as the cell drawing’s continuous discharge ceiling for the **whole system**. [Product](https://www.adafruit.com/product/328) · [PKCELL drawing](references/Adafruit-328-PKCell-r1.pdf) · [Mating extension](https://www.adafruit.com/product/1131) |
| BatterySpace #1244 / IPOD-2G37v1500 | The linked #1254 is the 3.2 mm bare foil-tab cell. #1244 incorporates that same cell, a factory protection board and 32 mm AWG26 leads with Molex 51021-0200. Mate via 51047-0200 with two 50125-8000 contacts. The mated pair sits in the narrow side bay. The modeled original lead paths are 30.7 mm before terminal insertion. | Obtain the maximum aged pack dimensions, lead exit, allowed lead bend, polarity and protection trip specification. The protected listing quotes 2 A maximum, while the cell PDF specifies **0.31 A continuous** and 3.1 A peak. Until BatterySpace reconciles those ratings for the finished pack, use 0.31 A as the continuous design ceiling. Operation of the full Pocket or an LED lid at that limit is unverified. [Bare-cell datasheet](references/BatterySpace-1254-PL325085-r7.pdf) · [Protected assembly](https://www.batteryspace.com/i-podinternalli-polymerbatteryfitsall1st2ndgenipod37volts1500mah.aspx) · [Molex mating part](references/Molex-510470200-r7.pdf) |

## Six contacts and the LED lid

| Pack pad | Signal | Host spring | Function |
|---|---|---|---|
| K1 | PACK_POS | J901 | Protected battery positive, bidirectional power |
| K2 | PACK_TS | J902 | Independent 10 kΩ thermistor |
| K3 | GND | J903 | Power and data return |
| K4 | PACK_RATE | J904 | Passive pack charge-rate strap |
| K5 | PACK_SDA | J915 | 3.3 V open-drain I²C data |
| K6 | PACK_SCL | J916 | 3.3 V open-drain I²C clock |

The original four contacts retain their physical positions. The new pair flank them at ±8 mm. At increasing X **in pack coordinates**, the order is SDA, positive, temperature, ground, rate, SCL. The Pocket rear view mirrors the X direction. Each wipe land is 2.25 × 3.25 mm on 3.20 mm pitch. The Harwin S7121-42R springs have 1.70 mm free height, a 1.50 mm working height and a 1.20 mm minimum working height. Check the combined spring force, contact resistance, wipe and card deflection on a six-contact coupon. [Contact datums](validation/contact-datums-r7.json) · [Harwin drawing](references/Harwin-S7121R-r1.pdf)

For a future illuminated lid, W5/W6 carry SDA/SCL. W7/W8 provide **protected single-cell voltage and ground** to the future local regulator and current-limited LED driver. The passive pack works with those four connections open. For the first demo, the Pocket can send an effect ID, color and brightness over I²C, with the lid driver generating the animation locally. Use a private 100 kHz segment on the RP2350B GPIO6/GPIO7 pair. U2 pins 3/4 are free on the routed host and support I²C1, and the S31 already communicates with the RP. Use host-side pull-ups to switched 3.3 V. Select a driver/buffer with powered-off high impedance and protection at the external contacts. Keep the lid dark and asleep on detach or loss of commands. The LED flex, driver, diffuser, lid attachment and firmware remain future design work. Account for lid drain while charging and measure charger termination and standby drain with the accessory fitted.

## Pocket integration and release status

The latest routed mainboard has the two matching post centers, but its JST power socket J905 and temperature wire pads W905/W906 occupy the new spring area. The included KiCad file places six springs at their real coordinates. Production mainboard copper still needs to be changed. Remove the three conflicting footprints, handle the listed local copper/via conflicts, connect PACK_POS/GND/TS, and restore hardware pack-rate selection. The separate data-dock schematic uses RP GPIO20–22. Keep its dock controls when integrating the pack and retain its charger-suspend controls. [Host spring overlay](electrical/LAB-40-host-contact-placement-only-r7.kicad_pcb) · [Copper and placement conflicts](validation/locked-host-r7.json)

For the 4.2 V BQ24074, the proposed host resistor network uses 3.40 kΩ from ISET to ground and 1.43 kΩ from ISET to K4. Open gives approximately 0.262 A, with a calculated upper bound of 0.290 A using 1% resistors and the datasheet programming-factor limit. A grounded strap gives about 0.884 A, bounded at roughly 0.98 A. Keep the existing external hot/cold hardware interlock and check open/short thermistor behavior as well. This network replaces the locked board’s single 1.00 kΩ setting. Confirm both current levels and the timeout for the larger packs with a battery simulator, plus input current, thermal regulation and accessory load before connecting a cell. [Charger datasheet](references/BQ24074.pdf)

The terminal PCB passed KiCad ERC, DRC, unconnected-pad and schematic-parity checks with errors and warnings enabled. Three loaded bases and both styles cleared the modeled shell lift and screw shafts. The fit model covers nominal lead dressing and the stated cell envelopes. Physical checks still needed include floor and card flex under the spring load, cell and harness retention, connector polarity, screw retention, temperature transfer, and loaded discharge. The slim pack also needs supplier confirmation of growth and current ratings before powering the device. [ERC](validation/terminal-erc-r7.json) · [DRC and parity](validation/terminal-parity-r7.json)

[Mounted on the six-spring Pocket concept](review/LAB-40-R7-mounted-r7.jpg) · [Board with cartridge removed](review/LAB-40-host-six-springs-r7.jpg) · [CAD and rebuilding](source/BUILD-r7.md)

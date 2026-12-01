# 4-inch LAB Pocket · R5 first-article handoff

The entire 80 × 163.765 mm Pocket is routed on eight layers. This is the active 6 × 5, 30-key board with a 4-inch non-touch Adafruit #5795 panel, Seeed 114993115 camera, 30 front indicators, 12 rear LEDs, both side expansion headers, native USB-C, the four-contact V4 data dock and one rear-left haptic motor. The PCB carries 465 footprints. KiCad 10.0.6 reports **zero unrouted connections, zero DRC violations, zero ERC violations and zero schematic-parity differences**. The project contains no per-item DRC exclusions. [Native project](layout/LAB-40-30key-8L-r5.kicad_pro) · [Board](layout/LAB-40-30key-8L-r5.kicad_pcb) · [Release audit](validation/release-audit-r5.json)

## Order files

| JLC step | Upload or setting |
|---|---|
| Quote the bare PCB | [Gerbers and plated/non-plated drills](fabrication/LAB-40-30key-dock-haptic-Gerbers-drill-r5.zip). Upload this inner ZIP directly. |
| PCB selections | FR-4, eight layers, 1.6 mm, JLC08161H-3313 nominal stack, 1 oz outer / 0.5 oz inner, black solder mask, white silkscreen, ENIG. |
| Vias | Select 0.15 mm minimum finished through drill, 0.30 mm minimum land, epoxy-filled and copper-capped via-in-pad (IPC-4761 type VII). All 2,319 vias are through vias. |
| Impedance | Specify 90 Ω differential USB and 50 Ω single-ended RF. Have CAM confirm the geometry on the quoted dielectric and copper stack before releasing the lot. Both L3 and L6 carry critical signals. The nearest ground references are L2 and L7 respectively. |
| PCBA | Double-sided assembly. [JLC BOM](assembly/LAB-40-30key-JLC-BOM-r5.csv) and [JLC placement file](assembly/LAB-40-30key-JLC-CPL-r5.csv) cover 310 top and 139 bottom placements. Check LED pin 1, the FPC contacts, bottom-side USB and microphones in the JLC placement preview before confirmation. |
| Parts availability | [Ten short rows and exact-part sourcing links](assembly/sourcing-r5.md). The S31 and all five mounting posts show zero public stock. A complete assembled order depends on sourcing those ten rows. |

The archive contains 15 Gerbers, two drill files and the KiCad Gerber job file. The native board uses a 0.127 mm minimum track and a 0.125 mm minimum board clearance. A footprint-specific rule covers the TPS61163 center-ball via. The stand is a separate assembly. [Fabricator capabilities](https://jlcpcb.com/capabilities/Capab) · [V4 stand and spring board](../../accessories/desk-data-dock-v4/README.md)

## Physical assembly

Fit both spring-contact speakers and the KOTL C0820B006F motor after reflow. The motor center is 13.0 mm from the rear-left edge and 13.9 mm above the bottom. Bond its adhesive face to the rear PCB. Trim, insulate as needed and solder the red lead to M961 pad 1 and blue lead to pad 2. Keep both leads within the modeled motor/termination envelope. The existing straight-insertion model gives 2.05 mm clearance to the dock and pack. Fit the display, camera flex, battery pack and mechanical accessories separately. J951 consists of four exposed PCB contacts. The RF tuning position L406 is DNP. [Hand-fit list](assembly/LAB-40-30key-hand-fit-r5.csv) · [Motor drawing](references-new/KOTL-C0820B006F-manufacturer-r1.pdf) · [Rear placement study](../main-40-solid-posts-r4/studies/rear-haptic-kotl-r1/README-r1.md)

## What was checked

- All 30 physical switch centers match the printed front. All 30 switch/diode/expander paths and all 29 front LED-to-LED data links were checked against the actual saved copper. The two PCA9555s have distinct I²C addresses, 0x20 and 0x21. [Pad-level check](validation/keypad-and-connectivity-r5.json)
- All 248 front support footprints with a measured body outline fall inside the glass footprint in plan view. The smallest margin is 0.45 mm. Y2 at the lower edge has 1.00 mm. The RP2350B remains under the glass. Its fifteen 100 nF bypasses are each on their assigned supply. The median matched pin-to-cap distance is 1.814 mm, with 6.00 mm at the longest pair. These are pad-center distances. Actual supply transient response needs a physical measurement. [Glass coverage](validation/panel-coverage-r5.json) · [RP2350B bypass audit](validation/rp-bypass-r5.json)
- Physical dock contact positions match V4. U952 selects the power source for the BQ24074 charger. U951 switches D+/D− to the S31. USB-C has priority. Checked S31-to-connector modeled length difference is 0.395 mm in one USB-C orientation, 0.367 mm in the other, and 0.002 mm to the dock contact centers. The dock input land to U952 is about 29.4 mm, and the U952-to-charger path is about 10.9 mm. [Signal and power paths](validation/electrical-paths-r5.json)
- Native post-refill ERC and full-board DRC, including parity and all track errors, passed. The plotted layer functions, drill files, archive integrity, board dimensions, 449 BOM/CPL designators and 83 local component PDFs were verified. [ERC](validation/ERC-r5.json) · [DRC](validation/DRC-r5.json) · [Bare-board electrical-test netlist](validation/LAB-40-electrical-r5.d356)

## First assembled unit

1. Bring up the rails from a current-limited source with the battery disconnected. Confirm S31 boot/download and RP2350B rails and clock, then run the panel/camera, memory and SD tests. Scope the RP core and 3.3 V pins during GPIO and display load steps.
2. Exercise both USB-C orientations and the powered dock, alone and with native USB present. Verify enumeration, sustained transfers, contact bounce, source priority, absence of reverse current and battery-temperature charge inhibit. The stand typically limits a default-current source to 64 mA and a higher-advertised source to 435 mA. A running display can consume the whole default budget.
3. Set U961 (DRV2605L, I²C 0x5A) to ERM mode for the KOTL motor, rated 3.0 V. Set the drive and overdrive limits from the motor rating before playing effects. Check startup current, rail droop, sound and dock clearance.
4. Verify all 30 keys, simultaneous presses and LED order. Check antenna match and range with the screen and pack installed. The RF feed includes 144.10 mm on L3. Ground-fill sampling found 0.86 mm outside the centerline ground reference on each adjacent layer, including the launches. USB speed, radio performance and charging behavior require powered first-article tests. [Ground-return measurements](validation/release-audit-r5.json)

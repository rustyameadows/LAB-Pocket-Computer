# Pocket keypad development breakout with a socketed XIAO

Proposal R1 · 2026-11-29 · Companion study for Key Deck R2

## What the prototype would test

Build the Pocket's complete 5-column, 4-row keypad so we can judge the production switch click, see the indicator in its real position above each key, and write animations across all four rows. Use the original 13.5 mm column pitch and 17 mm row pitch. Center each LED 4.17 mm above its switch. Use the same two manufacturer part numbers as the Pocket.

| Per board | Part | Purpose |
|---:|---|---|
| 20 | E-Switch TL3301NF160QG/P010515, JLC C273527 | Actual Pocket tactile switch |
| 20 | OPSCO SK6805-EC10-000, JLC C22394946 | Actual Pocket addressable RGB indicator |
| 2 | HCTL PM254-1-07-Z-8.5, JLC C2897370 | Factory-installed 1 × 7 female headers, 2.54 mm pitch |
| 20 | 1N4148WS, JLC C2128 | Isolate individual keys during simultaneous presses |
| 1 | TI SN74LV1T34DBVR, JLC C100024 | Translate the controller's 3.3 V LED data to 5 V |
| 21 | 100 nF capacitors, JLC C14663 | Local supply bypass for each pixel and the level shifter |
| 2 | 100 Ω series and 100 kΩ pull-down resistors, JLC C22775 and C25803 | LED data input conditioning |

Target a roughly 75 × 85 mm green two-layer PCB with lead-free HASL and components on one face. A user-supplied, pinned Seeed Studio XIAO MG24 plugs into the headers and provides USB power and programming. Bring four row signals, five column signals and one LED data signal to the sockets and label them for jumper-wire use. An external controller needs only data, 5 V and ground to run the pixels alone.

## Estimated batch cost

USD, delivered to ZIP 92277. These are budget estimates for a proposed layout. Recheck stock, assembled shipping weight and JLC's BOM review before ordering.

| Cost per order | 2 assembled | 5 assembled | 10 assembled | 20 assembled |
|---|---:|---:|---:|---:|
| Bare boards (5, 5, 10, 20 fabricated) | $5.20 | $5.20 | $6.40 | $18.00 |
| Switches | $10.43 | $20.71 | $36.78 | $73.56 |
| LEDs | $4.26 | $8.02 | $13.73 | $27.19 |
| Socket strips | $0.64 | $1.60 | $3.20 | $6.39 |
| Level shifters | $1.83 | $2.56 | $4.38 | $8.04 |
| Diodes, capacitors and resistors | $0.86 | $1.75 | $3.22 | $6.21 |
| Assembly setup and stencil | $9.71 | $9.71 | $9.71 | $9.71 |
| Loading allowance for four extended parts | $12.28 | $12.28 | $12.28 | $12.28 |
| Machine soldering | $0.80 | $2.01 | $4.02 | $8.03 |
| Socket soldering | $4.04 | $4.73 | $5.88 | $8.17 |
| **Factory subtotal** | **$50.05** | **$68.56** | **$99.59** | **$177.59** |
| Estimated import charge and local tax | $22.76 | $31.17 | $45.28 | $80.74 |
| Shipping allowance | $10–26 | $10–26 | $14–32 | $18–40 |
| **Delivered total** | **$83–99** | **$110–126** | **$159–177** | **$276–298** |

The budget uses JLC Economic assembly, the published 35% U.S. PCB/SMT import rate, and an estimated 7.75% local tax on duty-inclusive goods. Factory subtotals use unrounded inputs. At the stock check, JLC showed 355 switches and 50,479 LEDs. Twenty boards require 400 switches, so the twenty-board estimate depends on replenishment of the exact part at the same price tier.

The next hardware step, if selected, is schematic capture and two-layer layout. Before fabrication, verify the switch-to-LED footprint clearance, socket orientation and pinout, USB current budget, and the final assembly quote.

[Original Key Deck R2](README-r2.md) · [E-Switch at JLC](https://jlcpcb.com/partdetail/ESwitch-TL3301NF160QGP010515/C273527) · [RGB LED at JLC](https://jlcpcb.com/partdetail/23990532-SK6805_EC10000/C22394946) · [XIAO MG24 pinout](https://wiki.seeedstudio.com/xiao_mg24_getting_started/) · [JLC assembly fees](https://jlcpcb.com/help/article/pcb-assembly-price) · [JLC U.S. tariff](https://jlcpcb.com/news/logistics-update-us-china-tariff) · [California rates](https://cdtfa.ca.gov/taxes-and-fees/rates.aspx)

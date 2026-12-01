# R5 assembly sourcing · 1 December 2026

The JLC public parts query returned insufficient stock on ten of 103 distinct assembly BOM rows for a single Pocket. The other 93 rows had enough for one at the time of the query, before assembly attrition. The two PCA9555 expanders share one orderable row. JLC showed 519 of the exact E-Switch TL3301NF160QG under its drawing-suffixed listing C273527, with 30 required per board. The DRV2605L driver showed 6,592 available. [All 103 catalog checks](JLC-public-stock-2026-12-01-r5.csv)

| Part | Board function | Refs | Needed | Public stock | Exact-part source |
|---|---|---|---:|---:|---|
| ESP32-S31NRV16 | S31 host | U1 | 1 | 0 | [DigiKey](https://www.digikey.com/en/products/detail/espressif-systems/ESP32-S31NRV16/29821763) |
| 2450AT18A0100001E | 2.4 GHz antenna | ANT401 | 1 | 0 | [DigiKey](https://www.digikey.com/en/products/detail/johanson-technology-inc/2450AT18A0100001E/1560834) |
| 97730256330R | Five closed threaded mounting posts | H41, H42, H43, H901, H902 | 5 | 0 | [DigiKey](https://www.digikey.com/en/products/detail/w%C3%BCrth-elektronik/97730256330R/10056363) |
| APS6404L-3SQR-SN | RP2350B external PSRAM | U22 | 1 | 0 | [Mouser](https://www.mouser.com/en/ProductDetail/AP-Memory/APS6404L-3SQR-SN?qs=IS%252B4QmGtzzqsn3S5xo%2FEEg%3D%3D) |
| C0402C475M9PACTU | 4.7 µF capacitor | C108, C109, C110 | 3 | 0 | [DigiKey](https://www.digikey.com/en/products/detail/kemet/C0402C475M9PACTU/5767551) |
| C0603C150J5GACTU | 15 pF capacitor | C112, C113, C422, C423 | 4 | 2 | [DigiKey](https://www.digikey.com/en/products/detail/kemet/C0603C150J5GACTU/411053) |
| C1210C107M9PACTU | 100 µF capacitor | C147, C148 | 2 | 1 | [Mouser](https://www.mouser.com/en/ProductDetail/KEMET/C1210C107M9PACTU?qs=t7T%252Bw6J1MVWG%252BwA9gt9uDg%3D%3D) |
| CRCW0603169KFKEA | 169 kΩ resistor | R32 | 1 | 0 | [DigiKey](https://www.digikey.com/en/products/detail/vishay-dale/CRCW0603169KFKEA/1174920) |
| CRCW06031K43FKTA | 1.43 kΩ resistor | R901 | 1 | 0 | [DigiKey](https://www.digikey.com/en/products/detail/vishay-dale/CRCW06031K43FKTA/18738262) |
| LRC0402CS3N9GV001T | 3.9 nH RF inductor | L405 | 1 | 0 | [DigiKey](https://www.digikey.com/en/products/detail/johanson-technology-inc/LRC0402CS3N9GV001T/1915227) |

The S31 is the first part to secure. JLC also returned zero for the second exact-MPN catalog entry C9900297585 and the suffixed C9900275180 listing. Distributor links identify the exact component. Available quantities and JLC acceptance of externally sourced parts require confirmation. Ask JLC Global Sourcing for the short rows before paying for assembly. If using consignment, confirm the required quantity including setup attrition and JLC's packaging requirements before buying loose parts. [JLC parts-library and consignment procedure](https://jlcpcb.com/help/article/how-to-use-my-own-parts-for-pcb-assembly-order)

R901 uses Vishay CRCW06031K43FKTA, the 1.43 kΩ, 1%, 0603 orderable equivalent of the earlier FKEA suffix. J5’s manufacturer drawing covers the SJ-4351X family including SJ-43515TS-SMT. The native BOM, placement file and stock report describe the same 449 placements.

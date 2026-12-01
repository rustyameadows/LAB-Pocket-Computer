# LAB Pocket Computer

## Current 4-inch Pocket

**The front we are building has 30 tactile keys, six columns by five rows, with the tight spacing and the 4-inch display.** Use the front-fit model and its switch coordinates for keypad placement, covers and physical mockups. The latest battery enclosure is the standard-depth Dunes R14 with a concealed snap at each short end.

| Work | Current files on main |
| --- | --- |
| **Current electrical release** | [R5 order files, build notes and stock shortfalls](hardware/rev-4/eight-layer-30key-r5/README-r5.md) · [Routed board](hardware/rev-4/eight-layer-30key-r5/layout/LAB-40-30key-8L-r5.kicad_pcb) |
| 6 × 5 physical keypad | [Front preview](hardware/rev-4/main-40-solid-posts-r4/print/6x5-front-fit-r1/LAB-40-6x5-front-preview-r1.jpg) · [30 switch centers in mm](hardware/rev-4/main-40-solid-posts-r4/print/6x5-front-fit-r1/geometry-r1.json) · [Screen-on front STL](hardware/rev-4/main-40-solid-posts-r4/print/6x5-front-fit-r1/LAB-40-6x5-screen-front-fit-r1.stl) · [P1S plate](hardware/rev-4/main-40-solid-posts-r4/print/6x5-front-fit-r1/LAB-40-6x5-front-P1S-r1.3mf) |
| 30-key input mapping | [Alphanumeric layout and typing study](hardware/rev-4/main-40-solid-posts-r4/studies/thumb-keyboard-r1/review/LAB-40-6x5-thumb-keyboard-r1.pdf) |
| R14 Dunes battery pack | [Snap assembly and section](hardware/rev-4/battery-cartridge-r14/Assembly-r14.md) · [Editable P1S plate](hardware/rev-4/battery-cartridge-r14/print/LAB-40-Dunes-snap-P1S-r14.3mf) |
| Eight-layer placement and fit baseline | [R4 KiCad project](hardware/rev-4/main-40-solid-posts-r4/layout/LAB-40-solid-posts-r4.kicad_pro) · [Board layout](hardware/rev-4/main-40-solid-posts-r4/layout/LAB-40-solid-posts-r4.kicad_pcb) · [Board mounts and fit checks](hardware/rev-4/main-40-solid-posts-r4/README-r4.md) |
| Development hardware | [USB data dock](hardware/accessories/desk-data-dock-v4/README.md) · [Key deck](hardware/accessories/key-deck-r2/README-r2.md) · [XIAO breakout proposal](hardware/accessories/key-deck-r2/LAB-Keypad-XIAO-breakout-proposal-r1.md) |

**Electrical handoff.** R5 routes the complete 30-key Pocket on eight layers, including native USB-C, the four-contact charging/data dock and one rear haptic motor. ERC, DRC, unconnected items and PCB/schematic parity all report zero. Bare-board fabrication files are ready. The [JLC stock check](hardware/rev-4/eight-layer-30key-r5/assembly/sourcing-r5.md) identifies ten exact parts with insufficient public stock for one assembled board.

A pocket-sized creative computer for making, playing and living with tiny programs.

LAB combines the tactile character of a Pocket Operator, the playful immediacy of a Game Boy, the programmability of a calculator and the openness of a microcontroller development board. It is a platform for small games, visual and musical instruments, personal utilities, experiments and ambient desk displays.

Make an app on your computer, with or without a coding agent. Preview it in a virtual LAB, install it on the physical device, then play with it or leave it on your desk doing something delightful.

## Earlier revisions and planning

<details>
<summary>Rev A through Rev 3A and original concept documents</summary>

[Rev 3A audio revision and volume build budget](hardware/rev-3a/LAB-Pocket-R3A-handoff-r1.md) includes the routed stereo audio update, factory exports and 500- and 1,000-device cost comparisons.

[Rev 3 manufacturing handoff and build costs](hardware/rev-3/LAB-Pocket-R3-manufacturing-handoff-r2.md) covers the corrected switch BOM, factory sourcing holds, prototype budget, KiCad project and upload files.

[Rev 2 bonded-core design](hardware/rev-2/README.md) includes the narrower PCB, matched top-entry card slots, centered camera, exposed Jauch pack and an actual-size review drawing.

## Bare-board Rev A

The [first hardware revision](hardware/rev-a/README.md) includes an editable KiCad project, a full-size fit drawing, a Blender assembly, three renders and the component datasheet archive. Its 82 × 146 mm PCB has fourteen exposed touch pads, sixteen switches and clear outside corners. [Front render](hardware/rev-a/renders/front.png) · [Schematic PDF](hardware/rev-a/review/LAB-Pocket-schematics.pdf)

## Initial hardware direction

- ESP32-S3 host as the original baseline; ESP32-P4 with a separate wireless processor (e.g. ESP32-C6) is the leading camera-capable host candidate.
- Independently programmable RP2350B user processor with its own memory and flash.
- Approximately 2.73-inch square 320 × 320 color IPS display.
- Sixteen tactile buttons with app-specific mappings.
- Proposed dual capacitive touch rails, seven segments on each side of the display (14 independent touch zones).
- Factory-installed, service-replaceable internal microSD (32 GB working target) plus a separate externally accessible microSD expansion/import slot; dedicated firmware flash remains separate.
- Rear-facing programmable color camera: Seeed IMX219 (8 MP MIPI CSI-2) is the lead candidate, with ST VD66GY global shutter (1.5 MP) as a specialized alternative.
- Twelve individually addressable rear-facing RGB LEDs and raised feet for an ambient pool of light.
- USB-C rechargeable power: a thin, service-replaceable ~5,000 mAh flat LiPo is the lead concept; two 21700 Li-ion cells are an alternative form factor with roughly twice the energy and a possible integrated desk stand.
- Four sensitive digital MEMS microphones with independent channels; two ultra-thin stereo speakers (four-speaker alternative) and a required 3.5 mm CTIA TRRS headset jack with stereo output and mono microphone input.
- Bosch BMI270 six-axis IMU and rear-facing Vishay VEML3328 colorscope with white illumination; optional separate ambient light sensor and expansion.
- Raw PCB and enclosed editions.

The host manages the device and its peripherals. The user processor is a playground that developers can program through an SDK, native code or replacement firmware. Independent recovery is a key design goal.

## Original planning documents

| Document | Purpose |
| --- | --- |
| [Product brief](docs/product-brief.md) | Vision, use cases, product principles and scope |
| [Hardware architecture](docs/hardware-architecture.md) | Dual processors, peripherals, communications, power and recovery |
| [Preliminary BOM](docs/bom.md) | Candidate components, rough unit costs and sourcing assumptions |
| [Developer ecosystem](docs/developer-ecosystem.md) | SDK, virtual device, native development and agent integrations |
| [Starter applications](docs/starter-apps.md) | Candidate built-in apps and what they teach |
| [Prototype roadmap](docs/prototype-roadmap.md) | Learning sequence, benchmarks and decision gates |
| [Industrial design references](docs/design-references.md) | Original notebook sketch and generated open-board concept |

## Original project status

Concept and feasibility stage. The current hardware configuration is a working hypothesis, not a finalized design. The original preliminary cost model was $46.40 for a raw-board device at 1,000 units, including assembly, display and battery. The dual-card storage, touch rails, rear camera, revised battery/power system, revised audio and possible host/wireless changes are not yet fully priced; see the updated BOM. These are not supplier quotations.

First milestone: connect development boards, a representative display, buttons and RGB LEDs. Demonstrate a color instrument, responsive 2D graphics, interprocessor communication and recovery from crashed user firmware. Measure performance and power before committing to custom PCBA.

The Rev A schematics and layout are at design-review stage. Production firmware, full routing, supplier qualification and bench validation remain open. Licensing is undecided.

</details>

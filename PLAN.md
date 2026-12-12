# e39logger: project plan

Bus logger for a BMW E39 520i (2003, M54 engine), built around an ESP32-S3.
Status: schematic captured and passing the electrical rules check, parts placed on a 120 x 74 mm six-layer board (re-laid 2026-12-12, was 126 x 74), routed by script with no design rule errors, supplies on layer 4. The production files in `fab/jlcpcb/` are from the earlier layout and have not been regenerated. Not reviewed by a person, the validation gates are open, and nothing has been released for fabrication. Date: 2026-12-08.

## 1. Goal

A permanently installed logger that records the car's buses, position and motion,
sleeps on the battery without draining it, and cannot disturb the car.

## 2. Requirements

### Confirmed by the owner

| Topic | Requirement |
|---|---|
| Car | BMW E39 520i, 2003 |
| Buses | I-bus, K-bus, D-bus (diagnostic line) and CAN |
| Bus access | CAN, I-bus and K-bus are read-only. D-bus is read/write (diagnostic requests). |
| Power | Permanent 12 V supply. Hibernates most of the time. Switched 12 V means "stay on". |
| Protection | Fused (inline at the taps since 2026-12-12, no fuse on the board). Designed to automotive standards. |
| Storage | No SD card (too fragile). |
| Sensors | GPS and accelerometer. |
| Live view | Phone or laptop can show live telemetry. |
| Process | From 2026-11-28, by the owner's instruction: Claude makes the remaining design decisions, keeps the design simple, and does not over-optimise the hibernation current. Decisions and reasons are recorded in `docs/design-decisions.md`. The owner is asked only for things only they can supply. (Before that date every part and arrangement needed the owner's explicit go.) |
| Processor | ESP32-S3 module (Raspberry Pi and STM32 considered and rejected) |
| D-bus transmit | Ignition on only: the driver is powered from switched 12 V |
| Storage | Soldered eMMC, about 8 GB. The board is machine assembled. |
| Motion sensor | 6-axis with gyro (ST ASM330LHH family, automotive-qualified) |
| LTE | Optional footprint, Europe band variant. The board works with the modem unpopulated. |
| Mounting | Behind the dash or glovebox, so external GPS and LTE antennas |
| Scope | Hardware first. Firmware starts once the schematic is agreed. |

### Proposed by Claude, not yet confirmed

| Topic | Proposal |
|---|---|
| Read-only enforcement | Physical, not firmware: no transmit path exists on the board for CAN, I-bus or K-bus |
| Crash-safe state | Small FRAM next to the eMMC |
| GPS | u-blox MAX-M10S on I2C, external active antenna, backup supply for fast fix |
| LTE modem | Cat 1 bis module behind a load switch |
| Sleep budget | Under 100 µA from permanent 12 V |
| Wake sources | Switched 12 V, I/K-bus activity, CAN activity, motion, timer |
| Input protection | Designed to ISO 7637-2 and ISO 16750-2 pulses: load dump, reverse polarity, cold crank |
| Parts | AEC-Q qualified where such parts exist. ESP32, GPS and LTE modules are not qualified. |
| Live view | Wi-Fi access point with built-in web dashboard, SavvyCAN-compatible stream over Wi-Fi and USB |
| Connector | One automotive header for power, ground and buses. USB-C for flashing and debug. |
| Board | 6 layers, 120 x 74 mm (126 x 74 until the fuse holders were removed, 2026-12-12), machine assembled (JLCPCB), parts on one side (decided 2026-12-07, see `docs/design-decisions.md`) |

### Rules for choosing parts (set by the owner)

- Parts come from the JLCPCB assembly library first. Any part outside it is an exception and needs the owner's explicit go. Availability is confirmed from the listing, not from memory.
- Small passives (owner's decision, 2026-11-27): Basic commercial-grade resistors and small capacitors for ordinary jobs such as pull-ups, dividers and decoupling. Automotive-grade parts for anything on the car's 12 V line, on bus wires, or carrying real stress. The parts list flags which is which.
- Lookups are done on the live JLCPCB parts search through the owner's Chrome. The third-party catalogue mirror missed common parts and is not trusted for "not found".
- Fuses (owner's decision, 2026-12-12): no fuse on the board. Each 12 V feed gets an inline MINI blade fuse at its tap, 2 A (3 A at most), which protects the wire and the board and is still replaceable by hand with a standard car fuse. This replaces the earlier rule, kept here for the record: any fuse that can be bought as a blade-style fuse gets a blade-style holder on the board, so it can be replaced by hand with a standard car fuse. A soldered fuse is only considered where no suitable blade fuse exists, and then as a question to the owner.
- Owner-approved choices stand until the owner changes them. When evidence shows one may not meet requirements, it is brought to the owner as a question with options, not reopened or changed by an agent. New selections must be supported by datasheets and sourcing checks.
- For every function, many alternatives are surveyed: modern parts and long-standing standard ones.
- Recommendations are based on what people actually use (open designs, dev boards, forums, commercial products found online), not only on matching specifications.

## 3. Open decisions

Phase 0 decisions were closed on 2026-11-27 (see section 2). The architecture and first five block notes are now drafted, but they are not schematic sign-off. Open for the next gate:

1. Exact ESP32-S3 module variant and pin assignment with usable-pin and boot-strap checks.
2. Worst-case sleep-current budget using datasheet maxima and measured module current.
3. E39 electrical measurements: bus levels, sleep state, CAN tap location, D-bus pins, and power sources.
4. Remaining part approvals and sourcing checks listed in the block notes.

## 4. Things to check on the car

| Check | Why it matters |
|---|---|
| Instrument cluster type (high with pixel text display, or low) | Decides whether a separate I-bus exists |
| Manual or automatic gearbox | Automatic adds gearbox messages on CAN and the D-bus |
| Where to tap CAN (cluster connector or engine computer harness) | CAN is not on the OBD socket in the E39 |
| Where to tap I-bus and K-bus (for example behind the radio or at the cluster) | Sets cable lengths and connector pin count |
| OBD socket pinout: D-bus on pin 7 and pin 8 | From memory, must be verified before wiring |
| A permanent and a switched 12 V source, and their existing fuses | Sets the inline fuse ratings |

## 5. Phases

Each phase ends with a review by the owner, and the next phase does not start before that. The owner makes every design decision. The validation gates in `docs/validation-gates.md` still apply before fabrication.

| Phase | Work | Output | Owner decides |
|---|---|---|---|
| 0. Requirements | Close the open decisions in section 3 and the car checks in section 4 | This file, updated | Everything in section 3 |
| 1. Architecture | Block diagram, power tree, sleep current budget, pin assignment | `docs/architecture.md` | Block structure, sleep budget, pin map |
| 2. Block design | One block at a time: part choice, circuit, calculations, alternatives | One design note per block | Part and circuit for each block |
| 3. Schematic | Capture in KiCad 10, electrical rules check | `e39logger.kicad_sch`, PDF | Schematic sign-off |
| 4. Simulation | Input protection against the ISO pulses, bus receivers, CAN tap, hand-over and hold-up time | `sim/` results | Whether margins are acceptable |
| 5. Sourcing | Stock, price and part numbers for every line | BOM | Substitutions, total cost |
| 6. Layout | Placement, routing, antenna and high-current rules, design rules check | `e39logger.kicad_pcb` | Placement, connector positions, size |
| 7. Fabrication | Gerbers, placement file, assembly drawing | `fab/` | Order |
| 8. Bring-up | Bench test plan, then in-car install plan | `docs/bringup.md` | When it goes in the car |

Block order for phase 2 (most safety-relevant first):

1. Power input: reverse polarity, transient protection (fuses are inline in the car)
2. Regulators, power gating and hibernation
3. Wake logic and switched 12 V sensing
4. CAN receiver (listen-only)
5. I-bus and K-bus receivers
6. D-bus transceiver
7. Processor core, USB, pin map
8. Storage and power-fail hold-up
9. GPS, accelerometer, clock
10. LTE (if kept)
11. Connectors and test points

## 6. Folder layout

Mirrors the `upsbridge` project.

| Folder | Contents |
|---|---|
| `docs/` | Architecture, block design notes, datasheets |
| `lib/` | Project symbols and footprints |
| `scripts/` | Schematic and board generator scripts |
| `sim/` | Simulations |
| `fab/` | Fabrication outputs |

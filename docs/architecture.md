# e39logger: architecture (draft)

Status: architecture draft, updated 2026-11-27 after the first validation pass. Part numbers outside `parts.md` are still candidates; this is not schematic sign-off.

**Review status:** power protection, crank ride-through, awake-rail voltage, wake capture and
power-domain isolation remain unproven. See `power-and-integration-review.md`, and `review-response.md` for what has since been
resolved on paper and which decisions are waiting for the owner; historical
simulated voltages in the block notes are examples, not ratings or worst-case guarantees.

## 1. Block diagram

```mermaid
flowchart LR
  subgraph CAR[Car]
    B30[Permanent 12 V]
    B15[Switched 12 V]
    CAN[CAN H/L]
    IB[I-bus]
    KB[K-bus]
    DB[D-bus]
  end

  B30 --> F1[Inline fuse 2 A, in the car] --> D1[Series diode 1000 V] --> LIM[Proposed limiter] --> VL[V_LIM]
  B15 --> F2[Inline fuse 2 A, in the car] --> PROT2[Protection] --> VIGN[VIGN_PROT]

  VL --> LDO[Always-on linear regulator 3.3 V] --> SW[Power switch, higher input wins]
  VL --> BUCK1[Awake buck 3.5 V] --> SW
  SW --> R33[3V3 rail]
  VL --> BUCK2[LTE buck 3.8 V, with undervoltage cut-out] --> VLTE[V_LTE]
  R33 --> LS[Load switch] --> PER[3V3_PERIPH]

  R33 --> MCU[ESP32-S3]
  R33 --> WAKE[I/K-bus receivers and wake]
  R33 --> RTC[Clock]
  PER --> EMMC[eMMC] --- MCU
  PER --> IMU[6-axis IMU on SPI] --- MCU
  PER --> FRAM[FRAM] --- MCU
  PER --> GPS[GPS] --- MCU
  PER --> CANRX[CAN receiver, listen-only] --> MCU
  VLTE --> LTE[LTE modem, optional] --- MCU

  CAN --> CANRX
  IB --> WAKE
  KB --> WAKE
  WAKE --> MCU
  WAKE --> EN[Wake logic] --> BUCK1
  MCU --> EN
  DB <--> DTX[D-bus transceiver] <--> MCU
  VIGN --> DTX
  VIGN --> IGNS[Ignition sense] --> MCU
  IGNS --> EN
  USB[USB-C] --- MCU
```

Key points:

- **Front end:** series diode (the fuse is inline in the car's wiring, not on the board) and proposed limiter. Its maximum output and survival during a load dump of up to 101 V are not established. The intended arrangement does not clamp the car's supply.
  Paper result since (`review-response.md` sections 2 and 3): worst-case limiter output 36.8 V at 25 °C and 39.3 V at 85 °C with the 30 V zener, against 44 V absolute and 40 V operating for the buck regulators; junction rise in the dump under 20 K. Bench confirmation is still required.
- **Two 3.3 V regulators:** a small always-on linear regulator for hibernation, and a larger switching regulator that runs only when awake. A power switch chip joins them so they stay isolated from each other.
- **Wake logic:** ignition and I-bus or K-bus activity switch the awake regulator on in hardware at the same moment they wake the processor. The processor then holds it on.
- **Peripherals** hang off a load switch and are fully off in hibernation.
- **Read-only by construction:** the CAN, I-bus and K-bus blocks have no transmit path. Only the D-bus block can drive a car wire, and its driver is powered from switched 12 V.
- **Wake sources (agreed):** switched 12 V, I-bus or K-bus activity, timer. No CAN wake, no motion wake.

## 2. Operating states

| State | Entered when | Powered | Not powered |
|---|---|---|---|
| Hibernate | Ignition off and buses quiet for a set time | Processor in deep sleep, wake comparators, clock, optionally GPS backup | Everything else |
| Bus watch | I-bus or K-bus activity, ignition off | Processor, I/K-bus receivers, eMMC | CAN, GPS, LTE, D-bus driver (no supply) |
| Drive | Switched 12 V present | Everything, LTE if fitted | |
| Timer wake | Timer | Processor, battery voltage measurement, optionally LTE for a report | Rest |

This table states intended behavior, not an implemented rail configuration. With the single
`3V3_PERIPH` switch shown, turning on eMMC also powers every device on that rail; separate
switches, different rail placement, or different state definitions are needed for selective
power-off. GPS backup needs its own defined supply path and safe control state.

## 3. Power tree

| Rail | Source | Load | Notes |
|---|---|---|---|
| `V_LIM` | Permanent 12 V after the inline fuse, series diode and limiter | All three regulators | Operating and transient voltage ranges are unverified; crank and light-load limiter corners need analysis and testing. Calculated since: up to 39.3 V at 85 °C in a load dump, 4.1 to 4.9 V with 6 V at the connector and up to 1.5 W drawn (`review-response.md` sections 2 and 5). |
| `3V3` | Power switch, fed by the always-on regulator (3.3 V) and the awake regulator (proposed 3.5 V) | Processor, bus receivers and wake circuit, clock, GPS backup | Existing buck divider can exceed 3.6 V at a tolerance corner; rail not approved. No divider fits between the always-on regulator's 3.37 V and the 3.6 V limit with margin: owner decision D1 in `review-response.md`. |
| `3V3_PERIPH` | Load switch from `3V3` | eMMC, IMU, FRAM, GPS, CAN receiver logic | Off in hibernation |
| `V_LTE` (3.8 V) | LTE regulator from `V_LIM` | LTE modem | Fitted only with the modem. Undervoltage cut-out so the modem drops out before the logger in a deep crank. Enable divider 270 kohm over 47 kohm: cut-out 5.2 to 8.7 V, restart 6.4 to 9.3 V at the regulator input (block 2). |
| `VIGN_PROT` | Switched 12 V after the inline fuse and protection | D-bus driver, ignition sense | Not a supply for anything that must run while parked. Its protection is not designed yet. |

Parts with the owner's go are listed in `parts.md`. The reasoning is in `blocks/01-power-input.md` and `blocks/02-regulators.md`.

The CAN receiver uses the selected 5 V transceiver and therefore adds the switched TPS7B8250 5 V rail described in block 4.

## 4. Sleep current budget

Target (agreed): under 100 µA from permanent 12 V in hibernation.

The always-on regulator is linear, so every µA drawn on the 3.3 V rail comes straight from the battery.

Recomputed 2026-11-27 in `review-response.md` section 10. Marks: [DS] datasheet table, [CALC] calculated, [SIM] simulated, [ASSUMED]. All figures in µA.

| Item | Typical | Maximum | Source of figure |
|---|---|---|---|
| ESP32-S3 module, deep sleep | 7 (timer only), 8 (RTC peripherals on) | not specified; variants with in-package PSRAM "might be higher" | [DS] ESP32-S3-WROOM-1 v1.8 table 6-7, 3.3 V, 25 °C |
| Always-on regulator's own current | 6 | 15, -40 to 125 °C | [DS] ROHM BD733L2 |
| Power switch, input in use | 1.35 | 3.7 to 85 °C, 4.5 to 105 °C | [DS] TI LM66200 table 6.5 |
| Power switch, other input | 0.05 to 0.22 | 0.32 | [DS], test condition differs |
| Awake and LTE regulators, shut down, two | 2.0 | 6.0 at 25 °C only, no hot limit | [DS] TI LMR14030-Q1 |
| 5 V regulator for CAN, shut down | 0.3 | 1.0 | [DS] TI TPS7B82-Q1 |
| Bus comparators, two | 0.78 | 1.8 | [DS] TI TLV7031 table 6.7 |
| Bus reference divider and hysteresis resistors | 1.6 | 1.9 at 14.4 V | [CALC] |
| Limiter gate zener and gate leakage | under 0.1 | 0.2 at 25 °C | [DS] CJ BZT52C30, IXTA3N50D2 |
| Ceramic capacitors on the limiter node | under 0.1 | 0.8 at 25 °C | [ASSUMED] insulation figure |
| Bulk capacitor behind the limiter | not specified | **50** at rated voltage, after 2 minutes | [DS] Panasonic ZA series, 0.01 CV |
| 3.3 V rail capacitor | not specified | **63** at rated voltage, after 2 minutes | [DS] Murata ECAS specification |
| Clock chip (candidate) | 0.16 | not known | Maker's product page |
| Battery voltage divider | 1.3 | | [ASSUMED] 10 Mohm, not designed |
| Wake logic, ignition sense, LTE enable network | 0 | leakage only | Concepts in `review-response.md` sections 6 and 7 |
| Load switch and switched devices, off | not known | not known | Parts not chosen |
| **Total without GPS backup, without the two polymer capacitors** | **about 21** | about 33 for the rows that have a maximum, plus the module | [CALC] |
| GPS backup, when the firmware keeps it on | 28 | not specified | [DS] u-blox MAX-M10S R08 table 17 (part not yet approved) |
| **Total with GPS backup, without the two polymer capacitors** | **about 49** | | [CALC] |
| Through the bus wires, drawn from the car and not through the logger's supply pin | 2.7 per bus while the bus is high | | [SIM] `sim_busrx.py` |

With every available maximum, three times typical assumed for the module and typical for the GPS
backup, the sum is about 57 µA without and 85 µA with GPS backup. The two polymer capacitors are
kept out of the sums: their datasheet leakage limits (50 and 63 µA at rated voltage) would by
themselves exceed the budget, and their real leakage at 12.6 V and 3.3 V is not specified. That is
owner decision D7 and measurement M11.

The typical column is an estimate, not evidence that either case meets the budget.
The 5 V regulator shutdown, divider, pull-up, protection and PCB leakage also need explicit
accounting. Measure current at the battery connector over the intended temperature range.

## 4a. Logging data rate

Recomputed 2026-11-27 in `review-response.md` section 10. Raw payload, before file-system overhead. All [CALC] from the stated assumptions.

| Stream | Assumption | Rate | Per hour |
|---|---|---|---|
| IMU at 100 samples/s | 6 axes x 2 bytes + 4-byte timestamp = 16 bytes | 1.6 kB/s | 5.8 MB |
| IMU at 1,000 samples/s | 16 bytes per sample (12 bytes if read in blocks with one timestamp per block) | 16 (12) kB/s | 57.6 (43.2) MB |
| CAN, expected | 1,000 frames/s [ASSUMED, to be measured on the car], 16 bytes per frame | 16 kB/s | 57.6 MB |
| CAN, bus saturated | 4,500 frames/s at 500 kbit/s | 72 kB/s | 259 MB |
| I-bus, K-bus, D-bus, each, saturated | 873 bytes/s plus timestamps | 1.3 kB/s | 4.7 MB |
| GPS at 10 Hz | 40 bytes per fix [ASSUMED] | 0.4 kB/s | 1.4 MB |

| Case | Per hour | Hours on 8 GB with 7,000 MB usable [ASSUMED] |
|---|---|---|
| Typical drive, IMU at 100 samples/s | about 67 MB | about 104 |
| Typical drive, IMU at 1,000 samples/s | about 119 MB | about 59 |
| Everything saturated, IMU at 1,000 samples/s | about 331 MB | about 21 |

The "about 40 MB per hour extra" in section 7 corresponds to block-stamped samples (43.2 MB). With a
timestamp on every sample it is 57.6 MB.

## 5. Processor resources and provisional pin map

**The previous map was invalid:** GPIO38 and GPIO39 cannot measure analog voltages, and the
peripheral switch and awake-regulator hold were omitted. The following is a feasibility exercise,
not an approved pin assignment or a module selection.

**Temperature rating (added 2026-11-27):** the module datasheet (v1.8, section 1) rates the R8
variants, including N16R8, to 65 °C ambient, or 85 °C only with PSRAM error correction enabled.
Other variants are rated 85 °C and the H4 variants 105 °C. This has to be weighed when the module
variant is chosen (open decision 1 in `PLAN.md`).

The reference candidate is **ESP32-S3-WROOM-1-N16R8**. Its 8 MB octal PSRAM occupies module
GPIO35-37; GPIO26-34 are not available at the module pads. GPIO0, GPIO3, GPIO45 and GPIO46 are
strapping pins and are kept out of the allocation below. GPIO19 and GPIO20 are the native USB
pair. GPIO43 and GPIO44 are the default UART0 TX/RX pins, respectively, and GPIO39-42 are JTAG
pins; using them for peripherals affects those debug interfaces.

| GPIO | Candidate signal | Constraints |
|---:|---|---|
| 1 | Battery voltage ADC | ADC1; protected and scaled input required |
| 2 | Ignition voltage ADC | ADC1; sharing this analog node with digital wake is **not yet proven** |
| 4 | I-bus receiver | RTC GPIO; data and candidate level wake input |
| 5 | K-bus receiver | RTC GPIO; UART RX and candidate level wake input |
| 6 | Awake-regulator hold | Output to hardware wake/hold logic |
| 7, 8, 9, 10 | eMMC D0, D1, D2, D3 | 4-bit SDMMC |
| 11, 12 | eMMC CMD, CLK | SDMMC; voltage, pull-ups and power-off isolation to verify |
| 13 | CAN RX | TWAI receive; transceiver TX hard-wired silent |
| 14, 15 | D-bus RX, TX | UART; output must be inactive safely at reset |
| 16, 17 | LTE RX, TX | UART; optional modem |
| 18 | LTE modem control | Candidate PWRKEY; actual modem requirements not yet known |
| 19, 20 | USB D-, D+ | Native USB |
| 21, 38 | I2C SDA, SCL | Clock, GPS and FRAM; power-domain isolation still open |
| 39 | Peripheral load-switch enable | Safe default and sequencing required |
| 40, 41, 42 | IMU MOSI, MISO, CS | SPI; JTAG pins |
| 43 | IMU SCK | UART0 TX/boot output; prove no harmful boot pulses or back-power |
| 44 | IMU interrupt | UART0 RX; external loading must not interfere with boot/debug |
| 47 | LTE buck enable | Safe default and modem power-down sequencing required |
| 48 | GPS backup control | Candidate switch control; safe default and sleep retention required |

This uses **29 GPIOs** and has **no verified spare**. It does not yet allocate the D-bus
switched-pull-up control, the D-bus transceiver enable, the CAN 5 V regulator enable, GPS time
pulse, or a status LED. Some may be combined or fixed by hardware, but none is free without a
circuit and behavior review. GPIO3/45/46 may be usable under carefully controlled reset
conditions; they are not counted as spare. GPIO0 is reserved for boot/download. The original
36-signal budget was not a validated physical pin count, and this map does not prove that the
complete design fits.

### Rescue plan: I2C analog and digital I/O

If GPIOs remain insufficient, consider the **TI TLA2528** as an I2C I/O expander. It has eight
independently configurable channels for 12-bit analog input, digital input or digital output.
For example, battery and ignition voltage measurement and suitable slow controls could move to
it, freeing ESP32 pins. The existing bus already needs two GPIOs; the candidate would share it
with the clock, GPS and FRAM. This is a fallback, **not an approved part or architecture change**.

The [TLA2528IRTER listing](https://jlcpcb.com/partdetail/TLA2528IRTER/C2866175) is JLCPCB
Extended, C2866175; current stock and price remain unconfirmed. The part is commercial-grade
and rated from -40 to +85 °C, not automotive-qualified. Its channels default to analog inputs
after reset. Before using it, check safe external defaults, I2C address conflicts, awake and
sleep current, input divider and transient protection, power-domain isolation and back-powering.
Bus receivers, ignition wake and safety-critical startup behavior must not depend on I2C polling.
See the [TI product information and datasheet](https://www.ti.com/product/TLA2528).

Additional constraints before approval:

- The ESP32-S3 has three hardware UARTs: this allocation assumes K-bus, D-bus and LTE use them
  concurrently. Reassign or disable the UART0 boot console before normal peripheral use. I-bus
  software/pulse decoding still needs to be demonstrated at the required traffic rate.
- The SDMMC host can route signals through the GPIO matrix and supports 3.3 V eMMC. Actual
  device I/O voltage, startup, power-off isolation and layout remain to be verified.
- Deep-sleep GPIO wake is **level**, not edge capture. I/K-bus idle polarity and ignition wake
  must be made compatible with the selected wake scheme, including mixed-polarity cases. Hardware
  must hold the awake regulator on long enough for the processor to take over.
- Wake and processor boot take time: the triggering byte or message cannot be assumed captured.
  Measure startup latency and decide whether losing it is acceptable or buffering is required.
- Concepts proposed 2026-11-27 (`review-response.md` sections 7 and 8): bus edges are stretched
  onto one active-high wake node that also enables the awake regulator, which makes the wake a
  level and removes the mixed-polarity case; the I2C bus is split by a two-transistor switch so the
  clock stays reachable with the peripheral rail off. The first message after wake is lost with
  this architecture (owner decision D4).
- All switched-off peripherals must be checked for back-power through their signal pins. The
  architecture currently puts eMMC, GPS, IMU, FRAM and CAN logic on one switched rail, so the
  selective operating-state table above is not yet demonstrated.
- Confirm the exact module's availability, temperature rating and owner's go, the EN/boot circuit,
  USB flashing, and safe default levels before adopting this table.

Sources: [Espressif GPIO and RTC GPIO](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/gpio.html),
[ESP32-S3-WROOM-1 datasheet](https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf),
[SDMMC host](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/sdmmc_host.html),
[UART](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/uart.html),
and [sleep modes](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/system/sleep_modes.html).

Known address overlap to check: FRAM parts occupy 0x50 to 0x57 and the RV-3032 class clock chip sits at 0x51.

## 6. Timekeeping

- **Target (agreed):** timestamps within a second, even after weeks parked.
- **Clock chip:** temperature-compensated class on I2C, powered from the always-on `3V3` rail. Candidates surveyed so far: RV-3032-C7, NXP PCA2131, DS3231. The exact chip remains unselected.
- **GPS:** corrects the clock at every fix. Timer wakes for a correction while parked are a firmware option.
- **Backup:** none. If the car battery is disconnected, the clock restarts and events are marked unsynchronised until the next GPS fix.
- **I2C across two power domains:** the clock is always powered, while GPS and FRAM are proposed on the switched rail. The IMU is on SPI. Switched pull-ups do not provide a usable bus while that rail is off; RTC access and power-off isolation both need an actual circuit.

The RV-3032-C7 candidate specifies ±2.5 ppm at -40 to +85 °C, equivalent to ±4.54 s over
three weeks before other errors. GPS corrections or another time source are therefore needed
to guarantee the one-second target over that interval.

Checked 2026-11-27: 2.5 ppm x 21 days = 4.54 s is correct, and 1 s is reached after 4.63 days.
The maker's product page gives ±1.5 ppm from 0 to 50 °C, ±2.5 ppm from -40 to 85 °C and ±20 ppm
from 85 to 105 °C. Holding 1 s for three weeks would need 0.55 ppm, which no surveyed clock chip
offers. Options (relax the live target, correct stored data at the next fix, GPS wakes every three
days) are owner decision D6 in `review-response.md`.

## 7. Decisions taken (2026-11-27)

| Decision | Outcome |
|---|---|
| GPS backup supply in hibernation | Switchable by firmware |
| Power tree | A depletion-transistor limiter holds the regulator input near 30 V, followed by separate always-on, awake and LTE regulator paths. LTE is deliberately allowed to drop out before the logger during a deep crank. |
| Load dump | Ride through an unsuppressed 90 to 101 V load dump without clamping it |
| Cranking | Keep running down to about 6 V at the connector |
| Parts sourcing | JLCPCB library first, exceptions need the owner's go |
| Clock | Compensated clock chip plus GPS sync, no backup supply |
| Read-only on CAN, I-bus, K-bus | Physical: no transmit path on the board |
| Wake sources | Switched 12 V, I-bus or K-bus activity, timer |
| Sleep budget | Under 100 µA |
| Sensor bus | IMU on its own SPI link, GPS, FRAM and clock on I2C |
| Motion logging rate | Adjustable from 100 to 1,000 samples a second (at 1,000 it roughly doubles the log size, my estimate of about 40 MB per hour extra) |

Still open: exact ESP32 module pin map, worst-case sleep budget, E39 measurements, and bench validation of the protection and bus interfaces.

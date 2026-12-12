# Block 4: CAN receive (listen-only)

Status: transceiver, tap protection and 5 V regulator decided. Series resistor value awaits a bench test. 2026-11-27.

## Requirements

| Item | Requirement |
|---|---|
| Bus | E39 powertrain CAN, 500 kbit/s, tapped as a stub with no termination (CAN is not on the OBD socket in this car) |
| Read-only | Enforced physically: the processor has no way to put a bit on the bus |
| Unpowered behaviour | The receiver is off in hibernation, so its bus pins must be high impedance when unpowered |
| Wake | Not a wake source |
| Supply | 3.3 V switched logic rail plus a gated 5 V rail for the selected TJA1051. |

## Decision on how strict read-only is for CAN (owner, 2026-11-27)

**A standard automotive CAN transceiver with its driver hard-wired off.** The transmit input is tied to the supply, the silent pin (if the part has one) is strapped, and neither is connected to the processor. The chip contains a driver, but nothing on the board can activate it.

This differs from the I-bus and K-bus, where no driver exists at all. The reason is that a home-made CAN receiver is hard to get right, while a hard-wired transceiver keeps a proper, standards-compliant receiver.

## Survey (2026-11-27)

Datasheets opened for the TI, NXP, onsemi and Microchip parts below. JLCPCB read live. **No CAN transceiver is a Basic part.** All are Extended.

### What real loggers and interfaces do

| Design | How listen-only is enforced |
|---|---|
| comma panda | Firmware only. The transceivers are enabled regardless. |
| CANedge2 | A configuration mode (no acknowledge, no transmit). Mechanism not stated. |
| Macchina M2 | TJA1051 with its transmit input and silent pin both wired to the processor: capable, but firmware-controlled |
| candleLight / CANable | Firmware silent mode |
| OVMS v3 | Both: controller listen-only plus a transceiver mode pin driven by the processor |
| RejsaCAN v3 | SN65HVD230, mode pin on a processor pin, no listen-only claim |
| ELM327 | Firmware, silent monitoring by default |
| Kvaser | Software silent mode, plus one product advertised as hardware-silent ("cannot transmit"), method undisclosed |

None of the open designs found enforces listen-only purely in hardware. This board would be stricter than all of them.

Reports of taps disturbing a bus:

- **Wrong bit rate while acknowledging:** the ELM327 datasheet and CSS Electronics both warn that a node which is not silent and runs at a slightly wrong bit rate causes errors on the bus. A hard-wired silent node cannot do this.
- **Cutting the transmit wire:** one account of an ESP32 with its transmit pin simply disconnected that then stopped receiving. A floating transmit input is the likely cause (my reading). It supports tying the input to the supply, not leaving it open.

### Transceivers, from datasheets

| Part | Supply | Silent pin | When unpowered | Bus fault voltage | Automotive grade |
|---|---|---|---|---|---|
| TJA1051T/3 | 5 V plus a logic supply pin (2.8 to 5.5 V) | Yes | "Ideal passive", 5 µA maximum leakage, lets go of the bus if either supply drops | plus or minus 58 V | Yes |
| TCAN1051 family | 5 V, logic supply pin on the V versions | Yes | Bus and logic pins high impedance | plus or minus 58 V (70 V on H versions) | Grade 1 |
| TJA1057GT/3 | 5 V plus logic supply pin | Yes | Ideal passive | plus or minus 42 V | Yes |
| NCV7357 | 5 V | Yes | No disturbance | plus or minus 42 V | Grade 0 |
| SN65HVD233 / 235 | 3.3 V only | A mode pin held high gives "listen only": driver off, receiver on | "Does not disturb the bus" | plus or minus 36 V | Q1 versions exist, but the stocked ones are not Q1 |
| SN65HVD230 | 3.3 V only | Mode pin high gives a listen-only standby | Does not disturb the bus | minus 4 to plus 16 V only | Q versions exist |
| TCAN330 / 337 | 3.3 V only | Yes | High impedance | plus or minus 14 V only, too low for a car | not seen |
| TCAN3413 / 3414 | 3.3 V | No (standby only) | High impedance | plus or minus 58 V | not seen |
| ISO1044B / ISO1042 | Isolated, needs an isolated 5 V on the bus side | No | High impedance | plus or minus 58 V | 1042-Q1 exists |

### JLCPCB in stock

| Part | Maker | JLCPCB | Stock | Price | Supply and mode pin |
|---|---|---|---|---|---|
| TJA1051T/3/1J | NXP | C38695 | 141,055 | 0.50 EUR | 5 V plus logic supply, silent pin |
| TJA1051TK/3/1J | NXP | C2875699 | 20,458 | 0.82 EUR | Same, leadless package |
| TCAN1051HGVDR | TI | C124013 | 2,498 | 1.30 EUR | 5 V plus logic supply, silent pin, 70 V fault rating, not Q1 |
| TCAN1051GVDRQ1 | TI | C190986 | 771 | 0.76 EUR | 5 V plus logic supply, silent pin |
| NCV7357D13R2G | onsemi | C603987 | 179 | 0.56 EUR | 5 V, silent pin |
| SN65HVD235DR | TI | C111810 | 15,705 | 1.42 EUR | 3.3 V, listen-only by mode pin |
| SN65HVD233DR | TI | C61643 | 1,647 | 0.80 EUR | 3.3 V, listen-only by mode pin |
| SN65HVD230DR | TI | C12084 | 134,141 | 0.52 EUR | 3.3 V, low fault rating |

Clones are listed under the TJA1051 name (Tokmas, SIT, Chipanalog). The maker must be NXP.

Protection parts in stock: PESD2CAN (C75176), PESD1CAN (C15771), SZNUP2105LT1G automotive (C233494), and common-mode chokes from TDK and Murata.

### Protecting the tap

- **Series resistors in both CAN wires:** no published limit was found. From the TJA1051's own figures (input resistance 19 kohm minimum, 0.9 V threshold, 1.5 V on the bus) the receiver would still work with several kohm per wire, so about 1 kohm per wire leaves margin. That is a derivation, not a datasheet figure, and needs simulation and a bench test. Its value: a failed chip or a short on the board can then load the car's bus with no less than 2 kohm, against a bus impedance of 60 ohm.
- **TVS diode:** if fitted behind the series resistors, a TVS that fails short only takes out the logger's own channel, not the car's bus.
- **Common-mode choke:** a receive-only node emits nothing, so it is optional.

### E39 details still not confirmed

Wire colours from a BMW training document (CAN-Low yellow/brown, CAN-High yellow/black or yellow/red), the tap point and pin numbers at the cluster, and an E39-specific capture of message identifiers. E46 identifiers at 500 kbit/s are confirmed in rusEFI's code: 0x153, 0x316, 0x329, 0x613, 0x615.

## Decisions (owner, 2026-11-27)

| Topic | Decision |
|---|---|
| Transceiver | **NXP TJA1051T/3/1J**, SO8, JLCPCB C38695, 141,055 in stock, 0.50 EUR. Transmit input and silent pin both strapped to the logic supply, receive output only to the processor. |
| Tap protection | About 1 kohm in each CAN wire at the connector, then a small automotive TVS, then the transceiver |

Consequences and open points:

- **A gated 5 V supply is required** for the transceiver; the selected TPS7B8250QDGNRQ1 implementation is described below.
- **The 1 kohm value is not approved yet.** It is my derivation and needs simulation and a bench test.
- **TVS candidate under the passives rule:** onsemi SZNUP2105LT1G (automotive, C233494, 178,033 in stock, 0.06 EUR). Series resistors from an automotive series.
- **Datasheet points to confirm for the schematic:** current drawn from 5 V while listening, and the state of the bus pins when the 5 V supply is present but the logic supply is off.

## Series resistor check (simulation, 2026-11-27)

Script `sim/sim_cantap.py`, results `sim/cantap_results.md`. One 2 µs bit at 500 kbit/s, receiver at its 19 kohm minimum input resistance, weakest bus level 1.5 V. The capacitances used (30 pF per wire for the TVS, 20 pF per pin for the chip) are assumptions, not datasheet values.

| Series resistor per wire | Voltage at the receiver, weakest bus level | Margin over the 0.9 V threshold | Extra edge delay |
|---|---|---|---|
| None | 1.50 V | 0.60 V | 0 |
| 470 ohm | 1.43 V | 0.53 V | about 30 ns |
| 1 kohm | 1.36 V | 0.46 V | about 65 ns |
| 2.2 kohm | 1.22 V | 0.32 V | about 165 ns |
| 4.7 kohm | 1.00 V | 0.10 V | about 500 ns |

Reading: 1 kohm per wire costs 0.14 V of the 0.60 V margin and delays edges by about 65 ns, 3 % of a bit. It is a reasonable value. 2.2 kohm still works on paper but uses half the margin. A bench test on a real bus is still needed before the value is final.

## 5 V supply for the transceiver

Decision (owner, 2026-11-27): a small 5 V linear regulator with an enable pin, fed from behind the limiter and switched on with the other peripherals. The limiter's maximum voltage is not yet established; 34.3 V was a historical model result.

### Survey: live JLCPCB lookup, 2026-11-27. All Extended.

Rows marked (ds) were confirmed in the datasheet. JLCPCB's "Enable" tags proved unreliable (one part tagged Enable has no such pin), so only (ds) rows are trusted for that.

| Part | Maker | Input rating | Output | Current when on / shut down | Enable pin | Automotive grade | JLCPCB | Stock | Price |
|---|---|---|---|---|---|---|---|---|---|
| TPS7B8250QDGNRQ1 | TI | 40 V operating, 45 V absolute (ds) | 300 mA | 2.7 µA / 0.3 µA (ds) | Yes (ds) | Yes | C424924 | 2,982 | 1.99 EUR |
| TPS7B8250QDRVRQ1 | TI | Same | 300 mA | Same | Yes | Yes | C2862522 | 1,127 | 1.44 EUR (leadless) |
| BD450M2WFP3-CE2 | ROHM | 42 V operating, 45 V absolute (ds) | 200 mA | 40 µA / not confirmed | Yes (ds) | Yes | C308596 | 10,000 | 0.55 EUR |
| BD450M2WEFJ-CE2 | ROHM | Same | 200 mA | Same | Yes (ds) | Yes | C3029510 | 1,251 | 0.50 EUR |
| TPS7A1650QDGNRQ1 | TI | 60 V operating, 62 V absolute (ds) | 100 mA | 5 µA / 1 µA (ds) | Yes (ds) | Yes | C2832237 | 2,490 | 4.37 EUR |
| TPS7B8150DGNR | TI | 40 / 45 V (ds) | 150 mA | 2.7 / 0.3 µA (ds) | Yes (ds) | No | C2864577 | 470 | 1.16 EUR |
| NCP730BMT500TBG | onsemi | 38 V operating, 40 V absolute (ds) | 150 mA | 1.8 / 0.35 µA (ds) | Yes (ds) | No | C892822 | 6,819 | 0.86 EUR |

Ruled out: parts without an enable pin (TPS7B6950, NCV4264-2, NCV8664, BD750L2, AP7381), NCP730 for its thin 38 V rating, LP2951 (30 V), and several with almost no stock.
### Decision (owner's go, 2026-11-27)

**TI TPS7B8250QDGNRQ1**, HVSSOP-8, JLCPCB C424924, 2,982 in stock, 1.99 EUR. Automotive, 40 V operating and 45 V absolute, enable pin, 0.3 µA shutdown current, all confirmed in the datasheet.

## Review response: CAN during a deep crank (2026-11-27)

With 6 V at the connector the limiter output is 4.1 to 4.9 V (`../review-response.md` section 5), so the TPS7B8250 cannot hold 5 V and its output follows its input. The TJA1051 needs 4.5 V and may switch off anywhere between 3.5 and 4.5 V (NXP datasheet, to be saved in `docs/datasheets`). CAN reception through a 6 V crank is therefore not assured, although the logger itself keeps running. **Owner decision D8.**

TPS7B82-Q1 figures confirmed from SLVSDQ0K: 40 V operating, 45 V absolute with the note "withstand 45 V for 200 ms", shutdown current 0.3 µA typical and 1 µA maximum.

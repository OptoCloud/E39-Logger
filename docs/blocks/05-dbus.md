# Block 5: D-bus (diagnostic line), read and write

Status: transceiver, pull-up and switched 12 V input arrangement decided. Small limiter transistor not yet chosen or simulated. 2026-11-27.

**Review hold:** the proposed limiter's zener knee, minimum-load output, transistor spread,
thermal behavior and switched-input protection are unverified. Simulation results below do
not prove the TJA1027 operating limits or ignition-off safety.

## Requirements

| Item | Requirement |
|---|---|
| Bus | The diagnostic K-line on OBD-II pin 7, single wire, 12 V level, half duplex |
| Protocol | BMW DS2 at 9600 baud, 8 data bits, even parity |
| Transmit | Agreed: read and write, with the driver powered from switched 12 V so it cannot transmit with the ignition off |
| Unpowered | The bus pin must be high impedance, so the logger never pulls the car's line down |
| Wake | Not a wake source |
| Switched 12 V input | Own small fuse. Must survive transients up to about 100 V. Carries only tens of mA, so a series resistor and clamp can protect it. |

## Survey (2026-11-27)

### What real K-line and DS2 interfaces use

| Design | Bus circuit | Pull-up |
|---|---|---|
| ELM327 reference design | Transistor driver, resistor divider for receive | 510 ohm to 12 V |
| STN1110 reference design | Transistors for transmit, LM339 comparator for receive | To the switched supply |
| Macchina M2 | Two TJA1027 LIN transceivers | Not fitted |
| pazi88/ds2 and staalebk/ds2 (BMW MS41 to MS43 engine computers) | L9637D | not confirmed |
| KLineKWP1281Lib | L9637D, or TJA1021, or an LM339 cable | About 510 ohm |
| OBD9141 library | MC33290 or SN65HVDA100/195 | not confirmed |
| vwradio tool | FT232 plus L9637D | not confirmed |
| Common KKL cable (teardown) | CH340 plus LM339 | not confirmed |

Counts: dedicated ISO 9141 chip 4, discrete transistor plus comparator or divider 4, LIN transceiver 3. The BMW DS2 hobby projects use the L9637D, which has no stock at JLCPCB.

Known problems:

- **Transmit time-out:** many LIN transceivers cut off a transmit pulse longer than about 20 to 30 ms. That blocks the slow start-up handshake some protocols use. DS2 at 9600 baud never holds the line low for more than about 1 ms, so it is not affected, but a part without the time-out keeps other protocols possible.
- **Pull-ups wired straight to the socket:** the STN1110 datasheet warns that they cause sleep current and bus interference, "resulting in an engine stall" in its words.
- **Two testers at once:** two 510 ohm pull-ups in parallel make 255 ohm, more than some drivers can pull down. Elm advises 10 kohm on a device that only monitors.

### What is documented about DS2 on this car

| Item | Finding |
|---|---|
| Serial format | 9600 baud, 8 data bits, even parity. Frame: address, length, data, checksum. Engine computer address 0x12. The bus echoes what is sent. |
| Timing | Timeout 100 ms, 10 ms between bytes |
| Pins | OBD-II pin 7 carries the engine, gearbox and throttle line. Pin 8 carries the body line and is not populated on cars with both sockets. |
| Gateway | The instrument cluster passes diagnostics on to the I-bus and K-bus (one source) |
| Pull-up on the car side | Not found in any source. To be measured on the car at pin 7: idle voltage and how hard the line is pulled up. |

### Transceiver candidates, from datasheets

All LIN-type parts: receive output is open drain (pulled up to 3.3 V), about 30 kohm internal pull-up, and the transmitter is off when the enable pin floats.

| Part | Supply, operating / absolute | Bus pin limits | Leakage when unpowered | Transmit time-out | Automotive grade | JLCPCB | Stock | Price |
|---|---|---|---|---|---|---|---|---|
| TJA1027T/20/1J | 5 to 18 V / 42 V | plus or minus 42 V | 1 µA max | None | Yes | C194371 | 61,499 | 0.56 EUR |
| TLIN1027DRQ1 | 4 to 36 V / 45 V | plus or minus 45 V | 5 µA max | None | Yes | C2870086 | 104 | 0.85 EUR |
| TJA1021T/20/CM | 5.5 to 27 V / 40 V | plus or minus 40 V | 1 µA max | 27 ms | Yes | C128810 | 15,246 | 0.38 EUR |
| TLIN1029ADRQ1 | 4 to 36 V / 45 V | plus or minus 45 V | 5 µA max | 20 ms | Yes | C3235076 | 619 | 1.01 EUR |
| TLE7259-3GE | 5.5 to 27 V / 40 V | plus or minus 40 V | 1 µA typical | 8 ms | Yes | C540020 | 3,330 | 0.67 EUR |
| ATA663211 | 5 to 28 V / 40 V | minus 27 to plus 40 V | under 2 µA | 20 ms | Yes | C2934711 | 2,944 | 0.59 EUR |
| L9637D | 4.5 to 36 V / 36 V | minus 24 V to supply | µA level | None | not confirmed | none | 0, pre-order only | |

Common to every option:

- No part survives 100 V on its supply pin, so the switched 12 V input gets a series resistor and a clamp of its own.
- With the ignition off the chip has no supply, so it cannot drive the bus. A diode in the pull-up path stops the bus feeding back into the switched rail.
- A clone of the TJA1021 is listed under a similar name. The maker must be NXP.

## Decisions (owner, 2026-11-27)

| Topic | Decision |
|---|---|
| Transceiver | **NXP TJA1027T/20/1J**, JLCPCB C194371, 61,499 in stock, 0.56 EUR. No transmit time-out, automotive, used on the Macchina M2. |
| Pull-up | About 1 kohm to switched 12 V through a small transistor, switched by the processor. On only while the logger is actively talking. If another tester is seen on the line, the logger stays passive. |

To carry into the schematic:

- The TJA1027's supply is specified to 18 V (42 V absolute), so the switched 12 V feeding it is clamped below that, behind its fuse and a series resistor.
- A diode in the pull-up path, so the bus cannot feed the switched rail when the ignition is off.
- The receive output is open drain and is pulled up to 3.3 V.
- The pull-up value is provisional until OBD pin 7 has been measured on the car.
- The switched 12 V input protection (fuse, series resistor, clamp, ignition-sense divider) is not designed yet.

## Switched 12 V input (owner's decisions, 2026-11-27)

| Topic | Decision |
|---|---|
| Fuse | Inline MINI blade fuse at the tap, 2 A. The holder on the board was removed on 2026-12-12. |
| Protection | A small limiter transistor on the same principle as the main limiter: a depletion transistor with a 15 V zener on its gate, holding the transceiver supply near 16 to 18 V and passing only the load current (about 15 mA) |

Still to do:

- Choose the small limiter transistor. Candidates seen in the library on the mirror, not yet checked live or against datasheets: DN2540 (SOT-89), BSP135 (SOT-223).
- A series diode for reverse polarity and negative pulses, as on the main input.
- Simulate it: load dump, negative pulses, and the 18 V limit of the transceiver across the transistor's gate cut-off spread.
- Design the ignition sense and the wake logic that switches the awake regulator on.

## Small limiter for the switched 12 V input: candidate and simulation (2026-11-27)

**Microchip DN2540N8-G**, SOT-89: owner's go, 2026-11-27. JLCPCB C145573, Extended, 503 in stock, 1.75 EUR (checked live). Datasheet saved in `docs/datasheets`.

From the datasheet:

| Figure | Value |
|---|---|
| Voltage rating | 400 V |
| Gate cut-off voltage | minus 1.5 to minus 3.5 V |
| Current at 0 V gate | 150 mA minimum |
| On-resistance | 17 ohm typical, 25 ohm maximum |
| Gate limit | plus or minus 20 V |
| Power | 1.6 W in SOT-89. The datasheet states the part is free from thermal runaway and secondary breakdown, and gives a safe operating area graph. |

Simulated with a 13 V zener on the gate and a load of about 15 mA (transceiver plus pull-up):

| Transistor corner | Transceiver supply at 12.5 / 14.4 / 16 V in, and at a 24 V jump start | Peak in a 101 V load dump | Peak power | Energy |
|---|---|---|---|---|
| Weak (minus 1.5 V, 25 ohm) | 11.3 / 13.3 / 14.0 / 14.0 V | 14.1 V | 1.2 W | 0.12 J |
| Strong (minus 3.5 V, 10 ohm) | 11.6 / 13.5 / 15.1 / 16.0 V | 16.1 V | 1.1 W | 0.10 J |

Reading: these hypothetical model cases reach 16.1 V and about 1.2 W. They do not prove a
maximum supply voltage, SOA or transient thermal margin. The earlier 15 V gate-zener decision
and this 13 V simulated value are different; neither is an approved final circuit.


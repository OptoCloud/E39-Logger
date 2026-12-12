# Block 3: I-bus and K-bus receive, and wake on bus activity

Status: receiver type, protection and comparator decided. First-pass circuit simulated. 2026-11-27.

**Review hold:** receiver thresholds, independent component tolerances, actual bus levels,
power-off behavior and wake/capture timing are not validated. The existing model's common
resistor scaling is not a worst-case tolerance analysis. See `../power-and-integration-review.md`.

## Requirements

| Item | Requirement |
|---|---|
| Read-only | No transmit driver on the bus wire at all (agreed: physical, not firmware) |
| Bus loading | High impedance in normal operation; identify fault cases and verify their bus loading |
| Levels | 12 V single wire, idle high, 9600 baud (one bit is 104 µs). Must work with the battery from 6 to 16 V. |
| Wake | Bus activity should wake the logger; edge detection, latching and first-message capture remain unproven |
| Sleep current | A few µA for both channels together |
| Output | 3.3 V logic to the processor, on a pin that can also wake it |

## Survey: what real designs use (2026-11-27)

From published schematics that could be opened. Several well-known sources could not be opened (Resler's interface, two ESP32 boards), so this is not complete.

| Design | Bus-side circuit | Transmit driver present | How the threshold is formed | Protection on the bus pin |
|---|---|---|---|---|
| BlueBus v2 | Melexis TH3122 bus transceiver | Yes | Inside the chip | Series resistors and a capacitor, no TVS |
| arduino-ibustrx, receive-only version | Resistor divider 10 k / 4.7 k straight into the processor pin | No | The processor pin's own threshold | None. Loads the bus with about 15 kohm. |
| arduino-ibustrx, full version | Same divider plus a transistor on the bus | Yes | Same | None |
| e46canbus "simple" | Divider 47 k / 22 k plus a transistor | Yes | Processor pin | None |
| e46canbus "optocoupler" | Bus through 2 k into an optocoupler LED | Yes | LED forward voltage | 2 k only. Draws milliamps from the bus. |
| e46canbus "linbus" and an Arduino forum design | MCP2025 LIN transceiver | Yes | Inside the chip | Not read |

Counts: transceiver chip with a driver 3, resistor divider into a processor pin 3 (only one of them truly receive-only), optocoupler 1, comparator 0.

What the sources say about the bus:

- **Levels:** one project states 12 to 15 V. Other figures (idle about 12 to 13 V, the light module feeds the I-bus and the general module feeds the K-bus, about 16 minutes until the car fully sleeps) come from search snippets only. The low-level voltage and whether the bus stays high while the car sleeps are not confirmed.
- **Disturbing the bus:** one author notes that his transistor driver pulled the bus low and caused errors whenever his processor was not running. That is exactly the failure a receive-only design rules out.
- **Battery drain:** one inconclusive thread links an aftermarket bus adapter to battery drain.

No published design was found that is receive-only, high impedance and also wakes from a few µA. This block has no direct precedent to copy.

## Options for the receiver

| Option | Circuit | For | Against |
|---|---|---|---|
| A. Nano-power comparator, fixed threshold | Megohm divider from the bus into a comparator on the always-on 3.3 V rail, compared with a fixed fraction of 3.3 V (about 3.5 to 4 V at the bus), with hysteresis | Clean edges, defined threshold, under 1 µA per channel, one output serves data and wake. Megohm input limits normal load; faults still need analysis. | Threshold does not follow the battery. Fine as long as the bus low level is under about 2 V, which is not yet confirmed for this car. |
| B. Nano-power comparator, threshold follows the battery | As A, but the reference is a divider from the 12 V supply, so the threshold is about half the battery voltage, as real bus receivers do | Correct at any battery voltage from 6 to 16 V | A second megohm divider on the 12 V line per board (about 1 to 2 µA), and a 12 V node routed to the receiver |
| C. Resistor divider straight into the processor pin | Two resistors, as the hobby designs do | Fewest parts, no chip | Threshold is the processor pin's, loose and not battery-following. Slow edges. With megohm values the pin sees a very weak signal. |
| D. Bus transceiver chip with its transmit input tied off | TJA1021 or similar | Battery-following threshold and built-in bus wake at about 10 µA | Contains a driver, so it breaks the agreed read-only rule |

## Protection on the bus pin

Two ways to protect the receiver input:

- **Resistors only:** the divider's top resistance (megohms) limits any transient to microamps, which the comparator's input can absorb. Two resistors in series, so that one failing short still leaves megohms on the bus. Nothing is connected from the bus wire to ground except megohms.
- **TVS diode on the bus wire:** clamps transients at the connector, as CAN and LIN nodes usually do. But it adds capacitance to the car's bus, and a TVS that fails short pulls the whole bus down.

## Comparator candidates: live JLCPCB lookup, 2026-11-27

All Extended. No Basic part was seen.

| Part | Maker | Own current | Delay | Output | Automotive grade | JLCPCB | Stock | Price |
|---|---|---|---|---|---|---|---|---|
| TLV7031QDBVRQ1 | TI | 315 nA | 3 µs | Push-pull | Yes | C3658921 | 1,315 | 0.78 EUR |
| TLV7031QDCKRQ1 | TI | 315 nA | 3 µs | Push-pull | Yes | C3658630 | 9,087 | 0.79 EUR (smaller SC70 package) |
| TLV7031DBVR | TI | 315 nA | 3 µs | Push-pull | No | C2869832 | 84,823 | 0.36 EUR |
| TLV3691IDCKR | TI | 75 nA | 24 µs | Push-pull | No | C180352 | 5,965 | 0.74 EUR |
| MCP6541T-I/OT | Microchip | 600 nA | 4 µs | Push-pull | not confirmed | C80839 | 4,288 | 0.43 EUR |
| LPV7215MGX | TI | 580 nA | 4.5 µs | Push-pull | not confirmed | C2878861 | 4,388 | 1.33 EUR |
| TS881ICT | ST | 210 nA | 2 µs | Push-pull | not confirmed | C88382 | 282 | 0.77 EUR |
| TLV3701 | TI | 560 nA | 36 µs | Push-pull | Q1 exists | C139630 / C140261 | about 60 | about 1.05 EUR |

Too hungry for an always-on circuit: LM2903 (200 to 400 µA), LMV331 (60 µA), TLV1805 (135 µA).

Datasheet figures for the comparators are from TI product pages or the listing, not yet from opened datasheets. The input voltage limits of the TLV7031 with its supply present and absent still need confirming.

## Decisions (owner, 2026-11-27)

| Topic | Decision |
|---|---|
| Receiver type | Option B: nano-power comparator whose threshold follows the battery (about half the battery voltage) |
| Bus pin protection | Resistors only, two in series. No TVS and nothing but megohms between the bus wire and the board. |
| Comparator | TI TLV7031QDBVRQ1 (C3658921, 1,315 in stock, 0.78 EUR), go conditional on the datasheet confirming its input voltage limits |

Still to do in this block: confirm the comparator datasheet, choose divider values and hysteresis, simulate against bus transients and battery range, and decide how the wake polarity is handled if the bus turns out to be low while the car sleeps.

## Comparator datasheet check (2026-11-27)

TI TLV703x-Q1 datasheet, SNOSDA5D, revised February 2023, saved in `docs/datasheets`. The condition on the owner's go is met.

| Figure | Value |
|---|---|
| Automotive grade | AEC-Q100, Grade 1, minus 40 to plus 125 °C |
| Supply | 1.6 to 6.5 V |
| Own current | 315 nA |
| Delay | 3 µs |
| Built-in hysteresis | 6.5 mV typical |
| Input range in use | From the negative rail to 0.1 V above the supply |
| Input limits | Up to 7 V on the inputs, also when the chip is unpowered. Below ground the inputs are clamped by a diode and the current must stay under 10 mA. |

**Consequence for "resistors only":** the inputs have no clamp to the supply, so resistors cannot limit a positive spike by themselves. The divider has to be steep enough that the worst spike stays under 7 V at the pin. A ratio of about 1 to 30 does that: 163 V on the bus gives about 5.4 V.

## First-pass circuit and simulation (2026-11-27)

Script `sim/sim_busrx.py`, results `sim/busrx_results.md`, plot `sim/busrx_data.png`. The comparator is a behavioural model.

Circuit, per bus:

| Part of the circuit | Values |
|---|---|
| Bus divider | 2.2 Mohm plus 2.2 Mohm in series from the bus wire, 150 kohm to ground, 47 pF at the comparator input |
| Reference, shared by both buses | 4.7 Mohm plus 4.7 Mohm from the protected 12 V node, 165 kohm to ground, 100 nF |
| Hysteresis | 22 Mohm from the comparator output back to its input |

Results:

| Check | Result |
|---|---|
| Threshold | 47 to 51 % of battery voltage from 6 to 16 V, with 0.66 V of hysteresis on the bus |
| 9600 baud data | All edges received at 6, 12.5 and 16 V. Timing error 3 % of a bit or less, rising to 10 % at 6 V with a 2 V bus low level. |
| Plus 150 V spike on the bus | 3.9 V at the comparator input, limit 7 V |
| Minus 150 V for 2 ms | Input clamps at about minus 0.6 V with 34 µA flowing, limit 10 mA |
| Load dump 101 V on the bus | 3.3 V at the input, 22 µA into the board |
| Bus shorted to 24 V | 0.8 V at the input |
| Load on the bus | 4.55 Mohm, about 2.7 µA per bus at 12 V |

Limit at low battery: at 6 V the receiver needs the bus low level to be under 2.5 V.

Sleep current of this block: about 2.4 µA from the logger's own supply (reference divider 1.3 µA, two comparators 0.6 µA, feedback 0.3 µA), plus about 2.7 µA per bus drawn from the car through the bus wire while the bus is high. About 8 µA in total from the battery.

Open points:

- The resistor values above are from simulation only. The three high-value resistors on each bus wire should be an automotive series in a larger case size rated for the voltage. Parts not yet looked up.
- Comparator input offset and resistor tolerances are not yet in the simulation.
- What the bus does when the car is asleep is not confirmed. If it goes low, the wake edge is a rising one, which the processor can be set up for before it goes to sleep.

## Review response: wake and hold concept (2026-11-27)

Detail and arithmetic in `../review-response.md` section 7. A concept for the schematic, parts not chosen.

- Each comparator output is coupled through 10 nF to the gate of a small P-channel transistor (gate pulled up by 100 kohm). A falling edge switches it on for about 1 ms and charges a 4.7 µF "wake" capacitor from the always-on 3.3 V through about 10 ohm.
- Because the coupling is by edge, a bus stuck low or a bus that sleeps low cannot hold the logger awake, and the unknown sleeping level of the bus no longer matters.
- The wake capacitor feeds the enable of the awake regulator through a diode (100 kohm pull-down at the enable pin) and is also the single wake pin of the processor, active high. The hold pin of the processor reaches the enable through a second diode and does not feed the wake pin.
- One 104 µs bit charges the capacitor to about 2.85 V. The regulator then stays on at least 0.3 s, and 0.5 to 0.8 s after a whole message [CALC]. Firmware raises hold within that time.
- Sleep entry: firmware checks the wake node is low, drops hold, sleeps. An edge in between leaves the node high, so the level-sensitive wake fires at once. No race.
- **The first message after wake is lost.** The first byte ends 1.15 ms after the edge and the processor needs tens of milliseconds to boot. Avoiding that needs an always-on capture device: **owner decision D4**.
- TLV7031 supply current for the budget: 390 nA typical, 900 nA maximum each [DS table 6.7].

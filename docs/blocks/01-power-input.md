# Block 1: power input (fuses, reverse polarity, transient protection)

Status: selected limiter and diode, with an updated first-pass simulation. Schematic and bench validation remain open. 2026-11-27.

## Requirements (agreed with the owner)

| Topic | Decision |
|---|---|
| Load dump | Survive an unsuppressed load dump, about 90 V. Nothing is assumed about the alternator. |
| Cranking | Keep logging through engine start. Hold 3.3 V with the input down to roughly 4.5 V at the connector. |
| Board fuse | None since 2026-12-12 (was: mini blade fuse in a holder on the board for both 12 V inputs). The text below still describes the board fuse where it was written before that date. |
| Inline fuse | Required at each tap point in the car: MINI blade, 2 A (3 A at most). It protects the wire and the board. |
| 12 V source | Not decided. Design for the worst case: long thin wires and a shared fuse. |
| Sleep current | The protection circuit's share of the 100 µA budget is about 5 µA. |
| Other pulses | Reverse battery, jump start at 24 V, and the ISO 7637-2 switching transients. |

## Consequences to carry into the part survey

- A 90 V load dump means the protection diode must absorb far more energy than the common small types, and the regulator behind it needs a rating above the diode's clamping voltage.
- A reverse-polarity circuit that draws tens of µA while running breaks the sleep budget unless it can be bypassed or disabled in hibernation.
- Riding through a 4.5 V crank dip limits how much voltage the fuse, reverse-polarity element and filter may drop together.

## Survey: what real designs use

Collected by a research pass on 2026-11-27 from the published schematics. I have not re-opened each schematic myself.

| Design | Fuse | Reverse polarity | Transient protection | First regulator |
|---|---|---|---|---|
| OVMS v3.3 | 1 A, type not stated | Series Schottky STPS2L60 | No TVS. Common-mode choke, ferrite, 470 µF | AOZ1280CI buck |
| RejsaCAN v3.4 (ESP32-S3) | Polyfuse 1.1 A | Series Schottky DSS34 | SMF30A (200 W) | LMR14006 buck |
| Macchina M2 | Polyfuse 2.6 A | Series Schottky B340LA | SMBJ14A (600 W), ferrite, P-FET overvoltage cut-off | TPS54328 buck |
| Macchina A0 | Polyfuse 1.1 A | None | SMBJ20CA (600 W), ferrite | LM53601L buck |
| rusEFI Proteus 0.7 | None | Series Schottky | SM15T33CA (1500 W), damped LC filter | LMR14020 buck |
| rusEFI Hellen | Resettable | Series Schottky B5819W | SMCJ30A (1500 W), damped LC filter | LMR14020 buck, plus keep-alive LDO |
| microRusEFI 0.5.2 | None | Series Schottky SS54 | SM15T33C (1500 W) | TLE8888 supply, standby LDO |
| Speeduino DropBear V2 | Polyfuse | Series Schottky B360A | SMBJ40A (600 W) | NCV7805 linear |
| comma.ai NEO | None | None | None | PTN78020 buck module |
| Carloop v2.3 | None | None | 1SMB16CA (600 W) | RT8258 buck |

Not confirmed (no schematic found): WiCAN, WiCAN Pro, comma panda, Macchina P1, CANable, Freematics ONE+, AutoPi, CANedge.

Counts over the ten designs:

- **Reverse polarity:** series Schottky 7, none 3, P-FET 0, ideal diode controller 0.
- **TVS:** 600 W class 4, 1500 W class 3, 200 W class 1, none 2.
- **Fuse:** polyfuse or resettable 5, unstated type 1, none 4. No design uses a blade fuse on the board.
- **Regulator:** buck 8, linear 1, unconfirmed 1.

Lessons from forums and vendor notes:

- **Sleep current is the common field complaint.** OVMS users report it cannot go below 10 mA and one reports a ruined battery. Carloop draws 2 mA. WiCAN claims only "below 1 mA". No surveyed design reaches 100 µA.
- **Negative transients destroyed a surge-stopper circuit** on trucks (EEVblog). The author moved to a 6.6 kW load-dump TVS.
- **A TVS with too low a voltage conducts all the time** while the engine runs.
- **Do not rely on the TVS alone** (rusEFI forum): filter in front of the regulator, and expect repeated surges to fatigue fuses. Their worst-case unsuppressed load dump figure is about 87 V, 0.5 ohm, 400 ms.
- **Ideal diode controllers cost sleep current:** LM74700-Q1 draws 80 to 130 µA when enabled.

Sources: [OVMS hardware](https://github.com/openvehicles/Open-Vehicle-Monitoring-System-3), [RejsaCAN](https://github.com/MagnusThome/RejsaCAN-ESP32), [Macchina M2](https://github.com/macchina/m2-hardware), [Macchina A0](https://github.com/macchina/a0-hardware), [rusEFI Proteus](https://github.com/mck1117/proteus), [rusEFI Hellen](https://github.com/rusefi/hellen-one), [microRusEFI](https://github.com/rusefi/hw_microRusEfi), [Speeduino hardware](https://github.com/speeduino/Hardware), [comma NEO](https://github.com/commaai/neo), [Carloop](https://github.com/carloop/hardware), [EEVblog thread](https://www.eevblog.com/forum/projects/battery-protection-circuit/msg1311236/), [rusEFI forum](https://rusefi.com/forum/viewtopic.php?p=16599), [OVMS sleep current](https://www.openvehicles.com/node/3545), [Carloop sleep](https://carloop.github.io/community/t/leaving-a-carloop-running/192.html), [TI on reverse battery](https://www.ti.com/lit/pdf/sszt115)

## What the survey means for this design

None of the surveyed designs meets the two requirements that make this board unusual: a 90 V unsuppressed load dump, and under 100 µA asleep. Their protection is sized for a suppressed load dump at best.

Rough numbers for the 90 V case (my calculation, to be confirmed in simulation): with the forum's 87 V and 0.5 to 4 ohm source, a clamp holding the input near 50 V must carry on the order of 10 to 70 A for up to 400 ms. That is around a hundred joules or more, where a 600 W TVS is good for less than one joule. The same current flows through every fuse in front of the clamp, so a small fuse blows.

Options for the load dump:

| Option | How it works | For | Against |
|---|---|---|---|
| A. Ride through | Front end and regulator rated above 100 V. Nothing clamps the load dump, so no large current flows and no fuse blows. | Small parts, fuse survives, no energy to absorb | No hobby precedent in the survey. The short high spikes (over 100 V for microseconds) still need a small clamp in a narrow voltage window. Needs simulation. |
| B. Large load-dump TVS | A 6.6 kW class diode clamps to about 55 V, regulator rated 60 V or more. | The textbook automotive method, and the one the EEVblog author ended up with | Large part. A worst-case load dump is likely to blow the fuse, so the logger survives but stops until the fuse is replaced. |
| C. Series disconnect | A transistor opens or limits when the input exceeds about 30 V. | Regulator never sees high voltage | More parts, some sleep current, and the forum failure report was this kind of circuit. Macchina M2 uses a discrete version. |
| D. What the hobby designs do | 600 to 1500 W TVS and a 40 V class regulator | Most field experience | Does not meet the 90 V requirement on paper |

Options for reverse polarity:

| Option | Sleep current | Voltage drop at 0.5 A | Blocks back-flow during crank dips | Use in survey |
|---|---|---|---|---|
| Series Schottky | None | About 0.4 V | Yes | 7 of 10 |
| P-FET with gate zener | Near zero | Under 0.1 V | No, hold-up charge drains back into the car | 0 of 10 |
| Ideal diode controller | 80 to 130 µA (LM74700-Q1), which breaks the budget | Under 0.05 V | Yes | 0 of 10 (1 other open design found earlier) |

## Decisions (2026-11-27)

| Topic | Decision |
|---|---|
| Load dump strategy | Option A: ride through with a front end rated above 100 V. Nothing clamps the load dump. |
| Reverse polarity | Series Schottky diode |

Knock-on effects of riding through 100 V:

- **Switched 12 V input:** it feeds the D-bus driver and the ignition sense. Bus driver chips are typically rated around 40 V, so this input cannot simply ride through. Its current is small (tens of mA), so a series resistor with a small clamp is possible there without blowing a fuse. To be designed in blocks 3 and 6.
- **LTE supply:** the optional 3.8 V regulator also hangs on the protected battery rail, so it either needs the same 100 V rating or must sit behind the first regulator stage.
- **Bus inputs:** the CAN, I-bus, K-bus and D-bus pins see their own transients and are handled in their blocks.

## Second survey: parts for the ride-through front end

Collected by a research pass on 2026-11-27. Rows marked (s) come from search snippets or distributor listings, because the maker's site blocked the fetch. They are not confirmed from an opened datasheet.

### Finding: no single regulator meets every requirement

The wish list was: survives more than 101 V, regulates down to about 4.5 V in, 1 A, about 10 µA with no load. No part found does all four.

| Part | Max input (operating / absolute) | Min input | Output | No-load current | Automotive grade | Evidence of use |
|---|---|---|---|---|---|---|
| LTC7103 (s) | 105 / 110 V | 4.4 V | 2.3 A | 2 µA | not confirmed | No forum reports found |
| LM5169 / LM5168 | 115 / 120 V | 6 V | 0.65 / 0.3 A | under 10 µA | Q1 version exists | Newer part, no reports found |
| LTC7138 / LTC3638 / LTC3639 (s) | 140 to 150 V | 4 V | 0.4 / 0.25 / 0.1 A | 12 µA | LTC3639 (s) | No reports found |
| LM5164-Q1 | 100 / 100 V | 6 V | 1 A | 10.5 µA | Grade 1 | TI e-bike reference designs. Forum: destroyed at power-up by cable ringing into a small ceramic capacitor, repeated failures on a 52 V vehicle, light-load ripple complaints |
| LM5163-Q1 | 100 / 100 V | 6 V | 0.5 A | 10.5 µA | Grade 1 | Same family |
| LT8631 | 100 / 100 V | 3 V | 1 A | 16 µA | not confirmed | No reports found |
| SCT2A23A | 100 / 105 V | 4.5 V | 1.2 A | 160 µA (15 µA with an extra diode) | No | Stocked at LCSC, no reports found |
| MP9486A | 95 / 100 V | 4.5 V | 1 A | 170 µA | No | |
| XL7005A / XL7015 class | 80 to 100 V | 5 to 8 V | 0.4 to 1 A | 2.5 mA | No | Common cheap parts, far over the sleep budget |

Near misses at lower voltage: LMR38010-Q1 (80 V, 40 µA), LM5165-Q1 (65 V, 150 mA, 10.5 µA), MAX17761 (76 V).

Points that matter:

- **"100 V" parts have no margin.** Every TI 100 V part opened has an absolute maximum of exactly 100 V. The top of the load dump range is 101 V.
- **A general warning from builders:** one motor-controller project notes that "DCDC converters for 100V have plagued ESC stuff" and uses swappable modules.
- **TI's damping rule** after the power-up failure: a bulk capacitor at least four times the ceramic input capacitance, with 0.5 to 10 ohm series resistance.

### Series diode

It must block the negative pulses, so it sees about 162 V (my inference: input capacitor at 12 V, line at minus 150 V). That needs a 200 V class part.

| Part | Rating | Forward drop at 1 A | Automotive grade | Notes |
|---|---|---|---|---|
| Diodes SBR1U200P1 | 200 V, 1 A | 0.75 to 0.82 V | Stated qualified | |
| Vishay ES1D | 200 V, 1 A | 0.92 V | HE3 version | Ultrafast rectifier |
| Vishay S1D to S1M | 200 to 1000 V, 1 A | 1.1 V | HE3 version | Standard rectifier |
| Nexperia PMEG200G10ELR (s) | 200 V, 1 A | 0.8 to 0.88 V | Q version | One distributor lists it obsolete |
| ST STPS1150 (s) | 150 V, 1 A | 0.78 to 0.89 V | AY version | No margin at 162 V |
| SS1200 / SS2200 generics (s) | 200 V | 0.9 to 0.95 V | No | |

Correction to an earlier figure: I told the owner the Schottky would cost about 0.4 V. That holds for the 40 to 60 V parts in the surveyed designs. At 200 V the drop is about 0.8 V.

### Spikes above 100 V

No published design note was found for this exact window. A TVS cannot fit between a 101 V load dump and a 100 to 120 V regulator limit: a forum example shows an SMBJ75CA starting to leak at 83 to 92 V yet reaching 121 V at 5 A. What is used in practice is capacitance: TI states the short pulses are low energy and absorbed by the input capacitors. This was subsequently simulated with the selected two 100 nF capacitors and 5 µH cable inductance.

### Blade fuse holders

| Part | Mounting | Rating | Notes |
|---|---|---|---|
| Keystone 3568 | Through-hole, vertical | 20 A | Used on shared power distribution boards |
| Keystone 3557-2 | Through-hole, low-profile mini | 20 A | |
| Keystone 3563 / 3588 (s) | Surface mount clips / holder | 15 to 20 A | |
| Littelfuse 0153 series (s) | Through-hole, vertical | 15 to 20 A | Listed at LCSC |

No independent vibration data and no car-specific open hardware using them was found.

Sources: [TI E2E: LM5164 damaged at power-up](https://e2e.ti.com/support/power-management-group/power-management/f/power-management-forum/1509204/lm5164-en-uvlo-and-vin-pin-damage-upon-power-up), [All About Circuits: LM5164 failures on a 52 V vehicle](https://forum.allaboutcircuits.com/threads/lm5164-buck-converter-fails-due-to-regenerative-current-in-e-rickshaw-soc-meter-application.207735/), [TI E2E: LM5164 light-load ripple](https://e2e.ti.com/support/power-management-group/power-management/f/power-management-forum/1174005/lm5164-improved-no-load-ripple-peak-to-peak-performance), [MP2-ESC](https://github.com/badgineer/MP2-ESC), [TI E2E: LM5165 load dump](https://e2e.ti.com/support/power-management-group/power-management/f/power-management-forum/621256/lm5165-q1-load-dump-test), [TI on 100 V regulators without a clamp](https://www.ti.com/lit/pdf/ssztan0), [Diodes AN1192 reverse protection](https://diodes.com/assets/App-Note-Files/AN1192_App-Note_Automotive-RVP.pdf), [Keystone holders](https://www.farnell.com/datasheets/1872246.pdf), [fuse adaptor boards](https://capnkernel.github.io/2023/01/26/fuse-adaptor-pcbs.html)

### Revised options for the regulator front end

Cranking limits below are at the car connector, after about 0.8 V in the diode.

| Option | Load dump margin | Lowest cranking voltage | Peak output | Sleep current | Main risk |
|---|---|---|---|---|---|
| 1. LTC7103 class, single chip | 110 V absolute | about 5.2 V | 2.3 A | 2 µA | Figures not yet confirmed from the datasheet, likely the most expensive, no field reports found |
| 2. LM5169 class, single chip | 120 V absolute | about 6.8 V | 0.65 A | under 10 µA | Output current is tight for Wi-Fi plus eMMC, and it stops regulating in a deep crank |
| 3. LM5164-Q1 class, single chip | 100 V absolute, none | about 6.8 V | 1 A | 10.5 µA | Most used and automotive grade, but zero margin and several forum failures |
| 4. Voltage limiter in front of an ordinary 40 to 65 V regulator | Set by the limiter transistor, 150 V or more is easy | about 4 V | 1 A or more | Regulator 4 to 7 µA plus limiter leakage | A transistor holds the regulator input near 30 V and burns the excess as heat for the 0.4 s. Only the load current flows, so no fuse blows. Needs design and simulation, and it is my proposal, not something found in the surveyed designs. |
| 5. Go back to the large clamp diode | About 55 V clamp | about 4 V | 1 A or more | 4 to 7 µA | Fuse likely blows in a worst-case load dump |

### Decisions after the second survey (2026-11-27)

| Topic | Decision |
|---|---|
| Front end approach | Option 4: a voltage limiter in front of an ordinary 40 to 65 V low-sleep-current regulator. To be simulated before approval. |
| Cranking | Keep running down to about 6 V at the connector (relaxed from 4.5 V). |

## Third survey: limiters and low-sleep-current regulators, JLCPCB first

Collected by a research pass on 2026-11-27. Confidence is mixed:

- Analog Devices and Maxim datasheets could not be opened, so their figures come from search snippets, marked (s).
- JLCPCB stock comes from a third-party mirror of the catalogue, which is incomplete. "No hit" does not prove a part is absent.
- No candidate found is a JLCPCB Basic part. All confirmed ones are Extended.
- Many regulator families on the list were not reached (see the end of this section).

### Limiters

| Approach | Part | Sleep current | Keeps load powered in a surge | Drop in normal use | JLCPCB | Field reports |
|---|---|---|---|---|---|---|
| Surge stopper chip plus transistor | LTC4380-2 (s) | 8 µA | Yes, until its timer expires (length not confirmed) | Small | C688471 Extended, about 350 | Transistor lingering in linear mode at turn-off |
| Surge stopper chip plus transistor | LT4363-2 (s) | not confirmed | Yes. Maker's demo board rides 100 V for 500 ms | Small | C118131, about 3,100 | Transistor failed after weeks: a switching type was used where a linear-rated one is needed |
| Surge stopper chip plus transistor | LT4356-1 (s) | not confirmed | Yes | Small | C9047, about 85 | Chip died after a few hot plugs |
| Surge stopper chip plus transistor | MAX6495 (s) | not confirmed | Yes | Small | C556694, about 14,900 | None found |
| Cut-off controller | LM74502-Q1 | 45 µA | No, it disconnects | Small | C3236215, about 12,000 | None found |
| Cut-off controller | LM5060 | 1.4 mA | No | Small | C74456 | None found |
| Transistor alone, zener on its gate (depletion type) | IXTY08N50D2, 500 V | Zener leakage only | Yes | About 1.4 V at 0.3 A | C24131469, about 320 | None found |
| Transistor alone (depletion type) | IXTA3N50D2 | Zener leakage only | Yes | not confirmed, lower | C3281645, about 290 | None found |
| High-voltage linear regulator | TPS7A4001, 100 V | 25 µA | Yes | 0.3 V | C5144143 | Only 50 mA and 7 V minimum, so it does not fit |

All the controller chips are rated 65 to 80 V themselves and need their own resistor and zener to face 101 V.

Sizing note from the research pass: during the surge the transistor carries only the regulator's input current, roughly 40 to 120 mA, with about 68 V across it. That is 3 to 8 W for 0.4 s, or 1 to 3 J. It needs a 150 to 200 V part with a good linear-mode rating in a DPAK or larger package. TI's note adds that the standard asks for ten pulses a minute apart.

### Regulators (40 to 65 V class)

| Part | Input range | Output | No-load current | JLCPCB |
|---|---|---|---|---|
| LMR36506, 3.3 V fixed | 3 to 65 V | 0.6 A | 4 µA | C3190188 Extended, stock not confirmed |
| LMR36503 | 3 to 65 V | 0.3 A | 4 µA | C3190196, about 60 |
| LM5166 | 3 to 65 V | 0.5 A | 9.7 µA | C481392 Extended, about 68 |
| LM5165 | 3 to 65 V | 0.15 A | 10.5 µA | C92992 Extended, about 166 |
| LT8609 (s) | up to 42 V | 2 A | 2.5 µA | C580301, about 21 |
| LMR36510 | 4.2 to 65 V | 1 A | 26 µA | not confirmed |
| LT8620 (s) | 3.4 to 65 V | 2 A | 2.5 µA | Not found: would be an exception |
| LMR16006 / LMR14006 | 4 to 60 / 40 V | 0.6 A | 28 µA | Clones only / not found |
| TPS54360B | 4.5 to 60 V | 3.5 A | 146 µA | Not found |

Not researched yet: LM636xx, LMR336xx, LMR436xx, the rest of the LT86xx family, LTC363x, and all Maxim, MPS, ST, Microchip, Diodes, ROHM, Infineon and Richtek parts.

### What this means

- **The 1 A peak is the hard part.** In the library, the parts with a few µA of sleep current stop at 0.6 A. The one that reaches 2 A (LT8609) has about 21 in stock.
- **My estimate of the real 3.3 V peak** is about 0.55 to 0.6 A (Wi-Fi transmit, eMMC write, GPS and sensors together), which sits right at the 0.6 A limit. It needs checking against datasheets before relying on it.
- **A two-regulator arrangement** removes the conflict: a small always-on part for sleep, and a larger regulator that is only switched on when the logger is awake, so its sleep current does not matter and almost any common part fits. The owner chose a single regulator earlier, before these figures were known.

Sources: [ADI forum: LT4363 transistor failure](https://ez.analog.com/power/f/q-a/568640/lt4363-temporary-mosfet-gate-source-failure), [ADI forum: LTC4364 burn-outs](https://ez.analog.com/power/f/q-a/557672/ltc4364-mosfet-burning), [ADI forum: LTC4380 failure](https://ez.analog.com/design-tools-and-calculators/ltspice/f/q-a/578073/ltc4380-mosfet-failure/518351), [ADI forum: LT4356-1 hot plug](https://ez.analog.com/power/f/q-a/541927/lt4356-1-failure-during-hot-plug), [TI SNOAAA1](https://ti.com/lit/pdf/snoaaa1), [TI E2E: LM5165 ripple](https://e2e.ti.com/support/power-management-group/power-management/f/power-management-forum/579601/lm5165-about-ripple), [RejsaCAN](https://github.com/MagnusThome/RejsaCAN-ESP32)

### Decisions after the third survey (2026-11-27)

| Topic | Decision |
|---|---|
| Limiter type | A depletion-type transistor alone with a zener on its gate (IXTY08N50D2 class as the candidate). No controller chip. |
| 3.3 V supply | Two regulators: a small always-on one for hibernation and a larger one switched on only when awake. This replaces the single-regulator power tree agreed earlier. |

## Current shape of the block

Car 12 V, inline fuse in the car, board mini blade fuse, 200 V series diode, transistor limiter holding about 30 V, then the two regulators. Short spikes are absorbed by damped input capacitance.

No part has a go yet. Candidates so far: IXTY08N50D2 (limiter), SBR1U200P1 or ES1D class (diode), Keystone 3568 or Littelfuse 0153 class (fuse holder), LMR36503 or LM5165 class (always-on regulator). The awake-only regulator is not surveyed.

## Limiter transistor: what is confirmed so far

From the JLCPCB listing for C24131469, opened 2026-11-27: IXTY08N50D2, Littelfuse/IXYS, TO-252, Extended library, 500 V, 4.6 ohm at 0 V gate, 60 W, gate limit plus or minus 20 V. Stock and price were not shown in the fetched page.

From the datasheet (DS100178E, in `docs/datasheets`, downloaded by the owner):

| Figure | Value |
|---|---|
| Voltage rating | 500 V |
| Gate cut-off voltage | minus 2.5 to minus 4.5 V |
| On-resistance at 0 V gate | 4.6 ohm maximum at 25 °C, rising with temperature (figure 7) |
| Current at 0 V gate | 800 mA minimum |
| Power, thermal resistance | 60 W, 2.08 °C/W junction to case |
| Guaranteed safe operating area | 36 W for 5 s at 400 V and 90 mA, case at 75 °C |
| Gate limit | plus or minus 20 V continuous, 30 V transient |

The part is rated for linear operation, with a guaranteed safe operating area, which is exactly the duty a limiter needs.

## First-pass simulation (2026-11-27)

Script: `sim/sim_limiter.py`. Results: `sim/limiter_results.md`, plots `sim/limiter_loaddump.png` and `sim/limiter_cranking.png`.

**Review correction:** this section preserves historical screening results, not validated
corners. The historical SOA-pass and crank-margin claims below are superseded by
`../power-and-integration-review.md`; the current generated results use a different model and
plots may be stale when the optional plotting dependency is absent.

Circuit simulated: series diode, 5 µH cable inductance, two 100 nF 250 V input capacitors, the selected transistor with a 30 V zener on its gate fed through 1 Mohm, 110 µF after it, and the regulators as a constant-power load.

| Test | Result | Verdict |
|---|---|---|
| Load dump, 101 V, 0.5 ohm, 400 ms | Historical model: about 31 V output, 6.7 W peak and 0.47 to 0.49 J at 3 W. | No SOA or thermal pass established. |
| Cranking, 6 V for 100 ms, selected transistor | Historical model: 5.3 V at 0.5 W, 5.0 to 5.1 V at 1 W, 4.6 to 4.9 V at 1.5 W. | Logger margin and LTE cut-out timing are not established. |
| Pulse 2a, plus 112 V for 50 µs | Input capacitors rise to about 80 V, regulator input to about 22 to 23 V | Only modeled node peaks; component and waveform validation remains open. |
| Pulse 1, minus 150 V for 2 ms | Diode sees 162 V in reverse. Regulator input sags to 10.6 V. | Only a modeled node peak, not a component or pulse qualification. |

Limits of this simulation:

- The transistor is a level-1 corner model fitted to the selected part's datasheet limits, not a maker's model.
- The 5 µH cable inductance is included, but the pulse shapes are simplified and the fastest pulses (3a and 3b, nanoseconds) are not included.
- The load is an ideal constant-power sink, not the real regulators.

Findings:

- The model is useful for exploring the proposed limiter, but does not establish output voltage, junction temperature or SOA margin.
- Cranking is a potential weak point; actual load, temperature, diode drop and regulator dropout need validation.
- LTE may overload the shared path during crank; its load and shutoff timing remain unverified.

### Decisions after the simulation (2026-11-27)

| Topic | Decision |
|---|---|
| Limiter transistor size | Look at a lower-resistance part from the same family. IXTY08N50D2 is not chosen. |
| LTE supply | The LTE regulator sits behind the same limiter. Revised later: the modem does not have to stay up during a crank. |

What that sizing means (my arithmetic, to be simulated):

- With LTE at its 2 A peak plus the logger, the limiter must pass about 9 W. At a 6 V crank that is close to 2 A, and it needs roughly 0.35 ohm or less at room temperature to leave margin when hot.
- The series diode then has to be a 3 A class 200 V part, not the 1 A parts in the table above.
- The 2 A figure is the modem's worst case (2G bursts). In LTE mode the peaks are lower, so an energy-storing capacitor at the modem could relax this. To be settled with the modem's datasheet.

## Transistor size comparison (2026-11-27)

Datasheets for all three are in `docs/datasheets`. Script: `sim/sim_limiter_size.py`, results `sim/limiter_size_results.md`, plot `sim/limiter_size_cranking.png`.

| Part | On-resistance max | Current at 0 V gate | Guaranteed safe area (5 s) | Package | JLCPCB |
|---|---|---|---|---|---|
| IXTY08N50D2 | 4.6 ohm | 0.8 A | 36 W | TO-252 | C24131469, Extended |
| IXTA3N50D2 | 1.5 ohm | 3 A | 76 W | TO-263 | C3281645, Extended, 286 on the mirror, price 6.40 (currency not stated) |
| IXTA6N50D2 | 0.55 ohm | 6 A | 180 W | TO-263 | Not found. Only the through-hole IXTP6N50D2 turned up, with 1 in stock. Would be an exception. |

Historical illustrative 6 V crank cases ("hot" uses a 1.6 resistance multiplier, not a guaranteed worst case):

| Part | Temperature | 1.5 W, logger awake | 3.5 W, logger plus LTE average | 9 W, logger plus LTE 2 A burst |
|---|---|---|---|---|
| IXTY08N50D2 | 25 °C | 3.7 V | collapses | collapses |
| IXTY08N50D2 | hot | collapses | collapses | collapses |
| IXTA3N50D2 | 25 °C | 5.0 V | 4.0 V | collapses |
| IXTA3N50D2 | hot | 4.6 V | collapses | collapses |
| IXTA6N50D2 | 25 °C | 5.3 V | 4.9 V | 3.4 V |
| IXTA6N50D2 | hot | 5.2 V | 4.6 V | collapses |

Load dump at 9 W load: the historical model estimated 19 to 30 W peak and 1.3 to 2.6 J in the series path. A single 5 s SOA point does not prove any of these waveforms safe.

Findings:

- In these approximate cases a 2 A LTE burst substantially loads the 6 V crank path; no general conclusion about all possible parts follows.
- IXTA3N50D2 logger-only crank margin is not yet demonstrated.
- **Because the limiter is shared, an overloaded LTE supply would pull the logger down with it.** The LTE regulator needs an undervoltage cut-out set above the logger's minimum, so the modem drops out first.

### Decision: limiter transistor (owner's go, 2026-11-27)

**One IXTA3N50D2** (JLCPCB C3281645, Extended). No second footprint.

History: the owner first chose two in parallel so the LTE modem could ride through a crank, then asked why LTE needs to. It does not: nothing the modem does is time-critical, and logging does not depend on it. The requirement was dropped and the choice revised to a single transistor.

Historical illustrative simulation, 6 V crank:

| Temperature | 1.5 W, logger awake | 3.5 W, logger plus LTE average | 9 W, logger plus LTE 2 A burst |
|---|---|---|---|
| 25 C | 5.0 V | 4.0 V | collapses |
| hot | 4.6 V | collapses | collapses |

Load dump at 9 W: the model reports 31.4 V peak at the regulators, about 19.7 W peak and 1.5 J in the series path. The 76 W, 5 s datasheet point is at a different specified condition and is not a direct pass/fail comparison.

Points to carry into the schematic:

- **LTE does not have to survive a crank.** The LTE regulator gets an undervoltage cut-out set above the logger's minimum, so in a deep crank the modem switches off and the logger keeps running. Without the cut-out, an overloaded modem supply would pull the logger down too, since the limiter is shared.
- **A small gate resistor** at the transistor, the usual precaution against oscillation.
- **Stock and price** are from a third-party mirror (286 listed, 6.40, currency not stated). To be confirmed on the live JLCPCB page before ordering.

## Series diode survey against the JLCPCB library (2026-11-27)

Sizing: with LTE allowed to drop out at low voltage, the diode carries about 0.3 A on average with brief peaks under 2 A. Target: 2 to 3 A, 200 V or more.

Source: a third-party mirror of the JLCPCB catalogue for stock, price and flags, plus four live JLCPCB pages. Four more live pages were refused (rate limit). Prices have no currency stated.

- **No Basic part exists at 2 to 3 A and 200 V or more** in what was searched. Basic parts stop at 1 A (US1M C412437, SM4007PL C64898).
- **"Preferred" parts:** the mirror flags a set of JLCPCB house-brand parts (maker shown as "hongjiacheng") as preferred, while the live pages label the same parts Extended. Whether they avoid the Extended fee is not confirmed.

| Class | Part | Rating | Forward drop | Maker | JLCPCB | Stock | Price |
|---|---|---|---|---|---|---|---|
| Standard rectifier | S3MB | 1000 V, 3 A | 1.1 V at 3 A | House brand | C18199102, preferred flag | 328,707 | 0.030 |
| Standard rectifier | S3MB | 1000 V, 3 A | 1.1 V at 3 A | not stated | C47524 | 101,271 | 0.034 |
| Standard rectifier | S2MB | 1000 V, 2 A | 1.0 V at 2 A | House brand | C18199101, Extended on live page | 167,410 | 0.017 |
| Schottky | SS320 | 200 V, 3 A | 0.95 V at 3 A | House brand | C18199172, Extended on live page | 268,634 | 0.067 |
| Schottky | MBRS3200T3G | 200 V, 3 A | 0.84 V at 3 A | onsemi | C86674 | 22,517 | 0.30 |
| Schottky | SK3200B-LTP | 200 V, 3 A | 0.86 V at 3 A | MCC | C138792 | 8,185 | 0.083 |
| Schottky | STPS2200U | 200 V, 2 A | 0.80 V at 2 A | ST | C262963 | 1,566 | 0.33 |
| Schottky | SS2200 | 200 V, 2 A | not listed | not stated | C14332 | 400,576 | 0.048 |
| Ultrafast | MURS320-13-F | 200 V, 3 A | 0.875 V at 3 A | Diodes Inc | C95637 | 13,590 | 0.24 |
| Ultrafast | ES3DB | 200 V, 3 A | 1.25 V at 3 A | not stated | C64975 | 54,509 | 0.053 |
| Ultrafast | ES2D-E3/52T | 200 V, 2 A | not listed | Vishay | C183019 | 54,690 | 0.16 |

Not found in the library: SBR3U200, SBR2U200, the Nexperia PMEG200G parts, Vishay V3PM20 and V3F20, and the automotive-grade S3MHE3 and NRVBS3200. An automotive-grade ES2DHE3 exists with 127 in stock.

Trade-off:

- **A 200 V part has thin margin.** The simulated minus 150 V pulse puts 162 V across the diode. The fast burst pulse (3a) was not simulated, and from memory its level can reach about minus 220 V in the newer edition of the standard, which would exceed a 200 V rating. To be checked against the standard.
- **A 1000 V rectifier increases reverse-voltage margin.** Estimated forward drops at 0.3 to 0.4 A and their effect on crank margin remain unverified.
- **Transient behavior:** reverse recovery and parasitics need assessment for fast pulses; DC forward conduction alone does not establish suitability.
- **Field evidence:** the surveyed car designs all use 40 to 60 V Schottky parts, because none is built for these pulse levels. None uses a 200 V or 1000 V diode, so there is no direct precedent either way.

### Decision: series diode (owner's go, 2026-11-27)

**S3MB, 1000 V, 3 A standard rectifier.** Candidate listings: C18199102 (house brand, 328,707 on the mirror) or C47524. Which listing, and its live Basic or Extended status and price, is confirmed before ordering. The live page for C18199102 was refused by the rate limit.

Historical simulation with an approximate diode and IXTA3N50D2, 6 V crank; not guaranteed worst-case:

| Temperature | 1.0 W | 1.5 W, logger awake | 2.0 W |
|---|---|---|---|
| 25 C | 4.8 V | 4.6 V | 4.4 V |
| hot | 4.6 V | 4.2 V | 3.8 V |

Negative pulse of minus 150 V: 161 V across the diode, against its 1000 V rating.

The historical hot 1.5 W figure is 4.2 V. It does not prove crank operation: the awake buck has a 4 V operating input minimum, and diode and transistor temperature/tolerance behavior are not adequately modeled.

## Chosen so far in this block

Stock and prices read from the live JLCPCB parts search on 2026-11-27, through the owner's browser. All are Extended parts. No Basic part exists for any of them.

| Function | Part | JLCPCB | Stock | Price (1 off) | Status |
|---|---|---|---|---|---|
| Limiter transistor | IXTA3N50D2, Littelfuse/IXYS, TO-263 | C3281645 | 286 | 4.55 EUR | Owner's go |
| Series diode | S3MB-13-F, Diodes Incorporated, 1000 V 3 A, SMB | C70426 | 14,776 | 0.14 EUR | Owner's go |
| Capacitors in front of the limiter, two | AC1206KKX7RYBB104, Yageo automotive series, 100 nF 250 V X7R 1206 | C5552726 | 1,487 | 0.11 EUR | Owner's go |
| Limiter gate zener | BZT52C30, Changjing (CJ), SOD-123, 28 to 32 V, 100 nA leakage | C21561 | 9,030 | 0.02 EUR | Owner's go |
| Board fuse holder | Littelfuse 01530007Z, through-hole, 15 A 32 V | C206906 | 976 | 2.80 EUR | Owner's go. Condition met: the datasheet (MINI 153-PC series, rev 091925, in `docs/datasheets`) states fuse type MINI (297), 32 V, up to 20 A. This part number is the horizontal-mount version, so the fuse lies flat along the board. |
| Gate resistor, gate-source clamp zener (12 V) | not chosen | | | | Common parts, to be looked up |
| Bulk capacitors behind the limiter (50 V) | not chosen | | | | To be sized with the regulators in block 2 |

Decided arrangement in front of the limiter: small ceramics only, no bulk capacitor (owner's choice after the simulation below).

## Fuse holder, zener and capacitors: library lookup (2026-11-27)

Source: the third-party catalogue mirror, plus five live JLCPCB pages. **The mirror's search is unreliable for these parts.** It returned nothing for very common part numbers (every 30 V zener tried, and well-known 10 µF 50 V ceramics), so "not found" below does not mean a part is absent from the library. A reliable lookup needs JLCPCB's own parts search.

Mini blade fuse holders:

| Part | Mounting | Listing figures | JLCPCB | Stock | Price |
|---|---|---|---|---|---|
| Littelfuse 01530007Z | Through-hole | 32 V, 15 A, takes a blade fuse 11 x 3.8 mm | C206906, Extended | 976 | 4.36 |
| Littelfuse 01530008Z | Through-hole | 32 V, 20 A, 11 x 3.8 mm | C206907, Extended | 35 | 3.89 |
| Keystone 3588 | Surface mount, 16 x 7.4 mm | 20 A, blade clip, flagged "high difficulty" for assembly | C3206309, Extended | 548 | 1.54 |
| Keystone 3557 | Through-hole | not listed | C2680614 | 7,478 | 0.26 |
| XF-508PVS-A / -B (generic) | Surface mount | not listed | C17700141 / C17700142 | 812 / 626 | 0.40 / 0.34 |
| XF-508P-B-B (generic) | Through-hole | not listed | C19727305 | 61,422 | 0.27 |

No listing states which fuse family it takes (mini or low-profile mini). That has to be confirmed from the holder's datasheet before a go.

Zener for the gate (about 30 V): nothing found by the mirror. Nearest hits were 27 V (BZT52C27S, C22375300) and 36 V (MMSZ5258BT1G, C193869). 12 V parts for the gate-source clamp were found (MM3Z12, C19077460). To be looked up properly.

Capacitors:

| Use | Found | Notes |
|---|---|---|
| 250 V ceramic, 1 to 4.7 µF, surface mount | None found | Only leaded parts turned up |
| 160 to 200 V electrolytic, surface mount | 47 µF 160 V (C487208, 12.5 x 13.5 mm, Extended, 1,845), 22 µF 200 V (C88689, 10 x 10.2 mm, 11,606), 22 µF 160 V (C20607167, 10 x 10.5 mm, 4,147) | Large parts |
| 100 µF 50 V electrolytic, after the limiter | Many, for example C3151829 (6.3 x 7.7 mm, 390,483) and a polymer hybrid C5246561 (8 x 10.5 mm, 6,807) | |
| 10 µF 50 V ceramic 1206, after the limiter | C54619699 and others | Voltage and type not stated by the mirror |

## How much input capacitance is needed (superseded screening run, 2026-11-27)

With 5 µH of cable inductance added, strongest-case transistor (highest limiter output), single IXTA3N50D2, S3MB diode:

| Capacitors in front of the limiter | Pulse 2a: peak in front / at regulators | Hot plug to 14 V | Load dump: peak at regulators |
|---|---|---|---|
| A: 2.2 µF ceramic plus 47 µF 160 V electrolytic | 31 V / 22 V | No overshoot | 34.3 V |
| B: 100 nF ceramic plus 22 µF 200 V electrolytic | 35 V / 24 V | No overshoot | 34.3 V |
| C: two 100 nF ceramics only | 53 V / 27 V | No overshoot | 34.3 V |

Those rows were an earlier screening run with a different pulse source and are retained for comparison only. The updated `sim/sim_limiter.py` model includes 5 µH cable inductance and reports about 80 V at the two 100 nF input capacitors during pulse 2a. This is below the 250 V capacitor rating and the 500 V transistor rating, but it is no longer an assumption that can be left untested. Bulk capacitance remains behind the limiter, where 50 V parts are available.

## Next steps

1. Re-run the simulation for the single transistor with ten load dumps in a row and cable inductance.
2. Survey the mini blade fuse holder, the zener and the surge-rated input capacitors against the JLCPCB library.
3. Confirm JLCPCB status (Basic or Extended, stock) for the diode and fuse holder candidates from the actual listings.
4. Survey the awake-only regulator and the hand-over between the two regulators (this is block 2).
5. Bring each part to the owner for a go/no-go.

## Review response (2026-11-27)

Worked out in `../review-response.md` sections 2 to 5. Script `sim/sim_limiter_corners.py`, results
`sim/limiter_corners_results.md`. Marks: [DS] datasheet table, [GRAPH] read from a datasheet graph,
[SIM] simulated, [CALC] calculated, [ASSUMED]. No approved part is changed by this section.

### Highest limiter output

| Temperature | Zener maximum [DS, CJ Rev. 2.1: 32.0 V at 25 °C, up to 29.4 mV/K] | Cut-off magnitude [DS 4.5 V at 25 °C, x1.13 at 85 °C and x1.19 at 105 °C from GRAPH Fig. 11] | Limiter output, hibernating [CALC] | Awake at 1 W [SIM] |
|---|---|---|---|---|
| 25 °C | 32.0 V | 4.5 V | 36.8 V | 36.1 V |
| 85 °C | 33.8 V | 5.1 V | 39.3 V | 38.4 V |
| 105 °C | 34.4 V | 5.35 V | 40.1 V | 39.2 V |

- Limits on that node: LMR14030-Q1 40 V operating and 44 V absolute, TPS7B82-Q1 40 V and 45 V, BD733L2 45 V and 50 V, capacitors 50 V [DS].
- Reading: no absolute maximum is exceeded on the calculation (4.7 V in hand at 85 °C), but the margin to the 40 V operating limit of the two TI regulators is under 1 V at 85 °C and gone at about 100 °C.
- The zener voltage at 70 µA is not in its datasheet. That does not affect the maximum, since the 2 mA figure is an upper bound for any lower current.
- Candidate fix, **owner decision D2, not applied**: a 27 V zener of the same series gives 35.9 V at 85 °C, a 24 V zener 32.4 V.

### Gate-source clamp

- **Orientation:** a single clamp zener must have its cathode on the source and its anode on the gate. The other way round the gate-source voltage is held at -0.7 V and the transistor cannot limit. A back-to-back pair, as in the simulation, is also correct.
- **Value:** the limiter only holds its output down while the load exceeds the transistor leakage (50 µA maximum at 125 °C [DS], hibernation load about 20 µA typical). If leakage ever won, the output would rise to gate zener plus clamp. With the 12 V clamp listed in `parts.md` that is about 47 V at 85 °C [CALC], above the 44 V of the buck. A 7.5 V clamp (7.0 to 7.9 V [DS], above the 5.8 V worst cut-off) caps it at 42.4 V with the 30 V gate zener and 39.0 V with a 27 V one. The clamp was chosen under the passives rule; the change is listed with D2.

### Load dump heating and safe operating area

Read from the saved IXTA3N50D2 datasheet graphs [GRAPH]: transient thermal impedance 0.45 K/W at 10 ms, 0.78 at 100 ms, 0.93 at 0.4 s, 1.0 K/W steady. SOA at 75 °C case: constant-power lines, 75 W DC, about 95 W for 100 ms, no second-breakdown section drawn.

| Load | Peak power [SIM] | Energy [SIM] | Junction rise above case |
|---|---|---|---|
| 3 W | 6.6 W | 0.43 J | 3 K |
| 9 W | 19.8 W | 1.48 J | 9 K (18 K as a simple bound) |

- The worst case uses 27 % of the 75 °C DC line at 70 V, and 44 % of the 45 W allowed with a 105 °C case [CALC].
- Ten pulses a minute apart average 25 mW [CALC].
- **The thermal and SOA concern is closed on paper.** One bench shot remains as confirmation (gate list M4).

### Cranking, with the S3MB curve

S3MB typical forward voltage [GRAPH, DS16005 Fig. 2]: 0.77 V at 0.1 A, 0.82 V at 0.3 A, 0.91 V at 1 A. On-resistance factor [GRAPH Fig. 7]: 1.65 at 100 °C, 1.93 at 125 °C junction. Board fuse and tracks 0.10 ohm [ASSUMED].

| Case | Limiter output at 6.0 V, 1.0 W | at 1.5 W | Lowest connector voltage for 4.0 V, 1.0 W | 1.5 W |
|---|---|---|---|---|
| 25 °C, worst diode | 4.74 V | 4.53 V | 5.33 V | 5.54 V |
| -40 °C, worst diode | 4.71 V | 4.57 V | 5.33 V | 5.49 V |
| junction 100 °C, worst diode | 4.51 V | 4.14 V | 5.56 V | 5.89 V |

[SIM] `sim_limiter_corners.py` part B. The 6 V requirement is met up to 1.5 W of regulator input power. It is not met during a sustained 2.1 W radio peak when hot (3.56 V). Firmware should keep the radio quiet while the battery reads under about 8 V.

`sim_limiter.py` and `sim_limiter_size.py` use a generic diode that drops 0.57 V at 0.3 A [CALC] against 0.82 V for the S3MB, so their crank figures are about 0.25 V optimistic.

### Shorted transistor

A drain-to-source short is invisible in normal running and exposes every 40 to 50 V part to the load dump. The board fuse is rated 32 V [DS]. Options and recommendation: `../review-response.md` section 4, **owner decision D3**.

# Block 2: regulators behind the limiter

Status: all three regulators, the power switch and the regulator diode have the owner's go. Coil and capacitors chosen. Open: datasheet confirmations listed in docs/parts.md, and a simulation of the hand-over. 2026-11-27.

**Review hold:** prior component approvals do not establish circuit suitability. The existing
awake feedback divider can exceed the ESP32 supply maximum; input protection, crank headroom,
handover, enable sequencing and temperature limits remain open. See
`../power-and-integration-review.md`. Historical figures below are not guaranteed maxima.

## What this block sees

- Input: the limiter output. Its load-dump maximum and minimum during a 6 V crank are not established by the simplified simulations.
- Two 3.3 V regulators (agreed): a small always-on one for hibernation and a larger one that runs only when the logger is awake.
- A third, gated regulator for the optional LTE modem, with an undervoltage cut-out so the modem drops out before the logger does.

## Always-on regulator

Agreed type: a linear regulator (no coil, no switching noise). Reasons: simplest circuit, and two of the surveyed car designs (rusEFI Hellen and microRusEFI) keep a standby linear regulator next to their main supply in the same way.

Requirements:

| Item | Requirement |
|---|---|
| Input rating | Above the verified maximum limiter output, with margin; maximum still unknown |
| Own current | A few µA |
| Output | 3.3 V, at least 100 mA, so the processor can boot before the larger regulator is switched on |
| Sleep cost | The hibernation load passes through the linear regulator; the total battery current remains unverified |

### Survey: live JLCPCB parts search, 2026-11-27

All are Extended parts. Figures are the listing's, not yet checked against datasheets.

| Part | Maker | Input max | Output | Own current | Package | Automotive grade | JLCPCB | Stock | Price |
|---|---|---|---|---|---|---|---|---|---|
| BD733L2FP3-CE2 | ROHM | 45 V | 200 mA | 6 µA | SOT-223 | Yes (the "-C" series, from memory, to be confirmed) | C2981755 | 932 | 0.50 EUR |
| BD733L2FP-CE2 | ROHM | 45 V | 200 mA | 9 µA listed | TO-252 | As above | C5336684 | 1,727 | 0.80 EUR |
| TPS7B8233QDGNRQ1 | TI | 40 V | 300 mA | 5 µA | HVSSOP-8 | Yes | C5220182 | 2,404 | 1.87 EUR |
| TPS7B8233QDRVRQ1 | TI | 40 V | 300 mA | 6.5 µA | WSON-6 2x2 | Yes | C2869742 | 503 | 2.77 EUR |
| TPS7B8133DRVR | TI | 40 V | 150 mA | 4.5 µA | WSON-6 2x2 | No | C2876250 | 1,706 | 1.19 EUR |
| TPS7B8133QDRVRQ1 | TI | 40 V | 150 mA | 3.5 µA | WSON-6 2x2 | Yes | C2864449 | 245 | 4.08 EUR |
| NCP730BMT330TBG | onsemi | 38 V | 150 mA | 1.8 µA | WDFN-6 2x2 | No | C892821 | 8,533 | 0.83 EUR |
| AP7381-33Y-13 | Diodes Inc | 40 V | 150 mA | 2.5 µA | SOT-89 | No | C460411 | 2,887 | 1.45 EUR |
| MPQ2013AGQ-AEC1-Z (adjustable) | MPS | 40 V | 150 mA | 3.3 µA | QFN-8 3x3 | Yes | C5129838 | 1,791 | 1.59 EUR |
| GM7333TB | Gatemode | 40 V | 250 mA | 1.5 µA | SOT-89 | No | C2833582 | 36,956 | 0.07 EUR |
| LM2936 3.3 V versions | TI | 40 V | 50 mA | 15 µA | several | Some | several | 4 to 1,132 | 1.55 EUR and up |

Ruled out or weak:

- LM2936: the classic automotive standby regulator, but only 50 mA and 15 µA.
- ABLIC S-1142 (50 V): pre-order only, no stock.
- NCP730: 38 V is only 3.7 V above the limiter peak.

Evidence of real use for these specific parts: none found yet. The evidence is for the arrangement (a standby linear regulator), not for a part.

### Decision (owner's go, 2026-11-27)

**ROHM BD733L2FP3-CE2**, SOT-223, JLCPCB C2981755, 932 in stock, 0.50 EUR.

Confirmed from the datasheet (ROHM BD7xxL2-C series, Rev.008, 19 Nov 2021, in `docs/datasheets`):

| Figure | Value |
|---|---|
| Automotive grade | AEC-Q100 qualified, Grade 1 |
| Input voltage | Operating up to 45 V, absolute maximum 50 V. Limiter peak is not established. |
| Minimum input | 4.37 V for the full 200 mA, starts from 3.0 V at no load |
| Own current | 6 µA typical, 15 µA maximum, over minus 40 to plus 125 °C |
| Output | 3.3 V, 3.23 to 3.37 V, 200 mA |
| Dropout | 0.6 V typical, 1.0 V maximum at 200 mA |
| Capacitors | Ceramic allowed on the output. At least 0.1 µF on the input. Application circuits show 1 µF in and 4.7 µF out (exact stable range still to be read from the stability chart). |
| Temperature | Minus 40 to plus 125 °C |

Two points for the schematic:

- **Sleep budget:** the worst-case own current is 15 µA, not the 6 µA typical. The total battery current remains unbounded until the other loads and leakage are specified and measured.
- **Output must never sit above the input.** The datasheet warns that reversing the input and output potentials can damage the part. Holding the output slightly above 3.3 V with the awake regulator is fine while both share the same input, but the power-down sequence and the crank case need checking in the schematic.

## How the two regulators work together (owner's decisions, 2026-11-27)

| Topic | Decision |
|---|---|
| Joining the two outputs | A power switch (ideal-diode or load-switch chip) connects the awake regulator to the 3.3 V rail only when it is running. The two regulators are fully isolated from each other. Part not surveyed yet. |
| Switching the awake regulator on | Hardware wake signals (ignition, I-bus or K-bus activity) switch it on directly, at the moment they wake the processor. The processor then holds it on and releases it to return to hibernation. |

Consequences:

- With the power switch, the ROHM regulator's output is never held above its own setpoint, which removes the reverse-potential concern noted above.
- The power switch adds a little voltage drop and a few µA. Its sleep current counts against the 100 µA budget only if it sits on the always-on side.
- A timer wake has no hardware signal, so on a timer wake the processor starts on the small regulator and then switches the larger one on itself.

## Power switch between the two regulators

### Survey: live JLCPCB parts search and TI datasheets, 2026-11-27

No Basic part exists in this class. All are Extended. No automotive-grade version of the two best candidates is listed.

| Part | Type | Rating | On-resistance | Sleep current | Reverse blocking | JLCPCB | Stock | Price |
|---|---|---|---|---|---|---|---|---|
| LM66200DRLR | Dual ideal diode (the higher input wins automatically) | 2.5 A, 1.6 to 5.5 V | 40 mohm typical | 1.3 µA typical | Both inputs, on and off | C3235556 | 17,468 | 0.39 EUR |
| TPS2116DRLR | Priority multiplexer (a pin or a divider decides) | 2.5 A, 1.6 to 5.5 V | 40 mohm typical | 1.3 µA typical | Both inputs | C3235557 | 54,308 | 0.34 EUR |
| TPS22917DBVR | Single load switch in the awake path only | 2 A | 90 mohm typical, 140 max | 0.5 µA on, 10 nA off | Only after about 0.5 A flows backwards | C2681320 | 19,692 | 0.34 EUR |
| LM66100DCKR / Q1 | Single ideal diode | 1.5 A | 91 mohm typical | 150 nA | Weak when on: about 0.5 A reverse before it blocks | C2869734 / C5219211 | 47,136 / 1,711 | 0.18 / 0.31 EUR |

Ruled out: MAX40200 and MAX40203 (1 A), LM73100, TPS2121 and TPS2120 (hundreds of µA), TPS2113A and TPS2115A (2.8 V minimum, pricey), LTC4411 (40 µA, 72 in stock), several load switches without confirmed reverse blocking.

Facts from the LM66200 and TPS2116 datasheets:

- Switch-over is 6.2 µs typical at the specified 3.3 V condition, not a guaranteed maximum. The output capacitor and connected loads determine the droop.
- Active input current is up to 4.4 µA on VIN1 or 4.5 µA on VIN2 through 105 °C under the datasheet conditions; standby-input current is additional.
- TI advises about 100 µF on the output where reverse blocking is relied on.

Evidence of use:

- **LM66200:** SparkFun staff say they now use it for USB and battery power joining on their newer boards (IoT Node for LoRaWAN, Thing Plus RP2350), replacing a diode-and-transistor circuit that leaked onto the unpowered input. That is the closest real-world match to this role.
- **LM66100 pairs:** forum snippets report both devices on at once when the two voltages are close, with current flowing backwards. TI points people to the TPS2116 instead.
- No report was found of this exact keep-alive-plus-main-regulator use, and none of latch-up or chatter for the LM66200.

Proposed wiring: awake regulator on one input, ROHM regulator on the other, output to the 3.3 V rail. The present buck divider gives 3.403 to 3.656 V before switch drop in a DC reference/resistor tolerance calculation. Therefore neither the 3.6 V rail limit nor reliable source selection is established; input assignment, switchover thresholds, load and transients require a complete review.

### Decision (owner's go, 2026-11-27)

**TI LM66200DRLR**, SOT-583, JLCPCB C3235556, 17,468 in stock, 0.39 EUR. Not automotive grade (none is listed).

The 3.5 V target and 100 µF output capacitor are provisional, not approved for schematic capture until rail voltage and handover are closed.

## Schottky diode for the LMR14030-Q1 regulators

**Decision (owner's go, 2026-11-27): onsemi MBRS360BT3G**, SMB, JLCPCB C59027, 26,006 in stock, 0.23 EUR. One per LMR14030 regulator.

One per regulator. Needs 60 V or more and 3 A. All Extended, no Basic part found. No automotive-grade version in stock (NRVBS360 is pre-order only).

| Part | Maker | Package | Drop at 3 A | Leakage at 60 V | JLCPCB | Stock | Price |
|---|---|---|---|---|---|---|---|
| MBRS360BT3G | onsemi | SMB | 630 mV | 30 µA | C59027 | 26,006 | 0.23 EUR |
| MBRS360T3G | onsemi | SMC | 630 mV | 150 µA | C24449 | 36,109 | 0.21 EUR |
| B360B-13-F | Diodes Inc | SMB | 700 mV | 500 µA | C91546 | 24,428 | 0.18 EUR |
| SS36-E3/57T | Vishay | SMC | 750 mV | 500 µA | C35722 | 12,428 | 0.28 EUR |
| SK36A-LTP | MCC | SMA | 750 mV | 100 µA | C106867 | 16,116 | 0.05 EUR |
| SS36 / SS36B | MDD | SMA / SMB | 700 mV | 500 µA | C16015 / C35490 | 301,748 / 117,684 | 0.03 to 0.07 EUR |

Field evidence: the surveyed car designs use this class of diode on their regulators (B340, B360, SS54 families).

## Awake regulator

Requirements: tolerate the verified limiter voltage range, provide sufficient regulated 3.3 V current, minimize shutdown current, ride through the specified crank, and keep radio noise acceptable. Input extrema and required current still need confirmation.

### Survey: live JLCPCB parts search, 2026-11-27 (58 search terms)

**No Basic part fits.** The only Basic buck regulators seen were a 36 V part (TPS5430) and a fixed 5 V one (XL1509-5.0). Everything below is Extended. Listing figures unless marked as confirmed.

Candidates rated 40 V or more, in stock:

| Part | Maker | Rating | Output | Needs external diode | Automotive grade | JLCPCB | Stock | Price |
|---|---|---|---|---|---|---|---|---|
| LMR14020SDDAR | TI | 4 to 40 V | 2 A | Yes | No | C187824 | 10,599 | 0.64 EUR |
| LMR14030SDDAR | TI | 4 to 40 V | 3.5 A | Yes | No | C182078 | 8,956 | 0.42 EUR |
| LMR14030SQDDARQ1 | TI | 4 to 40 V | 3.5 A | Yes | Yes | C485817 | 2,311 | 2.25 EUR |
| LMR14030QDPRRQ1 | TI | 4 to 40 V | 3.5 A | Yes | Yes | C2071779 | 2,965 | 2.68 EUR |
| LMR16030SDDAR / PDDAR | TI | 4.3 to 60 V | 3 A | Yes | No | C136648 / C90665 | 10,000 / 40,596 | 0.61 / 0.64 EUR |
| LMR36520ADDAR / FADDAR | TI | 4.2 to 65 V | 2 A | No | No | C2879422 / C1858395 | 3,833 / 4,272 | 1.07 EUR |
| LMR38020SDDAR / FDDAR | TI | 4.2 to 80 V | 2 A | No | No | C3192337 / C5149193 | 10,713 / 5,772 | 2.43 / 1.15 EUR |
| TPS54360DDAR / BQDDARQ1 | TI | 4.5 to 60 V | 3.5 A | Yes | Second one yes | C44377 / C2687968 | 54,790 / 6,544 | 0.62 / 2.46 EUR |
| TPS54340DDAR / BQDDARQ1 | TI | 4.5 to 42 V | 3.5 A | Yes | Second one yes | C45886 / C2070644 | 4,904 / 1,262 | 0.97 / 2.59 EUR |
| AP64200SP-13 | Diodes Inc | 3.8 to 40 V | 2 A | No | No (the Q version has 8 in stock) | C3192345 | 11,509 | 0.76 EUR |
| SY8303AIC | Silergy | 4.5 to 40 V | 3 A | not confirmed | No | C97054 | 95,605 | 0.57 EUR |
| MAX17502EATB+T | ADI | 4.5 to 60 V | 1 A | not confirmed | No | C571005 | 2,219 | 2.50 EUR |
| LT8609AEMSE | ADI | 3 to 42 V | 3 A | No | No | C673982 | 2,084 | 4.48 EUR |
| XL1509-3.3E1 / LM2596 types | XLSEMI and others | 4.5 to 40 V | 2 to 3 A | Yes | No | several | 2,297 and up | 0.27 EUR and up |

In stock but ruled out:

- **Rated under 40 V:** LMR33620 and LMR33630 (36 V), LM53601 (36 V, the Macchina A0 part), TPS5430, TPS54202, TPS54331, genuine MP1584, AP63200 and others.
- **Too little current:** LMR14006 (600 mA, the RejsaCAN part).
- **Clone warning:** JLCPCB lists clones under well-known names (for example a "TPS54560BQDDARQ1-JSM"), and old LM2596 types are widely copied. The maker column must be checked on every order.

Datasheet facts confirmed by opening the datasheets:

| | LMR14020-Q1 | AP64200 | LMR16030 | TPS54360B-Q1 | LMR36520 | LMR38020 |
|---|---|---|---|---|---|---|
| Operating input | 4 to 40 V | 3.8 to 40 V | 4.3 to 60 V | 4.5 to 60 V | 4.2 to 65 V | 4.2 to 80 V |
| Absolute maximum | 44 V | 42 V | 65 V | 65 V | 70 V | 85 V |
| Output | 2 A | 2 A | 3 A | 3.5 A | 2 A | 2 A |
| Frequency | 200 kHz to 2.5 MHz, set by a resistor | 100 kHz to 2.2 MHz | 200 kHz to 2.5 MHz | 100 kHz to 2.5 MHz | 400 kHz fixed | 200 kHz to 2.2 MHz |
| Spread spectrum | Only the "SSQ" variants | Yes | No | not confirmed | No | "S" variants |
| External diode | Yes | No | Yes | Yes | No | No |
| Shutdown current | 1 µA typical, 3 max | 1 µA typical | 1 µA typical, 3 max | 2.25 µA typical, 4.5 max | 5.3 µA typical | 3 µA typical, 10 max |
| Low input | Starts by 3.9 V | Regulates to about 3.1 V | Starts by 4.2 V | 4.5 V minimum | 4.2 V minimum | 4.2 V minimum |
| Automotive grade | Grade 1 | Q version exists | No | Grade 1 | No | Q version not in stock |

The LMR14030 datasheet itself has not been opened yet. Its figures above are from the listing and the LMR14020 family.

Evidence of use and problems:

- **LMR14020:** used by rusEFI Proteus and Hellen (from the earlier schematic survey). No new open designs found for the other candidates.
- **Forum reports (search snippets only, the pages would not open):** LMR16030 with large low-frequency ripple and audible noise at light load, and a noise-peak complaint about LMR14020-Q1 run at 2.2 MHz.
- **None found** about cranking resets or GPS/LTE interference for any of these parts.

Reading of the survey:

- **Limiter margin:** 34.3 V was a historical simulation, not a guaranteed maximum. Input-voltage margin is not closed.
- **Cranking:** input voltage and converter dropout under the actual load remain unverified; the 4 V operating minimum is not itself a guaranteed output-regulation margin.
- **Shutdown current:** my brief said 2 µA, but the sleep budget has room for 5 to 10 µA, so LMR36520 and LMR38020 are not ruled out by it.

### Decision (owner's go, 2026-11-27)

**TI LMR14030SQDDARQ1**, HSOIC-8, JLCPCB C485817, 2,311 in stock, 2.25 EUR. The go was conditional on the datasheet, which is now checked.

Confirmed from the datasheet (SNVSAG3B, revised December 2024, in `docs/datasheets`):

| Figure | Value |
|---|---|
| Automotive grade | AEC-Q100, Grade 1 |
| Input | 4 to 40 V operating, 44 V absolute maximum (also on the enable pin). Limiter peak is unverified. |
| Output | 3.5 A, integrated high-side switch, so an external Schottky diode is needed |
| Shutdown current | 1 µA typical, 3 µA maximum at 25 °C; full-temperature maximum not specified in that row |
| Undervoltage lockout | Starts at 3.5 to 3.9 V rising |
| Maximum duty cycle | Approximately 97% in dropout; not a guaranteed worst-case regulation boundary |
| Frequency | 200 kHz to 2.5 MHz, set by a resistor |
| Spread spectrum | Not in this variant. Only the "SSQ" part numbers have it, and JLCPCB had 50 of those at 7.69 EUR. |
| Enable | Precision enable input, usable as an adjustable undervoltage cut-out |

Still to choose for this regulator: the Schottky diode, inductor, capacitors and switching frequency.

## LTE regulator

### Decision (owner's go, 2026-11-27)

**A second TI LMR14030SQDDARQ1**, set to about 3.8 V, fitted only on boards with the modem. Same part as the awake regulator, so one part to verify and one layout pattern.

- The undervoltage cut-out carried from block 1 is done with this part's precision enable pin and two resistors, set above the logger's own minimum so the modem drops out first in a deep crank.
- The exact output voltage and the bulk capacitance at the modem are set when the modem is chosen.

## Design values for the two LMR14030-Q1 regulators

Switching frequency (owner's decision, 2026-11-27): about 400 kHz, below the AM band.

Worked out from the datasheet equations. These are first-pass values for the schematic, not yet simulated.

| Item | Awake regulator, 3.5 V | LTE regulator, 3.8 V | Basis |
|---|---|---|---|
| Frequency resistor | 63.4 kohm | 63.4 kohm | Datasheet equation 5: RT = 42904 x f^-1.088, f in kHz |
| Feedback divider | 100 kohm over 27 kohm, gives 3.53 V nominal; **not safe to approve as-is** | 100 kohm over 24.3 kohm, gives 3.84 V nominal; modem limits not yet known | Reference 0.75 V (0.735 to 0.765 V over temperature) |
| Coil | 10 µH | 10 µH | Ripple about 0.6 to 0.7 A at 13 V in, about 0.8 A at the 34 V limiter peak |
| Coil current rating | Saturation 5 A or more | Same | The regulator's current limit is 4.1 to 7.7 A |
| Boot capacitor | 100 nF | 100 nF | Datasheet |
| Enable | Pulled down by a resistor, driven high by the wake logic | Divider from the input for the undervoltage cut-out, gated by the processor | The pin has an internal 1 µA pull-up and enables the chip if left floating, so "off by default" needs a pull-down |

Notes:

- **The same coil serves both regulators,** so it is one part number.
- **Minimum on-time check:** the simple duty-cycle calculation is not a substitute for checking pulse skipping, ripple and regulation across the actual input and load ranges.
- **Light load:** the regulator drops into a sleep mode with lower frequency and more ripple at small loads. The forum reports for this family are about that. It matters little here, since the regulator only runs when the logger is awake and drawing current.
- **The enable pull-down costs about 1 µA** in hibernation per regulator, the internal pull-up current.

### Coil and capacitors (owner's go, 2026-11-27)

Live JLCPCB lookup. No Basic coil of this size exists and no in-stock listing states automotive grade outright.

| Function | Part | JLCPCB | Stock | Price |
|---|---|---|---|---|
| Coil, one per LMR14030 | TDK SPM10065VT-100M-D, 10 µH, 21 mohm | C5119327 | 977 | 0.78 EUR |
| Regulator input capacitors | Murata GCM32EC71H106KA03L, 10 µF 50 V, automotive series | C126612 | 24,630 | 0.27 EUR |
| Always-on regulator input | Murata GCM21BR71H105KA03L, 1 µF 50 V, automotive series | C126592 | 20,037 | 0.08 EUR |
| Regulator output capacitors | Samsung CL32B226KOJNNNE, 22 µF 16 V | C55530 | 122,641 | 0.11 EUR |
| Bulk behind the limiter | Panasonic EEHZA1H101P, 100 µF 50 V polymer hybrid | C109086 | 1,804 | 0.75 EUR |
| 3.3 V rail at the power switch | Murata ECASD40J107M015K00, 100 µF 6.3 V polymer aluminium | C882592 | 1,949 | 0.48 EUR |

The full approved list, with the small parts chosen under the passives rule, is in `docs/parts.md`.

## Review response (2026-11-27)

Worked out in `../review-response.md` sections 1, 6 and 10. No approved part is changed by this section.

### Awake rail window

- The LM66200 datasheet (SLVSG04, now in `docs/datasheets`) gives **no selection threshold**. It states that the higher input is used and tests at 0.1 V and 0.2 V difference. Its on-resistance at 3.3 V is 40 mohm typical, 59 mohm maximum to 105 °C: under 1 mV of drop at light load.
- ESP32-S3-WROOM-1: 3.6 V is both the recommended and the absolute maximum (module datasheet v1.8, tables 6-1 and 6-2).
- BD733L2: 3.23 to 3.37 V, stated for 8 to 16 V input and up to 100 mA.
- The buck must sit between 3.37 V and 3.60 V, a ratio of 1.068. The reference alone spans 1.041. With 1 % resistors the divider needs 1.074: **no value fits.** With 0.1 % resistors (100k over 27.4k, 3.487 V nominal) the DC range is 3.412 to 3.563 V, about 40 mV from each limit, before ripple and overshoot. With the 0.1 V selection margin of the datasheet test condition nothing fits at any tolerance.
- **Owner decision D1.** Recommended: the TPS2116 priority multiplexer (surveyed above) with the buck at a plain 3.3 V, 91k over 27k at 1 %: 3.163 to 3.396 V [CALC]. Not applied.

### LTE undervoltage cut-out: enable divider

From the LMR14030-Q1 datasheet: threshold 1.05 / 1.20 / 1.38 V, pin current 1.0 µA below and 4.6 µA above the threshold (3.6 µA hysteresis current), **currents typical only**.

RENT = 270 kohm from the limiter output, RENB = 47 kohm to ground, 1 %.

| | Calculation | Value |
|---|---|---|
| Restart, nominal | 1.20 + 270k x (1.20 / 47k - 1.0 µA) | 7.82 V |
| Cut-out, nominal | 7.82 - 270k x 3.6 µA | 6.85 V |
| Restart, range | threshold and resistor corners, pin current 0.5 to 2 µA [ASSUMED] | 6.43 to 9.33 V |
| Cut-out, range | hysteresis current 2.5 to 4.7 µA [ASSUMED] | 5.17 to 8.65 V |

Voltages are at the limiter output. The lowest cut-out, 5.17 V, is 1.2 V above the 4.0 V floor of the logger.

- **Default off:** the top leg of the divider goes through a small P-channel high-side switch driven from the LTE enable pin of the processor through an N-channel transistor. With the processor asleep or in reset the divider is disconnected and RENB holds the pin low. Without the switch the divider would enable the modem supply by itself and draw 40 µA. Parts not chosen.
- **Firmware latch:** the 0.97 V hysteresis is about equal to the recovery of the input when the modem lets go. After a cut-out the firmware keeps the modem off until the battery has read above about 11 V for several seconds.

### Datasheet confirmations from `parts.md`

| Item | Result |
|---|---|
| LM66200 sleep current over temperature | 1.35 µA typical, 3.7 µA to 85 °C, 4.5 µA to 105 °C on the active input [DS] |
| Panasonic EEHZA1H101P | ZA series is AEC-Q200 compliant, 2000 mA ripple at 100 kHz. **Leakage limit 0.01 CV = 50 µA** at rated voltage after 2 minutes [DS]. |
| Murata ECASD40J107M015K00 | **Leakage limit 63 µA** at rated voltage [DS, JCPY1-9012K-01]. Murata lists leakage-sensitive circuits as a prohibited use. This part sits on the always-on rail. **Owner decision D7.** |
| TDK coil, BD733L2 stable capacitor range | Still open |

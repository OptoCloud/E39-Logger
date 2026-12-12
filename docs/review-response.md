# Response to the power and integration review

Status: paper work, 2026-11-27. This file answers `power-and-integration-review.md` and
`validation-gates.md` finding by finding. Nothing here is a bench result. No approved part and
no owner decision has been changed: where a finding points at one, it is framed in section 13
as a decision for the owner.

How figures are marked:

- **[DS]** datasheet table, with the datasheet and table named.
- **[GRAPH]** read by eye from a datasheet graph (typical curve unless stated). Reading error about 5 %.
- **[SIM]** simulated, with the script named. All simulations use a level-1 transistor model and are screening quality.
- **[CALC]** calculated here, arithmetic shown.
- **[ASSUMED]** an assumption, to be replaced by a datasheet figure or a measurement.

Datasheets fetched for this response and saved in `docs/datasheets`: TI LM66200 (SLVSG04),
TI TPS2116 (SLVSFG1A), TI TPS7B82-Q1 (SLVSDQ0K), Espressif ESP32-S3-WROOM-1 (v1.8),
Diodes Inc S3A/B-S3M/B (DS16005 Rev. 18-2), CJ BZT52C2V4-C43 (Rev. 2.1),
u-blox MAX-M10S (UBX-20035208 R08), Panasonic ZA series, Murata ECAS specification JCPY1-9012K-01.
The RV-3032-C7 datasheet could not be downloaded: its figures below come from the Micro Crystal product page.

Interpreters: every script in `sim/` was run with KiCad's Python 3.11
(`C:\Program Files\KiCad\10.0\bin\python.exe`, which has `wx`, so the plots were regenerated).
`sim_limiter_sensitivity.py` and the new script also run with the system Python 3.14, which has
`numpy` but no `wx`. The reviewer's statement that the scripts run without `wx` is correct.

## 1. Awake 3.3 V rail tolerance

**Claim.** The 100 kohm over 27 kohm divider on the awake LMR14030-Q1 can reach 3.656 V, above the
ESP32-S3 module's 3.6 V limit, and lowering it runs into the always-on regulator's 3.37 V maximum
because the LM66200 passes the higher input.

**Verified.**

| Figure | Value | Mark |
|---|---|---|
| LMR14030-Q1 feedback reference | 0.735 / 0.750 / 0.765 V over -40 to 125 °C junction (0.744 to 0.756 V at 25 °C) | [DS] SNVSAG3B table 5.5 |
| Buck output, 100k/27k, 1 % | 0.735 x (1 + 99/27.27) = 3.403 V, 0.750 x (1 + 100/27) = 3.528 V, 0.765 x (1 + 101/26.73) = 3.656 V | [CALC], same as the reviewer |
| ESP32-S3-WROOM-1 supply | Absolute maximum 3.6 V. Recommended 3.0 to 3.6 V. The two maxima coincide, so there is no allowance above 3.6 V at all. | [DS] module datasheet v1.8 tables 6-1 and 6-2 |
| BD733L2 output | 3.23 to 3.37 V, valid for 8 V < VCC < 16 V and 0 to 100 mA, -40 to 125 °C | [DS] ROHM Rev.008 electrical characteristics |
| LM66200 on-resistance at 3.3 V | 40 mohm typical, 59 mohm maximum to 105 °C. Drop is 30 mV at 0.5 A and under 1 mV at 10 mA. | [DS] SLVSG04 table 6.5, [CALC] |
| LM66200 selection threshold | **Not specified.** The datasheet only states "the highest voltage is used" and tests its currents at VIN1 > VIN2 + 0.1 V and VIN2 > VIN1 + 0.2 V. No comparator threshold or hysteresis is given. | [DS] SLVSG04 sections 6.5 and 7.6.1 |
| GPS (MAX-M10S, not approved) | VCC absolute maximum 3.6 V, operating 1.76 to 3.6 V | [DS] u-blox R08 tables 12 and 13 |
| eMMC, IMU, FRAM | Not chosen. The e.MMC standard supply range is 2.7 to 3.6 V. | [ASSUMED] |

So every load on the rail has the same 3.6 V ceiling, and the mux drop does not help at light load.
The claim is **confirmed**.

**The real window.** For the LM66200 to pick the buck reliably, the buck must stay above the
always-on regulator. The buck must also stay at or below 3.6 V.

- Reference tolerance alone spans 0.765 / 0.735 = 1.0408.
- A divider with two resistors of tolerance t adds about 2t x (1 - 0.75/Vout) = 1.574 x t each way. [CALC]
- Needed spread, top over bottom: 1 % resistors 1.0741, 0.5 % 1.0573, 0.1 % 1.0441, ideal resistors 1.0408. [CALC]
- Available window if the buck only has to exceed 3.37 V by nothing: 3.6 / 3.37 = 1.0682.
- Available window if the buck has to exceed 3.37 V by the 0.1 V of the LM66200 test condition: 3.6 / 3.47 = 1.0375.

| Divider tolerance | Fits 3.37 V to 3.60 V | Best nominal | DC range | Margin over 3.37 V / under 3.60 V |
|---|---|---|---|---|
| 1 % | No (1.0741 > 1.0682) | none | | |
| 0.5 % | Just | 3.48 V | 3.384 to 3.578 V | 14 mV / 22 mV |
| 0.1 % (for example 100k over 27.4k) | Yes | 3.487 V | 3.412 to 3.563 V | 42 mV / 37 mV |
| any, with 0.1 V selection margin | **No** (1.0408 > 1.0375) | none | | |

These are DC figures. Ripple, the light-load burst mode of the buck, load-release overshoot and the
mux's unspecified selection band all eat into 14 to 42 mV. **No divider gives a guaranteed margin on
both sides with the present arrangement.** The best that can be said for 0.1 % resistors is "about
40 mV each side on a DC calculation, to be proven on the bench".

**Alternatives.**

| Option | What changes | Rail when awake | Rail asleep | Open points |
|---|---|---|---|---|
| A. TPS2116 priority multiplexer in place of the LM66200 (the surveyed alternative, same SOT-583 package, different pin functions) | The buck gets priority by a pin, not by being higher. In priority or manual mode VIN1 is used whenever PR1 is above its 0.92 to 1.08 V reference, also when VIN2 is higher: the datasheet characterises exactly that case ("VIN1 powers VOUT, VIN2 > VIN1 + 0.2 V"). The buck can then be set to a plain 3.3 V. | 91k over 27k, 1 %: 0.735 x (1 + 90.09/27.27) = 3.163 V to 0.765 x (1 + 91.91/26.73) = 3.396 V, nominal 3.278 V. Margin 160 mV over 3.0 V and 200 mV under 3.6 V. [CALC] | BD733L2, 3.23 to 3.37 V | How PR1 is driven (see below). Quiescent current is the same as the LM66200: 1.35 µA typical, 4.5 µA maximum to 105 °C on the always-on input. [DS] SLVSFG1A table 6.5. Changes an approved part. |
| B. Keep the LM66200, 0.1 % divider at 3.487 V | Two resistors | 3.412 to 3.563 V DC | 3.23 to 3.37 V | Not guaranteed, see above. Needs a bench proof of selection, ripple and overshoot at the module pins. |
| C. A different always-on regulator with a lower output | New part | Wider window | Lower rail asleep | The BD7xxL2 family only offers 3.3 V and 5.0 V [DS]. A 3.0 V part would sit at the module's 3.0 V minimum. Not attractive. |
| D. A series element behind the always-on regulator to lower its voltage at the mux | One diode or resistor | Window widens | Rail drops by the diode voltage | A resistor makes the mux oscillate under load. A diode puts the sleeping module near or under 3.0 V when it boots on the small regulator. Rejected. |

Driving PR1 with the TPS2116 (concept, to be simulated with the hand-over): MODE tied to the
always-on 3.3 V (manual mode, MODE high needs at least 1 V [DS]), PR1 from the buck output through
a divider with a capacitor, for example 100k over 100k with 220 nF. PR1 then follows the buck
output with about 11 ms delay, so a dead buck can never be selected and the rail is not handed to
a buck that is still in soft start. With MODE and PR1 both low (buck off) the datasheet truth
table passes the higher input, which is the always-on regulator. A spare processor pin on PR1 is
the simpler alternative, but the pin map has no spare.

**Outcome.** Confirmed. Not resolvable on paper with approved parts. **Owner decision D1.**
**Open:** hand-over simulation, then bench measurement of the rail at the module pins (gate list M1, M2).

## 2. Limiter output at light load and over temperature

**Claim.** With a -4.5 V cut-off, a 32 V zener and 1 mW load the model gives about 36.5 V. The zener's
behaviour at 70 µA and over temperature is unknown.

**Verified.**

| Figure | Value | Mark |
|---|---|---|
| Gate feed current in a 101 V dump | (101 - 30) / 1 Mohm = 71 µA | [CALC] |
| BZT52C30 (CJ) zener voltage | 28.0 to 32.0 V at 2 mA, 25 °C. Impedance 80 ohm at 2 mA, 300 ohm at 0.5 mA. Leakage 0.1 µA maximum at 21 V. | [DS] CJ Rev. 2.1 table |
| Zener temperature coefficient | 24.4 to 29.4 mV/K ("typical" range, at 2 mA) | [DS] same table |
| Zener voltage at 70 µA | **Not in the datasheet.** The curves stop at 0.5 mA, where the 30 V curve is still almost vertical. | [GRAPH] |
| IXTA3N50D2 gate cut-off | -2.0 to -4.5 V at 250 µA, 25 V, 25 °C | [DS] DS100148D |
| Cut-off against temperature | Magnitude grows: x0.89 at -40 °C, x1.13 at 85 °C, x1.19 at 105 °C, x1.23 at 125 °C | [GRAPH] Fig. 11 |
| Slope below 250 µA | About 0.24 V per decade of current at 25 °C, 0.36 V per decade at 100 °C | [GRAPH] Fig. 4 and 5 |
| Off-state leakage | 5 µA maximum at 25 °C, 50 µA maximum at 125 °C (at 500 V and -5 V gate) | [DS] |

The low-current zener gap does not matter for the **maximum**: a zener's voltage rises with current,
so the 2 mA maximum is an upper bound for 70 µA. It matters only for the minimum, which is harmless.

Highest limiter output = highest zener voltage + largest cut-off magnitude at the load current:

| Temperature | Zener maximum | Cut-off at 250 µA | Extra at about 20 µA | Limiter output, hibernating | Awake, 1 W [SIM] |
|---|---|---|---|---|---|
| 25 °C | 32.0 V | 4.5 V | 0.26 V | **36.8 V** | 36.1 V |
| 85 °C | 32.0 + 60 x 0.0294 = 33.8 V | 4.5 x 1.13 = 5.1 V | 0.4 V | **39.3 V** | 38.4 V |
| 105 °C | 32.0 + 80 x 0.0294 = 34.4 V | 4.5 x 1.19 = 5.35 V | 0.4 V | **40.1 V** | 39.2 V |

[CALC] from the rows above, [SIM] `sim_limiter_corners.py` part A, which reproduces the reviewer's
36.5 V at 25 °C and gives 38.8 V and 39.7 V at 85 and 105 °C before the hand-added low-current term.

Against the parts on that node:

| Part | Operating maximum | Absolute maximum | Margin at 85 °C (39.3 V) |
|---|---|---|---|
| LMR14030-Q1 (VIN and EN) | 40 V | 44 V [DS] | 0.7 V operating, 4.7 V absolute |
| TPS7B82-Q1 | 40 V | 45 V, with the note "withstand 45 V for 200 ms" [DS] SLVSDQ0K 5.1 | 0.7 V / 5.7 V |
| BD733L2 | 45 V | 50 V [DS] | 5.7 V / 10.7 V |
| EEHZA1H101P, GCM 50 V ceramics | 50 V rated | | 10.7 V |

**Is 36.5 V a real concern?** Yes in direction, and the reviewer's figure is too low, not too high:
temperature adds about 2.5 V at 85 °C. On the calculation the worst-case parts stay under every
absolute maximum by at least 4.7 V, so this is not a damage finding. But the 40 V operating maximum
of the two TI regulators is reached at about 100 °C and the margin to it at 85 °C is under 1 V.
The owner's own rule in block 2 was "input rating above the limiter output, with margin". That
margin is not there with a 30 V zener.

**A second effect the review did not list: leakage.** The limiter only holds its output down if
the load draws more than the transistor leaks. The guaranteed leakage is 50 µA at 125 °C [DS], and
the hibernation load is about 20 µA typical with no guaranteed minimum. If leakage ever exceeded
the load, the output would rise until the gate-source clamp conducts. With the 12 V gate-source
clamp in `parts.md` that ceiling is zener + 12.7 V + 0.7 V, about 47 V at 85 °C [CALC], above the
44 V of the buck. Leakage at 70 V and 85 °C is in reality far below the 125 °C, 500 V limit, so
this is a paper gap, but it is closed for the price of one part value: a lower gate-source clamp
(for example 7.5 V from the same CJ series, 7.0 to 7.9 V [DS], which must stay above the
5.8 V worst cut-off at 105 °C and 20 µA) caps the output at gate zener + 8.6 V whatever the
leakage: 42.4 V at 85 °C with the 30 V zener, 39.0 V with a 27 V zener [CALC]. Orientation matters: a single zener must
have its cathode on the source and its anode on the gate. The other way round it clamps the
gate-source voltage at -0.7 V and the transistor could never turn off. The simulation uses a
back-to-back pair, which is also correct.

**Paper fix available.** A lower gate zener from the same approved series:

| Gate zener | Limiter output, hibernating, 85 °C / 105 °C [SIM]+0.4 V | Lowest limiter level (cold, weak transistor) [CALC] |
|---|---|---|
| BZT52C30 (approved) | 39.2 / 40.1 V (39.3 V by hand at 85 °C) | 28.0 - 65 x 0.0294 + 2.0 x 0.89 = 27.9 V |
| BZT52C27 (candidate) | 35.9 / 36.7 V | 25.1 - 65 x 0.0253 + 1.8 = 25.2 V |
| BZT52C24 (candidate) | 32.4 / 33.1 V | 22.8 - 65 x 0.0220 + 1.8 = 23.2 V |

A lower limiter level costs nothing in normal running (it only acts above that level) and the
24 V jump start still passes almost undisturbed. BZT52C30 has the owner's go, so this is
**owner decision D2**.

**Outcome.** Confirmed and extended. Resolved on paper as a bounded calculation. Needs an owner
decision on the zener value, and one measurement (M3) because the cut-off temperature factor and
the zener coefficient are typical-curve figures.

## 3. Limiter thermal and safe-operating-area margin

**Claim.** One 5 s point at 400 V does not prove the load dump waveform or ten repetitions safe.

**Verified.** The saved datasheet has the graphs needed. They were rendered and read by eye.

| Figure | Value | Mark |
|---|---|---|
| Guaranteed SOA test | 400 V, 0.19 A, 5 s, case 75 °C: 75 W | [DS] |
| Thermal resistance junction to case | 1.0 K/W | [DS] |
| Transient thermal impedance | 0.02 K/W at 10 µs, 0.063 at 100 µs, 0.18 at 1 ms, 0.45 at 10 ms, 0.78 at 100 ms, 0.93 at 0.4 s, 1.0 from about 1 s | [GRAPH] Fig. 17 |
| SOA at 75 °C case | DC line 0.75 A at 100 V and 0.15 A at 500 V, which is 75 W along the whole line. The 100 ms line is about 95 W, the 10 ms line about 165 W. | [GRAPH] Fig. 16 |
| Shape of the SOA lines | Straight constant-power lines up to 500 V. No steeper second-breakdown section is drawn. | [GRAPH] |

Load dump stress, 101 V, 0.5 ohm, 400 ms decay, from `sim_limiter_corners.py` part C:

| Load behind the limiter | Peak power | Energy | Junction rise above case (convolved with Fig. 17) | Simple bound, peak x 0.93 K/W |
|---|---|---|---|---|
| 1 W | 2.2 W | 0.14 J | 1.0 K | 2.0 K |
| 3 W (logger awake, worst) | 6.6 W | 0.43 J | 3.0 K | 6.1 K |
| 9 W (logger plus a 2 A modem burst lasting the whole dump) | 19.8 W | 1.48 J | 9.2 K | 18.4 K |

[SIM]. The operating point is about 70 V and 0.1 to 0.3 A. At 70 V the 75 °C DC line allows
75 / 70 = 1.07 A [CALC], so even the 9 W case uses 27 % of the DC line. With the case at 105 °C the
DC allowance is (150 - 105) / 1.0 = 45 W [CALC], still 2.3 times the worst case.

Ten pulses one minute apart: 1.48 J every 60 s is 25 mW average [CALC]. With an [ASSUMED] 40 K/W
from the tab to ambient on a TO-263 pad that is 1 K of case rise. The tab alone (about 1 g of
copper, 0.385 J/gK, [ASSUMED] mass) warms under 4 K per pulse even with no heat flow out. Starting
from 85 °C ambient the junction stays under about 85 + 4 + 18 = 107 °C against 150 °C [CALC].

Normal running: 0.3 A through 1.5 ohm is 0.14 W, a 6 K rise at 40 K/W [CALC].

Read from a graph, not from a table: the thermal impedance and the SOA lines. Nothing needed for
this check was unreadable. What the datasheet does not give at all: SOA at a case temperature
above 75 °C (scaled here by the 150 °C limit) and any derating for repeated pulses.

**Outcome.** The concern was fair as a statement about evidence, but on the datasheet's own graphs
the margin is large: **not confirmed as a risk, resolved on paper.** A single bench shot remains
as confirmation (M4). The dissipation depends on the load, not on the dump: if the modem is ever
allowed more than about 9 W input, redo the table.

## 4. Shorted limiter transistor as a single fault

**Claim.** A drain-to-source short would expose 40 V parts to the load dump. Containment is undefined.

**What the downstream parts would see.**

- In normal running at 12 to 16 V: nothing. The limiter is idle below its zener voltage, so a
  shorted transistor is a **hidden fault**. It cannot be detected by measuring voltages.
- At a 24 V jump start: 24 V minus the diode, inside every rating.
- In a 101 V load dump: the full dump, minus about 1 V, on the LMR14030-Q1 (44 V absolute), the
  TPS7B82-Q1 (45 V), the BD733L2 (50 V) and the 50 V capacitors. These parts must be expected to
  fail, possibly short, and a failed buck switch would put the input on the 3.3 V rail.
- The same exposure follows from an open gate zener. A shorted gate zener is safe: the transistor
  pinches off and the logger simply loses power.

**Fuse.** The board holder and MINI blade fuses are rated 32 V [DS] Littelfuse MINI 153-PC. A fuse
asked to open during a 101 V event is outside its voltage rating, so "the fuse will clear it" is
not guaranteed by the fuse datasheet either. The fuse value itself is not chosen yet.

**Why a plain clamp does not fit.** A clamp behind the limiter must stay off at the highest healthy
limiter output (39.3 V at 85 °C with the 30 V zener, 35.9 V with a 27 V zener) and must hold the
node under 44 V while carrying enough current to open the fuse. A TVS with a 36 to 40 V stand-off
clamps at 58 to 65 V at rated current [ASSUMED from typical TVS series tables, to be checked for
any part considered]. The window is too narrow for a TVS. Only a crowbar (a thyristor fired by a
zener, which collapses to a volt or two) fits, and only together with the lower gate zener of
section 2.

**Options** (owner decision D3):

| Option | Effect of the fault | Sleep current | "Nothing clamps the car's supply" | Cost |
|---|---|---|---|---|
| A. Accept and document | Logger destroyed in the rare case of a hidden short plus an unsuppressed dump. Current limited by the board fuse and the inline fuse. | None | Kept | None. Needs the fault-injection test M5 to show the failure is contained. |
| B. Crowbar behind the limiter, firing at about 41 to 43 V | Fuse blows, electronics survive. Needs the 27 V gate zener so the healthy limiter stays under the firing level. | Trigger zener leakage, well under 1 µA [ASSUMED] | Kept in normal operation. In the fault case the logger deliberately shorts the supply through the diode and fuse until the fuse opens. | Three or four new parts to choose. The fuse voltage rating question above applies. |
| C. Two limiter transistors in series | A single short is harmless | None | Kept | 4.55 EUR more, and on-resistance doubles to 3 ohm (5 ohm hot), which loses the 6 V crank (section 5). |
| D. Regulators rated above 101 V | Fault irrelevant | Higher | Kept | This is the single-chip route the owner already rejected in block 1. |

Recommendation: A for the first board, with the fault-injection test, and the fuse value chosen
as small as the inrush allows. B is the upgrade if the test shows an unacceptable failure.

**Outcome.** Confirmed. **Owner decision D3**, plus measurement M5.

## 5. Crank margin at 6 V

**Claim.** With 1.15 V in the diode, 2.6 ohm and 1.5 W the regulators see 3.83 V, under the buck's
4 V minimum. The reviewer labelled this an illustration.

**Check of the arithmetic.** V = 6 - 1.15 - 2.6 x 1.5 / V gives V = (4.85 + sqrt(4.85² - 15.6)) / 2
= 3.832 V. Correct. The inputs are not supportable, in the pessimistic direction:

| Input | Supported figure | Mark |
|---|---|---|
| S3MB forward voltage | Typical curve: 0.69 V at 10 mA, 0.77 V at 0.1 A, 0.82 V at 0.3 A, 0.86 V at 0.5 A, 0.91 V at 1 A, about 1.0 V at 3 A. Maximum 1.15 V only at 3 A. | [GRAPH] DS16005 Fig. 2, [DS] table |
| Diode worst case used here | Whole typical curve x 1.15 (ratio of the 3 A maximum to the 3 A typical), plus 0.13 V at -40 °C | [ASSUMED] |
| IXTA3N50D2 on-resistance | 1.5 ohm maximum at 25 °C [DS]. Factor 0.66 at -40 °C, 1.4 at 75 °C, 1.65 at 100 °C, 1.93 at 125 °C junction [GRAPH] Fig. 7. So 2.48 ohm at 100 °C and 2.9 ohm at 125 °C. The scripts' "hot" factor of 1.6 corresponds to about 97 °C. | [CALC] |
| Board fuse, holder, tracks | 0.10 ohm | [ASSUMED] |
| Car wiring and inline fuse | Excluded: the requirement is stated at the connector | |
| Logger input power | 0.8 to 1.0 W logging without radio, 1.5 W with Wi-Fi serving a client, 2.1 W during a sustained transmit peak. From: processor 92 to 108 mA at 240 MHz with the modem asleep and 355 mA peak transmit [DS] module tables 6-4 and 6-6, GPS 12 mA [DS] u-blox table 15, eMMC writes 50 to 100 mA average [ASSUMED], buck efficiency 85 % at 4 to 5 V input [ASSUMED]. | [ASSUMED] range |
| Lowest regulator input | 4.0 V is the LMR14030-Q1 operating minimum [DS]. Its falling undervoltage lockout can be as high as 3.9 - 0.285 = 3.6 V [CALC from DS, hysteresis typical]. Below that the logger stops, because the always-on regulator cannot carry the awake load. | |

**Result** (`sim_limiter_corners.py` part B, [SIM]; the hot rows keep the diode at its 25 °C
worst case, which is conservative):

Limiter output with 6.0 V at the connector:

| Case | 0.8 W | 1.0 W | 1.5 W | 2.1 W |
|---|---|---|---|---|
| 25 °C, typical diode | 4.95 V | 4.87 V | 4.68 V | 4.43 V |
| 25 °C, worst diode | 4.82 V | 4.74 V | 4.53 V | 4.27 V |
| -40 °C, worst diode | 4.77 V | 4.71 V | 4.57 V | 4.39 V |
| junction 100 °C, worst diode | 4.64 V | 4.51 V | 4.14 V | 3.56 V |
| junction 125 °C, worst diode | 4.56 V | 4.40 V | 3.94 V | 3.16 V |

Lowest connector voltage that still leaves 4.0 V for the regulators:

| Case | 0.8 W | 1.0 W | 1.5 W | 2.1 W |
|---|---|---|---|---|
| 25 °C, worst diode | 5.24 V | 5.33 V | 5.54 V | 5.78 V |
| -40 °C, worst diode | 5.27 V | 5.33 V | 5.49 V | 5.66 V |
| junction 100 °C, worst diode | 5.43 V | 5.56 V | 5.89 V | 6.27 V |
| junction 125 °C, worst diode | 5.51 V | 5.67 V | 6.04 V | 6.49 V |

A hand calculation with the same inputs agrees within 0.15 V (it credits the hot diode with its
lower drop).

**Comparison with the existing scripts.** `sim_limiter.py` now reports 4.61 to 5.36 V and
`sim_limiter_size.py` 4.64 to 4.96 V at 1.5 W. Both use a generic diode (`IS=1u N=1.6`) that drops
0.57 V at 0.3 A [CALC: 1.6 x 25.85 mV x ln(0.3 / 1e-6) + 0.3 x 0.15], against 0.82 V on the S3MB
curve. They are about 0.25 V optimistic. They also apply the 6 V in front of 0.2 ohm of wiring,
which hides part of that. The older block 1 table (4.2 V hot at 1.5 W) was nearer the mark.

**Statement.** With the approved parts the logger keeps running down to **5.3 to 5.6 V at the
connector at 1.0 W, and 5.5 to 5.9 V at 1.5 W** (junction up to 100 °C). The 6 V requirement is
met with 0.1 to 0.7 V in hand as long as the logger draws no more than 1.5 W during the dip. It is
not met during a sustained 2.1 W radio peak with a hot transistor.

**If more margin is wanted:**

- Firmware: no Wi-Fi transmission and no modem while the battery reading is under about 8 V. This
  holds the load at 1 W or less during a crank. No hardware change.
- The LTE cut-out of section 6, already agreed.
- Hardware routes would touch approved parts: a second transistor in parallel (0.75 ohm, the
  owner's earlier and withdrawn choice) gains about 0.3 V hot at 1.5 W.

**A side effect found on the way.** The CAN transceiver's 5 V comes from a linear regulator on the
same node. With 4.2 to 4.9 V there, the 5 V rail sags to about the same value. The TJA1051 needs
4.5 V and may switch itself off anywhere between 3.5 and 4.5 V (NXP datasheet table, read from an
extracted text copy, not yet saved in `docs/datasheets`). **CAN logging through a 6 V crank is
therefore not assured** even though the logger keeps running. Owner decision D8.

**Outcome.** Partly confirmed: the margin is thin, but the reviewer's example understates it.
Resolved on paper for loads up to 1.5 W. Needs measurement M6 (real input power, real diode) and
a decision on D8.

## 6. LTE regulator undervoltage cut-out

**Claim.** The enable divider, thresholds and hysteresis are not designed.

**Datasheet basis** [DS] LMR14030-Q1 SNVSAG3B table 5.5 and section 6.3.6:

- Enable threshold 1.05 / 1.20 / 1.38 V.
- The pin sources 1.0 µA below the threshold and 4.6 µA above it. The difference, 3.6 µA, is the
  hysteresis current. **All three currents are typical only**, with no limits.
- Enable must be valid for 25 µs before the part reacts.
- Start: VSTART = VEN + RENT x (VEN / RENB - IEN). Stop: VSTOP = VSTART - RENT x IHYS. (Datasheet
  equations 2 and 3, rearranged.)

**Targets**, all at the limiter output (the regulator's input):

- Cut-out never below about 5 V, so the modem lets go at least 1 V before the logger's 4.0 V floor.
- Restart never above about 9.5 V, so the modem works on any healthy battery (a 12.0 V battery
  gives about 10.8 V there).

**Values:** RENT = 270 kohm, RENB = 47 kohm, both 1 %.

Nominal [CALC]: VSTART = 1.20 + 270k x (1.20 / 47k - 1.0 µA) = 1.20 + 270k x 24.53 µA = **7.82 V**.
Hysteresis = 270k x 3.6 µA = 0.97 V. VSTOP = **6.85 V**.

Corners [CALC], with the pin currents [ASSUMED] to vary 0.5 to 2.0 µA and 2.5 to 4.7 µA because
the datasheet gives no limits:

| Corner | Calculation | Result |
|---|---|---|
| Lowest restart | 1.05 + 267.3k x (1.05 / 47.47k - 2.0 µA) | 6.43 V |
| Highest restart | 1.38 + 272.7k x (1.38 / 46.53k - 0.5 µA) | 9.33 V |
| Lowest cut-out | 6.43 - 267.3k x 4.7 µA | **5.17 V** |
| Highest cut-out | 9.33 - 272.7k x 2.5 µA | 8.65 V |

The spread comes almost entirely from the threshold itself (1.38 / 1.05 = 1.31). Tighter resistors
do not help.

Does the modem let go in time? Worst case a 9 W input burst at 5.17 V draws 1.74 A from the
110 µF behind the limiter if the source could give nothing: 1.74 A / 110 µF = 15.8 V/ms, so 0.4 V
in the 25 µs reaction time. The node is then at about 4.8 V, still above 4.0 V [CALC].

**Two things the two resistors do not do.**

1. **Default off.** The enable pin's own pull-up turns the regulator on. A divider from the limiter
   output would therefore run the modem supply whenever the processor is asleep or in reset. A
   pull-down switch on the enable pin fixes that but leaves the divider drawing 12.6 V / 317 kohm
   = 40 µA all the time [CALC], which breaks the sleep budget. The clean arrangement is a small
   high-side switch in the divider's top leg: a P-channel transistor (60 V class) between the
   limiter output and RENT, its gate pulled up by 1 Mohm and pulled down through an N-channel
   transistor and a second 1 Mohm by the processor's LTE enable pin. With the processor asleep both
   transistors are off, the divider is disconnected, RENB holds the pin at 1 µA x 47 kohm = 47 mV,
   and the cost is leakage only. The two 1 Mohm resistors halve the gate voltage so the P-channel
   gate stays inside 20 V at a 40 V input. These are ordinary small parts, not yet chosen.
2. **Chatter.** When the modem lets go, the input recovers by about 0.33 A x 2.6 ohm = 0.9 V for a
   2 W modem load [CALC], about the same as the 0.97 V hysteresis. The hardware alone could cycle.
   Firmware must therefore latch the modem off after any cut-out and restart it only after the
   battery has read above about 11 V for several seconds. The restart needs the modem's power-key
   sequence anyway.

**Outcome.** Confirmed as missing, **resolved on paper**: values, corners and the default-off
arrangement are above and copied into block 2. Remaining: measurement M7, and the modem's real
current once a modem is chosen.

## 7. Wake and hold logic

**Claim.** Deep-sleep wake is level-sensitive, the bus outputs idle high and pulse low, nothing
holds the awake regulator until firmware takes over, and stuck lines, sleep-entry races and the
first message are undefined.

**Constraints checked.**

- TLV7031 output is push-pull [DS] SNOSDA5D. Supply current 390 nA typical, 900 nA maximum per comparator over temperature [DS] table 6.7.
- One bit at 9600 baud is 104 µs. A byte with parity is 11 bits, 1.15 ms [CALC].
- The awake regulator's enable needs 1.38 V worst case to turn on and sources up to 4.6 µA typical
  while on [DS]. A pull-down must therefore be under about 1.05 V / 4.6 µA = 228 kohm to be able to
  turn it off [CALC]: use 100 kohm.
- The module's deep-sleep current is quoted for RTC peripherals on (8 µA) and off (7 µA) [DS].

**Proposed circuit concept** (ordinary small parts, none chosen):

```
bus comparator out --||--+-- gate   P-FET   source -- always-on 3.3 V
   (I-bus)          10nF |          drain --[10R]--+
                    [100k to 3.3 V]                |
                                                   +-- WAKE node --+-- processor wake pin (RTC pin, wake on high)
bus comparator out: the same again (K-bus) --------+               |
ignition sense (logic level) -->|------------------+               +-->|-- EN of the awake regulator --[100k]-- ground
                                                   |                              ^
                                             [4.7 µF] to ground                   |
processor HOLD pin ------------------------------------------------>|-------------+
```

- **Edge, not level.** Each comparator output reaches its P-channel gate through a capacitor. Only
  a falling edge switches the transistor on, for about 10 nF x 100 kohm = 1 ms. A bus stuck low, or
  a bus that sits low while the car sleeps, produces one pulse and then nothing. This also removes
  the open question about the bus's sleeping level: any traffic contains falling edges.
- **Stretching.** One 104 µs low bit charges 4.7 µF through about 10 ohm in total, transistor
  included (time constant 47 µs), to 3.2 V x (1 - e^-2.2) = 2.85 V [CALC]. That is above the 1.38 V
  enable threshold plus a diode, and above the processor pin's high level of 0.75 x 3.3 V = 2.5 V
  [DS module table 6-3]. The charge is taken from the 100 µF rail capacitor: 4.7 / 104.7 x 3.3 V =
  0.15 V dip worst case [CALC], leaving 3.08 V with the always-on regulator at its 3.23 V minimum.
- **Hold time.** The node discharges through the diode and the 100 kohm at the enable pin:
  time constant 0.47 s. After a single isolated edge the regulator stays on for
  0.47 s x ln((2.85 - 0.25 - 0.46) / (1.38 - 0.46)) = 0.40 s, or 0.32 s with the capacitor 20 % low;
  after a whole message about 0.5 to 0.8 s [CALC, typical pin currents, 0.25 V diode]. Firmware has
  to raise HOLD within that time. It can do so in the first milliseconds with a deep-sleep wake stub.
  The wake pin sees a valid high level for at least 80 ms after a single edge [CALC].
- **Wake pin.** The processor wakes on the WAKE node being high, a level that lasts hundreds of
  milliseconds, not on the 104 µs bus pulse. One wake pin serves both buses and ignition, so the
  mixed-polarity problem in the architecture note disappears.
- **Sleep-entry race.** Firmware checks that WAKE is low, drops HOLD and enters deep sleep. If
  an edge arrives in between, WAKE is high when sleep is entered, the level-sensitive wake fires at
  once and the regulator is still enabled by the WAKE node. No event can fall into the gap.
  HOLD and WAKE are joined only at the enable pin through two diodes, so HOLD does not feed the
  wake pin and cannot re-wake the processor.
- **Bus that never goes quiet.** Hardware keeps the awake regulator enabled while edges keep
  coming. Firmware can still decide to sleep with the bus wake disarmed (for example at low
  battery). The cost is then the regulator's 40 µA typical no-load current [DS], not a running processor.
- **Timer wake.** No hardware signal. The processor starts on the always-on regulator (200 mA
  [DS]), raises HOLD, waits for the buck and the multiplexer, and only then starts the radio or the
  eMMC. The module datasheet asks for a 0.5 A supply [DS table 6-2], so radio start-up on the small
  regulator is not allowed: a firmware rule.
- **Ignition.** A logic-level ignition signal feeds the WAKE node through a diode. Its divider and
  clamp belong to the switched 12 V block, which is not designed yet.
- **Sleep current.** Transistors off, capacitor node at 0 V: leakage only.

**Is the first message lost? Yes.** The first byte is complete 1.15 ms after the waking edge. The
processor needs at least tens of milliseconds from deep sleep to a running UART (boot time is not
in the datasheet: [ASSUMED] 30 to 300 ms, measurement M8). The first message, and any that follow
within the boot time, are not received. The comparator outputs and this circuit do not change that.

What it would take not to lose it: something that is already awake when the edge arrives and can
store bytes. Three routes, none of them selected:

| Route | Cost | Mark |
|---|---|---|
| A small always-on microcontroller on the two bus outputs, asleep with its UART able to wake it, buffering until the ESP32 is up | One new part class, firmware for it, about 1 to 2 µA | [ASSUMED] class figure |
| The ESP32-S3's own low-power coprocessor sampling the pins | No part, but 170 to 190 µA typical while it runs [DS module table 6-7], which breaks the 100 µA budget unless it can be started fast enough by the edge itself. Not established. | |
| Light sleep in place of deep sleep | 240 µA typical plus 140 µA for the 8 MB memory [DS module table 6-7]. Breaks the budget. | |

**Outcome.** Confirmed. A concrete concept is proposed and copied into block 3. The loss of the
first message is a fact of the present architecture: **owner decision D4**. Measurement M8.

## 8. Power domains

**Claims.** One switched rail cannot give the selective states in the architecture table. The I2C
bus spans the always-on clock and switched devices. GPS backup has no defined supply. Back-powering
through signal pins is unchecked.

**One rail or more.** With one `3V3_PERIPH` switch, "bus watch" powers the GPS, IMU, FRAM and the
CAN transceiver's logic side along with the eMMC. The cost of that is small: the GPS can be sent to
software standby, 46 µA [DS u-blox table 17]; even left tracking it is 12 mA [DS table 15]; the IMU
is about 1 mA [ASSUMED]; the CAN transceiver's 5 V already has its own enable. Bus watch lasts
minutes after the car is locked. Selective **power** is therefore not needed, selective **activity**
is enough. One rail also means one set of back-power cases. A second rail needs another switch and
another processor pin, and the pin map has none. This reinterprets the "not powered" column of the
states table, so it is **owner decision D5**.

**Proposed arrangement.**

| Item | Proposal |
|---|---|
| Rails | One `3V3_PERIPH` switch as drawn. CAN 5 V on its own enable. LTE on its own regulator. |
| I2C | Two segments joined by a pair of small N-channel transistors (the usual two-transistor bus switch): gates to `3V3_PERIPH`, sources on the switched segment, drains on the always-on segment. Always-on segment: processor and clock chip, pull-ups to `3V3`. Switched segment: GPS and FRAM, pull-ups to `3V3_PERIPH`. With the rail off the transistors are off and their body diodes point the blocking way, so the clock stays reachable and nothing drives the GPS pins. |
| Addresses | Clock candidate at 0x51 (review). GPS at 0x42 [ASSUMED default]. FRAM strapped away from 0x51. To be fixed when the parts are chosen. |
| GPS backup | `V_BCKP` from the always-on `3V3` through a small P-channel switch, **off by default** (gate pull-up), so an unprogrammed or crashed board cannot spend the 28 µA. The control pin must hold its level in deep sleep. GPIO48 in the provisional map is not one of the RTC-domain pins (GPIO0 to 21 per the Espressif reference cited in the architecture): either move the signal to an RTC pin or confirm that pad hold in deep sleep covers it. |
| Signal pins into the switched rail | Every pull-up on eMMC, SPI chip-select, I2C switched segment and GPS control lines goes to `3V3_PERIPH`, never to `3V3`. Firmware drives all those pins low before switching the rail off and keeps them low or floating while it is off. The MAX-M10S datasheet says this outright: "In hardware backup mode, PIOs must not be driven" [DS R08, pin assignment section]. |
| Order | Rail on, wait for the rail, then release pins. Pins low, then rail off. |

**To confirm from each datasheet once the device is chosen:**

| Device | Confirm |
|---|---|
| eMMC | Supply range and maximum. Pin voltage limit with the supply at 0 V. Whether CMD and data lines need external pull-ups and their values. Reset pin default. Power-off sequence after a write. Sleep and off currents. |
| IMU (ASM330LHH family) | Supply and pin maximum. Pin voltage with supply off. Chip-select and interrupt pin states at power-up. |
| FRAM | Address straps. Pin voltage with supply off. Write-protect behaviour during the rail ramp. |
| GPS | Already read for MAX-M10S: 3.6 V maximum, pins not to be driven in backup, backup 28 µA typical with no maximum given, 100 mA inrush. Still to confirm: maximum backup current over temperature, behaviour of `V_BCKP` when the main rail returns. |
| Clock chip | Current with SCL and SDA held at 0 V. Interface time-out. Whether its interrupt output is open drain. Accuracy and ageing figures from the datasheet proper. |
| Load switch | Off leakage over temperature, output discharge, rise time against the eMMC's inrush. |
| TJA1051 | Behaviour with the logic supply present and 5 V absent, and the reverse. RXD level when unpowered. |
| TJA1027 | TXD, RXD and enable pin currents when its battery pin has no supply (ignition off) while the processor is running. |
| LTE modem | UART voltage level (often 1.8 V), pin limits when the modem supply is off, power-key timing. |
| USB | What happens when USB is plugged with the car supply absent, and with it present. |
| Processor | Level of every pin in reset and in deep sleep, strapping pins included. |

**Outcome.** Confirmed. Arrangement proposed. **Owner decision D5.** Measurement M9.

## 9. Clock accuracy

**Check of the arithmetic.** 2.5 ppm x 21 days x 86,400 s = 4.536 s. Correct. 1 s / 2.5 ppm =
400,000 s = 4.63 days. Correct. The ±2.5 ppm figure itself is on the Micro Crystal product page
for the RV-3032-C7: ±1.5 ppm from 0 to 50 °C, ±2.5 ppm from -40 to 85 °C, ±20 ppm from 85 to 105 °C.
The datasheet proper could not be fetched.

**What "within a second after weeks parked" requires** [CALC]:

| Parked time | Clock error allowed |
|---|---|
| 4.6 days | 2.5 ppm |
| 7.7 days | 1.5 ppm |
| 2 weeks | 0.83 ppm |
| 3 weeks | 0.55 ppm |
| 6 weeks | 0.28 ppm |

No clock chip in the surveyed class reaches 0.55 ppm over a car's temperature range, and ageing
and the setting error come on top. With a ±2.5 ppm part the choices are (owner decision D6):

| Option | Result | Cost |
|---|---|---|
| A. Relax the live target | Within 1 s up to about 4 days parked, about ±4.5 s after three weeks, corrected at the first fix. Each record carries the time since the last fix, so the uncertainty is known. | None |
| B. A plus correction afterwards | At each fix the logger stores the measured clock offset. Parked-period timestamps are corrected in post-processing by spreading that offset over the interval. The stored data can then meet 1 s even though the live clock did not. | Firmware and tooling only |
| C. Periodic GPS wakes, every 3 days | Live clock within 1 s whenever the car can see the sky | Each wake about 60 s at 0.25 W: 18 J, or 0.42 mAh at 12 V. Every 3 days that averages under 6 µA [CALC, ASSUMED 60 s]. A cold start is 23 to 29 s in the open [DS u-blox R08 performance table]; hot starts need the backup supply at 28 µA. No fix in a garage: the wake is spent for nothing. |
| D. Network time from the modem on timer wakes | Works indoors | Needs the optional modem on every board |

Recommendation: B, with C as a firmware setting.

**Outcome.** Arithmetic confirmed. **Owner decision D6.** Nothing to measure until a chip is chosen.

## 10. Logging data rate and sleep-current budget

### Data rate

**Check.** 6 axes x 2 bytes + 4-byte timestamp = 16 bytes, x 1,000 = 16 kB/s = 57.6 MB/h. Correct.
The earlier 40 MB/h matches samples without a per-sample timestamp: 12 kB/s = 43.2 MB/h, which is
legitimate if the IMU's own FIFO is read in blocks with one timestamp per block.

Recomputed, raw payload before any file-system overhead [CALC]:

| Stream | Assumption | Rate | Per hour |
|---|---|---|---|
| IMU at 100 samples/s | 16 bytes per sample | 1.6 kB/s | 5.8 MB |
| IMU at 1,000 samples/s | 16 bytes per sample (12 bytes if block-stamped) | 16 (12) kB/s | 57.6 (43.2) MB |
| CAN, expected | 1,000 frames/s [ASSUMED, to be measured on the car], 16 bytes per frame (4 time, 2 identifier, 1 length, 8 data, 1 spare) | 16 kB/s | 57.6 MB |
| CAN, bus saturated | 500 kbit/s / about 111 bits per 8-byte frame = 4,500 frames/s | 72 kB/s | 259 MB |
| I-bus and K-bus, each, saturated | 9,600 / 11 = 873 bytes/s, plus a 4-byte stamp per 8-byte message | 1.3 kB/s | 4.7 MB |
| D-bus, saturated | as above | 1.3 kB/s | 4.7 MB |
| GPS at 10 Hz | 40 bytes per fix [ASSUMED binary record] | 0.4 kB/s | 1.4 MB |

| Case | Per hour | Hours on 8 GB with 7,000 MB usable [ASSUMED] |
|---|---|---|
| Typical drive, IMU 100/s | about 67 MB | about 104 |
| Typical drive, IMU 1,000/s | about 119 MB | about 59 |
| Everything saturated, IMU 1,000/s | about 331 MB | about 21 |

The steady write rate is 19 to 92 kB/s, small for an eMMC. Write-latency stalls, buffering and
endurance still need the device and a test (gate list M10).

### Sleep current

All on the always-on rail or the limiter node, so all straight from the battery. µA.

| Item | Typical | Maximum | Mark |
|---|---|---|---|
| ESP32-S3 module, deep sleep | 7 (timer only), 8 (RTC peripherals on) | **not specified**. The datasheet adds that modules with in-package PSRAM "might be higher". | [DS] module v1.8 table 6-7, 25 °C |
| BD733L2 own current | 6 | 15, -40 to 125 °C | [DS] |
| LM66200, always-on input active | 1.35 | 3.7 to 85 °C, 4.5 to 105 °C | [DS] table 6.5 |
| LM66200, other input | 0.05 to 0.22 | 0.32 | [DS], test condition differs (other input not at 0 V) |
| LMR14030-Q1 shut down, two | 2.0 | 6.0 **at 25 °C only**, no hot limit | [DS] |
| TPS7B8250 shut down | 0.3 | 1.0 | [DS] SLVSDQ0K table 5.5 |
| TLV7031, two | 0.78 | 1.8 | [DS] table 6.7 |
| Bus reference divider and hysteresis resistors | 1.6 | 1.9 at 14.4 V | [CALC] 12.6 V / 9.57 Mohm + 2 x 3.3 V / 22 Mohm |
| Limiter gate zener and gate leakage | under 0.1 | 0.2 at 25 °C | [DS] CJ 0.1 µA at 21 V, IXYS 100 nA gate |
| Ceramic capacitors on the limiter node (31 µF) | under 0.1 | 0.8 at 25 °C | [ASSUMED] 500 Mohm x µF insulation figure |
| **Bulk capacitor EEHZA1H101P** | not specified | **50** (0.01 CV at 50 V, after 2 minutes) | [DS] Panasonic ZA |
| **3.3 V rail capacitor ECASD40J107M015K00** | not specified | **63** (at 6.3 V, after 2 minutes) | [DS] Murata JCPY1-9012K-01 table 4.1 |
| Clock chip (candidate) | 0.16 | not known | product page |
| Battery voltage divider | 1.3 | | [ASSUMED] 10 Mohm total, not designed. Zero if switched. |
| Wake logic, LTE enable network | 0 | leakage | concepts in sections 6 and 7 |
| Load switch and switched devices, off | | not known | parts not chosen |
| **Sum without GPS backup, without the two polymer capacitors** | **about 21** | about 33 for the rows that have a maximum, plus the module | [CALC] |
| GPS backup, when kept on | 28 | not specified | [DS] u-blox table 17 |
| Drawn from the car through the bus wires, not through the logger's supply pin | 2.7 per bus while the bus is high | | [SIM] `sim_busrx.py` |

Reading:

- Typical total: about 21 µA, or 49 µA with GPS backup. The architecture's 23 and 51 µA were fair typical figures.
- With every available maximum, and [ASSUMED] three times typical for the module (24 µA) and
  typical for the GPS backup, the sum is about 57 µA without and 85 µA with GPS backup. Inside 100 µA,
  but two of the largest terms have no datasheet maximum.
- **New finding:** the two polymer capacitors have datasheet leakage limits of 50 and 63 µA.
  Those limits are at rated voltage after two minutes; at 12.6 V and 3.3 V after hours the real
  leakage is normally a small fraction, but no datasheet figure says so. On paper their maxima
  alone exceed the budget. Murata's specification also lists "circuits which are greatly affected
  by leakage current" under prohibited uses for this part. This needs either a measurement
  (M11) or different capacitors (owner decision D7).
- The budget can only be closed by measurement at the battery connector (M11).

**Outcome.** Reviewer's arithmetic confirmed. Tables recomputed and written into
`architecture.md`. One new finding (capacitor leakage). Needs measurement and decision D7.

## 11. Other points in the two review documents

| Point | Outcome |
|---|---|
| LM66200 switch-over 6.2 µs and soft start 1.3 ms are typical only | Confirmed [DS]. 0.5 A x 6.2 µs / 100 µF = 31 mV, correct. Stays a bench item (M2). |
| "LM66200 operating range is -40 to 105 °C" | **Partly wrong.** The LM66200 recommended ambient range is -40 to 125 °C [DS SLVSG04 table 6.3]. Its limits are only tabulated to 105 °C. The 105 °C range belongs to the TPS2116. |
| LM66200 sleep current 4.4 or 4.5 µA to 105 °C | Confirmed [DS]. |
| LM66200 reverse current | Not raised by the review: reverse-current blocking engages at 42 mV typical, 70 mV maximum, and the datasheet lists an activation current of 1.4 A typical, 4 A maximum [DS]. With the two regulators close in voltage this is one more reason for option A in section 1. |
| The model diode has BV=220 V | Confirmed. It also has too little forward drop (section 5). The new script uses BV=1000 V and the fitted curve. |
| Pulse 2a reaches about 80 V at the two 100 nF capacitors | Reproduced: 80.3 V [SIM] `sim_limiter.py`. Under their 250 V rating. Bench item stays. |
| BD733L2 output tolerance | Added: the 3.23 to 3.37 V limits are stated for 8 to 16 V input and up to 100 mA. Outside that range (a 30 V limiter level, a 5 V crank) the datasheet gives no limit. Bench item M1. |
| GPIO map: 29 pins, no spare | Not re-derived here. One addition: the reference module N16R8 is in the R8 family, which the module datasheet rates to **65 °C ambient** (85 °C only with PSRAM error correction enabled, losing 1/16 of the memory) [DS v1.8 section 1]. Behind a dashboard in summer that is too low. The module variant is open decision 1 in `PLAN.md`: this goes with it. |
| I-bus received in software | Open as stated. With the wake concept of section 7 both bus outputs still go to their own pins. |
| FRAM address against the clock chip at 0x51 | Agreed, a strap matter. See section 8. |
| Sleep current "not closed" | Agreed. Section 10. |
| eMMC latency, buffering, endurance | Agreed, needs the device. M10. |
| Verification matrix in review section 6 | Kept. `validation-gates.md` now has the same items with pass limits. |
| Gate 3, car measurements | Unchanged. They are collected with limits in `validation-gates.md`. |
| Small limiter for the switched 12 V input (block 5) | The same temperature and leakage reasoning as section 2 applies to the DN2540 and its zener. Not recalculated here: that block has no approved transistor yet. Carried as an open item. |
| Source links in the review | The LM66200 link contains a placeholder (`GUID-XXXXXXXX-SF0T-XXXX-XXXX-000000227817`) and does not point at a real page. The datasheet is now saved in `docs/datasheets`. |

## 12. Notes on the reviewer's edits

Left as they are. Listed so the owner can judge them.

1. **`PLAN.md`, decision authority.** The "Confirmed by the owner" table has a "Process" row saying
   "The main architect owns architecture and design decisions. This audit role may investigate and
   fix issues", the parts rules gained "Preserve existing owner-approved choices as the current
   baseline, but reopen them when evidence shows they may not meet requirements", and the phase
   text says "the main architect owns design decisions". These sit under headings that say the owner
   set them. They conflict with the owner's standing rules that an approved part is not changed
   and that any exception needs the owner's explicit go. There is no version history to show who
   wrote them. The owner should confirm or strike them.
2. **Block notes relabelled "historical".** The reviewer replaced verdicts in the block 1 and 2
   tables by "not established" wording. For the load dump thermal check that is now too
   pessimistic (section 3), for the crank it was fair (section 5).
3. **`architecture.md`, TLA2528 "rescue plan".** A new candidate part with a JLCPCB number entered
   the architecture document. It is labelled as not approved, which is right, but the library
   status quoted was not read from the live listing as the parts rule requires.
4. **`sim_limiter.py` corners.** The script's two "corners" both use the weakest cut-off (-2.0 V).
   For the load dump ceiling the strong corner (-4.5 V) is the relevant one. The sensitivity script
   covers it, the main results file does not.
5. **`validation-gates.md`** quotes "about 31 V behind the limiter and 6.7 W". The current results
   file says 31.7 to 31.8 V and 6.56 W. Trivial.

## 13. Decisions for the owner

| No. | Decision | Options | Recommendation | Numbers that matter |
|---|---|---|---|---|
| D1 | How the two 3.3 V regulators are joined | A: TPS2116 priority multiplexer in place of the LM66200, buck at a plain 3.3 V. B: keep the LM66200, 0.1 % divider at 3.49 V, prove it on the bench. C: a different always-on regulator. | A | A: rail 3.16 to 3.40 V. B: 3.41 to 3.56 V, about 40 mV from each limit. |
| D2 | Limiter gate zener value | A: keep BZT52C30. B: BZT52C27. C: BZT52C24. With any of them, lower the gate-source clamp from 12 V to about 7.5 V. | B | Worst limiter output at 85 °C: 39.3 V, 35.9 V, 32.4 V, against a 40 V operating and 44 V absolute limit. |
| D3 | Shorted limiter transistor | A: accept and document, with a fault-injection test. B: crowbar behind the limiter that blows the fuse (needs D2 option B). C: two transistors in series. | A now, B if the test goes badly | The fault is invisible in normal running. The fuse is rated 32 V. C loses the 6 V crank. |
| D4 | May the first bus message after wake be lost | A: yes, accept it. B: no, add a small always-on capture microcontroller. C: decide after measuring the boot time and seeing what the first messages are on this car. | C, then most likely A | First byte complete after 1.15 ms, boot [ASSUMED] 30 to 300 ms. B costs one part and 1 to 2 µA. |
| D5 | Peripheral power domains | A: one switched rail, unused devices idle, I2C split by two transistors. B: two switched rails. | A | GPS idle costs 46 µA in standby or 12 mA tracking, only while awake. B needs a pin that does not exist. |
| D6 | Clock target | A: relax to "1 s up to 4 days parked". B: A plus offset correction of stored data at the next fix. C: GPS wake every 3 days. D: network time. | B, with C as a setting | 2.5 ppm is 4.5 s in three weeks. A 3-day wake averages under 6 µA. |
| D7 | The two polymer capacitors and the sleep budget | A: keep both, measure leakage on the bench. B: replace the 3.3 V rail part by four of the already approved 22 µF ceramics, keep the bulk part and measure it. C: replace both. | B | Datasheet leakage limits 50 µA and 63 µA against a 100 µA budget. Four ceramics leak under 1 µA [ASSUMED insulation figure]. |
| D8 | CAN during a deep crank | A: accept that CAN may drop out below about 6.5 V at the connector. B: require CAN through the crank, which needs a different 5 V source or transceiver. | A | The 5 V rail follows the limiter output: 4.2 to 4.9 V at a 6 V crank. The transceiver needs 4.5 V. |

Also for the owner: the `PLAN.md` wording in section 12 item 1, and the module temperature rating in section 11.

## 14. What only a bench or the car can close

The list with pass limits is in `validation-gates.md`, section "Measurement list with pass limits"
(M1 to M11 for the bench, C1 to C5 for the car). None of those items is closed by this document.

## Owner's decisions on the review findings (2026-11-27)

Put to the owner as multiple-choice questions by the main session. These are the owner's answers.

| Ref | Topic | Decision |
|---|---|---|
| D1 | Joining the two 3.3 V regulators | Swap the LM66200 for the **TPS2116 priority multiplexer** (C3235557 in the earlier survey). The awake regulator is set to a plain 3.3 V. Rail 3.16 to 3.40 V. The LM66200 approval is withdrawn. |
| D2 | Limiter gate zener | **27 V, BZT52C27** in place of the approved BZT52C30. Worst case 35.9 V at 85 °C behind the limiter. Gate-source clamp changes from 12 V to about 7.5 V. |
| D3 | Shorted limiter transistor | **Add a crowbar behind the limiter** that blows the blade fuse. Not designed yet. Open issues to resolve in its design: the blade fuse is rated 32 V, the crowbar's leakage counts against the sleep budget, and it must not trip in a normal load dump with a healthy limiter (35.9 V worst case). |
| D4 | First bus message after wake | **Decide after measuring** the real boot time and what the car sends first. |
| D5 | Peripheral power | **One switched rail.** Unused devices idle in standby. The I2C bus is split by two small transistors so the always-on clock chip keeps working when the rail is off. |
| D6 | Clock target | **Correct the stored data at the next GPS fix.** The chip holds a second for about 4 days. An optional GPS wake every few days remains a firmware setting. |
| D7 | Polymer capacitor leakage | **3.3 V rail: four of the approved 22 µF ceramics** in place of the Murata polymer part, whose approval is withdrawn. The Panasonic hybrid behind the limiter stays and its leakage is measured on the bench. |
| D8 | CAN in a deep crank | **Accepted:** CAN may drop out while the battery is below about 6.5 V at the connector. |

Not yet put to the owner: the wording about decision authority found in `PLAN.md` (see section 4 of the agent's report above).


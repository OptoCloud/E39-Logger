# Block 7: crowbar behind the limiter (design study)

Status: paper study and screening simulation, 2026-11-28. Nothing here is approved, no part is
chosen, and no approved part is changed. Parts named are **candidates** for the owner. The study
answers owner decision D3 in `../review-response.md` ("add a crowbar behind the limiter that blows
the blade fuse").

How figures are marked (same scheme as `../review-response.md`):

- **[DS]** datasheet table, document named.
- **[GRAPH]** read from a datasheet graph.
- **[LIST]** read from the live JLCPCB listing on 2026-11-27 or 28. A listing is not a datasheet.
- **[SIM]** `sim/sim_crowbar.py`, results in `sim/crowbar_results.md`. Behavioural models, screening quality.
- **[CALC]** calculated here, arithmetic shown.
- **[ASSUMED]** assumption, to be replaced by a datasheet figure or a measurement.

Datasheets fetched for this study and saved in `docs/datasheets`: Littelfuse MINI 32V (297 series,
revised 09/27/2024), Littelfuse MINI 58V (997 series), WeEn BT151S-650R (Rev.02, 25 March 2025),
Vishay SM8S (88387, 06-Feb-2026). Read but not saved: TI TPS3760 (SBVS420A), TI ATL431 (SLVSCV5E),
TI TL431, Littelfuse Low Profile MINI 58V (0891). Not obtained: ST TS820 and X02 thyristors,
Littelfuse SIDACtor, any 5.0SMDJ datasheet (listing figures used for those).

## 1. What the crowbar is for

| Situation | Without a crowbar | With a crowbar |
|---|---|---|
| Limiter transistor shorted drain to source, then an unsuppressed load dump (up to 101 V, 0.5 to 4 ohm, 400 ms) | V_LIM follows the dump. LMR14030-Q1 (44 V absolute), TPS7B82-Q1 (45 V), BD733L2 (50 V) and the 50 V capacitors are overstressed [DS, `../review-response.md` section 2]. A failed buck switch can put the input on the 3.3 V rail. The dead silicon then shorts the supply anyway and the fuse sees the same fault, uncontrolled. | V_LIM is pulled to about 1 to 2 V before it reaches 44 V. The fuse opens. Everything behind the limiter survives. |

The crowbar does not make the fault harmless: the board still needs a new transistor and a new
fuse. It converts "logger destroyed, possibly with heat" into "fuse blown, electronics intact".

## 2. Threshold window

Healthy limiter output, 27 V gate zener (BZT52C27, owner decision D2), hibernation load, from
`sim/limiter_corners_results.md` part A plus the hand-added low-current term of
`../review-response.md` section 2:

| Temperature | Highest healthy V_LIM | Mark | Ceiling if transistor leakage ever exceeds the load (gate zener + 8.6 V) | Mark |
|---|---|---|---|---|
| -40 °C | 28.9 - 65 x 0.0253 + 4.5 x 0.89 + 0.26 = 31.5 V | [CALC] from [DS] and [GRAPH] figures of the review response | 27.3 + 8.6 = 35.9 V | [CALC] |
| 25 °C | 33.4 + 0.26 = 33.7 V | [SIM]+[CALC] | 28.9 + 8.6 = 37.5 V | [CALC] |
| 85 °C | 35.9 V | review response | 30.4 + 8.6 = 39.0 V | review response |
| 105 °C | 36.7 V | review response | 30.9 + 8.6 = 39.5 V | [CALC] |

Upper limit: 44 V, the absolute maximum of VIN and EN of the LMR14030-Q1 [DS, SLVSD04 table 5.1].

Two windows follow:

| Window | From | To | Width | Total tolerance allowed |
|---|---|---|---|---|
| W1: above the normal healthy limiter | 36.7 V (105 °C) | 44 V | 7.3 V | (44 - 36.7) / (44 + 36.7) = plus or minus 9.0 % [CALC] |
| W2: also above the leakage ceiling | 39.5 V (105 °C) | 44 V | 4.5 V | plus or minus 5.4 % [CALC] |

W2 is the paper gap described in the review response (leakage 50 µA maximum at 125 °C and 500 V
[DS] against a hibernation load of about 20 µA). It is unlikely in practice, but a trigger that
fires inside it would blow the fuse of a healthy board, and section 6 shows that a false firing
also costs the limiter transistor.

"Total tolerance" has to hold the trigger's initial tolerance, its temperature drift, the gate
voltage spread of the thyristor (0.25 V minimum at 125 °C to 1.5 V maximum at 25 °C [DS BT151S])
and the voltage the trigger needs on top to deliver the gate current.

**Does a practical trigger fit?**

Independent zener from V_LIM to the thyristor gate, gate resistor 220 ohm, BT151S class thyristor
(gate current 15 mA maximum [DS]). Firing level = zener voltage at the current it must deliver +
gate voltage. The zener must deliver 0.25 V / 220 ohm = 1.1 mA at least and 1.5 V / 220 ohm +
15 mA = 21.8 mA at most [CALC]. Zener impedance 90 ohm at 2 mA [DS, CJ Rev. 2.1, 36 V row] is
taken for the whole rise above 2 mA, which overstates it: (21.8 - 2) mA x 90 ohm = 1.8 V [CALC].
Temperature coefficient of a 36 V zener: 30.4 to 37.4 mV/K [DS, CJ].

| Trigger zener | Lowest firing level at 105 °C | Margin over 36.7 V | Highest firing level at 105 °C | Margin under 44 V | Fits W1 | Fits W2 |
|---|---|---|---|---|---|---|
| 36 V, 5 % (CJ BZT52C36, 34.0 to 38.0 V [DS]) | 34.0 + 80 x 0.0304 - 0.08 + 0.25 = 36.6 V | -0.1 V | 38.0 + 80 x 0.0374 + 1.8 + 1.5 = 44.3 V | -0.3 V | **No** | No |
| 39 V, 5 % (CJ BZT52C39, 37.0 to 41.0 V [DS], 33.4 to 41.2 mV/K) | 37.0 + 2.67 - 0.08 + 0.25 = 39.8 V | 3.1 V | 41.0 + 3.30 + 1.8 + 1.5 = 47.6 V | -3.6 V | **No** | No |
| 36 V, 2 % (BZT52B36 class, 35.28 to 36.72 V [LIST]; coefficient taken from the CJ 36 V row, the B-grade maker's own datasheet was not read) | 35.28 + 2.43 - 0.08 + 0.25 = 37.9 V | 1.2 V | 36.72 + 2.99 + 1.8 + 1.5 = 43.0 V | 1.0 V | Yes, about 1 V each side | No (37.9 V is under 39.5 V) |
| 36 V, 2 %, with a sensitive-gate thyristor (200 µA class) so the zener stays near 2 mA | 37.9 V | 1.2 V | 36.72 + 2.99 + 0.8 = 40.5 V [ASSUMED 0.8 V gate] | 3.5 V | Yes | No |

All [CALC]. At 25 °C and -40 °C the same 2 % part keeps 1.5 to 1.8 V over the healthy level,
because both zeners drift the same way.

Reference-class trigger (TPS3760 class supervisor: threshold 0.792 to 0.808 V, plus or minus 1 %
over -40 to 125 °C [DS SBVS420A], with a 1 % divider): about plus or minus 2.5 % in total [CALC,
1 % + 2 x about 0.7 % divider ratio error]. Set to 41.7 V it spans 40.7 to 42.7 V: **fits W1 and
W2.**

A third kind of trigger has no window at all: firing on **current in the limiter's own zener
string** (section 4, topology B). It compares V_LIM with the gate zener it shares with the
limiter, so the gate zener's tolerance and drift cancel.

**Answer:** the window is 36.7 to 44 V (plus or minus 9 % for everything). A 5 % zener does not fit.
A 2 % zener fits with about 1 V at each end. Staying clear of the leakage ceiling as well
(39.5 to 44 V) needs about plus or minus 2.5 %, a reference-class trigger, or the string trigger.

## 3. Candidate topologies

Leakage target: well under 1 µA against the 100 µA hibernation budget. V_LIM in hibernation is the
battery voltage less about 0.5 V.

| | A. TVS or zener clamp | B. Thyristor, fired by the limiter's zener string | C. Thyristor, fired by its own 2 % zener | D. Thyristor or MOSFET, fired by a supervisor or TL431 class reference | E. Protection thyristor (SIDACtor class) |
|---|---|---|---|---|---|
| How the level is set | Breakdown voltage of the diode | Gate zener + gate-source clamp, the two parts that already set the limiter. Fires when more than 1.1 to 22 mA flows in that string [CALC] | Zener voltage + gate voltage | Divider and reference | Breakover voltage of the device |
| Tolerance | SM8S36A: breakdown 40.0 to 44.2 V at 5 mA, clamps at 58.1 V at 114 A [DS Vishay 88387]. 5.0SMDJ36A: 36 V stand-off, 40 V breakdown, 58.1 V at 86.1 A [LIST] | Fires between healthy level + 1.2 V and 42.6 V at 105 °C (section 4) [CALC]. No window to meet | 37.9 to 43.0 V at 105 °C [CALC] | 40.7 to 42.7 V [CALC] | P0300SC: stays off to 25 V, breaks over by 40 V [LIST]. Anywhere in between is allowed |
| Fits W1 / W2 | **No.** Starts at 40 V but is at 58 V when it carries fault current, above the 44 V limit. Does not fit at any size | Yes / yes | Yes / no | Yes / yes | **No.** May fire from 25 V, below the healthy 36.7 V |
| Leakage at 13.5 V and 16 V, 25 °C | SM8S36A 10 µA maximum at 36 V [DS]. Nothing stated at 13.5 or 16 V | Trigger: none, it adds no path from V_LIM to ground. Thyristor off-state: see below | Zener 0.1 µA maximum at 25.2 to 27 V [DS CJ, LIST]. Lower at 16 V, not stated. Plus thyristor | TPS3760: 1 µA typical, 2.6 µA maximum supply, 0.1 µA sense input, plus the divider [DS]. ATL431: 0.2 µA maximum off-state at 36 V, 0.15 µA reference input, plus the divider [DS], but its cathode limit is 36 V, under the healthy 36.7 V | Not found in the listing. Datasheet not obtained |
| Leakage hot | 150 µA maximum at 36 V and 175 °C [DS] | Thyristor only | Zener: not in the CJ datasheet. Thyristor | Supply current maximum already covers 125 °C [DS] | Not confirmed |
| False-trigger risks | None (it cannot latch), but it conducts in every healthy load dump above 40 V if the limiter runs high | Gate needs more than 1.1 mA. Healthy load dump puts 74 µA in the string [CALC (101 - 27) V / 1 Mohm]: 13 mV at the gate [SIM]. dV/dt see below | Zener knee current near the healthy maximum. dV/dt see below | Comparator noise, needs a filter capacitor. Latch needed with a MOSFET | Fires on dV/dt and on any excursion above its breakover |
| Current it must carry | The whole dump for 400 ms: 11 to 86 A at the peak, falling [CALC (101 - 58) / 4 and / 0.5], hundreds of joules at 0.5 ohm [CALC 58 V x 86 A x about 0.1 s]. Its own rating is 114 A for a 10/1000 µs pulse [DS], a thousand times shorter | Fault current until the fuse opens: 23 to 115 A for 2 to 55 ms [SIM] | Same | Same | Same. P0300SC surge rating 100 A [LIST], waveform not stated |

Thyristor off-state leakage: the BT151S-650R datasheet gives 0.1 mA typical, 0.5 mA maximum at
650 V and 125 °C [DS]. **No thyristor datasheet read gives a figure at 16 V or at 25 °C.** At
13.5 V and room temperature the real figure is expected to be nanoamps [ASSUMED], but it is the
one leakage term of the thyristor options that can only be closed by measurement (new item M13
in section 10).

TRIAC: no advantage over an SCR here (one polarity only) and gate sensitivity differs by
quadrant. Not looked up. MOSFET crowbar: does not latch by itself, so once V_LIM collapses its
drive disappears. It needs a latch powered from somewhere else. Not pursued.

dV/dt firing: BT151S-650R withstands 200 V/µs minimum with 100 ohm gate to cathode, 50 V/µs minimum
with the gate open, at 125 °C [DS]. The thyristor sits across 130 µF. The fastest V_LIM can move is
current / capacitance: the simulated hot plug to 27 V draws 7.2 A [SIM], which is 7.2 A / 130 µF =
0.055 V/µs [CALC], 3,600 times under the rating. With a shorted transistor at 115 A it is 0.9 V/µs
[CALC]. dV/dt firing is not a concern at this node.

## 4. Recommended topology in detail (B, with the companion measure)

```
VIN ---+--------------[ limiter transistor D ... S ]----+---- V_LIM ---+--- regulators
       |                        G                       |              |
      1 Mohm                    |                       |             SCR anode
       +------------------------+--|<|--(7.5 V clamp)---+              |
       |                        |   anode on G, cathode on S          SCR cathode --- GND
     27 V gate zener (x2 in parallel, cathodes on G)                   |
       |  anodes                                                       |
       +---------------------------------------------------------------+ SCR gate
                                                 220 ohm and 100 nF from gate to GND
```

- The gate zener's anode no longer goes straight to ground. It goes to the thyristor gate, which
  has 220 ohm and 100 nF to ground. In normal life the zener carries leakage only, and at most
  74 µA in a load dump: 16 mV across 220 ohm [CALC], 13 mV [SIM]. The limiter level moves by that
  much.
- If the transistor is shorted, V_LIM rises with the dump while the gate is held at 27 V. When
  V_LIM is about 7.5 V above the gate, the gate-source clamp conducts, current flows from V_LIM
  through the clamp and the gate zener into the thyristor gate, and the thyristor fires.
- **This path exists in the present design already.** With a shorted transistor the two small
  zeners form a 35 V clamp straight across the dump with nothing to limit the current. They
  would be destroyed first, before the regulators. The crowbar uses that current as its trigger
  instead.

Firing level [CALC]:

| | Calculation | Value |
|---|---|---|
| Lowest: above the gate by | clamp minimum 7.0 V [DS] - 0.3 V for 1 mA instead of 5 mA [ASSUMED from 80 ohm knee impedance] + 0.25 V gate | 6.95 V |
| Healthy limiter needs at most | worst cut-off 4.5 x 1.19 + 0.4 [review response] | 5.75 V |
| Margin | 6.95 - 5.75 | 1.2 V, whatever the gate zener tolerance |
| Highest at 105 °C | 30.9 (gate zener) + 7.9 + 80 x 0.0053 (clamp) + 19.8 mA x 80 ohm + 16.8 mA x 15 ohm + 1.5 V gate | 42.6 V |
| Highest at 25 °C | 28.9 + 7.9 + 1.6 + 0.25 + 1.5 | 40.2 V |
| Simulated, 25 °C maximum zeners, dull thyristor corner | | 38.4 to 38.6 V [SIM, zener series resistance 30 ohm in the model] |

The 1.2 V lower margin is current-based too: in the leakage-ceiling case (W2) the string carries
at most 50 µA [DS leakage], 20 times under the 1.1 mA the gate needs. So W2 cannot fire it.

What this trigger covers, and what it does not:

| Fault | Result | Mark |
|---|---|---|
| Transistor shorted drain to source, load dump | Fires at 38.4 to 38.6 V. Fuse opens | [SIM] |
| Transistor shorted drain, gate and source together | Gate zener sees V_LIM directly. Fires at 30.5 V | [SIM] |
| Gate zener shorted | Transistor pinches off, V_LIM about 2 to 5 V, logger off. Crowbar idle (at most 101 µA through 220 ohm = 22 mV [CALC]) | reasoning |
| **Gate zener open** | **Not covered.** No current can flow in the string. V_LIM follows the dump: 99.7 V | [SIM] |
| Gate zener open, with a second gate zener in parallel | Limiter keeps working on the second zener: 38.1 V with a 32.9 V stand-in [SIM]. With two equal 27 V parts the level does not change at all | [SIM], reasoning |

Hence the **companion measure: two gate zeners in parallel.** Cost: one more BZT52C27 and at most
0.1 µA more leakage at 18.9 V [DS, LIST]. This is a change to the limiter and needs the owner's go.

Why not an independent zener for the gate-zener-open case instead (topology C, or B and C on one
thyristor)? It does fire (41.6 V [SIM]), but the transistor is then healthy and fully on with
about 95 V across it: 5.9 A [SIM], about 560 W [CALC], against a 165 W, 10 ms safe-area line
[GRAPH, review response]. The transistor is destroyed and the fuse opens only after it has
shorted. The regulators are saved, the transistor is not. The second gate zener avoids the event
altogether.

## 5. Fuse coordination

Fuse data [DS]:

| | 2 A | 3 A | 5 A | Document |
|---|---|---|---|---|
| Cold resistance | 55.6 mohm | 33.75 mohm | 17.75 mohm | MINI 32V rev. 09/27/2024, MINI 58V |
| Typical I2t, 32 V datasheet 2024 ("average value from breaking capacity tests, melting time before arcing") | 9 A2s | 20 A2s | 37 A2s | MINI 32V rev. 09/27/2024 |
| I2t, older 32 V sheet and the 58 V sheet | 2.8 A2s | 9.4 A2s | 25 A2s | MINI 32V (RS copy), MINI 58V |
| Opening time at 135 / 200 / 350 / 600 % of rating | 0.75 to 600 s / 0.15 to 5 s / 0.08 to 0.5 s / 0.03 to 0.1 s | same | same | MINI 32V rev. 09/27/2024 (the older sheet says 0.25 s at 350 %) |
| Allowed load at 80 °C | 1.4 A | 2.0 A | 3.4 A | same, typical derating |

The simulation uses the larger (2024) I2t figures, which is the slower case.

Shorted transistor, 101 V dump rising in 10 ms, string trigger [SIM]:

| Source | Fuse | Peak current in fuse and diode | Firing to melt | I2t let through to melt | Car voltage (open circuit) when the fuse melts |
|---|---|---|---|---|---|
| 0.5 ohm | 2 A | 77 A | 2.2 ms | 9 A2s | 59 V |
| 0.5 ohm | 3 A | 96 A | 3.5 ms | 20 A2s | 71 V |
| 0.5 ohm | 5 A | 115 A | 5.0 ms | 37 A2s | 84 V |
| 4 ohm | 2 A | 23 A | 21 ms | 9 A2s | 89 V |
| 4 ohm | 3 A | 23 A | 54 ms | 20 A2s | 68 V |
| 4 ohm | 5 A | 24 A | not melted within 270 ms (36.6 of 37 A2s) | | the dump is over |

Hand check, 0.5 ohm, 3 A: at firing the car is at about 40 V, so I = (40 - 1 - 1.5) / (0.5 + 0.1
+ 0.034) = 59 A, rising 8.75 V/ms / 0.63 ohm = 14 A/ms. I2t reaches 20 A2s after about 3.6 ms at
about 100 A [CALC]. Agrees with the simulation.

The 4 ohm, 5 A case: the fuse outlasts the dump. The thyristor stays latched on the battery
through the shorted transistor, about (13.5 - 0.9 - 1.4) / 0.25 ohm = 45 A [CALC, 0.25 ohm total
ASSUMED], and the fuse then opens at 13.5 V, inside its rating, in under 0.1 s [DS 600 % row].

Stress on the other parts:

| Part | Rating | Stress | Verdict |
|---|---|---|---|
| S3MB-13-F series diode | 100 A, 8.3 ms half sine, single [DS DS16005]. As I2t: 100^2 x 0.0083 / 2 = 41.5 A2s [CALC] | 2 A fuse: 77 A, 9 A2s. 3 A: 96 A, 20 A2s. 5 A: 115 A, 37 A2s [SIM]. Arcing time adds to these | 2 A: inside. 3 A: inside on I2t by a factor 2, peak at the limit. 5 A: peak above 100 A and no I2t margin. For pulses shorter than 8.3 ms the datasheet gives nothing; I2t capability normally falls with shorter pulses [ASSUMED], so the 3 A case is not proven either |
| BT151S-650R (candidate) | 120 A for 10 ms, I2t 72 A2s, on-state 1.75 V maximum at 23 A [DS] | Same current as the diode | Inside for all three fuses |
| The same thyristor, capacitor discharge | Rate of current rise 30 A/µs maximum [DS] | 130 µF at 38 V discharges into it: 1,400 A peak in the model, which has no inductance and no thyristor spreading [SIM]. Energy 0.5 x 130 µF x 38^2 = 0.09 J [CALC] | **Outside the dI/dt rating on paper.** The energy is tiny, and a thyristor that fails from this fails short, which still opens the fuse [ASSUMED]. A series element (about 0.1 ohm pulse resistor, or 1.5 µH) would bring it inside the rating at the cost of 10 V more on V_LIM during the fault. To be settled on the bench (M5) |
| PCB tracks in the fault path (connector, fuse, diode, transistor, thyristor, ground return) | Copper heating, no heat flow: rise = I2t x 1.72e-8 / (area^2 x 3.45e6) | 1 mm wide, 35 µm: 4.1 K per A2s, 150 K at 37 A2s. 2 mm wide: 38 K [CALC] | 2 mm or wider, 35 µm, including the ground return |
| Gate zener and clamp (SOD-123) | 500 mW continuous [DS] | Up to about 22 mA for the few microseconds until the thyristor is on | Negligible |

After the fuse opens: V_LIM is at zero, the thyristor drops out, the logger is off, including the
always-on rail and the clock. Nothing recovers by itself. The car sees a load of 23 to 115 A for 2
to 55 ms and then nothing. The inline fuse at the tap carries the same current: it should be at
least twice the board fuse in I2t so the board fuse opens first [ASSUMED rule of thumb, to be
checked when the inline fuse is chosen].

### The fuse is rated 32 V and the event is up to 101 V

What the datasheets say [DS]:

- MINI 297: voltage rating 32 V DC, interrupting rating 1000 A at 32 V DC.
- MINI 58V (997 series): 58 V DC, 1000 A at 58 V DC, 2 to 30 A, "same time-current characteristic
  as the 32 V MINI fuse", "fits into standard MINI fuse sockets", with a rejection feature that
  keeps lower-voltage fuses out of 58 V sockets.
- Holder 01530007Z: maximum voltage rating 32 V.

What that means here:

- **The crowbar does not relieve the fuse.** It pulls the load side to about 2 V, so the whole
  source voltage stands across the fuse the moment it opens: 59 to 89 V in the table above [SIM],
  rising toward 101 V. The idea that the crowbar "collapses the voltage across the fuse" is the
  wrong way round. It collapses the voltage across the logger.
- Every simulated case is above 32 V, and every one is above 58 V as well (the lowest is 59 V).
  **No MINI fuse is rated to interrupt this event.**
- Outside its rating a fuse may keep arcing after the element has melted. The arc voltage of a
  MINI fuse at 60 to 100 V is not published. Bracketing it at 30 V and 60 V [ASSUMED], a 3 A fuse
  would arc for 63 to 160 ms and take 96 to 189 J at 0.5 ohm, or 8 to 99 ms and 1 to 12 J at 4 ohm
  [SIM]. The fuse weighs 0.57 g and its housing is PA66, UL 94 V-2 [DS]. A hundred joules or more
  in that body means a ruptured or burnt fuse and soot on the board, possibly a brief flame.
- It is self-limiting: the arc cannot outlast the dump (400 ms at most), because 13.5 V cannot
  sustain it [ASSUMED]. V_LIM stays near 2 V throughout, so the electronics stay protected even
  while the fuse arcs [SIM].
- The same fuse faces the same voltage without a crowbar, once the overstressed regulators short.
  The crowbar does not create this problem. It makes it happen every time instead of sometimes.

Alternatives:

| Alternative | Effect | Status |
|---|---|---|
| Littelfuse MINI 58V, 0997 series, in the approved holder | Raises the fuse's own rating from 32 to 58 V. Still under the 59 to 89 V it would see. The holder stays a 32 V part [DS] | 0997002.WXN (2 A) is in stock at JLCPCB: C3661386, Extended, 2,058, 0.60 EUR [LIST]. Other ratings not searched |
| A blade fuse rated 80 V | Littelfuse lists 80 V blade fuses only in ATO size (FKS) and MAXI size (FK3), 1000 A at 80 V DC, per search results. **Not confirmed from a datasheet. No 80 V or higher MINI fuse was found.** Needs a different holder than the approved one, and 80 V is still under 101 V | Would be a question to the owner |
| A soldered fuse rated 125 V DC or more in series | The only way to have a rated interruption. It must be the one that opens, so it is not hand-replaceable: against the owner's blade-fuse rule | Question to the owner under that rule ("only where no suitable blade fuse exists") |
| Rely on the inline fuse in the car as well | Two gaps in series roughly double the arc voltage [ASSUMED]. Helps, proves nothing: that fuse is a 32 V part too | Free |
| Smallest fuse the load allows | Opens earliest, at the lowest car voltage (59 V instead of 84 V at 0.5 ohm), with the least energy | 2 A carries 1.4 A at 80 °C, 3 A carries 2.0 A [DS]. Logger alone needs about 0.5 A at 6 V [CALC 3 W / 6 V]; with the modem at 9 W and 8 V about 1.1 A [CALC] |
| Let the fuse survive the dump and open afterwards on the battery | Would be a rated interruption at 13.5 V | Rejected: diode and thyristor would carry the whole dump, about 130 A decaying, I2t near 870 A2s [CALC 132^2 x 0.05], twenty times their ratings |

**Plain statement:** with or without the crowbar, opening the board fuse during a 101 V load dump
is outside the rating of the fuse and of the holder, and the MINI 58V fuse narrows the gap but
does not close it. The crowbar keeps the electronics safe regardless. Whether the fuse opens
cleanly can only be shown by the fault-injection test (M5), done on a sacrificial board with the
real fuse.

## 6. Can the crowbar latch or hold the supply down in normal operation?

Yes, if it ever fires with a healthy limiter, and that is the main risk of adding it.

- Holding current of the BT151S-650R: 7 mA typical, 20 mA maximum; latching current 40 mA maximum
  [DS]. The logger's own current is irrelevant: the thyristor shorts V_LIM, the transistor's gate
  stays at the battery voltage, and the transistor feeds the short with everything it can pass.
- Simulated at 13.5 V with the weakest transistor (3 A at zero gate voltage): 4.9 A continuous,
  V_LIM 0.9 V [SIM]. A stronger transistor passes more.
- 4.9 A is 243 % of a 2 A fuse (opens in 0.15 to 5 s), 162 % of a 3 A fuse (0.75 to 600 s) and
  97 % of a 5 A fuse, which may never open [DS time-current table].
- Meanwhile the transistor dissipates about (13.5 - 0.9 - 0.9) x 4.9 = 57 W [CALC]. It overheats
  within seconds and probably fails short, after which the fuse opens quickly.
- So one false firing costs a fuse and, unless the fuse is 2 A and on the fast side, the limiter
  transistor. **A 5 A fuse is not compatible with a crowbar.**

What keeps it from firing: the gate needs at least 1.1 mA (0.25 V across 220 ohm). The largest
healthy string current is 74 µA in a load dump and 50 µA of leakage. Simulated gate voltage: 13 mV
in the load dump, 3 mV at a 1 µs hot plug to 16 or 27 V, under 1 mV in the 112 V, 50 µs pulse
[SIM]. The 100 nF at the gate absorbs the charge that the transistor's 24 pF reverse capacitance
[DS] can inject: 24 pF x 100 V / 100 nF = 24 mV [CALC]. The fast burst pulses (3a, 3b) were not
simulated: new bench item M14.

Healthy limiter, gate zener failed:

| Gate zener | Load dump result | Crowbar |
|---|---|---|
| Shorted | Transistor off, logger loses power, no damage | Idle |
| Open, single zener, string trigger | V_LIM 99.7 V, regulators destroyed | Does not fire [SIM] |
| Open, single zener, independent trigger (C) | V_LIM held under 41.6 V, transistor destroyed (560 W), then fuse | Fires [SIM] |
| Open, two zeners fitted | Nothing happens, the other zener carries on | Idle |

## 7. The silent case: shorted transistor in normal running

Battery 12 to 16 V: V_LIM equals the input, nothing fires, nothing is wrong electrically. 24 V
jump start with a shorted transistor: V_LIM 26.3 V at 27 V on the connector, inside every rating,
no firing even with the sensitive thyristor corner and both triggers [SIM]. (The string trigger
would start at 25.1 V + 7.0 V = 32.1 V at the earliest [CALC].)

The fault must not stay hidden, because the crowbar is a one-shot backup and the board is
unprotected against the next ordinary overvoltage that is too slow or too small to blow the fuse.
Two ways to find it, both periodic firmware self-tests while awake:

| Method | How | Signal | Extra parts | Mark |
|---|---|---|---|---|
| 1. Gate pull-down test (preferred) | A small 60 V transistor, driven by a processor pin, connects a 1 Mohm resistor from the limiter gate to ground for a few tens of milliseconds. Together with the 1 Mohm gate feed the gate drops to half the input. A healthy limiter follows its gate | At 13.5 V in: healthy V_LIM falls to about 6.75 + 1.6 to 3.7 = 8.3 to 10.5 V; shorted, it stays at 12.7 V. At least 2 V of difference on the existing battery measurement | One small transistor, one resistor. Off-state leakage through 1 Mohm: nanoamps [ASSUMED]. If the test transistor fails short the limiter runs at half the input: the logger browns out, which is a safe failure | [CALC]; cut-off at 0.1 A load estimated as 80 % of the 250 µA value [ASSUMED] |
| 2. Drop measurement | Measure the node in front of the transistor and V_LIM at two load levels (radio off, radio on) and compare the change in the difference | Healthy: 0.25 A x 0.6 to 2.9 ohm = 0.15 to 0.7 V. Shorted: under 15 mV | A second divider on the node in front of the limiter, which sees the full load dump, plus its leakage | [CALC]; 0.6 ohm lower bound [ASSUMED] |

Method 1 must not run while the modem is on (its cut-out sits at 5.2 to 8.7 V [review response])
or during a crank. It also proves that the gate feed resistor and the gate-source clamp are
intact. Neither method can prove the gate zeners: that needs more than 27 V.

On detection: record it, report it on the dashboard and over the modem, and keep logging. The
crowbar still covers the load dump.

## 8. Simulation summary

`sim/sim_crowbar.py`, results `sim/crowbar_results.md`. Behavioural thyristor (two-transistor
latch, sensitive corner 0.4 mA and dull corner 15 mA), behavioural fuse (opens at the datasheet
typical I2t), level-1 transistor, S3MB fit extrapolated above 3 A.

| Case | Result |
|---|---|
| Healthy limiter, 101 V dump, 105 °C corner, hibernating to 9 W | No firing. V_LIM 34.7 to 36.1 V. Gate 13 mV (string) or 1 mV (2 % zener at its minimum) |
| Healthy, 112 V 50 µs pulse; hot plug to 16 V and 27 V | No firing |
| Shorted transistor, 101 V dump, 0.5 and 4 ohm, 2, 3 and 5 A fuses | Fires at 38.4 to 38.6 V (string) or 41.5 to 41.6 V (2 % zener at its hot maximum). V_LIM never exceeds the firing level. Peak 23 to 116 A. I2t 9, 20, 37 A2s |
| Standing current at 13.5 V / 16 V | String trigger: no trigger current. Zener trigger: 52 / 62 nA with the datasheet maximum drawn as a resistor. Thyristor off-state: placeholder only, not a result |

Not modelled: thyristor dV/dt and dI/dt limits, fuse arcing (bracketed separately with an assumed
arc voltage), PCB inductance, the fast burst pulses, real zener knees.

## 9. JLCPCB facts for the parts named (candidates, not choices)

All Extended. No Basic row was seen for any of these searches (first results page only).

| Function | Part | Maker | C-number | Stock | EUR | Listing |
|---|---|---|---|---|---|---|
| Thyristor | BT151S-650R,118 | WeEn | C256454 | 760 | 1.17 | TO-252, 650 V, 12 A, 132 A surge |
| Thyristor | BT151S-500R,118 | WeEn | C909686 | 2,295 | 0.91 | DPAK, 500 V, 12 A |
| Thyristor, sensitive gate | TS820-600B-TR | ST | C2970068 | 208 | 0.64 | DPAK, 600 V, 8 A, 200 µA, 73 A surge |
| Thyristor, sensitive gate | MCR12DSMT4G | Littelfuse | C3614957 | 3 | 1.13 | DPAK, 600 V, 12 A, 100 A, 200 µA |
| Thyristor, small | X0202MN 5BA4 | ST | C221522 | 6,360 | 0.30 | SOT-223, 1.25 A, 22.5 A surge: too small for this fault current |
| Not in stock | S6012D (Littelfuse), BT152B D2PAK (WeEn), TN1215-600B (ST) | | | 0 to 3 | | pre-order or consign |
| Second gate zener | BZT52C27 | CJ | C81935 | 648 | 0.023 | SOD-123, 25.1 to 28.9 V, 100 nA |
| 2 % trigger zener (topology C) | BZT52B36-E3-08 | Vishay | C6136358 | 430 | 0.21 | SOD-123, 35.28 to 36.72 V, 100 nA at 27 V |
| 2 % trigger zener (topology C) | BZT52B36 RHG | Taiwan Semiconductor | C3028976 | 1,942 | 0.043 | SOD-123F, 35.28 to 36.72 V, 45 nA |
| Supervisor (topology D) | TPS3760A012DYYR / -Q1 | TI | C5218894 / C5218886 | 144 / 50 | 2.08 / 4.88 | 2.7 to 65 V, 0.8 V threshold, open drain |
| TVS, for the record (does not fit) | SM8S36AHE3_A/I | Vishay | C554015 | 12,259 | 1.73 | 6.6 kW, 36 V, clamps 58.1 V |
| Protection thyristor, for the record (does not fit) | P0300SC | Brightking | C78326 | 120,049 | 0.13 | 25 V off, 40 V breakover |
| Fuse 32 V | 0297002.WXNV / 0297005.WXNV | Littelfuse | C151091 / C151093 | 2,775 / 6,610 | 0.10 / 0.12 | 2 A / 5 A, 32 V. A 3 A search was not run |
| Fuse 58 V | 0997002.WXN | Littelfuse | C3661386 | 2,058 | 0.60 | 2 A, 58 V, 1 kA at 58 V |

None of the thyristors is stated to be automotive qualified in its listing or, for the BT151S, in
its datasheet.

## 10. Additions proposed for the measurement list

| No. | Measure | Pass limit |
|---|---|---|
| M5 (extend) | Fault injection with the crowbar fitted: transistor bridged, 101 V dump at 0.5 and 4 ohm, real fuse. Record V_LIM, current, fuse behaviour on camera | V_LIM under 44 V. Fuse opens without sustained arc or flame. Thyristor and diode: record whether they survive |
| M13 | Crowbar branch current at 13.5 V and 16 V on V_LIM, 25 and 85 °C | Under 0.5 µA at 85 °C |
| M14 | Thyristor gate voltage during pulses 2a, 3a, 3b and ten healthy load dumps | Under 0.1 V peak, no firing |
| M15 | Gate pull-down self-test: V_LIM step with healthy and bridged transistor | At least 1.5 V difference between the two |

## 11. Options for the owner

| Option | What is added | Fires at | Window | Added standing current | Covers | Does not cover |
|---|---|---|---|---|---|---|
| **1. Thyristor fired by the limiter's zener string, plus a second gate zener** (recommended) | DPAK thyristor (BT151S class candidate), 220 ohm, 100 nF, one more BZT52C27. The gate zeners return to ground through the thyristor gate | 38.4 to 38.6 V simulated, 42.6 V worst case hot | Not needed: tracks the limiter. 1.2 V and a factor 20 in current over the healthy case | Thyristor off-state only (to measure, M13). Second zener: at most 0.1 µA | Transistor shorted in any combination of pins. Gate zener open is made harmless by the second zener | A fault that opens both gate zeners |
| 2. Thyristor fired by its own 2 % 36 V zener | Thyristor, BZT52B36 class zener, 220 ohm, 100 nF. Limiter untouched | 37.9 to 43.0 V at 105 °C | Fits W1 with about 1 V each side. Does not clear the leakage ceiling (39.5 V) | Zener 0.1 µA maximum at 27 V, plus thyristor | Any cause of overvoltage on V_LIM, including an open gate zener (at the cost of the transistor) | Nothing by type, but the least margin against false firing |
| 3. Both triggers on one thyristor, plus the second gate zener | Option 1 plus the 2 % zener | Whichever comes first | As option 2 for false firing | As option 2 | Everything in 1 and 2 | Carries option 2's false-firing margin |
| 4. Supervisor-fired thyristor (TPS3760 class) | Supervisor, divider, gate driver transistor, thyristor | 40.7 to 42.7 V | Fits W1 and W2 | 1 µA typical, 2.6 µA maximum, plus divider: misses "well under 1 µA" | Any cause | Most parts, most cost (2 to 5 EUR for the chip) |

Recommendation: **option 1.** Numbers that matter:

- Firing margin does not depend on any zener tolerance: 6.95 V needed against 5.75 V healthy.
- No new leakage path from V_LIM except the thyristor itself.
- Peak fault current 77 A (2 A fuse) to 115 A (5 A fuse) at 0.5 ohm; diode surge rating 100 A, 41.5 A2s.
- Board fuse: **2 A or 3 A, not 5 A.** 5 A exceeds the diode's surge rating in the fault and may never open after a false firing.
- A false firing latches and costs a fuse and probably the transistor: 4.9 A, 57 W.

Decisions needed with it:

| No. | Decision | Options |
|---|---|---|
| D3a | Trigger arrangement | Options 1 to 4 above |
| D3b | Second gate zener in parallel (a change to the limiter) | Yes (recommended) or no |
| D3c | Board fuse value | 2 A (opens earliest; 1.4 A at 80 °C), 3 A (2.0 A at 80 °C; diode at its limit), not 5 A |
| D3d | Fuse voltage rating | Keep MINI 32 V and rely on test M5; fit MINI 58V 0997 fuses (in stock as 2 A); or allow a soldered fuse rated above 101 V as an exception to the blade rule |
| D3e | Self-test for the silent fault | Gate pull-down test (one small transistor and one resistor), drop measurement, or none |
| D3f | Series element against the capacitor discharge into the thyristor | None and test (M5), or about 0.1 ohm pulse resistor in the thyristor's anode |

## 12. Not confirmed

- Thyristor off-state leakage at 13.5 to 16 V, at any temperature: not in any datasheet read.
- Whether a MINI fuse (32 V or 58 V) clears a 60 to 100 V, 25 to 190 A DC fault without sustained arcing. Arc figures above are assumed.
- 80 V blade fuses (ATO and MAXI size) are from search results, not from a datasheet. No MINI-size fuse above 58 V was found, which is not proof that none exists.
- S3MB surge capability for pulses shorter than 8.3 ms.
- Temperature coefficient and knee of a 2 % 36 V zener from the maker that would be used (CJ 5 % series figures were used).
- Zener leakage hot: not in the CJ datasheet.
- BT151S-650R behaviour when its 30 A/µs limit is exceeded by a 0.09 J capacitor discharge.
- Datasheets for TS820, X02, MCR12, SIDACtor P0300 and 5.0SMDJ were not obtained; their rows are listing data.
- The gate voltage of a sensitive-gate thyristor (0.8 V used) and the transistor's cut-off at 0.1 A in the self-test estimate.

## Owner's decisions (2026-11-28)

| Topic | Decision |
|---|---|
| Crowbar topology | **Option 1: a thyristor fired by the limiter's own zener string, with a second gate zener in parallel.** Fires at about 38.5 V (simulated), 42.6 V worst case hot. |
| Fuse on the permanent 12 V input | **Littelfuse MINI 58 V blade fuse, 2 A** (0997002.WXN, JLCPCB C3661386, 2,058 in stock, 0.60 EUR), in the approved holder. Chosen knowing that no MINI fuse is rated to interrupt the worst case (59 to 89 V or more across the opening fuse) and that only the fault-injection test can show it opens cleanly. |
| Limiter self-test | **Included.** The processor briefly pulls the limiter gate down and checks that the voltage behind the limiter drops. One small transistor, one resistor and one processor pin, which the pin map must find. |
| 27 V limiter zener | **Diodes Incorporated MMSZ5254BQ-7-F**, automotive suffix, SOD-123, 25.65 to 28.35 V, JLCPCB C6909633, 2,551 in stock, 0.04 EUR. Used for both gate zeners. |

Not yet decided: the thyristor part (candidate BT151S-650R, C256454), and whether its current-rise limit needs a small series resistor.

Known consequences, accepted with the decision: a false firing latches the thyristor on, and is expected to cost the limiter transistor and the fuse.

Thyristor: **WeEn BT151S-650R**, owner's go 2026-11-28 (JLCPCB C256454, 760 in stock, 1.17 EUR), with a 0.1 ohm series resistor planned unless a bench test shows it is not needed.

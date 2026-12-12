# e39logger: design decisions taken by Claude

On 2026-11-28 the owner withdrew the "ask me every decision" process: Claude is to decide, keep the design simple, and not over-optimise the hibernation current. This file records the decisions taken on that basis, each with its reason. Earlier owner decisions stand unless listed under "Simplified" below.

## Working rules from here

- Decide, write down why in a line or two, move on.
- Simple, proven circuits first.
- Hibernation current: anything comfortably under a few hundred µA is fine. No parts are added just to save µA.
- Still in force: JLCPCB library first, blade fuse holders, no transmit path on CAN, I-bus and K-bus.

## Simplified (these change something decided earlier)

| Topic | Earlier | Now | Why |
|---|---|---|---|
| Crowbar behind the limiter | Thyristor crowbar (BT151S) fired by the limiter's zener | **Dropped.** Kept: the second gate zener in parallel, and the limiter self-test. | The crowbar only matters if the limiter transistor has failed short and a load dump then arrives. The self-test finds a shorted transistor at the next wake, long before that. The crowbar adds a latching failure mode of its own (a false firing kills the limiter transistor and the fuse), and no blade fuse is rated to interrupt the event anyway. |
| Switching the awake regulator on | Hardware wake logic plus a processor hold | **Processor only.** The processor wakes on the always-on regulator and switches the awake regulator on from firmware before it powers peripherals or the radio. | Removes the pulse-stretch and latch circuit, its races and its stuck-bus case. The always-on regulator supplies 200 mA, enough to boot. If firmware never enables the awake regulator, the logger simply sits on a current-limited supply. |
| I2C bus across two power domains | Split by two transistors | **Not split.** The peripheral rail is on whenever the processor is awake, and the pull-ups sit on that rail. | The clock chip only needs the bus while the processor is awake, and then the rail is up. In hibernation the whole bus sits at 0 V, which every device on it allows. |
| First bus message after wake | Decide after measuring | **Accepted as lost.** | It follows from waking a processor on a bus edge. Boot time gets measured anyway during bring-up. |
| Polymer capacitor leakage, 3.3 V rail self-test pins and similar µA-level items | Under review | **Closed.** | Covered by the relaxed hibernation target. |

## Decided now

| Topic | Decision | Why |
|---|---|---|
| Ignition sense | Switched 12 V (behind its fuse and series diode) through a 100 kohm / 47 kohm divider with a small clamp diode to 3.3 V, into a wake-capable pin that can also measure the voltage | Two resistors and a diode. High from about 8 V upward. |
| Battery voltage measurement | 2.2 Mohm / 330 kohm divider from behind the limiter to an analog pin | Also used by the limiter self-test. About 5 µA. |
| Limiter self-test | A small transistor pulls the limiter gate to half the input through 1 Mohm. The processor checks that the voltage behind the limiter drops. | One transistor, one resistor, one pin. |
| CAN 5 V regulator enable | Tied to the switched peripheral rail | No processor pin needed. CAN is on whenever peripherals are. |
| D-bus control | One pin switches both the transceiver's enable and the pull-up | They are only ever needed together. |
| GPS time pulse | To the clock chip's event input and to one processor pin | Lets the clock chip time-stamp GPS time exactly. |
| LTE reset | Not wired. The modem is reset by cycling its regulator. | Saves a pin and a transistor. |
| LTE flow control | Not wired | The two-signal level shifter is already chosen. |
| Vehicle connector | One 10-way Molex Micro-Fit 3.0 style header: battery, ignition, two grounds, CAN high, CAN low, I-bus, K-bus, D-bus, one spare | Latching, rated for the current, common. Exact part to be checked at JLCPCB. |
| Board | 4 layers, 1.6 mm, about 100 x 70 mm, parts on the top side, through-hole only for the two fuse holders and the connectors | As planned at the start. |
| Status LED | One LED on GPIO0, lit when the pin is low | Doubles as the boot-strap pull-up. |

## Pin map

ESP32-S3-WROOM-1U-N16R2: 36 pads (GPIO0 to 21 and 35 to 48). GPIO0 to 21 can wake the processor and hold their state in deep sleep.

| GPIO | Function | Direction | Notes |
|---|---|---|---|
| 0 | Status LED (active low), boot button pad | Out | Strapping pin: must be high at reset, which the LED's pull-up to 3.3 V gives |
| 1 | Battery voltage behind the limiter | Analog in | First analog converter |
| 2 | Ignition sense | In, wake, analog | |
| 3 | CAN receive | In | Strapping pin with no effect in the default setup |
| 4 | K-bus receive | In, wake | Hardware serial port 1 |
| 5 | I-bus receive | In, wake | Pulse-capture peripheral |
| 6 | GPS backup supply switch | Out, held in sleep | |
| 7 | Awake regulator enable | Out, held in sleep | Pull-down keeps it off by default |
| 8 | I2C data | Bidirectional | GPS, FRAM (0x52), clock (0x51) |
| 9 | I2C clock | Out | |
| 10 | Motion sensor chip select | Out | The module's fast SPI pins |
| 11 | Motion sensor data out to sensor | Out | |
| 12 | Motion sensor clock | Out | |
| 13 | Motion sensor data in | In | |
| 14 | Peripheral rail enable (also enables the CAN 5 V regulator) | Out, held in sleep | Pull-down keeps it off by default |
| 15 | Limiter self-test | Out | Pull-down keeps it off by default |
| 16 | Motion sensor interrupt | In | |
| 17 | D-bus transmit | Out | Hardware serial port 2 |
| 18 | D-bus receive | In | |
| 19, 20 | USB | | Fixed |
| 21 | LTE regulator enable | Out, held in sleep | Pull-down keeps it off by default |
| 35 to 40 | eMMC: clock, command, four data lines | | 4-bit mode |
| 41 | LTE transmit (to modem, through the level shifter) | Out | Hardware serial port 0, moved off its default pins |
| 42 | LTE receive | In | |
| 43, 44 | Spare, brought to test pads | | The processor prints its boot messages on GPIO43 at reset, so nothing sensitive goes here |
| 45 | D-bus active: transceiver enable and pull-up switch | Out | Strapping pin that must be low at reset: the pull-down that keeps the D-bus off does that |
| 46 | LTE power key | Out | Strapping pin that must be low at reset: its pull-down does that |
| 47 | GPS time pulse | In | |
| 48 | Spare | | |

32 pads used, 4 spare (43, 44, 48, and 47 if the time pulse is left to the clock chip alone).

To confirm from Espressif's documentation during schematic capture: the exact strapping levels, and that outputs on GPIO0 to 21 hold their level through deep sleep. Power-up glitches on some pins are harmless here, because every load they could reach is off by default.

## Still needed from the owner

- The ST ASM330LHH datasheet and the Quectel EG915U hardware design guide, downloaded into `docs\datasheets` (the sites block automated downloads).
- Measurements on the car when convenient: OBD pin 7 idle voltage, I-bus and K-bus levels, where CAN is tapped. None of these blocks the schematic.

## Decided during schematic capture (2026-11-28)

| Topic | Decision | Why |
|---|---|---|
| Nano-SIM holder | Was GCT SIM8060-6-0-14-00-A (hinged, JLCPCB C6296715). Changed on 2026-12-07 to the push-in GCT SIM8066, see "SIM holder changed to push-in" below. | |
| Vehicle connector | Molex Micro-Fit 3.0, 43045-1000, right angle, 2 x 5 (JLCPCB C122421). Mating housing 43025-1000, crimp terminals 43030-0001. | In stock, latching, standard KiCad footprint. |
| Ignition clamp diode | B5819W (Basic part) in place of a BAT54 | Basic library, does the same job. |
| D-bus pull-up diode | M7 (Basic part) | Basic library. |
| LTE bulk capacitor | 470 µF 6.3 V polymer, jieerrui MA6.3V470M6X8 (C54321567) | The only well-stocked part with resistance and ripple figures listed. |
| USB power | A diode from the USB socket into the node behind the limiter, so the board can be powered and flashed on the bench from USB alone | One diode. |
| LTE regulator enable | Driven by the processor only. The battery-voltage cut-out for the modem is done in firmware. | A hardware divider would draw about 46 µA all the time. |

Every line in the parts list now has a JLCPCB number read from the live listing (`fab/e39logger-bom.csv`).

Still to do before a board can be laid out: five custom footprints (fuse holder, coil, clock chip, SMA jack, LTE module), then placement and routing.

## Board size (2026-11-28)

The footprints alone cover about 5,300 mm². On the planned 100 x 70 mm board that is 76 % of one side, which leaves no room for routing. The outline is therefore **130 x 90 mm** (about 46 % fill), parts still on the top side, 4 layers.

`e39logger.kicad_pcb` now exists as a starting point: all 190 footprints with their nets, the outline, and the parts parked in five groups (one per schematic sheet) below the board. Nothing is placed or routed yet.

## Placement (2026-12-07)

The line above is superseded: the parts are placed (`scripts/place_pcb.py`, drawing in `docs/e39logger-placement.svg`). Nothing is routed yet apart from the 11 short tracks the owner drew at the SIM holder and the motion sensor. Those two hand-placed clusters were moved as they were, tracks included.

A first placement the same day put parts near their ICs but not at their pins (decoupling 4 to 9 mm out, loose regulator loops). It was redone after reading the sister board's notes and a search for layout guidance. The rules and their sources are in `docs/layout-rules.md`.

| Topic | Decision | Why |
|---|---|---|
| Board size | **126 x 74 mm** (was 130 x 90) | 74 mm is what the left edge needs for the vehicle connector, two fuse holders and two mounting holes. 126 mm leaves the modem its straight antenna run. About 57 % of the top side is covered by parts. |
| Connector edges | Everything that leaves the board is on the two short edges. Left: vehicle connector and both fuse holders, fuse openings at the edge. Right: the three antenna jacks, 12 mm apart, and USB-C. | Fits an extruded case with two end plates, and the fuses can be changed without opening it. |
| Fuses | Kept wholly inside the outline, not overhanging as the holder's datasheet allows | The case is not chosen yet. |
| Floor plan | Switched 12 V, bus transceivers and bus receivers on the left, processor top centre, eMMC and GPS top right, 12 V limiter along the bottom left, 3.3 V regulators bottom centre, modem with its antenna line on the right, its regulator in the middle, SIM and USB bottom right | Follows the current from the vehicle connector along the bottom, and the signals along the top. |
| Regulators | Both buck regulators use one cell: input capacitor, IC and catch diode in one loop above the IC, 100 nF at the VIN pin, feedback resistors under the FB pin | TI's layout rules. One pattern to check instead of two. |
| Antenna lines | GPS and LTE run straight from the module pad to the jack, level with it, with their parts in line | Shortest 50 ohm run, no bends. |
| Bus inputs | The first megohm of each bus divider, the CAN resistors and the CAN TVS sit at the vehicle connector | Nothing beyond them carries more than a small current. |
| Decoupling | Every capacitor is placed for both its pads against the supply and ground pins of its IC | Owner's practice on the sister board. |
| Mounting | Four M3 holes (3.2 mm), 4 mm in from each corner. Board only, not in the schematic. | Usable whatever the case turns out to be. |
| Design rules | Minimum track and gap 0.127 mm, minimum hole 0.2 mm, copper to edge 0.25 mm (`scripts/board_rules.py`) | A step inside JLCPCB's limits (0.09 mm, 0.15 mm, 0.2 mm). |
| Net classes | Vehicle side of the limiters: 0.3 mm gap, 1.0 mm tracks for power and 0.3 mm for signals. Rails behind the limiters and regulators: 0.5 mm. Antenna lines: 0.15 mm. | See `docs/layout-rules.md` sections 4 to 6 and "Routing" below. |

Design rule check after placement: no errors other than unrouted nets. Silkscreen labels overlap in places, to be tidied after routing.

`make_pcb.py` refuses to overwrite an existing board, and `place_pcb.py` refuses to run once the board has routing beyond the two hand-routed clusters.

## Parts added after the layout review (2026-12-07)

Eleven capacitors, C65 to C75, added at the end of `scripts/design.py` so that no existing reference changes. They are on the board. They are in the schematic as well since it was regenerated, see below.

| Part | Where | Why |
|---|---|---|
| C65, C66: 100 nF | VIN pin of each buck regulator | TI datasheet asks for it |
| C67: 10 µF | Motion sensor VDD | ST asks for 100 nF plus 10 µF |
| C68: 2.2 µF, C69: 100 nF | eMMC VDDI | Brings VDDI to 3.2 µF plus 100 nF |
| C70: 1 µF | eMMC VCCQ | Third value of the recommended set |
| C71, C72: not fitted | Either side of the modem's antenna resistor | Quectel's reserved matching network |
| C73, C74, C75: 100 nF, 33 pF, 10 pF | Modem VBAT_RF pins | Quectel asks for the set on each supply branch |

C67 and C68 have no JLCPCB number yet (to be read from the live listing). Not added, to keep it simple: a TVS on the modem supply, 33 pF capacitors and an ESD array on the SIM lines, an ESD part on the antenna line. Quectel recommends all three.

## Schematic files regenerated (2026-12-07)

The schematic files had been edited in KiCad on 2026-11-28 between 01:41 and 01:43 (U11, R46 and R47 moved to the USB socket and wired directly, labels and wires around U10 moved). As saved they failed the electrical rules check with 106 violations: 23 pins of U10 not connected and the USB data lines crossed. The board was built from `design.py` and was not affected.

Owner's decision, 2026-12-07: regenerate from `scripts/design.py`. Done. The edited version is in KiCad's File > Local History. Result: electrical rules check 0 violations, the drawn netlist matches `design.py` on all 119 nets, the 11 new capacitors are in, `docs/erc.rpt` and the PDF are current.

The generator now also writes a name on every net. Before, nets that stayed inside one group were left for KiCad to name ("Net-(U2-SS)"), which differed from the names on the board, and the board's net classes go by name. The board-against-schematic check now reports no net that differs. What it still reports: 106 pads that have no net on the board where KiCad would write "unconnected-...", and differences in descriptive fields. Both are cosmetic and disappear at the first "Update PCB from Schematic".

Not done: drawing the USB protection part and the two CC resistors at the socket, as the owner's edit had started to. The generator arranges the drawing itself.

## Six layers (owner's decision, 2026-12-07)

The board has **6 copper layers**, not 4. Reason: the eMMC's 0.5 mm ball pitch. JLCPCB states that no track fits between such pads and recommends filled vias in the pads, which are free from 6 layers up and charged on 4.

| Layer | Use |
|---|---|
| 1 (top) | Parts, short signal runs, the antenna lines, ground pour |
| 2 | Ground, unbroken |
| 3 | Signals |
| 4 | Supply islands: V_LIM, 3.3 V, switched 3.3 V, modem 3.8 V. Ground elsewhere. |
| 5 | Ground, unbroken |
| 6 (bottom) | Signals, ground pour. No parts. |

Still to do before routing: pick JLCPCB's 6-layer stack and read the 50 ohm and 90 ohm widths for it from their calculator (the figures in `docs/layout-rules.md` section 6 are for the 4-layer stacks), and price the board.

## Pinouts checked against the datasheets (2026-12-07)

| Part | Checked against | Result |
|---|---|---|
| Motion sensor | ST DS15066 rev 2 (ASM330LHHG1), table 1 | All 14 pins match the schematic. The datasheet is for the G1 variant, the part on the list is the ASM330LHHTR: same package and family, but the ASM330LHH sheet itself has not been read. |
| LTE module | Quectel BG95xA / EG915U / EG91xQ compatible design V1.0, tables 7, 11 and 15 | Every pin used matches: supply 32, 33, 52, 53; 1.8 V output 29; power key 15; serial port 34, 35; SIM 43 to 47; USB 8, 9, 10; boot 75; antenna 60. |

ST recommends 100 nF plus 10 µF on the motion sensor's VDD: C67 added.

## SIM holder changed to push-in (owner's decision, 2026-12-07)

The owner asked how the card would be fitted with the USB socket beside the holder, and then chose a push-in holder that can be reached from outside the case.

| Topic | Decision | Why |
|---|---|---|
| Part | **GCT SIM8066-6-1-14-01-A**, JLCPCB C3032925 (extended part), push-push, with card detect, -40 to +85 degC | Same maker as the hinged holder it replaces, a full drawing exists. Of the five push-push holders JLCPCB lists, two were dropped for their temperature range (SOFNG -35 to +75, HOAUC -40 to +70). |
| Footprint | `lib/e39logger.pretty/nanoSIM_GCT_SIM8066-6-1-14-01`, drawn from GCT's drawing (rev B, `docs/datasheets/GCT-SIM8066-drawing.pdf`). JLCPCB's own footprint could not be downloaded to compare. | To be checked against a printed 1:1 copy or JLCPCB's preview before ordering. |
| Card detect | The switch pad is on the board and not connected | The modem does not need it. |
| Shell tabs | Tied to ground (numbered as the ground contact) | |
| Position | Right edge, below the USB socket, card slot at the board edge. The card stands 1.5 mm out of the holder when locked (0.9 mm beyond the board edge) and 4.2 mm when ejected. Pushing it in takes 0.85 mm of travel. | The case end plate needs a slot here. |
| What moved | USB socket up to sit under the LTE jack. Modem 2 mm to the left, which leaves a 4.8 mm channel for the USB lines. The modem's 470 uF capacitor from beside the modem to below it. The owner's hand-routed tracks at the old holder are gone. | The holder needs 14.2 mm of edge and its contact row reaches 15.7 mm into the board. |

Not confirmed: JLCPCB stock and price of C3032925 (their page did not show either when read). A push-push holder releases the card when its end is pressed, so the end plate slot should not let anything rest against the card.

## Routing (2026-12-07)

The board is routed: every net is joined, and the design rule check reports no error (only silkscreen overlap warnings, to be tidied). Done by `scripts/route_pcb.py`, a grid router grown from the sister board's, followed by `scripts/finish_pcb.py`. Close KiCad before running either. Once the board has been edited by hand, do not run them again.

| Topic | Decision | Why |
|---|---|---|
| Layers | Tracks on 1, 3, 4 and 6. Layers 2 and 5 carry ground only. Ground is poured on all six. | As decided for six layers. |
| Supplies | Pours on layer 4, see "Supply pours" below. The routed tracks (1.0 mm heavy, 0.5 mm for 3.3 V, 0.15 mm necks at fine-pitch pins) stay as the guaranteed connection. | Owner's rule, 2026-12-08. |
| Vehicle side | 1.0 mm tracks, 0.3 mm to everything else | Net classes. |
| Signals | 0.15 mm, 0.15 mm apart | |
| Antenna lines | 0.15 mm on the top layer only, no vias, straight. Layer 2 is cut away under each SMA centre pad. | 0.15 mm is the 50 ohm width over JLCPCB's thin (3313) outer prepreg on their 4-layer build. **To be read again from their calculator for the 6-layer stack that is ordered.** |
| Vias | 0.3 mm hole, 0.6 mm pad, through the board. None in or against a small part's pad. | Owner's rule from the sister board. |
| Vias in pads | The eMMC's used balls (0.15 mm hole, 0.3 mm pad, 22 of them) and the modem's ground pads (29) | Needs JLCPCB's filled and capped vias, free on six layers. To be selected when ordering. |
| Ground | A via beside every surface-mount ground pad (147), plus 262 stitching vias on a 5 mm grid | |
| Motion sensor, GPS module | No tracks on the top layer under them, no vias under them | ST and u-blox layout notes. |
| U.FL socket | Turned so its signal pad faces its jack | The footprint forbids tracks under the body. |

Figures: 2658 track segments (about 1.7 m on the top layer, 0.8 m on layer 3, 0.5 m on layer 4, 0.3 m on the bottom), 672 vias.

What the router does not do, left for a hand pass in KiCad: a via fence along the antenna lines, teardrops, tidying the silkscreen, and straightening tracks that wander (the 12 V input from the connector to its fuse is one).

How the router avoids walled-in pads, found by running it: fine-pitch parts get a short track out of every pad first, room for a via is kept at the end of every other signal pad, and the nets that still got stuck are routed early (list `FIRST` in the script).

## Supply pours (owner's rule, 2026-12-08)

The owner's rule: supplies are pours on an inner layer, the outer layers carry ground pour only, ground is stitched with vias. Done by `scripts/pour_pcb.py`, run after `finish_pcb.py`. Picture: `docs/e39logger-layer4-pours.png`.

| Topic | Decision | Why |
|---|---|---|
| Layer | All supply pours on layer 4 (In3). Layers 1, 2, 5 and 6 have ground pour only. Layer 3 has signal tracks and ground. | Layer 4 lies between the layer 3 tracks and the layer 5 ground plane, and already held the supply tracks. |
| Which nets | 16: the vehicle side (VBAT_IN, VBAT_F, VBAT_P, VIGN_IN, VIGN_F, VIGN_P), V_LIM, V_LTE, +3V3_BUCK, VBUS, V_DBUS, +5V_CAN, SIM_VDD, +3V3_AON, +3V3_PER, +3V3 | The two switch nodes stay small top-layer tracks on purpose. Sense and gate lines are signals. |
| Shape | Each pour follows the net's routed tracks and covers its pads, 1.5 to 2.5 mm wider on each side. Where two meet, the higher priority wins: vehicle side, then heavy rails, then small local rails, then the 3.3 V rails. | Made by script from the routing, so it needs no hand drawing. The shapes are lumpy; tidy by hand if wanted. |
| Car 12 V | The vehicle-side pours keep 0.5 mm from all other copper on layer 4 (0.3 mm elsewhere, by net class) and no other supply pour overlaps them. Ground stays under and over them: the car's ground is the board's ground. | 0.5 mm is far more than 40 V load dump needs; it is margin against contamination. |
| Vias into the pours | 71 added along the heavy top-layer tracks, about every 2.5 mm (V_LIM 21, V_LTE 12, VIGN_IN 12, VBAT_P 7, others fewer). The 3.3 V rails already had 24 and 29. | |
| Ground stitching | 5 mm grid kept, except 43 vias removed where they sat in the middle of a heavy pour. A via beside every ground pad as before. | A row of ground vias would cut a supply pour into a sieve. |

The rule check gives 5 warnings "thermal relief incomplete" for ground through-hole pads on layer 4 (the two regulators' pad vias and one connector pin), where a supply pour leaves them one spoke. They are joined to ground solidly on the other five layers. No other electrical finding.

## 3D models and bottom artwork (2026-12-08)

- `scripts/models_3d.py` gives every part a 3D model, for the viewer and renders only. Ten part types have plain block models made from the footprint outline and the datasheet height (`lib/3d/*.wrl`). The ESP32 module uses Espressif's own model (`lib/3d/vendor/`, from github.com/espressif/kicad-libraries). The two regulators use KiCad's library model. Manufacturer models for the others could not be fetched: KiCad's repository has none, Molex and GCT refuse automated downloads. Renders: `docs/renders/`.
- `scripts/art_pcb.py` draws the owner's artwork on the bottom silkscreen: "slopped by claude, hope my car doesnt explode" in crooked Microsoft Sans Serif, with the car exploding. The bottom side has no parts. The font is turned into outlines when the fabrication files are plotted, so the board house needs nothing.


## Spacing against JLCPCB's assembly table (2026-12-08)

Checked every pair of surface-mount parts against JLCPCB's "Minimum spacing for SMD components" (page dated 2026-09-09). The table has no rows for inductors, electrolytic capacitors, connectors or modules.

- Only failure: C53 and C54 sat 0.5 mm from the motion sensor U22; the table asks 1.0 mm between a leadless package and a chip part. Both were moved to 1.0 mm (C53 up and left, C54 right), by a direct edit of the board, not by the placement script. The interrupt line IMU_INT now runs between C54 and C67. C53 and C54 share a new ground via; C53 has a new supply via.
- U23 to U22 is 0.96 mm body to body and 1.23 mm pad to pad; the modem's capacitors are about 1.0 mm body to body. Left as they are: the page does not say in words which of the two is meant, and the miss is 0.04 mm at most.
- The buck inductors are 0.95 mm pad to pad from their nearest capacitors.

## Tidy-up pass (2026-12-08)

Done after routing, directly on the board. Order to repeat it: `smooth_pcb.py`, `refill.py`, `silk_pcb.py`.

- `scripts/smooth_pcb.py`: tracks lying inside a wider track of the same net removed (68), and 129 runs of track between fixed points replaced by one or two 45-degree pieces (970 pieces became 479). Pads, vias and branches do not move. Layer 4, the antenna lines and the USB and CAN pairs are left alone. Reason: the router left staircases and doubled tracks.
- `scripts/silk_pcb.py`: top designators set to 0.8 mm text and moved to free spots; 43 that have no free spot within 2.6 mm are hidden (they remain on the fabrication layer). Reason: 286 silkscreen warnings, most of them designators printed over pads. 0.8 mm text with 0.12 mm line is below JLCPCB's recommended 1.0 mm; to be confirmed readable before ordering.
- The bottom silkscreen (owner's artwork) is not touched by either script.
- Not done, would need re-routing: the detours of the heavy V_LIM tracks, and the empty left third of the board against the crowded centre.

## Supply tracks taken off the top layer (owner's rule, 2026-12-08)

`scripts/supply_top_pcb.py`, then `scripts/supply_bridge_pcb.py`, `refill.py` and the rule check. Do not run `pour_pcb.py` again after this: it shapes the pours from tracks that are now gone.

- Kept on top: links between pads of one net at most 2 mm of track apart (decoupling loops), and stubs of at most 3 mm from each group of pads to its vias. New vias where a group had too few: 1 for light rails, 2 for heavy and vehicle-side nets, 4 at large power pads.
- Top-layer supply track went from 498 mm to 344 mm. VBAT_IN and VIGN_IN (connector to fuses) are off the top layer completely.
- 59 mm of removed track had to be put back: the layer 4 pours are in separate pieces in 11 places, and the top track is what joins the pieces. Getting the rest off the top layer needs the layer 4 pours drawn as planned areas, one unbroken piece per net, with the signal tracks on layer 4 moved elsewhere. Not done.
- The VBAT_F and VIGN_F pours now hold only the fuse pin (the fuse to diode link is 5 mm of top track), which the rule check reports as two thermal-relief warnings.

## Planned supply layer and pre-production pass (2026-12-08)

Order to repeat: `plane_pcb.py`, `refill.py`, `supply_top_pcb.py`, `refill.py`, rule check, `supply_bridge_pcb.py` (with the board from before and the rule check report), `fence_pcb.py`, `refill.py`. `pour_pcb.py` is retired: `plane_pcb.py` replaces it.

- Layer 4: every supply net's vias and through-hole pins are joined by tracks on layer 4 itself (76 joins, 802 mm, 1.0 mm wide for vehicle-side and heavy rails, 0.5 mm for the rest, narrower where needed), and the pours are redrawn around that copper. Reason: the first pours were shaped from top-layer tracks and were in separate pieces, so the top tracks could not be removed.
- Not joined on layer 4: three small groups of +3V3 (near 49.4/26.3, 50.9/8.2 and 74.2/26.1 mm). They stay joined through top tracks.
- Top-layer supply track: 498 mm before, 289 mm now. What is left is links between pads at most 2 mm of track apart, stubs of at most 3 mm to vias, and 6 mm that bridges two places the pours do not reach.
- Four vias (+3V3 at 78.6/56.05, +3V3_PER at 81.25/24.85 and 67.75/45.45, VBAT_P at 37.7/50.7) now touch copper on layer 4 only. Harmless, reported by the rule check as warnings.
- Layer 4 as reference: signals run on layer 3 (next to the ground of layer 2) and on the bottom (next to the ground of layer 5), so none relies on layer 4.
- Antenna lines: 0.15 mm kept. With JLCPCB's 3313 outer prepreg (0.0994 mm, Dk 4.1 as published for the 4-layer stack, 35 um copper) the usual microstrip formula gives 49.8 ohm, about 48 with solder mask. Every antenna track is at most 7.6 mm long, so a few ohm of error does not matter. Not read from JLCPCB's own calculator for the 6-layer stack: choose the 3313 build when ordering and compare.
- Via fence: 12 ground vias along the antenna tracks (`fence_pcb.py`), where they fit between pads.
- C67: Samsung CL21A106KAYNNNE, 10 uF 25 V X5R 0805, JLCPCB C15850, Basic, 8.9 million in stock. C68: Samsung CL10A225KO8NNNC, 2.2 uF 16 V X5R 0603, C23630, Basic, 2.1 million in stock. Read from JLCPCB's part data on 2026-12-08.
- SIM holder C3032925: listed by JLCPCB as an Extended part. Stock and price still not readable from JLCPCB's own page; a third-party mirror showed 1268 in stock at about 1.69 on 2026-12-06. To be checked in a browser when ordering.
- Schematic rule check: 0 findings. Board against schematic: no net differences (106 notices are unconnected pins named differently, the rest are text fields).
- Production files in `fab/jlcpcb/`: Gerber and drill files (also as `e39logger-gerber.zip`), `bom-jlcpcb.csv` (82 lines, 187 parts), `cpl-jlcpcb.csv` (187 parts). C71 and C72 are not fitted. Part rotations are KiCad's and must be checked in JLCPCB's placement preview. Not uploaded to JLCPCB.
- The validation gates in `docs/validation-gates.md` are bench and in-car measurements. None has been done.

## Dividers sit at the pin they feed (2026-12-10)

Decision: every resistor divider (battery sense, ignition sense, the bus receiver dividers) is placed whole at the ADC or comparator pin it feeds. The measured rail or bus line is run to it. The high-impedance middle node stays a few millimetres long.

Reason: the owner pointed out that the battery sense track crossed half the board. The middle node of a 2M2 / 220k divider is high impedance, so every millimetre of it picks up switching noise. The rail side is low impedance and does not care how long it is. The earlier rule (first megohm at the connector) got this backwards and is withdrawn. The new placer treats it as a hard rule.

## Layout rebuilt from current loops (2026-12-10)

Cause of the owner's complaints (cramped switcher grounds, parts not turned to pack, limiter diode and transistor badly arranged, multiplexer and motion sensor near switching copper, GPS bias track under the antenna line, battery sense track across the board): the old placer put parts down one at a time in netlist order, each pulled toward pads already placed, with hand-typed cells for the regulators. Nothing in it knew where current flows, which nodes are noisy or sensitive, or that a divider belongs to its pin. Each complaint was then patched by another script.

New method:
- Rules come from the research report `reports/Mixed signal PCB layout rules.md` (sources in `research_notes/`). Main points: one unbroken ground plane, isolation by placement, small pulsed loops, ground by via at the pad, sensitive and high-impedance parts at their pins and away from switch nodes.
- `scripts/place_pcb.py` now only fixes the floor plan: connectors, modules, antenna-line parts, and block areas. Both buck regulators sit along the bottom edge next to the limiter, away from the motion sensor, clock, GPS and comparators.
- `scripts/optimize_pcb.py` (new) moves and turns all other parts together (simulated annealing, several runs, best kept). It scores the regulators' pulsed loops (input capacitor, VIN, SW, catch diode, ground) and output loops, which it finds from the netlist. It also scores vehicle-side chains, decoupling capacitors at their pins, dividers at the pin they feed, keep-out distances for sensitive parts, inductor spacing, nothing crossing an antenna line, and courtyard gaps (0.6 mm around power parts for ground vias, 0.75 mm at leadless parts). A final pass moves any part still too close to the nearest spot where it fits.
- `scripts/route_pcb.py`: ground vias are placed right after the antenna lines and before other signals, first within about 1 mm of the pad.
- `scripts/gnd_return_pcb.py` (new): two or three ground vias at each large ground pad of a power part.
- The GPS bias inductor's pad now sits on the antenna line itself (no stub).
- The first layout is kept as `archive/e39logger-2026-12-08-first-layout.kicad_pcb`.

The keep-out distances (QUIET in optimize_pcb.py) are estimates: no source gave a measured distance. A near-field probe scan and GPS signal-to-noise logging with each regulator on and off would settle them.

## Fuses moved off the board (2026-12-12)

Owner's decision, on Claude's recommendation. F1 and F2 (Littelfuse 01530007Z holders) are removed from the schematic and the board. The series diodes D1 and D9 now connect straight to the vehicle connector (nets VBAT_IN and VIGN_IN; VBAT_F and VIGN_F no longer exist).

Why:
- The wire needs an inline fuse at each tap anyway, and a 2 A fuse there protects the board as well as one on the board did.
- The only thing that needed a particular fuse on the board was the crowbar, and that was dropped on 2026-11-28.
- The two holders were the only through-hole parts besides the connectors, cost 2.80 EUR each, were 32 V parts on a line that sees up to 101 V, and set the 74 mm board height together with the connector.
- If a fuse ever has to open above its rating, it does so in an inline holder and not on the board.

What the board now depends on: an inline MINI blade fuse of 2 A on each 12 V feed, 3 A at most. The 1.0 mm vehicle-side tracks were sized for 2 A. A fault behind the limiter is held to a few amps by the limiter transistor, but a shorted part in front of it (D1, C1, C2) is cleared by the inline fuse alone. The top silkscreen says so next to the connector, and so do the README and the note on J1 in the schematic.

Done on the board: both holders deleted, the diode anodes joined to the connector pours on layer 4, pours refilled. Rule check: no new findings (the one open +3V3_BUCK connection was there before). Not done: the board was not placed again. The two holder sites at the left edge are empty, D1 and D9 sit where they sat behind the fuses, and the outline is still 126 x 74 mm. Moving them to the connector and shrinking the board belongs to the layout rebuild; `place_pcb.py` no longer anchors the fuses. `archive/e39logger-placed.kicad_pcb` still contains F1 and F2 and must be regenerated before the router is run from it.

The earlier fuse studies (`blocks/01-power-input.md`, `blocks/07-crowbar.md`, `review-response.md`) are kept as written. Their fuse data (I2t, voltage rating, the 58 V MINI type) applies unchanged to the inline fuse.

## Vehicle connector split in two (2026-12-12)

Owner's decision, on Claude's recommendation. The single 10-way header is replaced by two Molex Micro-Fit 3.0 right-angle headers with different pin counts, so they cannot be swapped:

| Ref | Part | JLCPCB | Pins |
|---|---|---|---|
| J1, power | 43045-0600, 2 x 3 | C127367, 26,591 in stock | 1 battery, 2 ignition, 3 and 6 ground, 4 and 5 not connected |
| J8, buses | 43045-0800, 2 x 4 | C122422, 7,381 in stock | 1 CAN high, 5 CAN low, 2 I-bus, 6 K-bus, 3 D-bus, 7 and 8 ground, 4 not connected |

Mating housings 43025-0600 (C293525) and 43025-0800 (C127351), crimp terminals 43030-0001. Stock read from the JLCPCB parts search on 2026-12-12. The 2 x 2 header first proposed for power (43045-0400) had no stock on either listing, which is why power uses the 2 x 3.

Why two and not one per bus: the power harness and the bus harness are separate cable runs, the pins that see the load dump are no longer beside bus pins, and each can be unplugged alone. One connector per bus was rejected: I-bus, K-bus and D-bus would be three identical one-wire connectors, and plugging the D-bus lead into the wrong one would put the board's only transmitter on a read-only bus.

## Layout redone on a smaller outline (2026-12-12)

With the fuse holders gone the outline goes from 126 x 74 to 120 x 74 mm. The height stays: the right edge (three antenna jacks, USB, SIM) needs it.

Owner's rules for this pass:
- The power header sits bottom left, the bus header top left, far apart.
- Everything on the car's 12 V before the limiters (both feeds) sits in one corner beside the power header (`DIRTY` in `scripts/place_pcb.py`). An isolation gap runs along the corner's two inner sides, with ground vias on the far side (`scripts/gap_pcb.py`). The gap is cut in the pours of the top layer, layer 3 and the bottom layer. Layers 2 and 5 and the supply pours on layer 4 stay whole, because the nets that cross the gap need their return path under them.

`scripts/optimize_pcb.py` changed with it:
- The annealing runs are separate processes run side by side (8 runs by default), the best is kept.
- Block areas are no longer hand-typed walls. Each block has a region sized from its parts that moves and changes shape during the search; a part outside its region and overlapping regions cost points. `AREAS` in `place_pcb.py` is only the starting point. The board edge, the mounting holes and the unfiltered corner remain hard limits.

What it took to get a routable placement (all in `scripts/place_pcb.py` unless noted):
- **Both buck regulators are fixed, hand-designed cells again** (`buck()`, `BUCK_CELLS`). The search left their input capacitors, catch diode and inductor 6 to 20 mm from the IC, and the router then could not lay the 1 mm supply tracks. In the cell the input capacitor, VIN, SW and the diode form one loop directly above the IC, the bootstrap capacitor sits between BOOT and SW, and the inductor and output capacitors follow to the right. U4 (modem supply) is at (58, 47.5), U2 (3.3 V) at (58, 64.5). The search holds these parts still.
- **Part-free channels** (`CHANNELS`): strips below and on both sides of the processor module and between the modem and the USB socket that the search must keep empty, so the pin rows can be escaped. Before this, the clock chip and a capacitor boxed in the module's left pin column.
- The unfiltered corner is `DIRTY = (0, 40, 46, 74)`; its parts must sit inside `DIRTY_AREA`.
- `scripts/route_pcb.py`: a pad that could not be reached is no longer used as the aiming point for the rest of its net; a net whose starting pad is shut in starts from another pad; the run stops after the heavy-net phase if more than 3 heavy supply connections fail (that is a placement fault, `--carry-on` overrides); each phase prints the elapsed time. A full run takes 10 to 17 minutes.

Result on `e39logger.kicad_pcb`: 120 x 74 mm, 204 footprints, 2,916 track pieces, 1,116 vias (843 on ground). The router left 3 connections open (USB D- at the socket's second pin, one 3.3 V pad of the IMU, the LED pin); the supply pour steps left 4 more where a pour replaced a track. All were closed: the USB pin by a via beside the pad and a 2 mm link on layer 3, the rest by `route_pcb.py --join --keep`. That mode laid 32 vias within 0.5 mm of an existing via of the same net; each pair was merged into one afterwards. Isolation gap: 1.0 mm wide, 82 mm long, 26 ground vias added along its clean side (7 spots already had one, 9 are blocked by tracks crossing the gap). Ground stitching is on a 3 mm grid.

Rule check (KiCad 10, all severities): 0 open connections, no short, clearance or courtyard finding. Left: 2 thermal-relief notes (ground pad 9 of U4 on layer 3 and pad 6 of J1 on layer 4; both pads are joined to the ground planes on layers 2 and 5) and 2 silkscreen-to-edge notes from the USB socket's own outline, which overhangs the edge by design. The earlier 126 mm board had 4 thermal-relief notes, 8 dangling vias and about 150 silkscreen notes.

Known loose ends: the two headers J1 and J8 have no 3D model, so they show as outlines in the renders. `finish_pcb.py` without `--stitch` must not be run after the supply pour steps: its tidy pass removes track ends that finish on a pour (it took 211 pieces and opened 10 connections when tried; that run was discarded). The production files in `fab/` are from the earlier layout.


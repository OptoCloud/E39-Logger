# e39logger: layout rules

Written 2026-12-07 from three sources: the owner's layout practice on the sister board (`..\upsbridge\docs\REPORT.md`), the datasheets in `docs/datasheets`, and an online search of that date. Each rule says where it comes from. "Not found" items are listed at the end and are not to be treated as settled.

`scripts/place_pcb.py` applies the placement rules. `scripts/route_pcb.py`, `scripts/finish_pcb.py` and `scripts/pour_pcb.py` (supply pours on layer 4, outer layers ground only: owner's rule) apply the routing rules they can (layers, widths, clearances, vias, ground). What they leave for a hand pass is listed under "Routing" in `docs/design-decisions.md`.

## 1. Stack and planes

| Rule | Source |
|---|---|
| Layer 2 is one unbroken ground plane. No tracks on it, no cuts under signals, under the switch nodes or under the inductors. | upsbridge rev D. TI SNVA638A (a cut ground under the high-current path cost 6 dB). Wyatt, Signal Integrity Journal (solid plane under the inductor measured better than a cut-out). |
| The other inner layer carries supply islands (V_LIM, 3.3 V, switched 3.3 V, modem 3.8 V), ground elsewhere. Each island is one piece and is entered through vias beside the pads. | upsbridge, 2026-11-25 |
| Decoupling capacitors join their pins on the top layer, not through the planes. | upsbridge |
| Neighbouring pads of one net are joined by solid copper blocks. Ground pours join surface-mount pads solidly. Thermal spokes only on through-hole pins. | upsbridge, 2026-11-25 |
| A via may touch the edge of a pad. The hole is never under a small part's pad. On big ICs a via may sit in a ground pad. | upsbridge (0603 parts tombstone when an open via wicks solder) |
| Ground stitching: a ring of vias at each mounting hole, a fence along the edges, a grid elsewhere. The pour runs up to the holes. | upsbridge rev D |
| Every signal that changes layer gets a ground via next to its via. | General practice, unsourced |
| Teardrops on, drawn last. | upsbridge |

**Six layers** (owner's decision, 2026-12-07, stack in `docs/design-decisions.md`). The plan had been 4. JLCPCB states that a track cannot pass between the pads of a 0.5 mm pitch BGA (it needs 0.27 mm, the gap is 0.25 mm) and recommends 0.25 mm pads with filled vias in the pads. Filled via-in-pad is free on 6 layers and up and charged on 4 layers (price not found). The eMMC is such a part. See section 7. With six layers the first rule applies to layers 2 and 5, and the supply islands are on layer 4.

## 2. Decoupling

| Rule | Source |
|---|---|
| Every part sits next to the pin it serves. The smallest capacitor is nearest the pin. | upsbridge |
| A decoupling capacitor is placed for its ground pad as well as its supply pad: both within a few mm of the IC's own pins. | TI SNVA021C: IC, input capacitor, output capacitor and diode grounds close together |
| Processor module: 22 µF and 100 nF at the 3V3 pin. Supply track 0.6 mm or wider, two vias per layer change. | Espressif datasheet p16, hardware design guidelines |
| eMMC: VCCQ 100 nF + 1 µF + 4.7 µF with the 1 µF nearest ball C6, VCC 220 nF + 4.7 µF, VDDI 100 nF + 2.2 µF at ball C2. | Swissbit EM-10 application note p7 and p10 (Samsung's own sheet gives no values in text) |
| Motion sensor: 100 nF + 10 µF on VDD, 100 nF on VDDIO. | ST DS15066 table 1 |
| Modem: each supply branch (VBAT_BB pins 32, 33 and VBAT_RF pins 52, 53) gets about 100 µF plus 100 nF, 33 pF and 10 pF at the pins. | Quectel hardware design p34 to 35 |
| CAN transceiver: capacitors at VCC and VIO, close to the pins. | NXP AH1014 p84 |
| Clock chip: 100 nF close. | Micro Crystal application manual p140 |

Result of the placement of 2026-12-07 (supply pad of the capacitor to the supply pin): 100 nF parts 1.3 to 2.5 mm, regulator input and output capacitors 2.1 to 2.5 mm, bulk capacitors 3 to 6 mm. Exception: the eMMC, whose supply balls are inside the ball field, 6 to 7 mm from the nearest spot beside the package.

## 3. Buck regulators (LMR14030-Q1, both identical)

| Rule | Source |
|---|---|
| Input capacitor as close as possible to VIN and GND. Add 100 nF right at the pin. | TI datasheet p20, p22 |
| The loop input capacitor, VIN pin, SW pin, catch diode, back to the capacitor's ground is the one that radiates. Keep it as small as it will go. | TI SNVA638A p4 |
| Inductor close to SW. Output capacitors at the inductor's output pad. | TI datasheet p22 |
| Feedback resistors at the FB pin. The sense track from the output stays away from SW and the inductor. | TI datasheet p22, SNVA021C |
| BOOT capacitor directly between pins 1 and 8. | TI datasheet p11 |
| 0.4 mm of track width per ampere at least, one via per 200 mA. | TI SNVA021C p2 |
| Thermal vias under the pad at about 1 mm pitch, 0.3 mm drill. | TI SLUA271C p7 |

Both regulators use the same cell in `place_pcb.py`. Measured: diode anode to input capacitor ground 2.8 mm, 100 nF to VIN 2.1 mm, feedback node 1.6 x 2.2 mm.

## 4. Supply tracks

| Path | Current | Width on the top layer |
|---|---|---|
| Vehicle connector, diode, limiter | 2 A inline fuse (3 A at most) | 1.0 mm (0.8 mm gives 10 K rise at 2 A) |
| V_LIM to the regulators | up to 1 A | 1.0 mm, or the inner island |
| Regulator switch node to inductor | 2 to 3 A | filled copper, as short as the cell allows |
| 3.3 V output | up to 2 A | inner island, 0.8 mm at least on top |
| Modem supply | 1.7 A typical, 2.5 A peak, at most 400 mV drop in a burst | VBAT_BB 2 mm, VBAT_RF 2.5 mm, star from the regulator output, or an island |

Widths for 10 K rise are from the IPC-2221 formula as computed by the search (constants from memory, not checked against the standard). On the 0.5 oz inner layers the same formula asks 4 mm for 2 A, which is why supplies there are islands and not tracks. One 0.3 mm via is good for roughly 1.5 A by the same formula: two vias for anything above 1 A.

JLCPCB copper: 1 oz outer, 0.5 oz inner by default.

## 5. Vehicle side

| Rule | Source |
|---|---|
| Protection parts sit at the connector, in line, with no vias or stubs before them. Copper before the protection is kept away from everything behind it. | TI SLVA680A p4 to 7 |
| A divider belongs to the pin it feeds, not to the rail or line it measures. All its parts (top resistor, bottom resistor, filter capacitor) sit at the comparator or ADC pin, so the high-impedance middle node is a few millimetres long. The long run, if any, is on the measured side: a supply rail or bus line, which is low impedance and picks up nothing that matters. Battery sense (VBAT_SENSE): the 2M2 top resistor takes V_LIM through a via to the layer 4 pour beside it, or a thin inner-layer V_LIM track with vehicle clearance; never a cross-board VBAT_SENSE track. The same applies to ignition sense and the bus dividers. This replaces the earlier rule that put the first megohm of each bus divider at the connector: that rule made the whole run to the comparator a high-impedance node. | Owner's review 2026-12-10, coupling into high-impedance nodes (I = C dv/dt) |
| The 1 kohm CAN resistors sit at the connector. | This design |
| Clamp ground goes straight into the plane with a via at the pad. | TI SLVA680A p7 |
| 100 V transient: 0.13 mm is enough under solder mask, 0.6 mm between bare pads (IPC-2221B table 6-1, read from a secondary copy). The vehicle net classes use 0.3 mm, set by the SOT-89 transistor's own pads. | IPC-2221B |
| CANH and CANL run together as a pair. The TVS is nearest the connector. | NXP AH1014 p78, p84 |
| Megohm divider nodes are as small as possible. A guard ring is possible but not planned. Leakage on a damp board is the risk: clean flux, and consider coating. | TI TLV7031 datasheet p27, Microchip, Analog Devices |
| The limiter transistor's heat in a load dump goes into its tab and the copper directly under it. Copper further away does nothing in 400 ms. | Littelfuse datasheet (thermal impedance at 0.4 s is 0.9 of the steady value), own inference |

## 6. RF

Three lines, each ending in an edge-mount SMA jack. All three are placed as straight runs level with their jack.

| Rule | Source |
|---|---|
| **These widths are for the 4-layer stacks and must be read again for the 6-layer stack chosen.** 50 ohm on JLCPCB's JLC04161H-7628 stack (0.21 mm from the top layer to layer 2): plain microstrip 0.36 mm, or 0.31 mm with ground 0.2 mm either side. On the 3313 stack: 0.15 mm. | JLCPCB impedance calculator, run 2026-12-07 |
| Order with material "FR-4 TG155": the calculator assumes it, the default material is different. Standard impedance tolerance is 20 % and free. | JLCPCB stack-up help page, gsuberland stack-up list |
| Under the jack's centre pad, cut layer 2 away (pad plus 0.6 mm) so the wide pad is not a 14 ohm lump. A measured example on this same stack: 0.33 mm track, 0.15 mm gap, 1 mm centre pad, vias every 2.5 mm, better than 26 dB return loss to 4.5 GHz. | R. Ruark, "A decent SMA transition", and Altium |
| Ground both sides of the line with a via fence, vias at least two track widths from the line, no thermal spokes on RF grounds, ground stubs end in a via. | Quectel p67, ST AN5407, u-blox integration manual p80 |
| Nothing crosses or runs parallel on the layer below. | Quectel p67 |
| Modem antenna line: a pi network is reserved (series 0 ohm, two shunt capacitors not fitted). Quectel's reference design for the EU variant fits 100 pF in the series position. | Quectel hardware design p65, reference design p12 |
| GPS: bias through 10 ohm and 27 nH from VCC_RF, DC block in line. RF_IN stands 0 dBm at most. u-blox recommends an extra SAW filter in designs with a cellular transmitter. The active antenna normally contains one. | u-blox integration manual appendix C, p77 |
| GPS and LTE antennas as far apart as possible. The jacks are 12 mm apart: the separation has to come from where the antennas on their cables are mounted. | u-blox integration manual p79 to 80 |
| Component pads in an RF line should match the line width. | ST AN5407 p20 |

Open on RF: the Wi-Fi path goes from the module through a short cable to a U.FL socket on the board and 9 mm of track to its jack. A U.FL pigtail straight to a panel-mount jack would drop the socket, the track and one jack. No source said which is usual.

## 7. eMMC

| Rule | Source |
|---|---|
| Pads 0.25 mm, not solder-mask defined, mask opening 0.35 mm. | Swissbit EM-10 note p6 |
| Balls marked NC may be routed through. Balls marked RFU may not. | Octavo eMMC note p4, Swissbit p11 |
| Used balls: DAT0 to 3 at A3, A4, A5, B2. CMD M5, CLK M6, reset K5, VDDI C2. | Samsung datasheet p5 |
| 50 ohm, under 50 mm, clock to data within 6 mm, no layer change, ground beside the clock. | Swissbit p4 to 5, Espressif layout guide |
| Clock series resistor near the processor. | Micron TN-FC-35 (seen as a search extract only) |
| JLCPCB assembles 0.5 mm BGAs in the economic service and X-rays them at no charge. | JLCPCB assembly capabilities |

The four data balls are in the outer two rows and escape outward. Clock, command, reset and the supply balls are inside the field and need a via each. That is why the board has six layers: filled vias in the pads.

## 8. Other parts

| Part | Rule | Source |
|---|---|---|
| Motion sensor | No tracks or vias on the top layer under it. More than 2 mm from a screw, 10 mm from connectors, away from hot parts. Ground by a track, not a pour. | ST TN0018 p9 to 14, p22 to 25 |
| Clock chip | Thermal spokes on its plane pads. Board separation by router can break the crystal: keep it away from the edge. | Micro Crystal application manual p145, p152 |
| USB | Protection part at the socket, in line. D+ and D- as a pair, 90 ohm (0.29 mm tracks 0.2 mm apart on the 7628 stack). | TI SLVA888C, Espressif, JLCPCB calculator |
| SIM | Away from RF and the modem supply. Ground between clock and data. 100 nF at the holder. | Quectel p54 |
| Large capacitor, inductors | The 100 µF hybrid capacitor exists in a vibration-proof version with a different footprint. The inductor weighs 3.4 g and is rated 30 g. | Panasonic ZA datasheet p1, TDK |

## 9. JLCPCB limits used

Track and gap 0.09 mm minimum on multilayer. Via 0.3 mm hole with 0.45 mm pad is the smallest without surcharge. Copper to routed edge 0.2 mm. Assembly: component bodies 2.5 mm from the edge by their terms (connectors overhang by nature and are not covered by any statement found). Edge rails and fiducials are needed for standard assembly and JLCPCB adds missing ones. Through-hole parts are hand soldered for a small fee.

The project rules in `scripts/board_rules.py` are a step inside these.

## 10. Not found

- Whether JLCPCB will fit the edge-mount SMA jacks, and their rule for parts that overhang the edge.
- The price of filled via-in-pad on 4 layers.
- Any example of a 0.5 mm pitch eMMC built at JLCPCB on a standard 4-layer board.
- A figure for the copper area a TO-263 needs for a 400 ms pulse.
- A layout note for the TJA1027.
- Henry Ott's stack-up page and the Analog Devices stack-up article (not reachable).

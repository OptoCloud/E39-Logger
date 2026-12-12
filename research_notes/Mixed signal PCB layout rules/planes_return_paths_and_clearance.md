# Ground planes, return paths, partitioning, layer stack, decoupling and voltage clearance on a 6-layer board

Scope: general physics and rules for a 6-layer, 1.6 mm board with ~0.1 mm dielectric between each outer layer and its adjacent inner layer, mixing switching regulators, an MCU, RF modules (LTE up to ~2.7 GHz), slow vehicle buses and a 12 V automotive input.

Source-quality legend used below:
- "Fetched" = page retrieved and read during this research session.
- "Background (not retrieved)" = well-known published source cited from the researcher's prior knowledge; the page could not be fetched in this session (hottconsultants.com returned HTTP 403, analog.com timed out, learnemc "where does the current flow" page returned 404). Verify before quoting as authoritative.
- "Own calculation" = arithmetic done by the researcher from the cited formula.

## 1. Return current path, current density vs lateral distance, crossover frequency, and self-partitioning of a solid plane

### Takeaway
Return current flows on the path of least impedance: spread out by resistance at low frequency, concentrated directly under the signal trace (least loop inductance) above a crossover that sources place anywhere from ~1 kHz to ~500 kHz depending on geometry, with Bogatin's measured value ~10 kHz. With 0.1 mm dielectric, ~80% of high-frequency return current lies within +/-0.3 mm of the trace centreline (own calculation), so one solid plane naturally keeps HF returns of separate blocks apart; it does not do so for DC/low-frequency, high-current returns (switcher input/output DC, load currents), which spread and share common impedance.

### Cited Findings
- Bogatin, "The Case for Split Ground Planes", Signal Integrity Journal, 21 Feb 2023 (fetched): below about 10 kHz the return current is set by resistance and spreads through the plane along the shortest paths, independent of the signal route; above about 10 kHz it is set by loop inductance and flows directly beneath the signal trace. Measured with a coax shunt experiment, 60 mA sine swept 1 kHz to 10 MHz; shunt current fell with a 1-pole response above ~10 kHz. https://www.signalintegrityjournal.com/articles/2982-the-case-for-split-ground-planes
- Same article: on an inductive-crosstalk board, mutual inductance was ~0.4 nH with no gap in the return plane and ~0.25 nH on the far side of a gap; Bogatin calls the reduction small, i.e. a split buys little isolation. https://www.signalintegrityjournal.com/articles/2982-the-case-for-split-ground-planes
- Crossover estimates disagree: RF Essentials glossary gives f ~ R/(2 pi L) with practical transition 50 kHz to 500 kHz on FR-4 (https://rfessentials.com/resources/rf-glossary/current-return/); an EEVblog forum post says 10 to 100 kHz (https://www.eevblog.com/forum/eda/ground-planes-loops-and-traces/); a Medium analysis by A. Kuehne finds reactance equals resistance near 1 kHz for its geometry (https://medium.com/@andre.kuehne_67586/pcb-return-paths-visualized-622bb952e1ac); TI Precision Labs "Crosstalk on PCB layouts" says return current follows beneath the trace above about 100 kHz (https://www.ti.com/content/dam/videos/external-videos/ja-jp/9/3816841626001/6307563213112.mp4/subassets/crosstalk-on-pcb-layouts-presentation-quiz.pdf). Search-result summaries, not all fully read.
- Background (not retrieved): Howard Johnson, "High-Speed Digital Design" (Prentice Hall, 1993), section on ground planes, gives the microstrip return-current density at lateral distance D from the trace centreline, trace at height H above the plane: J(D) = (I0 / (pi H)) * 1 / (1 + (D/H)^2). Also sigcon.com newsletter articles on return paths, https://www.sigcon.com/ . The same Lorentzian form is used by Altium/Zach Peterson articles (e.g. https://resources.altium.com/p/what-return-current-path-pcb, fetched only as a search snippet).
- Own calculation from Johnson's formula: fraction of return current within +/-D is (2/pi) * atan(D/H). Within +/-1H: 50%; +/-3H: 79.5%; +/-5H: 87.4%; +/-10H: 93.7%; +/-20H: 96.8%. With H = 0.1 mm (this stackup, outer layer to adjacent plane): 80% within +/-0.3 mm, 94% within +/-1 mm, 97% within +/-2 mm.
- Own calculation: plane spreading inductance is about mu0 * h; mu0 = 1.257 nH/mm, so for h = 0.1 mm a plane-pair "square" is ~0.126 nH/sq. This matches Bogatin's commonly quoted rule of ~32 pH/sq per mil of dielectric (background, "Signal and Power Integrity Simplified", Prentice Hall); 0.1 mm = 3.94 mil gives ~126 pH/sq.
- TI SLYT512 (search hit, not read in full) recommends one ground plane partitioned into analog and digital regions rather than a split: "It is always preferable to use only one ground plane." https://ti.com/lit/pdf/SLYT512

### Inferences
- Crossover is not a universal constant: it is R/(2 pi L) of the specific loop pair (trace-over-plane loop vs. the alternative low-resistance plane path). Thin dielectric lowers the under-trace loop inductance, so returns lock under the trace at lower frequency and more tightly. Use "above ~10 kHz the return follows the trace" (Bogatin, measured) as the design assumption; treat anything slower (DC, mains-frequency, 50/60 Hz, slow PWM fundamentals of load currents) as spreading resistively.
- A solid plane self-partitions only for the HF/edge content. It does not partition: (a) DC and low-frequency load currents, e.g. a regulator's input current from the 12 V connector, the LTE module's ~2 A burst supply current at the 217 Hz GSM-type burst rate (the LTE burst figure is a general characteristic of cellular modules, not sourced here); (b) high-amplitude currents whose IR drop across the plane is comparable to an analog signal's resolution (common-impedance coupling); (c) currents forced to detour by cut-outs, via antipad fields or slots. The rule is therefore placement: put the source and the load of each high-current loop close together so their spreading region does not overlap sensitive circuits, rather than cutting the plane.
- For 0.1 mm dielectric, a guard distance of ~1-2 mm (10-20H) between unrelated HF routes on the same plane reference already captures >94% of the return current; "3W"-type spacing rules become very easy to meet.

### Gaps
- Could not retrieve Johnson's or Ott's original pages to quote the formula verbatim with page number; LearnEMC "where does the current flow" page URL returned 404.
- No source found giving a crossover frequency computed specifically for 0.1 mm dielectric.

## 2. Split planes versus one solid plane with partitioning; trace crossing a gap; when gaps/moats are justified

### Takeaway
Modern consensus (Bogatin, TI, ADI, Ott, Clemson/Hubing) is: one continuous ground plane, partition by placement, never route a signal across a gap in its reference. Splits are justified only for galvanic isolation / safety barriers, or for a gap that runs parallel to (never crossed by) any signal. "Split AGND/DGND under the ADC" is legacy advice tied to older multi-board / single-ADC systems and is folklore for a single-board design with an MCU.

### Cited Findings
- Bogatin (fetched, SI Journal 2023): a split is justified only when the gap runs parallel to the signal path and return currents never cross it; the only possible benefit is reducing minor resistively coupled crosstalk. Any signal crossing a split creates reflections, ground bounce and EMI. https://www.signalintegrityjournal.com/articles/2982-the-case-for-split-ground-planes
- Clemson CVEL EMC FAQ (Hubing group), search snippet: "Never route a trace over a gap in the ground plane." https://cecas.clemson.edu/cvel/emc/FAQ/question-pcbdes04.html (page failed TLS verification on fetch; snippet only).
- Analog Devices, Analog Dialogue "What Are the Basic Guidelines for Layout Design of Mixed-Signal PCBs?" (search snippet; fetch timed out): "Over the years, splitting the ground plane between analog and digital has made sense but for modern mixed-signal devices, a new approach is recommended. Proper floor planning and separating signals should prevent any issues with noisy signals." https://www.analog.com/en/resources/analog-dialogue/articles/what-are-the-basic-guidelines-for-layout-design-of-mixed-signal-pcbs.html
- Altium (search snippet): "Crossing a split plane with a trace is bad because it increases inductance and complicates the path for the return current." If unavoidable, a capacitor, 0 ohm resistor or ferrite bridge next to the trace provides a return. https://resources.altium.com/p/splitting-planes-good-bad-and-ugly
- Cadence blog (snippet): if an H-shaped split is unavoidable, crossing traces should run only over the solid copper bridge. https://resources.pcb.cadence.com/blog/2021-should-you-ever-separate-analog-and-digital-ground-planes
- Design007 "Beyond Design: Split Planes - Reprise" (Barry Olney, snippet): use a pass-through gap in fences rather than splitting, since HF return follows the trace through the gap. https://iconnect007.com/article/123663/beyond-design-split-planesreprise/123666/design
- Disagreement: a 2008 "Dashboard" article (electro-tech-online mirror, snippet) says if an ADC is present the split should run across the ADC (AGND/DGND per pinout) https://www.electro-tech-online.com/custompdfs/2009/01/dash_jan08_tech.pdf ; Altium's "How to Properly Ground ADCs" argues a uniform plane is best for most systems https://resources.altium.com/p/how-properly-ground-adcs
- Radiation from crossing a gap: Ken Wyatt demo reported by Hackaday, 15 Mar 2024 (fetched): copper-clad board, trace crossing a narrow slot vs over solid plane, H-field probe and current probe. Near the gap harmonics ~5 dB higher; common-mode current on a long conductor attached to the plane ~20 dB higher with the gapped trace. No board stackup or rise time stated. https://hackaday.com/2024/03/15/the-perils-of-return-path-gaps (video https://www.youtube.com/watch?v=D2cmAVK2ois)
- Clemson EMCS97 paper (snippet) frames gap crossing as added ground-plane inductance, with common-mode voltage (and radiation) rising proportionally. https://cecas.clemson.edu/cvel/pdf/EMCS97-177.pdf
- TI ADS1220 EMI tips (snippet): some current travels around a slot causing crosstalk into adjacent victim traces; the slot acts like an antenna. https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/73/ads1220-emi-tips.pdf
- A stitching capacitor across a gap reduces radiation but adds a resonance peak (snippet, paper at https://par.nsf.gov/servlets/purl/10465871 ). Plane resonances coinciding with harmonics can raise emissions 5 to 15 dB (snippet, same search).
- Background (not retrieved): Henry Ott, "Electromagnetic Compatibility Engineering" (Wiley, 2009), ch. 16-17, and hottconsultants.com tech tip "Partitioning and Layout of a Mixed-Signal PCB" ( https://www.hottconsultants.com/techtips/split-gnd-plane.html , HTTP 403 in this session): advocates one ground plane with partitioning; if a split is used, connect at one point and route all crossing signals over that bridge; the "split ADC" advice applies to a single ADC with low digital current. Analog Devices MT-031 "Grounding Data Converters and Solving the Mystery of AGND and DGND" ( https://www.analog.com/media/en/training-seminars/tutorials/MT-031.pdf , timed out): AGND and DGND pins of a converter tied together to the analog plane at the chip; ground plane should be as continuous as possible. Keith Armstrong (EMC for PCBs series, cherryclough.com) and Rick Hartley talks also hold "one solid plane, partition by placement".

### Inferences
- Rule for the script: one unbroken GND plane on every inner ground layer; no cuts, slots or moats in GND. Partition by floor-planning: 12 V input/protection and switchers at one end/edge, RF modules with their own region and antenna feed at the board edge, MCU and logic central, bus transceivers at the connector edge.
- Legitimate gaps at these voltages: (a) the keep-out around antenna feed/matching as required by the RF module vendor (antenna clearance, not a ground split); (b) creepage/clearance cut-outs around nets that cross a galvanic isolation barrier (none needed in a non-isolated 12 V logger); (c) copper pull-back from board edge for manufacturing. None of these is "ground isolation".
- Moats around the 12 V input region are folklore at 12-50 V: the IPC clearances (section 7) are sub-millimetre, so no slot is warranted for voltage reasons.

### Gaps
- Original peer-reviewed measurement of radiated-emission increase (dB) vs gap geometry and rise time was not retrieved; the 20 dB figure is a demo, not a controlled study.
- Could not verify Ott's and MT-031's exact wording this session.

## 3. Layer stack principles

### Takeaway
Every signal layer should be adjacent to a solid reference plane (preferably GND) over thin dielectric; power and ground planes should be closely coupled as pairs. With 0.1 mm outer prepregs, L1 and L6 couple extremely tightly to L2 and L5, so L2 and L5 should be solid GND. Signals referenced to a power pour, or routed over a boundary between split supply pours, need their return to jump planes through decoupling capacitance and should be avoided for fast edges.

### Cited Findings
- LearnEMC decoupling tutorial (Hubing, fetched): "If the planes are very close (e.g., less than 0.5 mm), the plane inductance is negligible"; "If the power plane pairs are very closely spaced (e.g., less than 0.1 mm apart)" copper loss damps plane resonances significantly; widely spaced planes are 1 mm or more. https://learnemc.com/decoupling
- Spilma guide "Return current paths" (search summary): a via moving a signal between layers moves its return, which must cross between the two reference planes via a nearby stitching via or plane-pair capacitance; for GND-to-power transitions a stitching capacitor is the only fix. https://www.spilma.com/en/guides/return-current-paths
- Own calculation: parallel-plate capacitance for 0.1 mm FR-4 (er ~4.3) is e0*er/d = 38 pF/cm^2. For a plane pair separated by the ~1 mm core of a 1.6 mm 6-layer stack, it is ~10x less (~3.8 pF/cm^2). This is why a power layer only gives a useful HF return when it is tightly coupled to GND.
- Background (not retrieved): Ott, EMC Engineering, ch. 16 "Printed circuit board layout and stackup" lists objectives: (1) signal layer always adjacent to a plane; (2) signal layers tightly coupled to their planes; (3) power and ground planes closely coupled; (4) high-speed signals buried between planes; (5) multiple ground planes. For 6 layers he favours SIG / GND / SIG / SIG / PWR(or GND) / SIG or SIG/GND/PWR/GND/SIG/SIG variants and notes no 6-layer stack meets all objectives. Bogatin, "Signal and Power Integrity Simplified" 3rd ed. (Prentice Hall, 2018): reference changes must be accompanied by return vias; adjacent signal layers should route orthogonally.

### Inferences
- Recommended for this board (inference): L1 SIG/components, L2 GND (solid), L3 SIG + low-speed + local supply pours, L4 PWR pours tied to L3/L5 by caps or second GND, L5 GND (solid), L6 SIG/components. Both outer layers then see GND at 0.1 mm. An alternative "L3 GND, L4 PWR" pair is only valuable if their separating dielectric is thin; on a typical 1.6 mm 6-layer build with 0.1 mm outer prepregs the L3-L4 core is ~1 mm, so a PWR/GND plane pair there gives little capacitance (own calculation above).
- Supply rails as inner pours vs wide traces: pours lower DC resistance and inductance, but a pour that sits under a signal acts as that signal's reference. Prefer supply pours on an inner signal layer next to GND (L3/L4), shaped so no fast signal on another layer references them, and never route a fast signal across the boundary between two supply pours. Wide traces are adequate for low-current rails (e.g. a 3.3 V MCU rail) when decoupling is local.
- Inner signal layers (L3/L4) are a stripline sandwich between L2 and L5 only if L4/L3 is not itself a plane; when routing on L3 adjacent to L4 routing, run them orthogonal.

### Gaps
- No fetched source gives numeric crosstalk or emission penalties specifically for "signal adjacent to power plane" versus GND.

## 4. Layer changes and return vias

### Takeaway
When a signal changes layers and its reference plane changes, place a return (GND stitching) via adjacent to the signal via, roughly within 0.5-1.3 mm, when the reference changes between two GND planes; when it changes between GND and a power plane, a stitching capacitor near the via is needed. It matters for edges of ~1 ns (knee ~500 MHz) and USB full speed; it is irrelevant for I2C, CAN, K-line and similar slow buses except for EMC of their harmonics.

### Cited Findings
- Return via distance is not standardised: "Put one stitching via within 50 mil (1.27 mm) of each signal via"; "Every signal via has a stitching via within 0.5 mm, or within 0.38 mm above 10 GHz"; "keep the ground via within about 50 to 100 mil". Vendor blogs: AtlasPCB https://www.atlaspcb.com/blog/signal-return-path-ground-via-stitching-high-speed-pcb/ , UGPCB https://www.ugpcb.com/news/pcb-tech/electronic-design/high-speed-signal-layer-transitions-the-science-of-return-vias-in-pcb-design/ , Aivon https://www.aivon.com/blog/pcb-design/fr4-pcb-ground-via-placement-best-practices-for-signal-integrity/ (search summaries; vendor-quality sources).
- GND-to-PWR reference changes: stitching capacitor "within 50 mil of the signal via, with at least two vias from each end to the corresponding plane" (Spilma, search summary). https://www.spilma.com/en/guides/return-current-paths
- Background (not retrieved): Johnson, High-Speed Digital Design: knee frequency F_knee = 0.5 / Tr (10-90%). USB 2.0 specification: full-speed driver rise/fall 4 to 20 ns. I2C-bus specification UM10204 (NXP): Fast-mode tr max 300 ns. CAN transceivers (e.g. TJA1051 datasheet, in docs/datasheets) are slope-limited to tens of ns.
- Own calculation from F_knee = 0.5/Tr: 1 ns edge -> 500 MHz; USB FS 4 ns -> 125 MHz; I2C 300 ns -> 1.7 MHz; CAN ~50 ns -> ~10 MHz.

### Inferences
- Electrical length test (own calculation): a detour is negligible when well under 1/10 of the rise-time distance. In FR-4 (~6.7 ps/mm, i.e. ~150 mm/ns) a 1 ns edge spans ~150 mm, so a return via within ~1 mm is ample; the bigger concern is radiation/EMC (loop area and plane-cavity excitation) rather than SI.
- Rules: (a) fast nets (SPI clocks, SDIO/UART at MHz, USB, RF control and any trace to RF modules) changing between L1 and L6: one GND via within 1 mm of each signal via (both L2 and L5 are GND so a GND via joins both references); (b) avoid L1->L3/L4 transitions where the new reference is a power pour; if unavoidable, a 100 nF cap within ~1.3 mm bridging that pour to GND; (c) slow buses (I2C, CAN, K-bus/I-bus, LIN-like) need no dedicated return via, but still benefit from a nearby GND via (cheap, and the general stitching grid will supply one).

### Gaps
- No fetched peer-reviewed source quantifying emission increase vs return-via distance at 1 ns edges.

## 5. Decoupling: charge store limited by loop inductance; via and mounting inductance

### Takeaway
A decoupling capacitor only helps up to the frequency where its connection (mounting) inductance dominates; LearnEMC targets 1-3 nH connection inductance to the nearest plane. With a GND plane 0.1 mm below the component layer, the dominant inductance is the pad-to-via trace and the via-to-via loop, not the via barrel: put a via right beside each pad (or via-in-pad), keep the two vias close, never share a via between a cap and an IC pin if it lengthens the loop, and use 2 vias per pad for bulk/high-current caps.

### Cited Findings
- LearnEMC decoupling tutorial (Hubing, fetched): high-frequency decoupling capacitors need connection inductance to the nearest plane "on the order of 1-3 nH"; example global cap with ~40 nH connection is effective only to ~16 MHz, local cap with 15 nH to ~87 MHz; vias at opposite ends of a pad have "approximately twice the inductance" of vias at the side of the pad; "Two identical capacitors in parallel have twice the capacitance and half the inductance of one capacitor"; provide "at least one local decoupling capacitor for each active device"; local caps typically 0.01 to 4.7 uF; global caps 1-10 times the sum of locals; with planes <0.5 mm apart plane inductance is negligible and "ALL the decoupling capacitors are global"; two local caps on one input should generally have the same nominal value to avoid strong parallel resonance. https://learnemc.com/decoupling
- All About Circuits "Via Configurations for Connecting Decoupling Capacitors" (search summary): a typical total inductance from cap pads to the power-ground plane pair is ~1.1 nH; placing vias close together with opposite currents lowered it to ~0.7 nH in one example; with appropriate spacing multiple vias give inductance roughly inversely proportional to the number of vias. https://www.allaboutcircuits.com/technical-articles/different-via-configurations-for-connecting-decoupling-capacitors/
- Missouri S&T (Scholars' Mine), "Optimizing Decoupling Capacitor Placement to Reduce Effective Inductance" (search summary): effective inductance increases as the plane pair is located deeper in the stackup. https://scholarsmine.mst.edu/cgi/viewcontent.cgi?article=7383&context=ele_comeng_facwork
- Vendor rules of thumb (search summaries, low authority): single via ~1.0 nH for 62 mil board 10 mil drill; ~1.1 nH for 1.6 mm board 0.3 mm drill; trace stubs ~1 nH/mm; via-in-pad ~0.3-0.5 nH. e.g. https://www.nextpcb.com/blog/decoupling-capacitor-placement-pcb , https://jlcpcb.com/blog/decoupling-capacitors-guide
- Background (not retrieved): Johnson via-inductance formula L = 5.08 h [ln(4h/d) + 1] nH (h, d in inches). Own calculation: full 1.6 mm via, 0.3 mm barrel: ~1.3 nH (agrees with the 1.1 nH vendor figure). From L1 to L2 at 0.1 mm the barrel contributes only a few tens of pH (formula is crude when h < d). Novak (e.g. DesignCon papers on capacitor mounting inductance, Samtec/Oracle) and Murata SimSurfing data show that mounting inductance, not the capacitor's intrinsic ESL (~0.3-0.5 nH for 0402/0603), dominates above ~100 MHz; not retrieved this session.

### Inferences
- Rules for the script: (1) each IC power pin gets a cap on the same layer, cap within ~1-2 mm of the pin, cap GND pad via directly beside the pad (side placement, not end), cap supply pad connected to pin with the shortest trace; (2) each GND pad of a cap gets its own via to L2 (thin dielectric makes the L2 connection very low inductance); (3) do not daisy-chain cap GND through a trace to a distant via; (4) for bulk caps on switcher input/output and the LTE module supply: 2+ vias per GND pad; (5) because L1-L2 at 0.1 mm is a very low-inductance return, "global" decoupling via planes works well on this stack; local loop on the component layer still matters for switcher hot loops.
- Switching-regulator hot loop (input cap - high-side switch - low-side switch/diode) should be closed on L1 over L2 GND with the input cap GND and the IC GND sharing a short copper path and several vias; the GND plane directly under it (0.1 mm) gives image-current cancellation. (Inference from the return-path physics above; not separately sourced in this session.)

### Gaps
- Could not retrieve Novak's or Murata's numbers on mounting inductance vs pad/via geometry, nor a source quantifying "via beside pad vs shared via" in nH.

## 6. Stitching vias for outer-layer pours

### Takeaway
Outer-layer copper pours should be GND only, stitched to L2/L5 on a grid no coarser than lambda/20 at the highest frequency of concern; for 2.7 GHz that is ~2.7-3.1 mm in FR-4 (own calculation), tighter (~1.5-2 mm) along RF lines and board edges. Unstitched or single-via islands must be removed.

### Cited Findings
- lambda/20 is treated as a maximum stitching pitch at the highest significant frequency; formula max spacing = c / (20 f sqrt(er_eff)); "lambda/20 is the upper limit, not the recommended value"; around high-speed traces lambda/8 to lambda/20; at 10 GHz in FR-4 (er ~4.2) lambda/20 ~0.73 mm. (Vendor blogs, search summaries: https://www.atlaspcb.com/blog/pcb-ground-plane-stitching-via/ , https://www.atlaspcb.com/blog/rf-via-stitching-ground-plane-isolation/ , https://tracewidthcalculator.com/ground-via-stitching-calculator/ , https://www.ltpcba.com/knowledge-base/pcb-assembly-knowledge/ground-plane-stitching-vias-spacing-return-path/ )
- Own calculation for 2.7 GHz: free-space lambda = 111 mm; er_eff 4.2 (stripline) -> lambda = 54.2 mm, lambda/20 = 2.7 mm; er_eff ~3.2 (outer microstrip/pour) -> lambda = 62 mm, lambda/20 = 3.1 mm; free space -> lambda/20 = 5.6 mm. lambda/10 at 2.7 GHz in FR-4 = 5.4 mm. For the third harmonic of a 1 ns edge (knee 500 MHz) lambda/20 is far larger (~15 mm), so the RF band sets the pitch.
- Background (not retrieved): Bogatin and Hartley both caution that unstitched copper fill (islands) can resonate and couple; Ott recommends edge stitching ("via fence") around the board perimeter on boards with outer ground fills.

### Inferences
- Rules: (1) outer GND pour stitching grid <= 3 mm everywhere, <= 1.5 mm along RF feed lines and the RF module footprint edges, row along the board perimeter at <= 3 mm; (2) delete any pour fragment with fewer than 2 stitching vias, or any thin finger longer than ~lambda/20 (2.7 mm) without a via at its tip; (3) no power pours on outer layers next to RF.
- Folklore flag: lambda/20 itself is a rule of thumb (no standard defines it); sources range from lambda/8 to lambda/20 and some use lambda/10. Choosing lambda/20 at 2.7 GHz is conservative.

### Gaps
- No primary (peer-reviewed or textbook) source for lambda/20 fetched; all numeric support is vendor blogs.

## 7. Voltage clearance (IPC-2221B Table 6-1), 12 V automotive transients, and input-stage order

### Takeaway
At 12 V automotive levels, IPC-2221B clearances are tiny: 16-30 V needs 0.05 mm internal, 0.1 mm external uncoated; 31-50 V (TVS-clamped transients) 0.1 mm internal and 0.6 mm external uncoated; 51-100 V (unclamped load dump/pulse amplitudes) 0.1 mm internal, 0.6 mm external uncoated. No slots or moats are warranted; set nets that can see unclamped transients (connector side of the TVS) to the 51-100 V class (or 101-150 V if unclamped load dump is in scope) and the rest to standard fab minimums.

### Cited Findings
- IPC-2221B Table 6-1 per EMA Design Automation reproduction (fetched), minimum mm, voltage DC or AC peak:
  - 0-15 V: B1 0.05, B2 0.1, B3 0.1, B4 0.05, A5 0.13, A6 0.13, A7 0.13
  - 16-30 V: B1 0.05, B2 0.1, B3 0.1, B4 0.05, A5 0.13, A6 0.25, A7 0.13
  - 31-50 V: B1 0.1, B2 0.6, B3 0.6, B4 0.13, A5 0.13, A6 0.4, A7 0.13
  - 51-100 V: B1 0.1, B2 0.6, B3 1.5, B4 0.13, A5 0.13, A6 0.5, A7 0.13
  - 101-150 V: B1 0.2, B2 0.6, B3 3.2, B4 0.4, A5 0.4, A6 0.8, A7 0.4
  - Columns: B1 internal conductors; B2 external uncoated, sea level to 3050 m; B3 external uncoated above 3050 m; B4 external with permanent polymer coating, any elevation; A5 external with conformal coating over assembly, any elevation; A6 external component lead/termination uncoated, sea level to 3050 m; A7 external component lead/termination with conformal coating, any elevation. https://www.ema-eda.com/ema-resources/blog/pcb-clearance-and-creepage-distance-table/
  - The 16-30 V row is corroborated by another search snippet (0.05 / 0.1 / 0.1 / 0.05 / 0.13 / 0.25 / 0.13). JLCPCB's guide gives B1/B2 0.15/0.15 mm at 51-100 V and 0.20/0.20 at 101-150 V and B4 0.10 mm (https://jlcpcb.com/blog/pcb-voltage-clearance-guide), which conflicts with EMA's B2 0.6 mm; JLCPCB appears less reliable here.
  - Conflict: the pcb-toolkit Rust crate (docs.rs, fetched) hardcodes "IPC-2221C (2023)" Table 6-1 values with different columns and numbers, e.g. 31-50 V: B1 0.10, B2 0.64, B3 0.64, B4 0.30, B5 0.13, A6 0.13, A7 0.40, A8 0.80; 51-100 V: B2 0.64, B3 1.50; 101-150 V: B1 0.20, B2 0.64, B3 3.20. https://docs.rs/crate/pcb-toolkit/latest/source/src/spacing.rs . This suggests IPC-2221C restructured the table (an extra column and 0.6 -> 0.64 mm rounding). Treat EMA's as the IPC-2221B values and verify against the standard ( https://www.electronics.org/TOC/IPC-2221B.pdf is only the table of contents).
- ISO 7637-2 / ISO 16750-2 levels as applied in TI SNOAA13 "TLV1805-Q1 EVM ISO testing results" (Feb 2019, fetched and text-extracted) for a 12 V system: pulse 1 Us -100 V, Ri 10 ohm, td 2 ms, tr 1 us; pulse 2a Us 37 to 50 V, Ri 2 ohm, td 0.05 ms; pulse 3a -100 V and 3b +100 V, 100 ns-class fast bursts; pulse 4 cranking dip; pulse 5b clamped alternator load dump (clamped at 38 V in that test); ISO 16750-2 reversed voltage -14 V for 60 s; overvoltage/jump start 24 V for 60 s; superimposed AC 2 Vpp, 10 Hz to 30 kHz. The input TVS on that EVM clamped pulses 1, 2a, 2b to about +/-33 V; 100 ns pulses 3a/3b were reduced to <2 V by input bypass capacitors. The note states older unclamped alternators can rise to 90 V or more. https://www.ti.com/lit/pdf/snoaa13
- ISO 7637-2:2011 no longer specifies pulses 4, 5a and 5b; load dump is now ISO 16750-2 test A (unsuppressed) and test B (suppressed), formerly 5a/5b; suppressed load dump is typically clamped between 32 V and 40 V in 12 V systems (search summaries of ADI "Load-Dump Protection for 24V Automotive Applications" https://www.analog.com/en/technical-articles/loaddump-protection-for-24v-automotive-applications.html and MPS "From Cold Crank to Load Dump" https://www.monolithicpower.com/en/learning/resources/from-cold-crank-to-load-dump-a-primer-on-automotive-transients ; MPS page did not render).
- Exact ISO 16750-2 test A Us range (commonly quoted 79-101 V for 12 V systems) and Ri / td were NOT confirmed in this session (see Gaps).

### Inferences
- Clearance classes for the script (own derivation from the EMA table): nets on the connector side of the TVS (raw battery, fuse, reverse-protection input) can see -100 V to +100 V microsecond pulses and possibly an unsuppressed load dump; use the 51-100 V row (internal 0.1 mm, external uncoated 0.6 mm, uncoated component leads 0.5 mm) or 101-150 V (0.2 / 0.6 / 0.8 mm) if unclamped load dump above 100 V is in scope. Downstream of the TVS (clamped ~33-40 V): 31-50 V row (0.1 / 0.6 / 0.4 mm). Below the regulators (<= 15 V): standard fab minimums. All of these are sub-millimetre: no slots, moats or plane cut-outs are warranted at these voltages. IPC Table 6-1 is defined for working/peak voltage; applying it to sub-ms transients is conservative.
- Input-stage order and placement principle: connector -> fuse -> reverse-polarity protection (series diode or ideal-diode MOSFET) and TVS -> bulk/filter -> regulators, all along a straight line at the board edge next to the connector. The TVS surge current (amps to tens of amps) must return to the connector ground pin through a short, wide path (multiple vias to L2 right at the TVS pad, TVS placed between the connector's supply and ground pins), so the surge loop does not flow through the area under the MCU or RF modules. Ordering note: a unidirectional TVS placed before a reverse-polarity diode conducts forward on reverse battery (clamping it and possibly blowing the fuse, which some designs intend); placing it after the reverse protection avoids that but then the reverse device sees the full positive transient. TI SNOAA13 uses an input TVS ahead of the reverse-current controller clamping both polarities to ~33 V (bidirectional behaviour). These ordering trade-offs are engineering background, not quoted from a fetched source.

### Gaps
- Could not retrieve the ISO 16750-2 test A/B tables (Us 79-101 V, Ri 0.5-4 ohm, td 40-400 ms are commonly cited but unverified here); the ISO PDFs on lisungroup.com and iteh were not read.
- No Littelfuse, Vishay or Nexperia app-note text retrieved on TVS layout; placement principle above is inference.
- IPC-2221B original table not accessed; values rely on a single third-party reproduction (EMA) with a conflicting IPC-2221C transcription.
- IPC-2152 (current capacity) was not researched in this session.

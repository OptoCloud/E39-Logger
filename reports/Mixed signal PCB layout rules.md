# Shrink the loops, keep the plane whole

Most of what decides whether a mixed-signal board with switchers, radios and sensitive analog parts works comes from three things: **keeping every fast current loop small and folded flat over an unbroken ground plane, keeping high-dv/dt copper small and away from high-impedance nodes, and placing blocks so that noisy and sensitive circuits never share space or return current**. Cutting the plane is not one of them. The sources agree that one continuous ground plane, partitioned by placement rather than by splits, moats or islands, is the right answer for a single non-isolated board. Measured data backs this: cutting the plane under a buck's high-current path cost 6 dB of radiated margin, and a solid plane under the inductor and switch node gave about 20 dB lower near field at 100 to 300 MHz. On the stack in question (0.1 mm from each outer layer to a ground plane), the physics is unusually forgiving. About 80 % of a fast return current flows within 0.3 mm of its trace, so return paths partition themselves, RF feeds need a solid plane only about 1 mm either side, and same-layer coupling is down about 40 dB at 1 mm spacing. The real risks are elsewhere. Femtofarads of stray capacitance into megohm nodes, switch-node edges whose harmonics reach GNSS frequencies, stubs on RF lines, and DC currents (which do not follow the trace) are where boards fail. The 12 V input needs sub-millimetre clearances only, so voltage moats are folklore. The report ends with a rule table an automated placer and router can apply directly.

A note on evidence. The research drew on TI, ADI, Würth and ST application notes, LearnEMC (Hubing), Bogatin's and Archambeault's measurements, Rick Hartley's RF seminar notes and some vendor blogs. Several textbooks (Ott, Johnson, Paul) and some ADI pages could not be read directly. Numbers marked **(researchers' calculation)** were computed by the research team from standard formulas, not quoted from a source. Some sources were reached only through search summaries, and those are flagged where it matters.

## Return current hugs the trace within 0.3 mm on this stack

Everything else in this report rests on one rule of physics: return current takes the path of least impedance. At low frequency that is the least-resistance path, which spreads across the plane. Above a crossover frequency it is the least-inductance path, which is directly under the forward conductor. Bogatin measured the crossover at **about 10 kHz** with a coax-shunt experiment, sweeping a 60 mA signal from 1 kHz to 10 MHz ([Bogatin, Signal Integrity Journal](https://www.signalintegrityjournal.com/articles/2982-the-case-for-split-ground-planes)). Archambeault's PEEC model shows the return following a U-shaped trace at 1 MHz even though that path is longer, and splitting between paths at 50 kHz ([Archambeault 2008](https://fabacademy.org/2022/labs/fct/students/ricardo-marques/images/week13/BruceArchambeault-ReturnCurrentPaths.pdf)).

Sources disagree on where the crossover sits, from about 1 kHz ([Kuehne](https://medium.com/@andre.kuehne_67586/pcb-return-paths-visualized-622bb952e1ac)) to 50 to 500 kHz ([RF Essentials](https://rfessentials.com/resources/rf-glossary/current-return/)). The disagreement is real but harmless. The crossover is R/(2 pi L) of a specific geometry, not a constant, and thin dielectric pulls it lower. A design can safely assume that anything faster than about 10 kHz follows its trace, and that DC, load currents and low-frequency currents spread through the plane resistively.

How tightly the return follows the trace depends on height above the plane. Johnson's microstrip current-density law, J(D) proportional to 1/(1 + (D/H)^2), was used through secondary sources such as [Altium](https://resources.altium.com/p/what-return-current-path-pcb) and was not read in the original. Integrating it gives the fraction of return current within plus or minus D as (2/pi) atan(D/H). With H = 0.1 mm that is **80 % within 0.3 mm, 94 % within 1 mm and 97 % within 2 mm (researchers' calculation)**. A solid plane therefore self-partitions fast edges: two blocks 2 mm apart already share almost no high-frequency return current.

What a solid plane does not partition is DC and low-frequency current. That includes regulator input current from the connector, load currents, and anything whose IR drop is comparable to an analog signal's resolution. The research team's inference is that the cure is placement, not cutting: put the source and load of each high-current path close together, so that its spreading region never overlaps a sensitive area.

Plane inductance on this stack is tiny. It is about mu0 times h, roughly **0.126 nH per square at 0.1 mm**, which matches Bogatin's commonly quoted 32 pH per square per mil of dielectric **(researchers' calculation)**. LearnEMC states that with planes closer than about 0.5 mm, plane inductance is negligible ([LearnEMC decoupling](https://learnemc.com/decoupling)).

### Four coupling mechanisms, and which ones distance cures

Interference needs a source, a path and a victim ([Würth ANP047c](https://we-online.com/components/media/o109027v410%20ANP047c_The%20Behavior%20of%20Electro-Magnetic%20Radiation%20of%20Power%20Inductors%20in%20Power%20Management.pdf)). On one board, almost every path is a near-field path. At 400 kHz the near-field boundary lambda/2pi is about 120 m, and even at 150 MHz ringing it is about 0.32 m **(researchers' calculation)**. So "radiation" between parts on the same board is really capacitive or inductive coupling.

Capacitive coupling puts a voltage of roughly j omega C12 times the victim impedance onto the victim. LearnEMC's worked example gives about -40 dB crosstalk at 50 MHz between 150 ohm wires 3 mm apart. Crosstalk rises in proportion to frequency, and "doubling RS2 would double the crosstalk" ([LearnEMC, Electric-Field Coupling](https://learnemc.com/electric-field-coupling)). C12 also "falls off rapidly once the separation exceeds the wire height above the plane" (same source).

The consequence is the most important placement fact in this report. **A megohm node is about 10,000 times more susceptible than a 100 ohm node to the same stray capacitance and dv/dt (researchers' estimate).** Inductive coupling, by contrast, depends on mutual inductance and source di/dt, not on victim impedance, so low-impedance loops such as crystal circuits and current sense are the H-field victims.

Distance works steeply against small magnetic sources. Würth gives the H-field of a loop source as falling at (1/r)^3, which means **each doubling of distance buys about 18 dB (researchers' calculation)**, once r is several times the source size ([Würth ANP047c](https://we-online.com/components/media/o109027v410%20ANP047c_The%20Behavior%20of%20Electro-Magnetic%20Radiation%20of%20Power%20Inductors%20in%20Power%20Management.pdf)).

Common-impedance coupling is different. Distance does not cure it. Return-path topology does.

### Layer stack: both outer layers against ground at 0.1 mm

Ott's stack-up objectives are reported second-hand and were not read in the original. They are that every signal layer sits next to a plane, signals couple tightly to their planes, and power and ground are closely coupled. LearnEMC adds that planes under 0.5 mm apart have negligible inductance, and that pairs under 0.1 mm apart get significant resonance damping ([LearnEMC decoupling](https://learnemc.com/decoupling)).

For a 1.6 mm 6-layer board with 0.1 mm outer prepregs, the research team infers this stack:

| Layer | Use |
|---|---|
| L1 | Components and signals |
| L2 | Solid GND |
| L3 | Signals plus local supply pours |
| L4 | Supply pours or a second GND |
| L5 | Solid GND |
| L6 | Signals and components |

With this stack both outer layers see ground at 0.1 mm. An L3/L4 power-ground pair across the roughly 1 mm core would give only about 3.8 pF/cm^2, against 38 pF/cm^2 for 0.1 mm FR-4 **(researchers' calculation)**. That pair would add little.

When a signal leaves a GND reference for a power-pour reference, its return must jump planes through capacitance. Spilma recommends a stitching capacitor within about 1.3 mm of the signal via in that case ([Spilma](https://www.spilma.com/en/guides/return-current-paths)). The simpler rule is not to let fast signals reference supply pours at all.

## Switching loops: the pulsed loop is the only one whose size matters

In a buck, only the loop of input capacitor, switch and catch diode sees current start and stop on every edge. TI's Maniktala puts it plainly: "it is the AC paths that are considered critical, whereas the DC paths are not. That is the only basic rule to be kept in mind, and from which all the others follow" ([TI AN-1229](https://www.ti.com/lit/an/snva054c/snva054c.pdf)). The inductor current is triangular and its rate of change is limited by the inductor, so the series inductance of the inductor-side traces is "essentially benign" ([Hegarty, TI SLYT682](https://www.ti.com/lit/an/slyt682/slyt682.pdf)).

The commutated current step is about **1.2 times load current at switch turn-off and 0.8 times at turn-on** ([AN-1229](https://www.ti.com/lit/an/snva054c/snva054c.pdf)). The consequences scale with inductance times di/dt. Hegarty notes that at 5 A/ns, **2 nH of loop inductance gives 10 V of overshoot**. The loop rings at 1/(2 pi sqrt(L C)), measured at 160 MHz in his example. Loop inductance drives broadband EMI in the 50 to 200 MHz range, and diode recovery drives the band above 200 MHz ([Hegarty](https://www.ti.com/lit/an/slyt682/slyt682.pdf)).

The research team's own numbers show the scale. **2 nH with 100 pF rings at 356 MHz, and 10 nH with 300 pF rings at 92 MHz. 3 A commutated in 3 ns through 5 nH overshoots by 5 V, which is 40 % of a 12 V rail (researchers' calculation).** The loop must therefore be measured in millimetres.

Switching frequency is not what matters at GHz; edge speed is. AN-1229 notes that transition noise "has nothing to do with the basic PWM switching frequency" ([AN-1229](https://www.ti.com/lit/an/snva054c/snva054c.pdf)). The research team used the standard trapezoidal-spectrum envelope to show why. With 5 ns edges the second corner of the spectrum sits near 64 MHz, and the envelope at 1.575 GHz is a further 56 dB down. With 1 ns edges the corner moves to 318 MHz and the extra drop is only about 28 dB **(researchers' calculation)**. A 400 kHz buck threatens GNSS through its edges and ringing, not its fundamental.

### Ground return: fold the loop flat over L2

A solid plane right under the hot loop carries an image current. Hegarty puts it this way: "By Lenz's law, the current in the shield layer generates a magnetic field to counteract the originating magnetic field", which lowers inductance below what the loop area suggests. He adds that an "uninterrupted, continuous shield plane on layer 2" is of an importance that "cannot be overstated" ([Hegarty](https://www.ti.com/lit/an/slyt682/slyt682.pdf)).

The numbers from several sources agree on the trend:

- **TI SLVAEX2:** 4.8 nH on a 1.6 mm two-layer board, against 1.2 nH with the plane 0.4 mm away ([TI SLVAEX2](https://ti.com/document-viewer/lit/html/SLVAEX2/GUID-D3978B3F-CC99-4DBE-8224-4972B673B97F)).
- **ADI AN-139 (search summary only, numbers not verified):** reportedly 187 nH down to 13 nH with a plane at 0.12 mm ([ADI AN-139](https://www.analog.com/en/resources/app-notes/an-139.html)).
- **Kollman:** inductance is linear in height over the plane ([Kollman, Power Tip 56](https://www.eenewseurope.com/en/power-tip-56-estimate-pwb-interconnect-inductance/)).
- **TI AN-2155, measured:** cutting the plane under the high-current path cost **6 dBuV/m**. The note concludes that "it is not the routing of the switch to multiple layers that greatly increases EMI but the fact that doing so can interrupt the return path" ([TI AN-2155](https://www.ti.com/lit/pdf/snva638)).

From the microstrip formula, the research team estimates a trace over a plane at 0.1 mm at **about 0.10 nH/mm for 1 mm width and 0.054 nH/mm for 2 mm width**. A 10 mm hot-loop path on this stack therefore adds only about 0.5 to 1 nH, and component and package inductance then dominate **(researchers' calculation)**.

Sources disagree on absolute per-inch values over a plane. Kollman gives about 3 nH/inch and Archambeault 9.6 nH/inch ([Archambeault](https://fabacademy.org/2022/labs/fct/students/ricardo-marques/images/week13/BruceArchambeault-ReturnCurrentPaths.pdf)). The trend is agreed, so use ratios rather than the absolute values.

There is a genuine disagreement about vias. On one side:

- TI says the input-capacitor and diode traces "should not go pass through any vias on the way to the IC" ([AN-1229](https://www.ti.com/lit/an/snva054c/snva054c.pdf)).
- Hegarty says shield effectiveness is maximised "by avoiding vias to the extent that all of the noise current is kept on the top layer" ([Hegarty](https://www.ti.com/lit/an/slyt682/slyt682.pdf)).

On the other side, LearnEMC says every ground connection "should be made with a via connecting directly to the plane" ([LearnEMC PCB layout](https://learnemc.com/pcb-layout)). ADI's RAQ 207 simulation adds that a vertical hot loop through an inner layer can have lower ESL than a horizontal one ([ADI RAQ 207, DigiKey copy](https://forum.digikey.com/t/optimizing-the-switching-power-supply-layout-by-minimizing-hot-loop-pcb-esrs-and-esls/41743)).

The research team reconciles the two views like this. TI is warning against putting the loop's own conductors through vias, for example an input capacitor on the bottom side. LearnEMC is about tying local ground to the plane. Both hold if the input capacitor, switch and diode sit on L1 with their grounds joined by short top copper, and several vias at each ground pad tie that copper to L2. A via from L1 to L2 at 0.1 mm adds only about 0.03 nH, against about 1.3 nH for a full 1.6 mm via **(researchers' calculation using the Johnson via formula, which reproduces AN-1229's 1.2 nH figure)**.

Via current ratings also disagree. TI AN-1149 allows **one via per 200 mA** ([TI AN-1149](https://www.ti.com/lit/an/snva021c/snva021c.pdf)). TI's IPC-2152-based table allows **0.55 to 0.84 A for 8 to 12 mil vias** ([TI SLVA959B](https://www.ti.com/lit/an/slva959b/slva959b.pdf)). The conservative rule costs nothing, because more vias also lower inductance. SLVA959B warns that via rows can themselves form a gap in the plane.

### Ground domains: one plane, AGND and PGND tied at the pad

LearnEMC calls split planes between analog and digital "usually terrible advice". It says low to medium power DC-DC converters "should not have isolated power grounds" ([LearnEMC](https://learnemc.com/pcb-layout)). AN-1229 agrees for low-power parts, but notes that "in higher power applications" separate signal and power grounds are used ([AN-1229](https://www.ti.com/lit/an/snva054c/snva054c.pdf)). ADI calls the question "not that simple", and warns of offsets between PGND and AGND when planes are split ([ADI RAQ 159, search summary](https://www.analog.com/en/resources/analog-dialogue/raqs/raq-issue-159.html)).

TI datasheets resolve this at the IC: connect AGND and PGND at the exposed pad, then stitch the pad to the system plane. For two few-amp bucks, no source requires a power-ground island.

## Switch node and inductor: small copper, solid plane, dot to SW

The switch node is an electric-field source, swinging 0 to 12 V in nanoseconds. The hot loop is a magnetic source. Hegarty names three paths: conducted noise on the input, magnetic coupling from the power loop, and "electric field coupling from the SW-node copper surface" ([Hegarty](https://www.ti.com/lit/an/slyt682/slyt682.pdf)).

All sources agree on making the switch-node copper small:

- Hegarty calls for "a small SW-node copper area", "short and wide", with "a full ground plane under the SW node", and no top-layer pour under the inductor, to cut SW-to-VOUT capacitance ([Hegarty](https://www.ti.com/lit/an/slyt682/slyt682.pdf)).
- AN-1229 says the copper around the switch node must "be reduced, not increased" ([AN-1229](https://www.ti.com/lit/an/snva054c/snva054c.pdf)).

The research team sized the injected current. A 50 mm^2 SW pad 0.2 mm over the plane is about 9.5 pF, which injects about 38 mA into the plane during a 4 V/ns edge **(researchers' calculation)**. Halving the area halves that current.

Heat pulls the other way. In a positive buck the catch-diode cathode tab is the switch node. AN-1229 calls this "a conflict of interest" and warns that "overestimating the amount of the copper plane for device cooling is a common mistake, and can lead to excessive EMI". Size the copper from the diode's average loss, Iload times Vf times (1 - D), not from the load current ([AN-1229](https://www.ti.com/lit/an/snva054c/snva054c.pdf)). AN-1229 rejects a mirror SW island on another layer, because it breaks the ground plane. AN-2155 found that doubling the switch-node length increased near field but changed far field little ([AN-2155](https://www.ti.com/lit/pdf/snva638)). Near-field victims on the same board are exactly what this design has to protect.

### Copper under the inductor: solid wins, cutouts are folklore

The only controlled comparison found is Sandler's four identical 1 MHz bucks, written up by Wyatt. The boards had a solid plane, a cut under the switch node, a cut under the inductor, and cuts under both. Near-field scans favoured the solid plane by **7 to 10 dB from 150 kHz to 30 MHz and about 20 dB from 100 to 300 MHz**, with the ringing peak dropping from 33 to 13 dBuV. Conducted results were mixed. One plain LISN measurement had the solid board a few dB worse from 3 to 20 MHz, which the author says did not track the other methods ([Wyatt, Signal Integrity Journal](https://www.signalintegrityjournal.com/blogs/17-practical-emc/post/2694-dc-dc-converters-solid-return-plane-or-cutouts-under-switch-node-and-inductor)).

ADI accepts that eddy currents occur but says they "flow locally, only cause small losses, and hardly affect the function of a ground plane" ([ADI RAQ 164, search summary](https://www.analog.com/en/resources/analog-dialogue/raqs/raq-issue-164.html)). A plane does reduce effective inductance, more so when it is closer ([Altium, search summary](https://resources.altium.com/p/should-ground-be-placed-below-inductors-switching-regulators)). Cutouts under power inductors in a buck are therefore **folklore**. A cutout is defensible only for open drum cores in Q-sensitive resonant circuits.

Copper is not a complete shield at the switching fundamental. The skin depth of copper is about 0.1 mm at 400 kHz and 6.5 um at 100 MHz **(researchers' calculation)**. A 35 um plane therefore stops the ringing but only partly attenuates low-frequency H-field. Sensitive traces belong out from under the inductor and switch node even on inner layers ([AN-1229](https://www.ti.com/lit/an/snva054c/snva054c.pdf); [AN-1149](https://www.ti.com/lit/an/snva021c/snva021c.pdf)).

### Inductor type, orientation and spacing

Unshielded drum cores are "the worst offenders". Semi-shielded parts suit neighbours that "are not severely sensitive", and magnetic shielding does not reliably stop E-field ([Würth ANP047c](https://we-online.com/components/media/o109027v410%20ANP047c_The%20Behavior%20of%20Electro-Magnetic%20Radiation%20of%20Power%20Inductors%20in%20Power%20Management.pdf)).

On a 12 V, 400 kHz test converter, very close to this design, Würth measured E-field emissions **up to 8 dB lower when the winding start (the dot) connects to the switch node**, with H-field unchanged. It also measured switch-node ringing at 128 to 180 MHz, and found that metal-powder cores shield E-field less well above 1 MHz (same source).

The dot is not universal. ADI found symmetric windings that behave the same either way ([ADI Analog Dialogue](https://www.analog.com/en/resources/analog-dialogue/articles/does-the-assembly-orientation-of-an-smps-inductor-affect-emissions.html)), and Power Systems Design says the convention "is not always true for every vendor" ([PSD](https://www.powersystemsdesign.com/articles/three-quick-buck-emi-checks/97/14853)). The Usenet claim that polarity never matters is **folklore** contradicted by measurement ([thread](https://groups.google.com/g/sci.electronics.design/c/rnrt2rTEKHA)).

No measured data was found for coupling between two SMD power inductors as a function of spacing. Hartley's notes give a minimum of "One (1) Times Body Height" or perpendicular placement ([Hartley](http://www.qsl.net/va3iul/Files/RF-Microwave_PCB_Design_and_Layout.pdf)). For vertical-axis molded parts, rotating in plane does little, so spacing is the tool **(researchers' inference, unmeasured)**.

## Sensitive parts sit beside their pins, far from SW

Victim sensitivity is set by node impedance, so the placement hierarchy follows directly. The ranking is the research team's own, derived from the coupling physics:

1. Megohm dividers and feedback nodes
2. Crystal pins, especially the 32 kHz RTC crystal
3. ADC and RF receiver inputs
4. MEMS sensors, whose sensitivity is mechanical and thermal rather than electromagnetic

### Megohm dividers

AN-1229 gives the principle: "a trace can pick up noise only if at least one end of it is a high impedance node". Its preferred arrangement puts the divider resistors at the IC, so that the long run from the output is low impedance at both ends ([AN-1229](https://www.ti.com/lit/an/snva054c/snva054c.pdf)). AN-1149 says that keeping the feedback trace away from the inductor is "the more critical" of short versus away ([AN-1149](https://www.ti.com/lit/an/snva021c/snva021c.pdf)).

This is exactly the rule already agreed with the owner: **a resistor divider sits whole at the pin it feeds, and the long run is on the low-impedance measured side.** The research team quantified why. 10 fF of stray capacitance from a switch node slewing 12 V in 5 ns puts 120 fC onto the divider node. On 2 pF of node capacitance that is a **60 mV spike**. With a 1 nF capacitor on the node it is **0.12 mV (researchers' calculation)**. A megohm divider must either have femtofarads kept away from it or be given a low AC impedance with a filter capacitor at the pin. The sense connection belongs at the output capacitor, not on the inductor-to-capacitor copper.

### RTC crystal

ST AN2867 is the most explicit source. It says to place the crystal as close as possible to the MCU, and that a ground guard ring "is essential". Any high-frequency path "must be routed away", and a dedicated ground under the oscillator should connect to the nearest MCU ground ([ST AN2867 Rev 25](https://www.st.com/resource/en/application_note/an2867-oscillator-design-guide-for-stm32-microcontrollers-stmicroelectronics.pdf)). ST also quantifies the stakes: a 0.175 pF stray change at 45 ppm/pF pulls a 32 kHz RTC by about 7.8 ppm, or about 0.7 s/day. Microchip adds that no signals should be routed below the crystal lines on multilayer boards ([Microchip](https://onlinedocs.microchip.com/oxy/GUID-04B5982F-17EC-4A6E-B7FE-72DF0A5463B9-en-US-3/GUID-AA04B64F-3C38-4E1C-8B51-49DE3CFE2419.html)).

ST's "distinct" oscillator ground is the one vendor recommendation that cuts against "one plane, no islands". A forum thread argues that stitching the guard to the main pour defeats it, but that is opinion, not ST's position ([ST Community](https://community.st.com/t5/stm32-mcus-boards-and-hardware/pcb-layout-for-oscillator-separated-gnd-plane-confusion/td-p/875511)). With L2 a solid plane 0.1 mm below, a guard ring with its own via to L2 next to the MCU ground pin meets the intent without cutting any plane.

### MEMS IMU

ST TN1383 treats the IMU as a mechanical and thermal victim, not an EMI victim. It asks for symmetric lands, "never place any routing or via on the top side under the device", distance from heat sources including power-management ICs, placement equidistant from fasteners, and **at least 10 mm from the source of an external force** such as a connector or button ([ST TN1383](https://www.st.com/resource/en/technical_note/tn1383-pcb-design-guidelines-for-mems-sensors-stmicroelectronics.pdf)). Würth ANM001 adds **more than 2 mm** from holes, vias and components (search summary) ([Würth ANM001](https://www.we-online.com/components/media/o158575v410%20ANM001_MEMS_Sensor_PCB_Design_and_Soldering_Guideline.pdf)). TN1383 does not mention magnetic fields. That accelerometers and gyros ignore inductor fields is plausible physics but unsourced. It would not hold for a magnetometer.

### Zone spacing

Microchip's zoning guidance is to make noisy and sensitive parts as small as possible and "as far away from the sensitive ones as possible", adding that "the important part is reducing the size of the current loops, not the physical board area" ([Microchip Board Zoning](https://onlinedocs.microchip.com/oxy/GUID-52972CAB-8C1D-44E1-99A1-4899C2769960-en-US-2/GUID-68305C91-A25A-4D2E-BCE9-E8A750AD19C9.html)). **No source gave a millimetre figure** for the distance from a switch node or inductor to a sensitive node. The research team's starting value of three to five inductor body lengths is an unsourced estimate. It is grounded in the 18 dB-per-doubling law and the rule that capacitive coupling collapses beyond one plane height.

## RF lines are short 50 ohm lines; isolation comes from planes and distance

A 5 to 20 mm feed at 1.5 to 2.7 GHz is 0.05 to 0.3 guided wavelengths long. The guided wavelength at 2.7 GHz is about 62 mm, so lambda/10 is 6.2 mm **(researchers' calculation)**. That passes both published critical-length thresholds: lambda/16 from Hartley ([Hartley notes](http://www.qsl.net/va3iul/Files/RF-Microwave_PCB_Design_and_Layout.pdf)) and lambda/10 from Applied EE ([Applied EE](https://applied-ee.github.io/ee-notebook/docs/radio-rf/rf-fundamentals/frequency-vs-wavelength)). The disagreement between the two thresholds is moot here, because every feed must be a 50 ohm line.

On h = 0.1 mm and er about 4.3, a 50 ohm microstrip is **about 0.18 to 0.19 mm wide (researchers' calculation, Hammerstad; confirm with the fab's solver)**. Because the line is short, precision matters less than avoiding gross errors. A 10 mm, 40 ohm section at 1.575 GHz still gives about 18 dB return loss and 0.07 dB mismatch loss **(researchers' calculation)**. A 0.5 mm trace on 0.1 mm dielectric, about 20 ohm, would be a real mismatch.

Hartley observes that in practice "Microstrip ... is CPWG" ([Hartley](http://www.qsl.net/va3iul/Files/RF-Microwave_PCB_Design_and_Layout.pdf)). A Ponchak study found fences more than 3h from the line leave propagation "similar to the isolated microstrip" (search summary only, scanned PDF; [NASA NTRS](https://ntrs.nasa.gov/api/citations/20000056867/downloads/20000056867.pdf)). The practical rule is to pick one model and hold it constant along the whole line: either microstrip with the coplanar pour at least 0.3 mm (3h) away, or GCPW with a fixed gap from the fab's solver. What to avoid is a gap that wanders between 0.1 and 0.5 mm.

### Discontinuities that matter at 2.7 GHz on 0.1 mm

The research team computed the size of each discontinuity at 2.7 GHz on this stack:

| Discontinuity | Effect at 2.7 GHz (researchers' calculation) | Verdict |
|---|---|---|
| L1-to-L2 via | About 0.026 nH, 0.44 ohm | Negligible |
| 0402 pad | Roughly 0.05 to 0.1 pF excess, about 28 dB return loss | Small |
| 3 mm open stub | About 16 dB return loss | Matters; forbid |
| Stub of lambda_g/4 (15.5 mm) | Total reflection | Forbid |
| ESD part, 0.5 pF | 13.6 dB return loss | Too much for LTE |
| ESD part, 0.2 pF | 21.5 dB return loss | Acceptable |

Microwaves101 notes that a bend radius above three times the width is "almost indistinguishable from a straight section" ([Microwaves101](https://www.microwaves101.com/encyclopedias/mitered-bends)). A corner on a 0.18 mm trace is about lambda_g/340, so **"never use 90 degree corners" is folklore at these frequencies**. The same is true of power traces: AN-2155 measured that rounding traces "had little effect" ([AN-2155](https://www.ti.com/lit/pdf/snva638)).

Stubs are what to forbid. ADI's bias-tee note says the choke "performs best when it touches down directly on the RF trace" (search summary, [ADI AN-2061](https://www.analog.com/en/resources/app-notes/an-2061.html)). The research team derived the bias-tee order from circuit theory, without a module manual: supply, then current-limit resistor, then a capacitor to ground on its own via within about 0.5 mm, then the choke's cold end, with the choke's hot pad on the line. A choke impedance of at least 250 ohm keeps its loading under 0.04 dB.

Cutting the plane under wide pads is a tuning step, not a default. It becomes worth considering for connector footprints, 0603 and larger parts, and ESD parts.

### What may run near or under an RF line

LearnEMC gives microstrip crosstalk as proportional to 1/(1 + (s/h)^2). It calls the 3W rule "misleading" and 3H "a much better guideline" ([LearnEMC QOTW](https://learnemc.com/qotw-250929)). With h = 0.1 mm, crosstalk is **-20 dB at 0.3 mm, -40 dB at 1 mm and -52 dB at 2 mm (researchers' calculation)**.

Through a solid plane, the copper itself gives about 170 dB of absorption at 1.5 GHz **(researchers' calculation, 20 skin depths)**. Hartley's "60 dB of isolation" is unreferenced in his notes ([Hartley](http://www.qsl.net/va3iul/Files/RF-Microwave_PCB_Design_and_Layout.pdf)). The research team reads it as what remains once holes and plane edges are counted. So **"nothing may run under an RF line on any layer" is folklore for DC and slow traces below a solid plane**. The real hazard is their vias, which punch antipads into the reference plane. Foreign vias belong at least 1 mm from the line.

Stitching pitch rules range from lambda/8 to lambda/10 ([Altair Feko](https://help.altair.com/feko/topics/feko/user_guide/appendix/how_tos/feed_cpw/construct_cpw_feko_t.htm)) to lambda/20 ([Wikipedia citing Bahl and Harper](https://en.wikipedia.org/wiki/Via_fence); [Hartley](http://www.qsl.net/va3iul/Files/RF-Microwave_PCB_Design_and_Layout.pdf)), and down to 3h from LTCC work ([Ponchak, NASA NTRS](https://ntrs.nasa.gov/api/citations/20000056896/downloads/20000056896.pdf)). At 2.7 GHz, lambda_g/20 is **about 3 mm (researchers' calculation)**. The 0.3 mm (3h) rule is impractical and unnecessary over a plane 0.1 mm away.

Stitching vias exist mainly to stop pour slivers from resonating. Hartley says pours "too small to have vias must be removed". A mandatory via fence on both sides of every short feed is partly **folklore**: a dense fence is warranted only between the line and a specific aggressor.

### How isolation is actually achieved, and the case against moats

GNSS is the victim to design for. Field reports describe a **roughly 10 dB C/N0 drop** when a charging converter switched on, and pickup "if a trace is routed close to this area near the switch node" ([TI E2E 1399722](https://e2e.ti.com/support/power-management-group/power-management/f/power-management-forum/1399722/noise-coupling-with-gnss-receiver); [TI E2E 266777](https://e2e.ti.com/support/power-management-group/power-management/f/power-management-forum/266777/lmz16308-noise-gps-gnss)). Another report describes about 15 dB of desensitisation from a clock harmonic ([Criterion slides](https://www.slideshare.net/slideshow/gps-rf-front-end-considerations/59204146)). These are anecdotes, but the order of magnitude is right for a poor layout.

In the research team's ranking, built from Hartley and the physics, isolation comes from these measures, in order:

1. A continuous plane under everything
2. Distance, using the near-field fall-off
3. Routing partition, as Hartley puts it: "Digital Traces in the Digital Section. Period."
4. Filtering every conductor that enters the RF region
5. Stitched ground copper between sections, which Hartley sets at "20 H Wide"
6. A shield can, only when tests demand one

Hartley is categorical: "By Maintaining Isolation Between Circuits, Do Not Split Ground Plane" and "Ground Planes are Always Continuous" ([Hartley](http://www.qsl.net/va3iul/Files/RF-Microwave_PCB_Design_and_Layout.pdf)). **RF ground islands and moats are folklore for this kind of board.** A moat forces any crossing return to detour, and it forms a slot. Cellular-to-GNSS blocking is an antenna-isolation and filter problem, not a routing one.

So spacing RF far away is right, but the reason is near-field fall-off from the switch node, the inductor and clock copper, not "RF needs its own territory". Keep the antenna feeds at the opposite end of the board from the switchers and crystal.

## Splits, decoupling, vias and the 12 V input

**Splits.** The consensus is broad: Bogatin, Hubing's Clemson group, TI, ADI and Ott as reported.

- Bogatin says a split is justified only when the gap runs parallel to every signal and no return crosses it. He measured mutual inductance falling only from about 0.4 to 0.25 nH across a gap ([Bogatin](https://www.signalintegrityjournal.com/articles/2982-the-case-for-split-ground-planes)).
- Clemson's FAQ says "Never route a trace over a gap in the ground plane" ([Clemson CVEL](https://cecas.clemson.edu/cvel/emc/FAQ/question-pcbdes04.html)).
- TI says "It is always preferable to use only one ground plane" ([TI SLYT512](https://ti.com/lit/pdf/SLYT512)).
- ADI recommends floor planning over splitting for modern parts ([ADI Analog Dialogue](https://www.analog.com/en/resources/analog-dialogue/articles/what-are-the-basic-guidelines-for-layout-design-of-mixed-signal-pcbs.html)).

Wyatt's slot demonstration showed about **20 dB more common-mode current** on an attached cable for a trace crossing a slot. This was a demonstration, not a controlled study ([Hackaday](https://hackaday.com/2024/03/15/the-perils-of-return-path-gaps)). The dissent is a 2008 article that splits under the ADC per its pinout ([Dashboard article](https://www.electro-tech-online.com/custompdfs/2009/01/dash_jan08_tech.pdf)). That is legacy advice for single-ADC systems and **folklore** for a single board with an MCU.

**Decoupling.** LearnEMC targets a connection inductance of **1 to 3 nH** to the nearest plane. It notes that vias at opposite ends of a pad have "approximately twice the inductance" of vias at the side, asks for at least one local capacitor per active device, and advises against mixing values on one pin, to avoid parallel resonance ([LearnEMC decoupling](https://learnemc.com/decoupling)). Close, opposite-current via pairs cut a mounting from about 1.1 to 0.7 nH in one example ([All About Circuits](https://www.allaboutcircuits.com/technical-articles/different-via-configurations-for-connecting-decoupling-capacitors/)). With L2 at 0.1 mm, the pad-to-via trace dominates. The rule is a via beside each capacitor pad, not a trace to a distant via.

**Return vias.** Return-via distance rules come only from vendor blogs, ranging from 0.5 to 1.27 mm ([AtlasPCB](https://www.atlaspcb.com/blog/signal-return-path-ground-via-stitching-high-speed-pcb/)). With knee frequencies of about 500 MHz for 1 ns edges, 125 MHz for USB full speed and 1.7 MHz for I2C **(researchers' calculation)**, a GND via within 1 mm of each fast-signal via is ample. Slow buses need only the general stitching grid.

**Clearance at 12 V.** IPC-2221B Table 6-1, as reproduced by EMA, gives these minimum clearances in mm. The 0-15 V and 16-30 V rows use internal 0.05 mm and external 0.1 mm; the table below lists the rows that apply at the input:

| Voltage (DC or AC peak) | Internal (B1) | External, uncoated (B2) | Uncoated component leads (A6) |
|---|---|---|---|
| 31-50 V | 0.1 | 0.6 | 0.4 |
| 51-100 V | 0.1 | 0.6 | 0.5 |
| 101-150 V | 0.2 | 0.6 | 0.8 |

Source: [EMA Design Automation](https://www.ema-eda.com/ema-resources/blog/pcb-clearance-and-creepage-distance-table/).

The transcriptions conflict. A Rust crate encodes "IPC-2221C" values with 0.64 mm and different columns ([pcb-toolkit](https://docs.rs/crate/pcb-toolkit/latest/source/src/spacing.rs)), and JLCPCB's numbers disagree with both ([JLCPCB](https://jlcpcb.com/blog/pcb-voltage-clearance-guide)). Verify against the standard itself.

For the transient environment, TI's ISO 7637-2 test note lists pulse 1 at -100 V and pulses 3a/3b at plus and minus 100 V. Its input TVS clamped pulses 1 and 2a/2b to about plus or minus 33 V, and the note warns that old unclamped alternators can exceed 90 V ([TI SNOAA13](https://www.ti.com/lit/pdf/snoaa13)). Suppressed load dump is typically clamped at 32 to 40 V ([ADI load dump](https://www.analog.com/en/technical-articles/loaddump-protection-for-24v-automotive-applications.html), search summary).

Connector-side nets therefore take the 51-100 V row, or 101-150 V if unsuppressed load dump is in scope, and TVS-clamped nets take the 31-50 V row. **All of these are sub-millimetre, so voltage moats or slots around the input are folklore.** The input stage itself runs connector, fuse, reverse protection plus TVS, filter, then regulators, along one edge. The TVS ground needs multiple vias at its pad, so that surge current returns to the connector without passing under the MCU or radios **(researchers' inference)**.

## Consolidated rules for an automated layout script

Context: 6-layer, 1.6 mm board; L1 and L6 at 0.1 mm from solid GND on L2 and L5; two 400 kHz non-synchronous bucks; GNSS and LTE feeds 5 to 20 mm; megohm dividers; MEMS IMU; RTC crystal. In the Basis column, "calc" means a researchers' calculation, "est" means an unsourced estimate, and a citation name means a source above.

### Stack and planes

| # | Rule | Value | Basis |
|---|---|---|---|
| 1 | Stack | L1 sig, L2 GND solid, L3 sig and pours, L4 pours or GND, L5 GND solid, L6 sig | Ott as reported; calc |
| 2 | No cuts in GND layers | No slots, splits, moats or islands; no signals on L2 or L5 | Bogatin, LearnEMC, Hartley, AN-2155 |
| 3 | Via rows must not merge into a gap | Keep a copper web between antipads; check plane continuity after routing | SLVA959B |
| 4 | Fast signals reference GND only | No layer change onto a supply-pour reference; if forced, a stitching cap within 1.3 mm | Spilma |
| 5 | Floor plan | 12 V connector and protection, then bucks, at one edge; MCU central; IMU and crystal away from the bucks; antenna feeds at the far end | Microchip zoning, Hartley; est |

### Buck converters

| # | Rule | Value | Basis |
|---|---|---|---|
| 6 | Buck placement order | IC, then HF input cap and catch diode on L1 touching the pins, closing the loop on L1 copper; then inductor; then Cout; bulk input cap within about 25 mm | AN-1229 |
| 7 | Hot loop size | Perimeter 10 to 15 mm or less; no vias in series in the loop | AN-1229, Hegarty; calc |
| 8 | Ground vias at power pads | 2 to 4 or more per pad, at the pad, to L2; at least 1 via per 200 mA | AN-1149, SLVA959B |
| 9 | Plane under the buck | L2 solid under the hot loop, SW and inductor; no cutouts | Wyatt, Hegarty, AN-2155 |
| 10 | SW copper | Sized to average current only; no pour; no foreign pour under the inductor on L1 | Hegarty, AN-1229 |
| 11 | Inductor orientation | Dot pad to SW; overridable per part | Würth (up to 8 dB), ADI caveat |
| 12 | Inductor to inductor | At least 1 body height apart; more where possible | Hartley |
| 13 | Sensitive keep-out from SW and inductor | No sensitive traces under or beside them on any layer; 3 to 5 inductor body lengths to megohm nodes, crystal and RF | AN-1229, AN-1149; est |
| 14 | AGND and PGND | Tie at the exposed pad; via array to L2 | TI datasheets |
| 15 | Exposed-pad thermal vias | 0.2 to 0.33 mm holes at 1.0 to 1.2 mm pitch, no spokes | AN-1229 |
| 16 | Power trace width, 1 oz outer, 10 C rise | 2 A: 0.8 mm; 3 A: 1.4 mm; size by average current per section | calc, AN-1229 |

### Sensitive parts

| # | Rule | Value | Basis |
|---|---|---|---|
| 17 | Resistor divider (agreed with owner) | Whole divider at the pin it feeds; long run on the low-impedance measured side, taken at Cout or the measured point; filter cap at the pin for megohm dividers | AN-1229; calc |
| 18 | RTC crystal | Within a few mm of the MCU pins; guard ring on its own via to L2; no signals on L2 or L3 under it; no clocks or fast lines nearby | ST AN2867, Microchip |
| 19 | MEMS IMU | No top-side routing or vias under it; at least 10 mm from connectors and buttons; more than 2 mm from holes, vias and parts; equidistant from fasteners; away from regulators | ST TN1383, Würth ANM001 |

### RF feeds

| # | Rule | Value | Basis |
|---|---|---|---|
| 20 | RF feed geometry | 50 ohm microstrip about 0.18 to 0.19 mm wide (fab solver), constant from pin to connector, on L1, no layer change | calc, Hartley |
| 21 | RF reference | L2 solid at least 1 mm either side and under all pads; no foreign vias or antipads within 1 mm | calc, Hartley |
| 22 | RF coplanar pour | Pour edge at least 0.3 mm from the line, or a fixed GCPW gap; stitch at 3 mm or less (1.5 mm along RF and edges); delete islands that cannot take 2 vias | Hartley, Wikipedia; calc |
| 23 | RF same-layer clearance | Foreign traces at least 1 mm; no clock, SPI or SW copper in the RF region | LearnEMC; calc, Hartley |
| 24 | RF no stubs | Shunt parts sit on the line; no T-branches, test points or dangling option pads | calc, AN-2061 |
| 25 | Bias tee order | Supply, R, C to GND on its own via within 0.5 mm, choke cold end, choke hot pad on the line; DC block toward the module | calc, AN-2061 |
| 26 | ESD on RF lines | At the connector, with its own GND via; 0.5 pF or less for GNSS, 0.2 to 0.3 pF or less for LTE | calc |

### Decoupling and vias

| # | Rule | Value | Basis |
|---|---|---|---|
| 27 | Decoupling | One cap per power pin, within 1 to 2 mm, same layer, via beside each pad (not at its end); 2 or more vias for bulk caps; same value for paralleled local caps | LearnEMC, All About Circuits |
| 28 | Return vias | GND via within 1 mm of each fast-signal via; slow buses use the general stitch grid | AtlasPCB; calc |

### 12 V input

| # | Rule | Value | Basis |
|---|---|---|---|
| 29 | Clearance by net class | Connector side of TVS: internal 0.1, external 0.6, leads 0.5 mm (0.2 / 0.6 / 0.8 mm if unsuppressed load dump is in scope); after the TVS: 0.1 / 0.6 / 0.4 mm; at 15 V or below: fab minimum | EMA IPC-2221B, TI SNOAA13 |
| 30 | Input-stage order | Connector, fuse, reverse protection and TVS, filter, regulators along one edge; TVS GND multi-via at the pad | inference |

### Not to be applied

| # | Rule | Value | Basis |
|---|---|---|---|
| 31 | Folklore to skip | Corner mitring, 20 nH/inch over a plane, wide traces for inductance, mirror SW islands, inductor cutouts, voltage moats, RF islands, mandatory fences, banning DC traces under RF behind a plane | as cited above |

## Conclusion

On a stack with 0.1 mm to ground, the plane does most of the isolation work for anything fast: returns stay within a fraction of a millimetre and nearby coupling collapses. What the plane cannot fix is placement. Femtofarads into megohm nodes, DC currents that spread, switch-node edges whose harmonics reach 1.5 GHz, and stubs on RF lines all have to be designed out by where parts go and how short the critical loops are. That shifts the job of an automated layout script from drawing barriers to enforcing three invariants: never interrupt a reference plane, keep every pulsed loop and every high-dv/dt pad small, and keep high-impedance ends at the pin they serve. Moats, islands, mitred corners and blanket via fences can be dropped.

The open questions are quantitative, not conceptual. No source gave a measured millimetre distance between a switch node and a high-impedance node, measured coupling between two SMD power inductors, or measured switcher spectra at GNSS frequencies against distance. The 3-to-5-body-length keep-out and the edge-rate estimates are physics-based starting points, not validated limits. The most valuable verification is a near-field probe pass over the built board with the GNSS receiver's C/N0 logged while each buck is enabled and disabled. That measurement would settle whether those keep-outs are generous or tight.

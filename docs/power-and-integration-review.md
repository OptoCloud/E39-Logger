# Power and integration audit

Status: investigation and screening, 2026-11-27. No physical tests, schematic approval or
component substitutions are implied. The main architect owns the architectural decisions.
The numerical reports can be regenerated without `wx`; in that case existing PNG plots are
not regenerated and may be stale.

## 1. Awake 3.3 V rail: hold

The proposed LMR14030-Q1 divider is 100 kΩ over 27 kΩ, each 1%. Its feedback reference is
0.735 to 0.765 V over the specified junction-temperature range. Ignoring feedback bias,
temperature drift of the resistors, ripple and dynamic error:

| Case | Calculation | Buck output before LM66200 |
|---|---|---:|
| Nominal | 0.750 × (1 + 100/27) | 3.528 V |
| Low | 0.735 × (1 + 99/27.27) | 3.403 V |
| High | 0.765 × (1 + 101/26.73) | 3.656 V |

The ESP32-S3-WROOM-1 supply maximum is 3.6 V. The LM66200 is a switch, not a voltage
regulator: at low current its voltage drop may be too small to keep the module within range.
This is a plausible tolerance violation, not a measured failure. It also must not be solved
by simply lowering the divider without checking source selection: the standby LDO is specified
up to 3.37 V, so its overlap with the awake buck matters.

The LM66200's 6.2 µs switchover and 1.3 ms soft start are typical, not guaranteed maximum
timings. As an illustration only, ΔV = I × t / C gives 31 mV for 0.5 A and an ideal 100 µF
over 6.2 µs, before ESR, capacitor tolerance, DC bias, wiring and actual timing. Validate
startup, both handover directions and rail voltage at the module and eMMC pins, including
light load, worst load steps, component tolerance and temperature.

The LM66200's specified operating temperature range is -40 to +105 °C; the installation's
temperature requirement has not been closed. Its sleep current is not the previously quoted
3.6 µA for all temperatures: the datasheet gives active input maxima of 4.4 µA on VIN1 or
4.5 µA on VIN2 through 105 °C under stated conditions, plus standby-input current.

## 2. Limiter: output voltage and thermal behavior unproven

At 101 V input and an assumed 30 V gate, the 1 MΩ feed provides approximately 71 µA.
The zener voltage range cannot be carried over from its milliamp test current without the
selected CJ part's low-current and temperature characteristics. Also check gate leakage,
resistor tolerance, startup, capacitive feedthrough and minimum-load conditions.

`python sim/sim_limiter_sensitivity.py` exercises the existing approximate model with assumed
-2.0 and -4.5 V thresholds, 30 and 32 V zeners, and 1 mW, 1 W and 3 W loads. For example,
the -4.5 V/32 V/1 mW hypothetical case produces about 36.5 V peak. This demonstrates
sensitivity, **not** a guaranteed maximum: the zener model, transistor transfer curve and
1 mW load are not validated component corners. The normal simulation covers only -2.0 V.

For the selected IXTA3N50D2 the datasheet includes an SOA point at 400 V, 0.19 A, 5 s and
75 °C case. It does not by itself prove the actual changing voltage/current waveform,
junction temperature or repeated pulses safe. Obtain or validate appropriate transient
thermal impedance and SOA data, including initial case temperature, PCB thermal impedance,
device spread, pulse spacing and fault conditions. The current model omits these effects.
Its simplified diode also has BV=220 V despite the selected diode's 1000 V rating.

A shorted limiter transistor is a separate fault: downstream 40 V-rated regulators could be
exposed to the load dump. Fuse operation, downstream failure behavior and any fault
containment are not yet established. Do not equate the simulated energy or a 5 s SOA point
with a survival guarantee.

## 3. Crank and LTE sequencing: hold

The LMR14030-Q1 operating input is 4–40 V, with a 3.5–3.9 V rising UVLO threshold.
Its approximately 97% dropout duty cycle is not a guaranteed worst-case margin. The
standby LDO and the actual output under load need their own dropout and handover checks.

Illustration, not a component corner: if 6 V is measured at the connector, the series diode
drops 1.15 V, combined assumed transistor and interconnect resistance is 2.6 Ω, and the
constant input load is 1.5 W, then:

`V_LIM = 6 - 1.15 - 2.6 × (1.5 / V_LIM)`

The high-voltage equilibrium is 3.832 V, below the buck's 4 V operating minimum. The
1.15 V value comes from a 3 A diode test condition, not a verified drop at this current and
temperature; the 2.6 Ω and 1.5 W are assumptions. This is a sensitivity example, not a
prediction that the hardware fails. Measure and bound diode drop, wiring/fuse resistance,
transistor behavior, actual logger input power, output voltage and buck efficiency over
temperature and during the complete crank waveform.

The LTE buck enable divider, thresholds and hysteresis are not designed. The LMR14030-Q1
enable threshold spans 1.05–1.38 V and its enable-pin current changes with state. Derive
cutoff and restart corners including divider tolerances, gate currents, source impedance and
transient response, then check whether the shared input and modem capacitors keep the
logger alive until the modem actually stops drawing current. LTE recovery must not cause
repeated brownouts.

## 4. GPIO, wake, I2C and power-domain findings

- The provisional 29-GPIO map is not closed: D-bus enable/pull-up, CAN 5 V enable and GPS
  PPS are unallocated, UART0/JTAG reuse requires deliberate debug decisions, and the
  software I-bus receiver has not been demonstrated under concurrent traffic.
- ESP32-S3 deep-sleep external wake is level-sensitive. GPIO 4/5 can be used as RTC GPIOs,
  but wake polarity, already-active buses, latch/hold time, stuck-active lines and
  sleep-entry races must be designed. Hardware must safely hold the awake regulator until
  firmware takes over.
- At 9600 baud a bit is about 104 µs; a byte lasts roughly a millisecond depending on framing.
  Boot and peripheral startup cannot be assumed fast enough to receive the waking byte.
  Specify whether losing the first message is acceptable, measure latency, and if necessary
  evaluate an independently powered capture/buffer path. No buffer is selected.
- The architecture has one shared peripheral switch; it cannot power eMMC alone while
  guaranteeing GPS, IMU, FRAM and CAN logic are unpowered. The GPS backup rail and its
  sleep/reset control also need a concrete implementation. Audit every GPIO and bus for
  back-power during all startup and shutdown orderings.
- With pull-ups on the switched I2C rail, the always-on RTC is not usable when that rail is
  off. Consider isolation or a different domain arrangement only after verifying the selected
  devices' powered-off pin behavior and startup states. The IMU is on SPI, not I2C.
- The RV-3032-C7 candidate uses address 0x51. An address-selectable FRAM such as
  MB85RC256V can use an address other than 0x51, so this is not necessarily an unavoidable
  conflict. Confirm exact selected-device addresses and straps; neither part is selected here.
- An RTC rated ±2.5 ppm can drift ±4.54 s in three weeks. A one-second guarantee requires
  a better error budget or periodic correction; ±2.5 ppm alone reaches 1 s in about 4.63 days.

## 5. Sleep current and storage

The 51 µA estimate is a sum of typical and assumed values, not a measured or worst-case
battery current. Include module deep-sleep current, the standby regulator, power mux both
inputs, buck shutdown at temperature, CAN 5 V regulator shutdown, bus receivers, RTC, optional
GPS backup, switched loads, dividers, input protection, GPIO and PCB contamination/leakage.
Measure at the battery connector across the intended temperature and voltage range with all
population options and signal states. The less-than-100 µA requirement remains open.

At 1,000 samples/s, six 16-bit axes plus a 32-bit timestamp require 16 kB/s, or
57.6 MB/hour, before record framing, metadata, filesystem overhead and other buses.
The previous 40 MB/hour estimate is therefore not a sufficient budget for this example.
Use actual sensor format and timestamp scheme, then measure sustained and worst-case eMMC
write latency, buffering, power-fail integrity and endurance. No eMMC device or firmware
buffer sizing has been validated.

## 6. Verification matrix for the architect

Use appropriately rated current-limited laboratory equipment, probes and fixtures. Agree
exact waveforms, instrumentation, temperatures and pass/fail limits before testing; do not
infer ISO compliance from simplified PWL simulations.

| Test | Observe | Acceptance gate |
|---|---|---|
| Standby current | Battery input current, all population and signal states, hot/cold | Below 100 µA with a complete leakage budget |
| Startup and handover | Buck/LDO outputs, mux inputs and module/eMMC rails, light and peak loads | All devices remain within their specified operating limits; no reset or corrupt write |
| Crank and LTE cutout | Connector, limiter, logger and modem rails and currents, timing across load/temperature | Logger remains operational at the defined 6 V crank waveform; LTE may drop out without disturbing it |
| Load dump and repetition | Input/output waveform, series-device current, voltage and temperature, light and maximum loads | Regulator and component limits, SOA and transient thermal limits all satisfied with margin |
| Negative, positive and reverse-battery events | Pin voltages, current, recovery and input isolation | Limits respected and required operation/recovery documented |
| Fault injection | Simulated short/open components, fused and current-limited fixture | Safe fault behavior established without assuming the fuse protects every downstream part |
| Wake and logging | Trigger edge, rail rise, MCU ready, first received byte and sustained traffic | Meets an explicit first-message-loss policy and no unintended repeated wakes |
| Unpowered I/O | Currents and voltages on every switched-rail bus and control | No damaging injection, false wake or unacceptable battery drain |
| Storage | Actual bus and sensor traffic, power interruption, write-latency distribution | No loss beyond the explicitly defined policy; recovery and endurance acceptable |

Sources: [LMR14030-Q1 electrical characteristics](https://www.ti.com/document-viewer/LMR14030-Q1/datasheet/GUID-9F8839C5-F06F-4B2C-8EE1-3FDCBB50EE54),
[LM66200 electrical characteristics](https://www.ti.com/document-viewer/LM66200/datasheet/GUID-XXXXXXXX-SF0T-XXXX-XXXX-000000227817),
[IXTA3N50D2](https://www.littelfuse.com/assetdocs/littelfuse-discrete-mosfets-ixt-3n50-datasheet?assetguid=7d9bbc87-6f24-48dc-8dcf-2bc5554e3a93),
[ESP32-S3 sleep modes](https://docs.espressif.com/projects/esp-idf/en/v5.4/esp32s3/api-reference/system/sleep_modes.html),
[RV-3032-C7](https://www.microcrystal.com/fileadmin/Media/Products/RTC/Datasheet/RV-3032-C7.pdf),
[MB85RC256V](https://www.digikey.de/htmldatasheets/production/1756905/0/0/1/mb85rc256v-datasheet.html).

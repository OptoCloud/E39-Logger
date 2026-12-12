# Validation gates before schematic sign-off

Status: required engineering work, 2026-11-27.

The first-pass simulations now run without the optional `wx` plotting package. They are useful for
screening, not proof of automotive compliance. The following gates close the concerns found during
review.

## Gate 1: processor and power-domain closure

- Select the exact ESP32-S3-WROOM variant.
- Produce a pin table with GPIO restrictions, boot straps, USB, eMMC 4-bit timing pins, wake-capable
  inputs, ADC inputs, and the optional LTE population state.
- Recover at least one genuinely spare GPIO before schematic capture. Sharing buses or removing
  nonessential LTE controls is preferable to relying on undocumented module behavior.
- Replace estimated sleep-current rows in `docs/architecture.md` with temperature-aware maxima. Measure
  the selected module in deep sleep and verify that unpowered peripherals do not back-power the I2C bus.

## Gate 2: power-input bench correlation

- Close the awake 3.3 V rail tolerance and handover first: the proposed divider can reach
  3.656 V before the mux, above the module's 3.6 V maximum. See `power-and-integration-review.md`.
- Establish limiter output over temperature and at minimum load, zener knee, transistor SOA
  and transient thermal impedance, and shorted-transistor fault behavior.
- Build the limiter and regulator input as a bench coupon using the selected IXTA3N50D2, S3MB-13-F,
  100 nF 250 V input capacitors, and the intended cable inductance.
- Test a controlled 6 V, 100 ms crank equivalent at the measured logger load, including the
  LTE cutout and restart; the model's 4.6 V case is not a guaranteed lower bound.
- Test the positive short pulse with a properly rated pulse source or fixture. The updated model reaches
  about 80 V at the input capacitors, so probe rating, capacitor voltage rating, layout creepage,
  and ringing must be checked.
- Test the 101 V load-dump shape only with a current-limited automotive transient fixture. The model
  predicts about 31 V behind the limiter and 6.7 W peak transistor dissipation at a 3 W load.
- Verify the limiter temperature and safe-operating-area margin. Do not infer continuous thermal
  capability from the 400 ms energy number alone.
- Validate the LM66200 operating temperature, source selection, startup and handover, including
  load-step droop and output overshoot at every powered device.

## Gate 2a: wake, power domains and data integrity

- Specify whether the waking message may be lost, measure actual startup and capture latency,
  and resolve hold time, already-active lines and sleep-entry races.
- Reconcile the single peripheral power switch with selective bus-watch and timer states.
  Complete I2C and other signal isolation, device addresses and GPS backup sequencing.
- Close the RTC error budget against the one-second-after-weeks target and GPS correction policy.
- Calculate real logging throughput and demonstrate eMMC buffering, latency, recovery and endurance.

## Gate 3: E39 bus measurements

- Measure I-bus and K-bus idle and dominant-low levels at battery voltages near 6 V, 12.5 V, and
  16 V, including the car's sleep state. The comparator design needs the low level below its
  threshold; the 6 V / 2 V-low simulation already has about 10% bit-width error.
- Capture actual bus edges at 9600 baud and compare them with the receiver simulation, including
  wake polarity.
- Identify the exact CAN tap and measure dominant differential voltage and edge rate. Validate the
  1 kOhm series-resistor choice on a terminated live bus.
- Verify the diagnostic connector pins for the actual car and measure the K-line pull-up before
  approving the D-bus pull-up and TJA1027 compatibility.

## Gate 4: protection and unpowered-state review

- Confirm every bus receiver and transceiver is high impedance when its supply is off.
- Confirm the D-bus driver has no powered path from the permanent battery rail and cannot transmit
  with ignition off.
- Re-read the selected regulator capacitor, enable, reverse-current, and thermal specifications
  before assigning footprints.
- Run a final netlist-level review for accidental transmit paths on CAN, I-bus, and K-bus.

The project should not proceed to a production PCB until Gates 1 and 2 are closed and the car-specific
measurements in Gate 3 are recorded.

## Measurement list with pass limits (added 2026-11-27 by the review response)

Nothing in this list is closed. `review-response.md` narrows several gates above by calculation;
the measurements below are what is still needed, each with the limit it has to meet. Limits marked
(owner) depend on a decision listed in `review-response.md` section 13.

### On the bench

| No. | Measure | Conditions | Pass limit |
|---|---|---|---|
| M1 | 3.3 V rail at the module and eMMC pins, DC | Asleep and awake, no load to full load, limiter node from 4.5 V to its maximum, -40, 25 and 85 °C | 3.00 V to 3.60 V at every point. With decision D1 option B: awake rail also at least 50 mV above the always-on regulator at all times. |
| M2 | 3.3 V rail during hand-over, both directions, and during a 0 to 0.5 A load step | Scope at the module pins, 20 MHz bandwidth or more | Never below 3.00 V, never above 3.60 V, no repeated switching between the two sources |
| M3 | Limiter output in a load dump | 101 V, 0.5 ohm, 400 ms waveform from a current-limited fixture; load at hibernation level, 1 W and 3 W; 25 and 85 °C; if possible parts selected for strong cut-off | 40 V or less (operating limit of the buck and the 5 V regulator). Hard limit 44 V. |
| M4 | Limiter transistor temperature in a load dump, ten pulses one minute apart | 3 W and 9 W load, thermocouple or camera on the tab, 85 °C ambient if possible | Tab rise under 10 K per pulse and under 20 K after ten. No change in cut-off voltage or leakage afterwards. |
| M5 | Fault injection: limiter transistor bridged, then load dump | Fused, current-limited fixture, sacrificial board | Inline fuse opens or the current stays under the fuse rating. No flame, no damage to anything in front of the board connector. Record what fails. |
| M6 | Crank: limiter output, 3.3 V rail and logger input power | Connector stepped to 6.0 V for 100 ms, then ramped down until reset; logging with radio off and with Wi-Fi serving a client; 25 °C and hot | No reset and rail at least 3.00 V at 6.0 V. Record the input power (calculation assumed 0.8 to 1.5 W) and the lowest working voltage (calculated 5.3 to 5.9 V). |
| M7 | LTE cut-out and restart thresholds, and the logger rail while the modem is cut off under load | Input ramped down and up with a load equal to the modem's peak | Cut-out between 5.2 and 8.7 V and restart between 6.4 and 9.3 V at the regulator input. Logger rail stays within M1 limits. No repeated cycling with the firmware latch active. |
| M8 | Wake timing: bus edge to awake regulator in regulation, to firmware asserting hold, to first byte received | Single isolated byte, and a normal message burst | Hold asserted before the wake node falls below the enable threshold (calculated at least 0.3 s). First received byte time recorded for decision D4. No wake from a bus held low. |
| M9 | Unpowered-pin currents | Peripheral rail off, processor awake and asleep; ignition off with the processor awake; USB only | Under 1 µA into any unpowered device pin, peripheral rail stays under 0.3 V, no false wake |
| M10 | eMMC write latency and buffering | Recorded traffic at the "saturated" rates of the data-rate table | No dropped record with the chosen buffer. Longest stall recorded. |
| M11 | Sleep current at the board connector | 12.6 V and 14.4 V, after 1 hour settled, -40, 25 and 85 °C, with and without GPS backup, modem fitted and not fitted. Also the two polymer capacitors measured by themselves at 12.6 V and 3.3 V. | Under 100 µA in every case. Each polymer capacitor under 5 µA at 85 °C, or decision D7 applies. |
| M12 | Short positive pulse at the input capacitors | 112 V, 50 µs pulse through 2 ohm and the intended cable | Under 250 V at the capacitors (modelled 80 V), under 40 V behind the limiter |

### On the car

| No. | Measure | Pass limit or use |
|---|---|---|
| C1 | I-bus and K-bus idle and low levels with the battery near 12.5 V and during a crank, and their level while the car sleeps | Low level under 2.5 V at 6 V battery (receiver limit from block 3). Sleeping level recorded. |
| C2 | Bus traffic after locking the car: which messages come first after a quiet period, and for how long the buses stay active | Input to decision D4 and to the hibernate timer |
| C3 | Lowest voltage at the intended supply tap during a cold crank, and its duration | At or above 6.0 V. If lower, the requirement and section 5 of `review-response.md` are revisited. |
| C4 | CAN frame rate and the identifiers present at the tap, dominant differential voltage | Frame rate against the 1,000 frames/s assumed in the data-rate table. Differential level at least 1.5 V for the 1 kohm series resistors. |
| C5 | Temperature at the mounting place on a hot day, parked in the sun | Against the module variant's rating (65, 85 or 105 °C) and the 85 °C used in the calculations |

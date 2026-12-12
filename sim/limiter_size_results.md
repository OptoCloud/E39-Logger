# Limiter transistor size comparison

**Screening only:** approximate models, not guaranteed worst-case parts or an SOA pass. The diode, zener knee, temperature behavior, real regulator loads and transient thermal response require validation. "Hot" is an illustrative RDS(on) x 1.6.

## Cranking: regulator input left with 6 V at the connector

| Part | Temperature | 1.5 W (logger awake) | 3.5 W (logger + LTE average) | 9.0 W (logger + LTE 2 A burst) |
|---|---|---|---|---|
| IXTY08N50D2 | 25 C | 3.74 V | collapses (2.3 V) | collapses (1.2 V) |
| IXTY08N50D2 | hot | collapses (2.7 V) | collapses (1.7 V) | collapses (0.8 V) |
| IXTA3N50D2 | 25 C | 4.96 V | 3.98 V | collapses (2.3 V) |
| IXTA3N50D2 | hot | 4.64 V | collapses (2.9 V) | collapses (1.7 V) |
| IXTA6N50D2 | 25 C | 5.25 V | 4.87 V | 3.37 V |
| IXTA6N50D2 | hot | 5.15 V | 4.59 V | collapses (2.8 V) |
| 2x IXTA3N50D2 | 25 C | 5.19 V | 4.71 V | collapses (2.9 V) |
| 2x IXTA3N50D2 | hot | 5.05 V | 4.28 V | collapses (2.4 V) |

## Load dump 101 V: stress on the transistor at 9 W load

The following SOA points are specified at 400 V, 5 s and 75 C case; they are not a pass/fail comparison for this waveform.

| Part | Peak regulator input | Approx. peak series power | Approx. energy | Published SOA point |
|---|---|---|---|---|
| IXTY08N50D2 | 31.1 V | 30.8 W | 2.62 J | 36 W |
| IXTA3N50D2 | 31.4 V | 19.8 W | 1.48 J | 76 W |
| IXTA6N50D2 | 32.0 V | 19.3 W | 1.27 J | 180 W |
| 2x IXTA3N50D2 | 31.6 V | 19.6 W | 1.34 J | 76 W each |

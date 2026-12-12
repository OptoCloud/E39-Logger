# Limiter simulation

IXTA3N50D2 level-1 corner model, 30 V gate zener, 1 Mohm gate feed, 5 uH cable inductance, and two 100 nF 250 V input capacitors.

**Screening only:** these cases are not guaranteed worst-case corners. The zener knee, transistor temperature/SOA, component tolerances and real regulator behavior are not validated. The simplified diode has BV=220 V, not the selected diode rating. No compliance or pass is established.

Power is estimated from the voltage across the modeled series path times the sensed output current, not a validated transistor junction-power measurement.

## Load dump (101 V peak, 0.5 ohm source, 400 ms)

| Transistor case | Load | Peak at input caps | Peak regulator input | Approx. peak series power | Approx. energy | Peak current |
|---|---|---|---|---|---|---|
| selected, 25 C: -2.0 V, 1.5 ohm | 1.0 W | 100.5 V | 31.8 V | 2.20 W | 0.14 J | 1015 mA |
| selected, 25 C: -2.0 V, 1.5 ohm | 3.0 W | 100.4 V | 31.7 V | 6.56 W | 0.43 J | 1130 mA |
| selected, hot: -2.0 V, 2.4 ohm | 1.0 W | 100.5 V | 31.8 V | 2.25 W | 0.14 J | 1005 mA |
| selected, hot: -2.0 V, 2.4 ohm | 3.0 W | 100.4 V | 31.7 V | 6.56 W | 0.45 J | 1113 mA |

## Cranking (6 V at the connector for 100 ms)

| Transistor corner | Load | Lowest regulator input |
|---|---|---|
| selected, 25 C: -2.0 V, 1.5 ohm | 0.5 W | 5.36 V |
| selected, 25 C: -2.0 V, 1.5 ohm | 1.0 W | 5.14 V |
| selected, 25 C: -2.0 V, 1.5 ohm | 1.5 W | 4.93 V |
| selected, hot: -2.0 V, 2.4 ohm | 0.5 W | 5.27 V |
| selected, hot: -2.0 V, 2.4 ohm | 1.0 W | 4.95 V |
| selected, hot: -2.0 V, 2.4 ohm | 1.5 W | 4.61 V |

## Short pulses

| Pulse | Transistor corner | Peak at input caps | Regulator input (max, or min for pulse 1) | Peak reverse voltage on diode |
|---|---|---|---|---|
| 2a +112 V 50 us | selected, 25 C: -2.0 V, 1.5 ohm | 80.3 V | 23.3 V | 5 V |
| 2a +112 V 50 us | selected, hot: -2.0 V, 2.4 ohm | 80.3 V | 22.0 V | 5 V |
| 1 -150 V 2 ms | selected, 25 C: -2.0 V, 1.5 ohm | 12.2 V | 10.2 V | 163 V |
| 1 -150 V 2 ms | selected, hot: -2.0 V, 2.4 ohm | 12.2 V | 10.1 V | 163 V |

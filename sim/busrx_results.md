# Bus receiver simulation

Bus divider 2.2 Mohm + 2.2 Mohm over 150 kohm, reference 4.7 Mohm + 4.7 Mohm over 165 kohm from the 12 V node,
feedback 22 Mohm, 47 pF at the comparator input. Behavioural comparator with illustrative resistor scaling and offsets.

**Screening only:** all resistors scale together; independent tolerances, actual input offset over temperature and common-mode range, and actual car bus behavior are not established.

## Switching thresholds on the bus wire

| Battery | Output goes high at | Output goes low at | Hysteresis | Midpoint as a share of battery |
|---|---|---|---|---|
| 6.0 V | 3.16 V | 2.50 V | 0.66 V | 47 % |
| 9.0 V | 4.74 V | 4.08 V | 0.66 V | 49 % |
| 12.5 V | 6.58 V | 5.92 V | 0.66 V | 50 % |
| 14.4 V | 7.58 V | 6.93 V | 0.66 V | 50 % |
| 16.0 V | 8.43 V | 7.77 V | 0.66 V | 51 % |

## 9600 baud data, bit timing error at the output

| Battery | Bus low level | Bits received | Worst pulse width error |
|---|---|---|---|
| 6.0 V | 1.0 V | 20 of 20 edges | 2.7 us (3 % of a bit) |
| 6.0 V | 2.0 V | 20 of 20 edges | 10.9 us (10 % of a bit) |
| 12.5 V | 1.0 V | 20 of 20 edges | 0.2 us (0 % of a bit) |
| 12.5 V | 2.5 V | 20 of 20 edges | 3.2 us (3 % of a bit) |
| 16.0 V | 1.0 V | 20 of 20 edges | 0.3 us (0 % of a bit) |
| 16.0 V | 3.0 V | 20 of 20 edges | 2.7 us (3 % of a bit) |

## Threshold sensitivity at 12.5 V

| Comparator offset | Resistor scale | Rising threshold | Falling threshold |
|---|---|---|---|
| -8 mV | 99 % | 6.34 V | 5.68 V |
| -8 mV | 101 % | 6.34 V | 5.68 V |
| +8 mV | 99 % | 6.83 V | 6.17 V |
| +8 mV | 101 % | 6.83 V | 6.17 V |

## Transients on the bus wire: voltage reaching the comparator input (limits: -0.3 V and +7 V)

| Transient on the bus | Peak at comparator input | Lowest at comparator input | Peak current into the board |
|---|---|---|---|
| +150 V for 50 us | 3.92 V | 0.41 V | 37 uA |
| -150 V for 2 ms | 0.41 V | -0.57 V | 34 uA |
| load dump 101 V for 400 ms | 3.33 V | 0.41 V | 22 uA |
| short to 24 V (jump start) | 0.81 V | 0.41 V | 5 uA |

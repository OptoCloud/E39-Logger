# CAN tap with series resistors

One 2 us dominant bit (500 kbit/s), a 60 ohm differential bus, and receiver input resistance at its 19 kohm minimum and at a typical 30 kohm.
Dominant threshold 0.9 V maximum, recessive threshold 0.5 V minimum.

| Series resistor per wire | Bus dominant level | Receiver input resistance | Voltage at receiver | Margin over 0.9 V | Extra delay, turn-on / turn-off |
|---|---|---|---|---|---|
| 0 ohm | 1.5 V | 19 kohm | 1.50 V | 0.60 V | 0 ns / 0 ns |
| 0 ohm | 2.0 V | 19 kohm | 1.99 V | 1.09 V | 0 ns / 0 ns |
| 470 ohm | 1.5 V | 19 kohm | 1.42 V | 0.52 V | 30 ns / 30 ns |
| 470 ohm | 1.5 V | 30 kohm | 1.45 V | 0.55 V | 30 ns / 30 ns |
| 470 ohm | 2.0 V | 19 kohm | 1.90 V | 1.00 V | 25 ns / 30 ns |
| 470 ohm | 2.0 V | 30 kohm | 1.94 V | 1.04 V | 25 ns / 35 ns |
| 1000 ohm | 1.5 V | 19 kohm | 1.35 V | 0.45 V | 71 ns / 55 ns |
| 1000 ohm | 1.5 V | 30 kohm | 1.40 V | 0.50 V | 66 ns / 60 ns |
| 1000 ohm | 2.0 V | 19 kohm | 1.80 V | 0.90 V | 46 ns / 70 ns |
| 1000 ohm | 2.0 V | 30 kohm | 1.87 V | 0.97 V | 46 ns / 75 ns |
| 2200 ohm | 1.5 V | 19 kohm | 1.21 V | 0.31 V | 166 ns / 105 ns |
| 2200 ohm | 1.5 V | 30 kohm | 1.31 V | 0.41 V | 156 ns / 120 ns |
| 2200 ohm | 2.0 V | 19 kohm | 1.62 V | 0.72 V | 106 ns / 135 ns |
| 2200 ohm | 2.0 V | 30 kohm | 1.74 V | 0.84 V | 101 ns / 155 ns |
| 4700 ohm | 1.5 V | 19 kohm | 1.00 V | 0.10 V | 501 ns / 145 ns |
| 4700 ohm | 1.5 V | 30 kohm | 1.14 V | 0.24 V | 386 ns / 200 ns |
| 4700 ohm | 2.0 V | 19 kohm | 1.34 V | 0.44 V | 251 ns / 205 ns |
| 4700 ohm | 2.0 V | 30 kohm | 1.52 V | 0.62 V | 226 ns / 265 ns |

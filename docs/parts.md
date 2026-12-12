# e39logger: approved parts

Every part here has the owner's go. Stock and prices were read from the live JLCPCB parts search on 2026-11-27 and must be re-checked before ordering. The maker column must be checked on every order, because JLCPCB lists clones under well-known part numbers.

Grade: "Auto" means an automotive-qualified part or series. "Std" means commercial grade.

## Power input (block 1)

| Function | Part | Maker | Package | Grade | JLCPCB | Library | Stock | Price EUR | Notes |
|---|---|---|---|---|---|---|---|---|---|
| ~~Board fuse holders~~ removed 2026-12-12, fuses are inline | 01530007Z | Littelfuse | Through-hole, horizontal | Auto use stated | C206906 | Extended | 976 | 2.80 | Takes a MINI blade fuse, 32 V, up to 20 A. Datasheet confirmed. |
| Series diode | S3MB-13-F | Diodes Incorporated | SMB | Std | C70426 | Extended | 14,776 | 0.14 | 1000 V, 3 A rectifier |
| Capacitors in front of the limiter (2) | AC1206KKX7RYBB104 | Yageo | 1206 | Auto | C5552726 | Extended | 1,487 | 0.11 | 100 nF, 250 V, X7R |
| Limiter transistor | IXTA3N50D2 | Littelfuse/IXYS | TO-263 | Std | C3281645 | Extended | 286 | 4.55 | 500 V depletion type, 1.5 ohm. Datasheet confirmed. |
| Limiter gate zeners (2, in parallel) | MMSZ5254BQ-7-F | Diodes Incorporated | SOD-123 | Auto suffix | C6909633 | Extended | 2,551 | 0.04 | 27 V, 25.65 to 28.35 V. Replaces the BZT52C30. The second zener covers a single zener failing open. Owner decisions 2026-11-27 and 2026-11-28. |
| Inline fuse, permanent 12 V (same type, 2 A, for the switched feed) | 0997002.WXN | Littelfuse | MINI blade, 58 V | Auto use | C3661386 | Extended | 2,058 | 0.60 | 2 A. Not rated to interrupt the worst-case fault voltage: bench test required. |
| Bulk capacitor behind the limiter | EEHZA1H101P | Panasonic | 10 x 10.2 mm can | Auto series (to confirm) | C109086 | Extended | 1,804 | 0.75 | 100 µF, 50 V polymer hybrid, 10,000 h at 105 °C |

## Regulators (block 2)

| Function | Part | Maker | Package | Grade | JLCPCB | Library | Stock | Price EUR | Notes |
|---|---|---|---|---|---|---|---|---|---|
| Always-on 3.3 V regulator | BD733L2FP3-CE2 | ROHM | SOT-223 | Auto, Grade 1 | C2981755 | Extended | 932 | 0.50 | 45 V, 200 mA, 6 µA. Datasheet confirmed. |
| Awake 3.3 V regulator | LMR14030SQDDARQ1 | TI | HSOIC-8 | Auto, Grade 1 | C485817 | Extended | 2,311 | 2.25 | 40 V, 3.5 A, 400 kHz. Datasheet confirmed. |
| LTE 3.8 V regulator | LMR14030SQDDARQ1 | TI | HSOIC-8 | Auto, Grade 1 | C485817 | Extended | as above | 2.25 | Second one, fitted only with the modem |
| Regulator diode (1 per LMR14030) | MBRS360BT3G | onsemi | SMB | Std | C59027 | Extended | 26,006 | 0.23 | 60 V, 3 A Schottky |
| Coil (1 per LMR14030) | SPM10065VT-100M-D | TDK | 10.5 x 10 mm | Auto series (to confirm) | C5119327 | Extended | 977 | 0.78 | 10 µH, 21 mohm |
| Regulator input capacitors | GCM32EC71H106KA03L | Murata | 1210 | Auto | C126612 | Extended | 24,630 | 0.27 | 10 µF, 50 V, X7S |
| Always-on regulator input capacitor | GCM21BR71H105KA03L | Murata | 0805 | Auto | C126592 | Extended | 20,037 | 0.08 | 1 µF, 50 V, X7R |
| Regulator output capacitors | CL32B226KOJNNNE | Samsung | 1210 | Std | C55530 | Extended | 122,641 | 0.11 | 22 µF, 16 V, X7R |
| Power switch joining the regulators | TPS2116DRLR | TI | SOT-583 | Std | C3235557 | Extended | 54,308 | 0.34 | Priority multiplexer, 2.5 A. Replaces the LM66200 after the review (owner decision 2026-11-27). Awake regulator set to 3.3 V. |
| 3.3 V rail capacitors (4) | CL32B226KOJNNNE | Samsung | 1210 | Std | C55530 | Extended | 122,641 | 0.11 | Four 22 µF ceramics. Replace the Murata polymer part (withdrawn for its 50 µA class leakage limit). Owner decision 2026-11-27. |

## Bus interfaces (blocks 3, 4 and 5)

| Function | Part | Maker | Package | Grade | JLCPCB | Library | Stock | Price EUR | Notes |
|---|---|---|---|---|---|---|---|---|---|
| I-bus and K-bus receiver, one per bus | TLV7031QDBVRQ1 | TI | SOT-23-5 | Auto, Grade 1 | C3658921 | Extended | 1,315 | 0.78 | 315 nA comparator. Datasheet confirmed. |
| CAN transceiver, wired permanently silent | TJA1051T/3/1J | NXP | SO8 | Auto | C38695 | Extended | 141,055 | 0.50 | Maker must be NXP: clones are listed under this name |
| 5 V regulator for the CAN transceiver | TPS7B8250QDGNRQ1 | TI | HVSSOP-8 | Auto | C424924 | Extended | 2,982 | 1.99 | 40 V, enable pin, 0.3 µA shut down |
| D-bus transceiver | TJA1027T/20/1J | NXP | SO8 | Auto | C194371 | Extended | 61,499 | 0.56 | Powered from switched 12 V, clamped below 18 V |

Candidates under the passives rule for these blocks, not yet confirmed in the schematic:

| Function | Part | JLCPCB | Library | Stock | Notes |
|---|---|---|---|---|---|
| Bus divider resistors, 2.2 Mohm 1206 | Vishay CRCW12062M20FKEA | C2090939 | Extended | 1,194 | 200 V rating, automotive series |
| Reference divider resistors, 4.7 Mohm 1206 | Vishay CRCW12064M70FKEA | C2080736 | Extended | 1,470 | 200 V rating |
| Hysteresis resistor, 22 Mohm 0805 | Uniroyal 0805W8F2205T5E | C34719 | Extended | 10,002 | Commercial grade, on the 3.3 V side |
| 150 kohm 0603 | Uniroyal 0603WAF1503T5E | C22807 | Basic | 746,416 | |
| 165 kohm 0603 | Uniroyal 0603WAF1653T5E | C22816 | Extended | 10,352 | Could be swapped for a Basic value |
| CAN series resistors, 1 kohm 0603 | Yageo AC0603FR-071KL | C116692 | Extended | 4,170,000 | Automotive series, on the bus wires |
| CAN TVS | onsemi SZNUP2105LT1G | C233494 | Extended | 178,033 | Automotive, placed behind the series resistors |

## Processor and peripherals (block 6)

| Function | Part | Maker | Package | Grade | JLCPCB | Library | Stock | Price EUR | Notes |
|---|---|---|---|---|---|---|---|---|---|
| Processor module | ESP32-S3-WROOM-1U-N16R2 | Espressif | Module, external antenna connector | Std, minus 40 to 85 °C | C3013945 | Extended | 3,405 | 4.66 | All 36 pads usable. No automotive version exists. |
| Storage | KLM8G1GETF-B041 | Samsung | FBGA-153 | Std, minus 25 to 85 °C | C499918 | Extended | 529 | 18.60 | 8 GB eMMC 5.1. Compatibility with the ESP32-S3 host to confirm. |
| GPS | MAX-M10S-00B | u-blox | LCC-18 | Std, minus 40 to 85 °C | C4153167 | Extended | 989 | 9.82 | I2C, backup supply 28 µA. Datasheet read. |
| Motion sensor | ASM330LHHTR | ST | LGA-14 | Auto family | C459826 | Extended | 3,051 | 4.98 | 6-axis, on SPI. Datasheet still to read. |

| FRAM | MB85RC64TAPNF-G-BDERE1 | Ramxeed (Fujitsu) | SOP-8 | Std | C189804 | Extended | 24,431 | 0.87 | 64 kbit, I2C. Address to confirm against the clock chip. |
| USB-C socket | TYPE-C-31-M-12 | Korean Hroparts | 16-pin | Std | C165948 | Extended | 394,205 | 0.17 | |
| USB protection | USBLC6-2SC6Y | ST | SOT-23-6 | Auto | C2969755 | Extended | 5,127 | 0.31 | |
| Small limiter for the switched 12 V input | DN2540N8-G | Microchip | SOT-89 | Std | C145573 | Extended | 503 | 1.75 | 400 V depletion type, with a 13 V zener. Datasheet read, simulated. |

| Clock chip | RV-3032-C7 (TA-QA) | Micro Crystal | 3.2 x 1.5 mm | Auto (AEC-Q200) | C5366550 | Extended | 2,861 | 3.33 | 2.5 ppm, 160 nA, I2C address 0x51. Clock output to be switched off. |
| LTE modem (optional fit) | EG915U-EU (EG915UEUAC-N05-SNNSA) | Quectel | 126-pad LGA | Std | C7471302 | Extended | 590 | 10.96 | European bands confirmed. Needs a 1.8 V level shifter, not yet chosen. |

## Added on 2026-11-28

| Function | Part | Maker | Package | Grade | JLCPCB | Library | Stock | Price EUR | Notes |
|---|---|---|---|---|---|---|---|---|---|
| Crowbar thyristor (dropped) | BT151S-650R,118 | WeEn | DPAK | Std | C256454 | Extended | 760 | 1.17 | Not used: the crowbar was dropped on 2026-11-28, see `design-decisions.md`. |
| LTE level shifter (optional fit) | TXU0202QDCURQ1 | TI | VSSOP-8 | Auto | C7372013 | Extended | 3,596 | 0.88 | One signal each way, high impedance when either supply is off. Flow control unused. |
| Nano-SIM holder (optional fit) | SMN-303-ARP7 | XUNPU | Push-push | Std, minus 40 to 85 °C | C5137194 | Extended | 4,560 | 0.46 | Card detect contact |
| Antenna jacks (3) | BWSMA-KE-P001 (candidate) | BAT WIRELESS | SMA, board edge | Std | C496550 | Extended | 76,297 | 0.37 | Owner chose SMA at the board edge. Exact part still to confirm against the 1.6 mm board. |

## Small parts chosen under the passives rule (no separate go asked)

The owner's rule: Basic commercial parts for ordinary jobs, automotive parts on the 12 V line, bus wires and stressed positions.

| Function | Part | Maker | JLCPCB | Library | Notes |
|---|---|---|---|---|---|
| Resistors 100 k, 27 k, 1 M, 10 k, 100 ohm, 1 %, 0603 | 0603WAF series | Uniroyal | C25803, C22967, C22935, C25804, C22775 | Basic | Commercial grade |
| Frequency resistor 63.4 k and LTE divider 24.3 k | 0603WAF6342T5E, 0603WAF2432T5E | Uniroyal | C23093, C23348 | Extended | To be swapped for Basic values in the schematic if the resulting frequency and voltage are acceptable |
| 100 nF 50 V decoupling, 0603 | CC0603KRX7R9BB104 | Yageo | C14663 | Basic | For the 3.3 V side |
| 100 nF 50 V on the limiter node, 0603 | GCM188R71H104KA57D | Murata | C85864 | Extended | Automotive series |
| Always-on regulator output capacitor, 4.7 µF 16 V X7R 0805 | GCM21BR71C475KA73L | Murata | C90791 | Extended | No Basic X7R part of this value was found |
| Gate-source clamp zener, about 7.5 V | BZT52C7V5 class, Changjing (CJ) | to look up | Extended | Changed from 12 V after the review. Exact part to look up. |

## Still to confirm from datasheets

- TDK SPM10065VT-100M-D: automotive qualification, saturation and heating currents.
- Panasonic EEHZA1H101P: automotive qualification and ripple current at 400 kHz.
- LM66200: sleep-current maximum over temperature.
- BD733L2: stable output capacitor range.

## Datasheet notes added by the review response (2026-11-27)

No approval is changed here. Detail in `review-response.md`.

- LM66200: sleep-current maximum confirmed, 3.7 µA to 85 °C and 4.5 µA to 105 °C. No selection threshold is specified (decision D1).
- Panasonic EEHZA1H101P: AEC-Q200 confirmed. Leakage limit 50 µA at rated voltage (decision D7).
- Murata ECASD40J107M015K00: leakage limit 63 µA at rated voltage, on the always-on rail (decision D7).
- BZT52C30: 28.0 to 32.0 V at 2 mA, 24.4 to 29.4 mV/K. Limiter output up to 39.3 V at 85 °C (decision D2).
- BZT52C12 gate-source clamp: proposed 7.5 V of the same series, cathode to source (with D2).
- S3MB-13-F: 1.15 V maximum is at 3 A. Typical 0.82 V at 0.3 A.
- Still open: TDK coil qualification and currents, BD733L2 stable capacitor range.

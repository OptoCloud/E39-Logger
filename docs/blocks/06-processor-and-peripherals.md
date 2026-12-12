# Block 6: processor module and peripherals

Status: processor, storage, GPS and motion sensor decided. Clock, FRAM, LTE, SIM holder and USB parts still open. 2026-11-27.

Source: live JLCPCB parts search, plus the Espressif ESP32-S3-WROOM-1/1U datasheet v1.8 and the ESP32-S3 series datasheet v2.2. Prices are EUR for one piece. **Every in-stock part found is Extended. There is no Basic part for any of these functions.**

## Processor module

Facts from the Espressif datasheets:

| Item | Finding |
|---|---|
| Pads | 36 GPIOs: 0 to 21 and 35 to 48 |
| Octal memory variants (R8, R16V) | Lose GPIO35, 36 and 37, leaving 33. Rated only to 65 °C (85 °C with a reduced-memory mode). |
| Variants without memory or with 2 MB (N.., ..R2) | All 36 pads, minus 40 to 85 °C |
| 105 °C variant (H4) | Exists, but not stocked (special order) |
| Automotive version | None exists |
| Strapping pins | GPIO0 (pulled up), GPIO45 and GPIO46 (pulled down), GPIO3 (floating, must be defined by the circuit) |
| Fixed functions | USB on GPIO19 and 20, default serial port on GPIO43 and 44, JTAG on GPIO39 to 42 |
| Wake-capable pins | GPIO0 to 21 |
| Analog inputs | GPIO1 to 10 on the first converter, GPIO11 to 20 on the second |
| Power-up glitches | Short low pulses on GPIO1 to 14, 17 and 18, and high pulses on GPIO19 and 20, at power-up |
| Memory card host | Two slots, 1, 4 or 8 bit, supports eMMC 4.5 and 4.51. Compatibility with eMMC 5.x parts is not confirmed. |
| Serial ports and CAN | Three UARTs, one CAN controller, all routable to any pin |
| Current | Deep sleep 7 to 8 µA. Peak 355 mA while transmitting Wi-Fi. Supply of 500 mA or more recommended. |
| WROOM-1 against WROOM-1U | Built-in PCB antenna (18 x 25.5 mm) against a connector for an external antenna (18 x 19.2 mm) |

**Pin budget:** the design needs about 36 signals, and the module has exactly 36 pads on the non-octal variants, including the USB pins, all four strapping pins and the default serial port. There is no spare. An octal-memory variant cannot fit at all.

In stock (selection):

| Part | Antenna | Flash / extra memory | JLCPCB | Stock | Price |
|---|---|---|---|---|---|
| ESP32-S3-WROOM-1U-N16 | External | 16 MB / none | C2980298 | 3,833 | 4.09 |
| ESP32-S3-WROOM-1U-N16R2 | External | 16 MB / 2 MB | C3013945 | 3,405 | 4.66 |
| ESP32-S3-WROOM-1U-N8R2 | External | 8 MB / 2 MB | C3013944 | 2,651 | 4.11 |
| ESP32-S3-WROOM-1U-N8 | External | 8 MB / none | C2980297 | 1,492 | 4.16 |
| ESP32-S3-WROOM-1-N16R2 | PCB | 16 MB / 2 MB | C2913205 | 6,503 | 4.66 |
| ESP32-S3-WROOM-1-N8R2 | PCB | 8 MB / 2 MB | C2913204 | 8,484 | 4.26 |
| ESP32-S3-WROOM-1-N16 | PCB | 16 MB / none | C2913199 | 895 | 4.48 |
| ESP32-S3-WROOM-1-N16R8 (octal, does not fit) | PCB | 16 MB / 8 MB | C2913202 | 32,328 | 4.83 |

## Storage

| Part | Maker | Type | Temperature | JLCPCB | Stock | Price |
|---|---|---|---|---|---|---|
| KLM8G1GETF-B041 | Samsung | eMMC 5.1, 8 GB | minus 25 to 85 °C | C499918 | 529 | 18.60 |
| FEMDME008G-A8A39 | FORESEE | eMMC 5.1, 7.3 GB | minus 40 to 105 °C | C3249972 | 120 | 42.55 |
| SDINBDG4-8G-XI1 | SanDisk | eMMC 5.1, 8 GB | minus 40 to 85 °C | C577445 | 1,460 | 63.25 |
| MKEV008GCB-SC510 | MK | eMMC 5.1, 8 GB | minus 25 to 85 °C | C2987689 | 205 | 36.63 |
| MKDV8GIL-AST | MK | SD NAND, about 1 GB | minus 40 to 85 °C | C26159627 | 1,637 | 26.49 |
| MKDV4GIL-ABC | MK | SD NAND, about 0.5 GB | minus 40 to 85 °C | C55223696 | 344 | 13.91 |

- **eMMC is far more expensive than assumed when it was chosen.** The cheapest 8 GB part is 18.60 EUR and only rated to minus 25 °C. Parts rated to minus 40 °C cost 42 to 63 EUR.
- MK's SD NAND is listed in gigabits: "8Gbit" is about 1 GB.
- No usable stock: Micron, Kioxia, ISSI and Kingston eMMC, and the XTX SD NAND parts.
- Not surveyed: SPI NAND flash.

## FRAM (I2C)

| Part | Maker | Size | JLCPCB | Stock | Price |
|---|---|---|---|---|---|
| MB85RC64TAPNF-G-BDERE1 | Ramxeed (Fujitsu) | 64 kbit, 1.8 to 3.6 V, SOP-8 | C189804 | 24,431 | 0.87 |
| FM24CL64B-GTR | Infineon | 64 kbit, 2.7 to 3.65 V, SOIC-8 | C9829 | 18,648 | 1.45 |
| MB85RC256VPNF-G-AMERE2 | Ramxeed (Fujitsu) | 256 kbit | C45273903 | 16,390 | 1.97 |
| MB85RC16PNF-G-JNERE1 | Ramxeed (Fujitsu) | 16 kbit | C8739 | 18,338 | 0.65 |

Automotive-grade FRAM (FM24CL64B-GA, CY15B064J) is pre-order only. I2C addresses were not confirmed, so the possible clash with the clock chip at 0x51 is still open.

## Real-time clock

| Part | Maker | Listing | JLCPCB | Stock | Price |
|---|---|---|---|---|---|
| RV-3032-C7 (TA-QA) | Micro Crystal | 160 nA, minus 40 to 105 °C, temperature compensated | C5366550 | 2,861 | 3.33 |
| RV-8803-C7 (3 ppm) | Micro Crystal | 240 nA, temperature compensated | C2846926 | 2,958 | 2.84 |
| DS3231SN | ADI/Maxim | SOIC-16 | C9866 | 3,054 | 7.21 |
| PCA2131TF/Q900Y | NXP | 106 nA, automotive | C3301144 | 77 | 5.96 |
| PCF2131TFY | NXP | 64 nA | C3303772 | 130 | 4.46 |
| RX8900CE | Epson | 700 nA | C5903517 | 962 | 3.45 |
| INS5699C, SD3031 | DAPU, WAVE | Chinese compensated types | C7503002, C2988356 | about 2,500 | 1.60, 1.98 |

RV-3028-C7 is pre-order only. The accuracy target ("within a second after weeks") is under review: see `review-response.md` when it is written.

## GPS

| Part | Maker | Interfaces | JLCPCB | Stock | Price |
|---|---|---|---|---|---|
| MAX-M10S-00B | u-blox | Serial and I2C | C4153167 | 989 | 9.82 |
| NEO-M9N-00B | u-blox | Serial, I2C, USB, SPI | C5119087 | 905 | 13.64 |
| L76KB-A58 | Quectel | Serial only | C2916234 | 2,968 | 4.18 |
| ATGM332D-5NR32-G | Zhongkewei | Serial and I2C (I2C not verified in a datasheet) | C49233941 | 2,466 | 1.79 |
| MAX-M8Q-0 | u-blox | Serial and I2C | C6898733 | 114 | 8.51 |

Antenna connector: Hirose U.FL-R-SMT-1(80), C88374, 240,690 in stock, 0.09. SMA and FAKRA connectors were not checked.

MAX-M10S datasheet facts: supply 1.76 to 3.6 V, backup supply 1.65 to 3.6 V, minus 40 to 85 °C, no automotive statement. Hardware backup draws 28 µA. **In hardware backup its pins must not be driven**, so the I2C pull-ups must sit on the switched rail. It can bias an active antenna from its own pin (50 mA maximum).

## Motion sensor (6-axis)

| Part | Maker | Listing | JLCPCB | Stock | Price |
|---|---|---|---|---|---|
| ASM330LHHTR | ST | Automotive family, minus 40 to 105 °C, 2 to 3.6 V, SPI and I2C | C459826 | 3,051 | 4.98 |
| ISM330DHCXTR | ST | Industrial, minus 40 to 105 °C | C2655101 | 7,556 | 4.97 |
| LSM6DSOTR | ST | Consumer, minus 40 to 85 °C | C2655100 | 21,629 | 3.60 |
| BMI270 | Bosch | Consumer | C2836813 | 16,752 | 2.18 |
| IIM-42652 | TDK | Industrial, minus 40 to 105 °C | C2988404 | 2,278 | 11.26 |

## LTE modem and SIM holder

| Part | Maker | Listing | JLCPCB | Stock | Price |
|---|---|---|---|---|---|
| EG915UEUAC-N05-SNNSA | Quectel | none | C7471302 | 590 | 10.96 |
| EG915NEUAC-N06-SNNSA | Quectel | 3.4 to 4.5 V, minus 35 to 75 °C | C5356837 | 347 | 8.76 |
| A7670E-LASE | SIMCom | GSM and LTE, serial and USB | C5362211 | 456 | 8.73 |
| A7672E-FASE | SIMCom | none | C5370391 | 340 | 11.52 |

Band lists are not in the listings and are not confirmed for any of them. **No nano-SIM holder was found in stock** among the parts checked (the two searched are pre-order only). A wider search is still needed.

## USB

| Part | Maker | JLCPCB | Stock | Price |
|---|---|---|---|---|
| TYPE-C-31-M-12, 16-pin receptacle | Korean Hroparts | C165948 | 394,205 | 0.17 |
| TYPE-C 16PIN 2MD(073) | SHOU HAN | C2765186 | 973,981 | 0.07 |
| USBLC6-2SC6Y, automotive | ST | C2969755 | 5,127 | 0.31 |
| USBLC6-2SC6 | ST | C7519 | 27,259 | 0.14 |

## Small limiter transistor for the switched 12 V input (live check)

| Part | Maker | JLCPCB | Stock | Price |
|---|---|---|---|---|
| DN2540N8-G, SOT-89, 400 V | Microchip | C145573 | 503 | 1.75 |
| BSP135H6327, SOT-223, 600 V | Infineon | C3278599 | 470 | 0.71 |

## Not done in this survey

Datasheets for the eMMC, FRAM, clock, motion sensor and LTE candidates. User reports of ESP32-S3 sleep and brown-out pitfalls. SMA and FAKRA antenna connectors. A wider SIM holder search. SPI NAND as a storage alternative.

## Decisions (owner, 2026-11-27)

| Function | Decision |
|---|---|
| Processor module | **ESP32-S3-WROOM-1U-N16R2**, external antenna, 16 MB flash, 2 MB extra memory, all 36 pads, minus 40 to 85 °C. JLCPCB C3013945, 3,405 in stock, 4.66 EUR. |
| Storage | **Samsung KLM8G1GETF-B041**, 8 GB eMMC 5.1. JLCPCB C499918, 529 in stock, 18.60 EUR. Chosen knowing it is rated minus 25 to 85 °C, not minus 40 °C. |
| GPS | **u-blox MAX-M10S-00B**. JLCPCB C4153167, 989 in stock, 9.82 EUR. |
| Motion sensor | **ST ASM330LHHTR**. JLCPCB C459826, 3,051 in stock, 4.98 EUR. |

Open points these choices create:

- **Zero spare pins.** The pin map has to be worked through before the schematic, and some margin recovered.
- **eMMC compatibility:** the ESP32-S3 documents eMMC 4.5 and 4.51. This part is eMMC 5.1. Newer parts normally fall back to the older modes, but that is not confirmed and needs the Samsung datasheet and Espressif's documentation.
- **eMMC below minus 25 °C:** outside its rating on very cold starts. The firmware could hold writes in memory until the part warms up. To be decided when the storage block is designed.
- **Datasheets still to read:** Samsung eMMC, ASM330LHH.
- **An external Wi-Fi antenna and its connector** are now needed, in addition to the GPS and LTE antennas.

## Further decisions (owner, 2026-11-27)

| Function | Decision |
|---|---|
| FRAM | **Fujitsu/Ramxeed MB85RC64TAPNF-G-BDERE1**, 64 kbit, SOP-8, JLCPCB C189804, 24,431 in stock, 0.87 EUR. Go conditional on its datasheet confirming an I2C address that does not clash with the clock chip. |
| USB-C socket | **TYPE-C-31-M-12**, 16-pin, Korean Hroparts, JLCPCB C165948, 394,205 in stock, 0.17 EUR |
| USB protection | **ST USBLC6-2SC6Y** (automotive version), JLCPCB C2969755, 5,127 in stock, 0.31 EUR |
| LTE modem | **Quectel EG915U-EU** taken forward (C7471302, 590 in stock, 10.96 EUR). No final go yet: bands, supply and temperature range must be read from its datasheet first. |
| Clock chip | Not decided. Waiting for the accuracy question raised in the review. |
| Nano-SIM holder | Not found in stock. Wider search needed. |

## Datasheet checks (2026-11-27)

Datasheets saved in `docs/datasheets`.

### FRAM: condition met

Ramxeed MB85RC64TA datasheet DS501-00044-5v1-E.

| Item | Finding |
|---|---|
| I2C address | 0x50 to 0x57, set by three address pins on the SOP-8 package. Tying the middle pin high gives 0x52, clear of the clock chip. |
| Supply | 1.8 to 3.6 V |
| Current | Standby 8 µA typical, 10 maximum. It sits on the switched rail, so this does not count in hibernation. |
| Temperature | minus 40 to plus 105 °C |
| Pins when unpowered | Inputs must stay below the supply plus 0.5 V. With the rail off, the bus must be at or below 0.5 V. This is why the I2C split (owner decision D5) is needed. |

### eMMC: go on paper, with two cautions

Samsung eMMC 5.1 family datasheet Rev 1.1, and Espressif's ESP-IDF memory card host documentation.

| Item | Finding |
|---|---|
| I/O voltage | 1.8 V or 2.7 to 3.6 V, so 3.3 V is allowed |
| Bus | 1, 4 or 8 bit, full backward compatibility stated |
| ESP32-S3 host | 20 MHz and 40 MHz with 1, 4 or 8 lines at 3.3 V. Any pins. The fastest eMMC modes are not supported on the S3, and not needed. |
| Standby current | About 160 µA typical, up to about 485 µA at 85 °C. Off in hibernation. |
| Package | 153-ball, 11.5 x 13 mm, 0.5 mm pitch |

Cautions: no user report of this exact part on an ESP32-S3 was found, so it is unproven in the field. One distributor aggregator lists the part as obsolete (seen in a search snippet only), which matters for future stock.

### LTE modem: bands fit, but it needs level shifting

Quectel EG915U series specification V1.8 and the QuecOpen hardware design V1.0. The standard hardware design guide is behind Quectel's login and was not obtained.

| Item | Finding |
|---|---|
| LTE bands | B1, B3, B5, B7, B8, B20, B28: covers Europe |
| GSM | 850, 900, 1800, 1900 |
| Supply | 3.3 to 4.3 V, typical 3.8 V |
| Peak current | 1.7 A typical, 2.5 A maximum. Supply to be sized for 3 A with GSM. Measured LTE up to 774 mA. |
| Bulk capacitance | About 100 µF low-resistance, reference design shows 470 µF |
| Temperature | minus 35 to plus 75 °C operating, minus 40 to plus 85 °C extended |
| Off current | 32 µA when off but still supplied. Its regulator is shut down in hibernation, so this does not count. |
| Serial port | **1.8 V logic, 2.3 V absolute maximum.** A level shifter to the 3.3 V processor is required. |
| Power control | A power key held low 2 s to switch on and 3 s to switch off. Power must not be cut before it has shut down. |
| GPS | None in this module |
| Package | 126-pad LGA, 23.6 x 19.9 mm |

### Clock chips

| Item | RV-3032-C7 | RV-8803-C7 | PCA2131 |
|---|---|---|---|
| I2C address | 0x51 | 0x32 | 0x53 |
| Timekeeping current | 160 nA typical, 750 nA maximum to 85 °C | 240 nA typical | 106 nA typical |
| Accuracy | 2.5 ppm from minus 40 to 85 °C (1.5 s per week) | 3 ppm (1.8 s per week) | 3 ppm typical |
| Software trim | Yes, 0.24 ppm steps | Yes, 0.24 ppm steps | Yes, about 2 ppm steps |
| Event input that can time-stamp a GPS pulse | Yes, to 1/100 s | Yes | Yes, four inputs |
| Clock output | **On by default at 32 kHz**, costing about 1 µA until switched off in its settings | Gated by a pin | On by default |
| Automotive | AEC-Q200 version (the QA suffix, which is the one in stock) | AEC-Q104 version | AEC-Q100 |

### Motion sensor: not confirmed

The ST ASM330LHH datasheet could not be downloaded (the ST site timed out, distributors refused). The owner needs to download it by hand.

### SIM holders and antenna connectors: live JLCPCB lookup, all Extended

| Part | Maker | Type | JLCPCB | Stock | Price |
|---|---|---|---|---|---|
| SMN-303-ARP7 | XUNPU | Nano-SIM, push-push, card detect, minus 40 to 85 °C | C5137194 | 4,560 | 0.46 |
| SMN-303 | XUNPU | Nano-SIM, push-push, card detect | C266888 | 56,144 | 0.39 |
| SMN-305 | XUNPU | Nano-SIM, hinged | C266890 | 51,779 | 0.19 |
| SIM8060-6-0-14-00-A | GCT | Nano-SIM, hinged | C6296715 | 1,861 | 1.51 |
| SIM8066-6-1-14-01-A | GCT | Nano-SIM, push-push, card detect. Chosen 2026-12-07 | C3032925 | not shown | not shown |
| 693043020611 | Wurth | Nano-SIM, push-pull | C3647021 | 1,883 | 2.32 |
| ESDA6V1-5SC6Y | ST | SIM line protection, automotive | C2970918 | 5,390 | 0.19 |
| BWSMA-KE-P001 | BAT WIRELESS | SMA jack, board edge | C496550 | 76,297 | 0.37 |
| BWSMA-KWE-Z001 | BAT WIRELESS | SMA jack, right angle | C496551 | 109,984 | 0.47 |
| KH-SMA-KE8-G | Kinghelm | SMA jack, board edge | C530661 | 4,874 | 0.42 |
| U.FL-R-SMT-1(80) | Hirose | U.FL receptacle | C88374 | 240,690 | 0.09 |

No FAKRA board connector was found in stock.

## Decisions after the datasheet checks (owner, 2026-11-27)

| Function | Decision |
|---|---|
| Clock chip | **Micro Crystal RV-3032-C7, automotive (QA) version**, JLCPCB C5366550, 2,861 in stock, 3.33 EUR. Its 32 kHz clock output must be switched off in its settings. The FRAM is set to address 0x52 to stay clear of it. |
| LTE modem | **Quectel EG915U-EU: go**, JLCPCB C7471302, 590 in stock, 10.96 EUR. A level shifter between its 1.8 V serial port and the 3.3 V processor is needed and not yet chosen. Quectel's full hardware design guide (behind a login) is still to be obtained. |
| Antenna connectors | **SMA jacks at the board edge** for GPS, Wi-Fi and LTE. Candidate: BWSMA-KE-P001 (C496550). The Wi-Fi module's own small connector needs a short internal cable to its jack. |
| FRAM | Condition met: address 0x52. Approved part stands. |

Still open in this block: the motion sensor datasheet (owner to download), the level shifter, the SIM holder and its protection, the exact SMA part, and the pin map.


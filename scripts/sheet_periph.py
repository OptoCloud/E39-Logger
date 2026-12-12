# Sheet 4: storage, GPS, motion sensor, clock and FRAM.  Executed from design.py (shares its names).
box('RV-3032-C7', [('6', 'VDD', 'power_in'), ('1', 'VBACKUP', 'power_in'), ('5', 'VSS', 'power_in')],
    [('8', 'SCL', 'input'), ('2', 'SDA', 'bidirectional'), ('4', 'EVI', 'input'), ('3', 'INT', 'open_collector'), ('7', 'CLKOUT', 'output')],
    footprint='e39logger:MicroCrystal_C7_3.2x1.5mm', desc='Temperature-compensated real-time clock, I2C address 0x51')
box('KLM8G1GETF', [('M6', 'CLK', 'input'), ('M5', 'CMD', 'bidirectional'), ('A3', 'DAT0', 'bidirectional'), ('A4', 'DAT1', 'bidirectional'),
                   ('A5', 'DAT2', 'bidirectional'), ('B2', 'DAT3', 'bidirectional'), ('B3', 'DAT4', 'bidirectional'), ('B4', 'DAT5', 'bidirectional'),
                   ('B5', 'DAT6', 'bidirectional'), ('B6', 'DAT7', 'bidirectional'), ('K5', 'RSTN', 'input'), ('H5', 'DS', 'output'), ('C2', 'VDDI', 'passive')],
    [('E6', 'VCC', 'power_in'), ('F5', 'VCC', 'power_in'), ('J10', 'VCC', 'power_in'), ('K9', 'VCC', 'power_in'),
     ('C6', 'VCCQ', 'power_in'), ('M4', 'VCCQ', 'power_in'), ('N4', 'VCCQ', 'power_in'), ('P3', 'VCCQ', 'power_in'), ('P5', 'VCCQ', 'power_in')] +
    [(b_, 'VSS', 'power_in') for b_ in ('A6', 'C4', 'E7', 'G5', 'H10', 'J5', 'K8', 'N2', 'N5', 'P4', 'P6')],
    footprint='Package_BGA:LFBGA-153_11.5x13mm_Layout14x14_P0.5mm', desc='8 GB eMMC 5.1, 153-ball. Unlisted balls are not connected.', pitch=2 * g.G)
box('MAX-M10S', [('8', 'VCC', 'power_in'), ('7', 'VCC_IO', 'power_in'), ('6', 'V_BCKP', 'power_in'), ('14', 'VCC_RF', 'power_out'), ('11', 'RF_IN', 'input'),
                 ('1,10,12', 'GND', 'power_in')],
    [('16', 'SDA', 'bidirectional'), ('17', 'SCL', 'input'), ('4', 'TIMEPULSE', 'output'), ('2', 'TXD', 'output'), ('3', 'RXD', 'input'),
     ('5', 'EXTINT', 'input'), ('9', 'RESET_N', 'input'), ('13', 'LNA_EN', 'output'), ('15', 'VIO_SEL', 'input'), ('18', 'SAFEBOOT_N', 'input')],
    footprint='RF_GPS:ublox_MAX', desc='u-blox M10 GNSS receiver')
box('ASM330LHH', [('8', 'VDD', 'power_in'), ('5', 'VDDIO', 'power_in'), ('6,7', 'GND', 'power_in'), ('2', 'SDx', 'input'), ('3', 'SCx', 'input')],
    [('12', 'CS', 'input'), ('13', 'SCL', 'input'), ('14', 'SDA', 'bidirectional'), ('1', 'SDO/SA0', 'output'), ('4', 'INT1', 'output'), ('9', 'INT2', 'output'),
     ('10', 'OCS_AUX', 'input'), ('11', 'SDO_AUX', 'output')],
    footprint='Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y', desc='Automotive 6-axis motion sensor. Pinout taken from the ISM330DHCX: confirm against the ASM330LHH datasheet.')
box('MB85RC64TA', [('8', 'VDD', 'power_in'), ('1', 'A0', 'input'), ('2', 'A1', 'input'), ('3', 'A2', 'input'), ('4', 'VSS', 'power_in')],
    [('5', 'SDA', 'bidirectional'), ('6', 'SCL', 'input'), ('7', 'WP', 'input')],
    footprint='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', desc='64 kbit I2C FRAM')

q = d.sheet('periph', 'Storage, GPS, motion sensor, clock and FRAM')
q.text('eMMC on the 4-bit memory card host. Powered from the switched peripheral rail.')
q.part('U20', NAME + ':KLM8G1GETF', 'KLM8G1GETF-B041',
       {'CLK': 'MMC_CLK_R', 'CMD': 'MMC_CMD', 'DAT0': 'MMC_D0', 'DAT1': 'MMC_D1', 'DAT2': 'MMC_D2', 'DAT3': 'MMC_D3',
        'DAT4': NC, 'DAT5': NC, 'DAT6': NC, 'DAT7': NC, 'RSTN': 'MMC_RST', 'DS': NC, 'VDDI': 'MMC_VDDI',
        'VCC': '+3V3_PER', 'VCCQ': '+3V3_PER', 'VSS': 'GND'}, lcsc='C499918', mpn='KLM8G1GETF-B041', mfr='Samsung')
R(q, '22R', 'MMC_CLK', 'MMC_CLK_R', note='Series damping on the clock')
R(q, '10k', '+3V3_PER', 'MMC_CMD')
for n_ in ('MMC_D0', 'MMC_D1', 'MMC_D2', 'MMC_D3'):
    R(q, '47k', '+3V3_PER', n_)
R(q, '10k', '+3V3_PER', 'MMC_RST')
C(q, '1u', 'MMC_VDDI', 'GND', C0603)
C(q, '4u7 16V', '+3V3_PER', 'GND', C0805, 'C90791', 'GCM21BR71C475KA73L', 'Murata')
C100n(q, '+3V3_PER')
C100n(q, '+3V3_PER')

q.text('GPS on I2C with an external active antenna. The backup supply comes straight from a processor pin (28 uA).')
RST = '~' + '{RESET}'
SAFE = '~' + '{SAFEBOOT}'
q.part('U21', NAME + ':MAX-M10S', 'MAX-M10S-00B',
       {'GND': 'GND', 'TXD': NC, 'RXD': NC, 'TIMEPULSE': 'GPS_PPS', 'EXTINT': NC, 'V_BCKP': 'GPS_VBCKP', 'VCC_IO': '+3V3_PER', 'VCC': '+3V3_PER',
        'RESET_N': NC, 'RF_IN': 'GPS_RF', 'LNA_EN': NC, 'VCC_RF': 'GPS_VRF', 'VIO_SEL': NC, 'SDA': 'I2C_SDA', 'SCL': 'I2C_SCL', 'SAFEBOOT_N': NC},
       'RF_GPS:ublox_MAX', 'C4153167', 'MAX-M10S-00B', 'u-blox')
C100n(q, '+3V3_PER')
R(q, '1k', 'GPS_BCKP_EN', 'GPS_VBCKP')
C100n(q, 'GPS_VBCKP')
q.flag('GPS_VBCKP')
R(q, '10R', 'GPS_VRF', 'GPS_BIAS', note='Antenna supply current limit')
q.part(ref('L'), 'Device:L', '27n', {'1': 'GPS_BIAS', '2': 'GPS_ANT'}, 'Inductor_SMD:L_0402_1005Metric', 'C12669', 'LQG15HS27NJ02D', 'Murata', note='Bias feed for the active antenna')
C(q, '100p', 'GPS_ANT', 'GPS_RF', 'Capacitor_SMD:C_0402_1005Metric', note='DC block')
C(q, '10n', 'GPS_BIAS', 'GND', C0603)
q.part('J3', 'Connector:Conn_Coaxial', 'GPS antenna (SMA)', {'In': 'GPS_ANT', 'Ext': 'GND'}, 'e39logger:SMA_Edge_BWSMA-KE-P001', 'C496550', 'BWSMA-KE-P001', 'BAT WIRELESS')
q.part('J4', 'Connector:Conn_Coaxial', 'Wi-Fi antenna (SMA)', {'In': 'WIFI_ANT', 'Ext': 'GND'}, 'e39logger:SMA_Edge_BWSMA-KE-P001', 'C496550', 'BWSMA-KE-P001', 'BAT WIRELESS')
q.part('J5', 'Connector:Conn_Coaxial', 'Wi-Fi link (U.FL)', {'In': 'WIFI_ANT', 'Ext': 'GND'}, 'Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical', 'C88374', 'U.FL-R-SMT-1(80)', 'Hirose',
       note='Short cable from the module antenna connector to this, then to the SMA jack')

q.text('Motion sensor on its own SPI link. Symbol is the ISM330DHCX: pinout to be confirmed against the ASM330LHH datasheet.')
q.part('U22', NAME + ':ASM330LHH', 'ASM330LHHTR',
       {'SDO/SA0': 'IMU_MISO', 'SDx': 'GND', 'SCx': 'GND', 'INT1': 'IMU_INT', 'VDDIO': '+3V3_PER', 'GND': 'GND', 'VDD': '+3V3_PER', 'INT2': NC,
        'OCS_AUX': NC, 'SDO_AUX': NC, 'CS': 'IMU_CS', 'SCL': 'IMU_SCK', 'SDA': 'IMU_MOSI'},
       'Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y', 'C459826', 'ASM330LHHTR', 'STMicroelectronics')
C100n(q, '+3V3_PER')
C100n(q, '+3V3_PER')

q.text('FRAM (address 0x52) on the switched rail, and the clock chip (address 0x51) on the always-on rail')
q.part('U23', NAME + ':MB85RC64TA', 'MB85RC64TA', {'A0': 'GND', 'A1': '+3V3_PER', 'A2': 'GND', 'VSS': 'GND', 'SDA': 'I2C_SDA', 'SCL': 'I2C_SCL', 'WP': 'GND', 'VDD': '+3V3_PER'},
       'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'C189804', 'MB85RC64TAPNF-G-BDERE1', 'Ramxeed (Fujitsu)')
C100n(q, '+3V3_PER')
q.part('U24', NAME + ':RV-3032-C7', 'RV-3032-C7', {'VDD': '+3V3', 'VBACKUP': 'GND', 'VSS': 'GND', 'SCL': 'I2C_SCL', 'SDA': 'I2C_SDA', 'EVI': 'GPS_PPS', 'INT': NC, 'CLKOUT': NC},
       lcsc='C5366550', mpn='RV-3032-C7 TA QA', mfr='Micro Crystal', note='Clock output to be switched off in its settings. VBACKUP unused: tie-off to confirm.')
C100n(q, '+3V3')

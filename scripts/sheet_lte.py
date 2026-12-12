# Sheet 5: optional LTE modem.  Executed from design.py (shares its names).
# Pin numbers from Quectel EG915U Series QuecOpen Hardware Design V1.0, table 6.
# The standard (non-QuecOpen) hardware design guide was not available: check the pinout against it before ordering.
_gnd = [3, 31, 48, 50, 54, 55, 58, 59, 61, 62] + list(range(67, 75)) + list(range(79, 83)) + [89, 90, 91, 100, 101, 102]
_used = [('32', 'VBAT_BB', 'power_in'), ('33', 'VBAT_BB', 'power_in'), ('52', 'VBAT_RF', 'power_in'), ('53', 'VBAT_RF', 'power_in'),
         ('29', 'VDD_EXT', 'power_out'), ('15', 'PWRKEY', 'input'), ('17', 'RESET_N', 'input'),
         ('34', 'MAIN_RXD', 'input'), ('35', 'MAIN_TXD', 'output'),
         ('43', 'USIM1_VDD', 'power_out'), ('45', 'USIM1_DATA', 'bidirectional'), ('46', 'USIM1_CLK', 'output'), ('44', 'USIM1_RST', 'output'),
         ('42', 'USIM1_DET', 'input'), ('47', 'USIM1_GND', 'power_in'),
         ('8', 'USB_VBUS', 'input'), ('9', 'USB_DP', 'bidirectional'), ('10', 'USB_DM', 'bidirectional'), ('75', 'USB_BOOT', 'input'),
         ('20', 'STATUS', 'output'), ('21', 'NET_STATUS', 'output'), ('60', 'ANT_MAIN', 'passive')]
_taken = {int(p[0]) for p in _used} | set(_gnd)
_unused = [(str(n), 'P%d' % n, 'no_connect') for n in range(1, 127) if n not in _taken]
box('EG915U', _used + _unused[:45], [(','.join(str(n) for n in _gnd), 'GND', 'power_in')] + _unused[45:], width=40.64, pitch=2 * g.G,
    footprint='e39logger:Quectel_EG915U_LGA-126', desc='LTE Cat 1 bis module, Europe bands. Pins named Pnn are unused here.')
box('TXU0202', [('3', 'VCCA', 'power_in'), ('5', 'A1', 'input'), ('4', 'A2Y', 'output'), ('2', 'GND', 'power_in')],
    [('7', 'VCCB', 'power_in'), ('8', 'B1Y', 'output'), ('1', 'B2', 'input'), ('6', 'OE', 'input')],
    footprint='Package_SO:VSSOP-8_2.3x2mm_P0.5mm', desc='2-bit fixed-direction level shifter, high impedance when a supply is off')

LTE = dict(note='LTE option')
t = d.sheet('lte', 'Optional LTE modem')
t.text('Quectel EG915U-EU on its own 3.8 V supply (V_LTE). Everything on this sheet is fitted only on boards with the modem.')
nets = {'VBAT_BB': 'V_LTE', 'VBAT_RF': 'V_LTE', 'GND': 'GND', 'USIM1_GND': 'GND', 'VDD_EXT': 'LTE_1V8', 'PWRKEY': 'LTE_PKEY', 'RESET_N': NC,
        'MAIN_RXD': 'LTE_MRXD', 'MAIN_TXD': 'LTE_MTXD', 'USIM1_VDD': 'SIM_VDD', 'USIM1_DATA': 'SIM_IO_M', 'USIM1_CLK': 'SIM_CLK_M', 'USIM1_RST': 'SIM_RST_M',
        'USIM1_DET': NC, 'USB_VBUS': 'LTE_USB_VBUS', 'USB_DP': 'LTE_USB_DP', 'USB_DM': 'LTE_USB_DM', 'USB_BOOT': 'LTE_USB_BOOT',
        'STATUS': NC, 'NET_STATUS': NC, 'ANT_MAIN': 'LTE_RF'}
for _p in _unused:
    nets[_p[0]] = NC
t.part('U30', NAME + ':EG915U', 'EG915U-EU', nets, lcsc='C7471302', mpn='EG915UEUAC-N05-SNNSA', mfr='Quectel', **LTE)
t.part(ref('C'), 'Device:C_Polarized', '470u 6V3 polymer', {'1': 'V_LTE', '2': 'GND'}, 'Capacitor_SMD:CP_Elec_6.3x7.7', 'C54321567', 'MA6.3V470M6X8', 'jieerrui', note='LTE option. Bulk for transmit bursts.')
C22u(t, 'V_LTE', **LTE)
C100n(t, 'V_LTE', **LTE)
C(t, '33p', 'V_LTE', 'GND', C0603, **LTE)
C(t, '10p', 'V_LTE', 'GND', C0603, **LTE)
NFET(t, 'LTE_PWRKEY', 'LTE_PKEY', **LTE)
R(t, '0R', 'LTE_RF', 'LTE_ANT', note='LTE option. Place for antenna matching.')
t.part('J6', 'Connector:Conn_Coaxial', 'LTE antenna (SMA)', {'In': 'LTE_ANT', 'Ext': 'GND'}, 'e39logger:SMA_Edge_BWSMA-KE-P001', 'C496550', 'BWSMA-KE-P001', 'BAT WIRELESS', **LTE)
for net, lab in (('LTE_USB_VBUS', 'M_VBUS'), ('LTE_USB_DP', 'M_DP'), ('LTE_USB_DM', 'M_DM'), ('LTE_USB_BOOT', 'M_BOOT')):
    TP(t, net, lab)

t.text('Level shifter: the modem serial port is 1.8 V logic. It is enabled by the modem own 1.8 V output, so it is off when the modem is.')
t.part('U31', NAME + ':TXU0202', 'TXU0202QDCURQ1',
       {'VCCA': '+3V3', 'A1': 'LTE_TXD', 'A2Y': 'LTE_RXD', 'GND': 'GND', 'VCCB': 'LTE_1V8', 'B1Y': 'LTE_MRXD', 'B2': 'LTE_MTXD', 'OE': 'LTE_1V8'},
       lcsc='C7372013', mpn='TXU0202QDCURQ1', mfr='Texas Instruments', **LTE)
C100n(t, '+3V3', **LTE)
C100n(t, 'LTE_1V8', **LTE)

t.text('Nano-SIM holder')
t.part('J7', 'Connector:SIM_Card', 'Nano-SIM', {'VCC': 'SIM_VDD', 'RST': 'SIM_RST', 'CLK': 'SIM_CLK', 'GND': 'GND', 'VPP': NC, 'I/O': 'SIM_IO'},
       'e39logger:nanoSIM_GCT_SIM8066-6-1-14-01', 'C3032925', 'SIM8066-6-1-14-01-A', 'GCT', **LTE)
R(t, '22R', 'SIM_IO_M', 'SIM_IO', **LTE)
R(t, '22R', 'SIM_CLK_M', 'SIM_CLK', **LTE)
R(t, '22R', 'SIM_RST_M', 'SIM_RST', **LTE)
C100n(t, 'SIM_VDD', **LTE)

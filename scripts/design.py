"""e39logger schematic: parts and nets.  Run:  python design.py   (KiCad's bundled python)

Circuits and the reasons for them are in docs/design-decisions.md and docs/blocks/.
LCSC numbers are filled in only where they were read from the live JLCPCB listing.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import schgen as g  # noqa: E402
from schgen import NC, box  # noqa: E402

PROJ = os.path.dirname(HERE)
NAME = 'e39logger'
RAILS = ['V_LIM', 'VBAT_P', '+3V3', '+3V3_AON', '+3V3_BUCK', '+3V3_PER', '+5V_CAN', 'V_LTE', 'VIGN_P', 'V_DBUS', 'VBUS', 'LTE_1V8']
d = g.Design(NAME, 'E39 bus logger', '2026-11-28', 'B', rails=RAILS)

R0603 = 'Resistor_SMD:R_0603_1608Metric'
R1206 = 'Resistor_SMD:R_1206_3216Metric'
R0805 = 'Resistor_SMD:R_0805_2012Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
C1206 = 'Capacitor_SMD:C_1206_3216Metric'
C1210 = 'Capacitor_SMD:C_1210_3225Metric'
SOD123 = 'Diode_SMD:D_SOD-123'
SMB = 'Diode_SMD:D_SMB'

# value -> (lcsc, mpn, maker) for parts read from the live JLCPCB listing
RES = {'100k': ('C25803', '0603WAF1003T5E', 'Uniroyal'), '27k': ('C22967', '0603WAF2702T5E', 'Uniroyal'),
       '1M': ('C22935', '0603WAF1004T5E', 'Uniroyal'), '10k': ('C25804', '0603WAF1002T5E', 'Uniroyal'),
       '100R': ('C22775', '0603WAF1000T5E', 'Uniroyal'), '150k': ('C22807', '0603WAF1503T5E', 'Uniroyal'),
       '1k': ('C21190', '0603WAF1001T5E', 'Uniroyal'), '4k7': ('C23162', '0603WAF4701T5E', 'Uniroyal'),
       '63k4': ('C23093', '0603WAF6342T5E', 'Uniroyal'), '165k': ('C22816', '0603WAF1653T5E', 'Uniroyal'),
       '0R': ('C21189', '0603WAF0000T5E', 'Uniroyal'), '10R': ('C22859', '0603WAF100JT5E', 'Uniroyal'), '22R': ('C23345', '0603WAF220JT5E', 'Uniroyal'),
       '5k1': ('C23186', '0603WAF5101T5E', 'Uniroyal'), '22k': ('C31850', '0603WAF2202T5E', 'Uniroyal'), '29k4': ('C22974', '0603WAF2942T5E', 'Uniroyal'),
       '47k': ('C25819', '0603WAF4702T5E', 'Uniroyal'), '200k': ('C25811', '0603WAF2003T5E', 'Uniroyal'), '220k': ('C22961', '0603WAF2203T5E', 'Uniroyal')}
RES1206 = {'1k': ('C4410', '1206W4F1001T5E', 'Uniroyal'), '1M': ('C17927', '1206W4F1004T5E', 'Uniroyal')}
CAPS = {('10p', C0603): ('C1634', 'CL10C100JB8NNNC', 'Samsung'), ('33p', C0603): ('C1663', 'CL10C330JB8NNNC', 'Samsung'),
        ('47p', C0603): ('C1671', 'CL10C470JB8NNNC', 'Samsung'), ('220p', C0603): ('C27675', 'CL10C221JB8NNNC', 'Samsung'),
        ('10n', C0603): ('C57112', '0603B103K500NT', 'Fenghua'), ('1u', C0603): ('C15849', 'CL10A105KB8NNNC', 'Samsung'),
        ('100p', 'Capacitor_SMD:C_0402_1005Metric'): ('C1546', '0402CG101J500NT', 'Fenghua')}
_n = {}


def ref(prefix):
    while True:
        _n[prefix] = _n.get(prefix, 0) + 1
        r = '%s%d' % (prefix, _n[prefix])
        if r not in d.refs:
            return r


def R(sh, val, a, b, fp=R0603, lcsc='', mpn='', mfr='', **kw):
    if fp == R0603 and val in RES and not lcsc:
        lcsc, mpn, mfr = RES[val]
    if fp == R1206 and val in RES1206 and not lcsc:
        lcsc, mpn, mfr = RES1206[val]
    sh.part(ref('R'), 'Device:R', val, {'1': a, '2': b}, fp, lcsc, mpn, mfr, **kw)


def C(sh, val, a, b='GND', fp=C0603, lcsc='', mpn='', mfr='', **kw):
    if (val, fp) in CAPS and not lcsc:
        lcsc, mpn, mfr = CAPS[(val, fp)]
    sh.part(ref('C'), 'Device:C', val, {'1': a, '2': b}, fp, lcsc, mpn, mfr, **kw)


def C100n(sh, a, **kw):
    C(sh, '100n', a, 'GND', C0603, 'C14663', 'CC0603KRX7R9BB104', 'Yageo', **kw)


def C22u(sh, a, **kw):
    C(sh, '22u 16V', a, 'GND', C1210, 'C55530', 'CL32B226KOJNNNE', 'Samsung', **kw)


def C10u50(sh, a, **kw):
    C(sh, '10u 50V', a, 'GND', C1210, 'C126612', 'GCM32EC71H106KA03L', 'Murata', **kw)


def C1u50(sh, a, **kw):
    C(sh, '1u 50V', a, 'GND', C0805, 'C126592', 'GCM21BR71H105KA03L', 'Murata', **kw)


def Z(sh, val, k, a, lcsc='', mpn='', mfr='', **kw):
    sh.part(ref('D'), 'Device:D_Zener', val, {'K': k, 'A': a}, SOD123, lcsc, mpn, mfr, **kw)


def Z27(sh, k, a):
    Z(sh, '27V', k, a, 'C6909633', 'MMSZ5254BQ-7-F', 'Diodes Incorporated')


def Z7V5(sh, k, a):
    Z(sh, '7V5', k, a, 'C2121', 'BZT52C7V5', 'Changjing (CJ)')


def NFET(sh, gate, drain, source='GND', **kw):
    sh.part(ref('Q'), 'Transistor_FET:2N7002', '2N7002', {'G': gate, 'D': drain, 'S': source}, 'Package_TO_SOT_SMD:SOT-23', 'C8545', '2N7002', 'Changjing (CJ)', **kw)


def TP(sh, net, label):
    sh.part(ref('TP'), 'Connector:TestPoint', label, {'1': net}, 'TestPoint:TestPoint_Pad_D1.5mm')


# ------------------------------------------------------------------ custom symbols
box('IXTA3N50D2', [('1', 'G', 'input')], [('2', 'D', 'passive'), ('3', 'S', 'passive')], ref='Q',
    footprint='Package_TO_SOT_SMD:TO-263-2', desc='500 V depletion-mode N-MOSFET, limiter pass transistor')
box('DN2540N8', [('1', 'G', 'input')], [('2', 'D', 'passive'), ('3', 'S', 'passive')], ref='Q',
    footprint='Package_TO_SOT_SMD:SOT-89-3', desc='400 V depletion-mode N-MOSFET, small limiter')
box('BD733L2FP3-C', [('1', 'VCC', 'power_in'), ('2', 'GND', 'power_in')], [('3', 'VOUT', 'power_out')],
    footprint='Package_TO_SOT_SMD:SOT-223-3_TabPin2', desc='3.3 V 200 mA 45 V automotive LDO, 6 uA')
box('LMR14030SQDDA', [('2', 'VIN', 'power_in'), ('3', 'EN', 'input'), ('4', 'RT/SYNC', 'passive'), ('6', 'SS', 'passive'), ('7', 'GND', 'power_in'), ('9', 'PAD', 'power_in')],
    [('1', 'BOOT', 'passive'), ('8', 'SW', 'power_out'), ('5', 'FB', 'input')],
    footprint='Package_SO:TI_SO-PowerPAD-8_ThermalVias', desc='40 V 3.5 A automotive buck regulator')
box('TPS7B8250QDGN', [('1', 'IN', 'power_in'), ('2', 'EN', 'input'), ('3', 'NC', 'no_connect'), ('7', 'NC', 'no_connect')],
    [('8', 'OUT', 'power_out'), ('4', 'GND', 'power_in'), ('5', 'GND', 'power_in'), ('6', 'GND', 'power_in'), ('9', 'PAD', 'power_in')],
    footprint='Package_SO:MSOP-8-1EP_3x3mm_P0.65mm_EP1.68x1.88mm', desc='5 V 300 mA 40 V automotive LDO with enable')
box('TLV7031QDBV', [('3', 'IN+', 'input'), ('4', 'IN-', 'input')], [('1', 'OUT', 'output'), ('5', 'VCC', 'power_in'), ('2', 'VEE', 'power_in')],
    footprint='Package_TO_SOT_SMD:SOT-23-5', desc='Nano-power comparator, automotive')
box('TJA1027T', [('4', 'TXD', 'input'), ('1', 'RXD', 'open_collector'), ('2', 'SLP_N', 'input'), ('3', 'NC', 'no_connect')],
    [('7', 'VBAT', 'power_in'), ('6', 'LIN', 'bidirectional'), ('5', 'GND', 'power_in'), ('8', 'NC', 'no_connect')],
    footprint='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', desc='LIN / K-line transceiver without transmit time-out')
box('NUP2105L', [('1', 'IO1', 'passive'), ('2', 'IO2', 'passive')], [('3', 'GND', 'passive')], ref='D', pitch=2 * g.G,
    footprint='Package_TO_SOT_SMD:SOT-23', desc='Dual bidirectional CAN bus TVS')
box('TPS2116DRL', [('3', 'VIN1', 'power_in'), ('6', 'VIN2', 'power_in'), ('5', 'MODE', 'input'), ('4', 'PR1', 'input')],
    [('2,7', 'VOUT', 'power_out'), ('8', 'ST', 'open_collector'), ('1', 'GND', 'power_in')],
    footprint='Package_TO_SOT_SMD:SOT-583-8', desc='Priority power multiplexer, 2.5 A')
box('TJA1051T-3', [('3', 'VCC', 'power_in'), ('5', 'VIO', 'power_in'), ('1', 'TXD', 'input'), ('8', 'S', 'input'), ('2', 'GND', 'power_in')],
    [('7', 'CANH', 'bidirectional'), ('6', 'CANL', 'bidirectional'), ('4', 'RXD', 'output')],
    footprint='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', desc='CAN transceiver with silent mode and logic supply pin')

# ================================================================== sheet 1: power
p = d.sheet('power', 'Power input, limiter and regulators')
p.text('Vehicle connectors (power and buses) and permanent 12 V input: series diode, limiter (holds V_LIM to about 36 V in a 101 V load dump)')
p.part('J1', 'Connector_Generic:Conn_02x03_Odd_Even', 'Vehicle power',
       {'1': 'VBAT_IN', '2': 'VIGN_IN', '3': 'GND', '4': NC, '5': NC, '6': 'GND'},
       'Connector_Molex:Molex_Micro-Fit_3.0_43045-0600_2x03_P3.00mm_Horizontal', 'C127367', '43045-0600', 'Molex',
       note='No fuse on the board: each 12 V feed needs an inline MINI blade fuse at its tap, 2 A (3 A at most). '
            'Mating housing 43025-0600 (C293525), crimp terminals 43030-0001 (C259786)')
p.part('J8', 'Connector_Generic:Conn_02x04_Odd_Even', 'Vehicle buses',
       {'1': 'CANH_IN', '5': 'CANL_IN', '2': 'IBUS_IN', '6': 'KBUS_IN', '3': 'DBUS_IN', '7': 'GND', '4': NC, '8': 'GND'},
       'Connector_Molex:Molex_Micro-Fit_3.0_43045-0800_2x04_P3.00mm_Horizontal', 'C122422', '43045-0800', 'Molex',
       note='Bus harness. Different pin count from J1 so the two cannot be swapped. '
            'Mating housing 43025-0800 (C127351), crimp terminals 43030-0001 (C259786)')
p.part('Q1', NAME + ':IXTA3N50D2', 'IXTA3N50D2', {'G': 'LIM_G', 'D': 'VBAT_P', 'S': 'V_LIM'}, lcsc='C3281645', mpn='IXTA3N50D2', mfr='Littelfuse/IXYS')
p.part(ref('D'), 'Device:D', 'S3MB', {'A': 'VBAT_IN', 'K': 'VBAT_P'}, SMB, 'C70426', 'S3MB-13-F', 'Diodes Incorporated')
for _ in range(2):
    C(p, '100n 250V', 'VBAT_P', 'GND', C1206, 'C5552726', 'AC1206KKX7RYBB104', 'Yageo')
R(p, '1M', 'VBAT_P', 'LIM_G', R1206, note='1206 for voltage rating: sees about 75 V in a load dump')
Z27(p, 'LIM_G', 'GND')
Z27(p, 'LIM_G', 'GND')
Z7V5(p, 'LIM_G', 'LIM_GS')      # back to back: lets the gate sit below the source while limiting
Z7V5(p, 'V_LIM', 'LIM_GS')
R(p, '1M', 'LIM_G', 'LIM_TST', R1206, note='Self-test: pulls the gate to half the input')
p.part(ref('C'), 'Device:C_Polarized', '100u 50V', {'1': 'V_LIM', '2': 'GND'}, 'Capacitor_SMD:CP_Elec_10x10.5', 'C109086', 'EEHZA1H101P', 'Panasonic')
C10u50(p, 'V_LIM')
R(p, '2M2', 'V_LIM', 'VBAT_SENSE', R1206, 'C2090939', 'CRCW12062M20FKEA', 'Vishay')
R(p, '220k', 'VBAT_SENSE', 'GND')
C100n(p, 'VBAT_SENSE')
NFET(p, 'LIM_TEST', 'LIM_TST')
R(p, '100k', 'LIM_TEST', 'GND')
p.flag('VBAT_IN')
p.flag('GND')
p.flag('V_LIM')
p.flag('VBAT_P')

p.text('Always-on 3.3 V (hibernation) and awake 3.3 V buck, joined by a priority multiplexer')
p.part('U1', NAME + ':BD733L2FP3-C', 'BD733L2FP3-CE2', {'VCC': 'V_LIM', 'GND': 'GND', 'VOUT': '+3V3_AON'}, lcsc='C2981755', mpn='BD733L2FP3-CE2', mfr='ROHM')
C1u50(p, 'V_LIM')
C(p, '4u7 16V', '+3V3_AON', 'GND', C0805, 'C90791', 'GCM21BR71C475KA73L', 'Murata')
p.part('U2', NAME + ':LMR14030SQDDA', 'LMR14030SQDDARQ1',
       {'VIN': 'V_LIM', 'EN': 'BUCK_EN', 'RT/SYNC': 'BUCK_RT', 'SS': 'BUCK_SS', 'GND': 'GND', 'PAD': 'GND', 'BOOT': 'BUCK_BOOT', 'SW': 'BUCK_SW', 'FB': 'BUCK_FB'},
       lcsc='C485817', mpn='LMR14030SQDDARQ1', mfr='Texas Instruments')
C10u50(p, 'V_LIM')
C10u50(p, 'V_LIM')
R(p, '100k', 'BUCK_EN', 'GND', note='Off by default: the EN pin has an internal pull-up')
R(p, '63k4', 'BUCK_RT', 'GND', note='400 kHz')
C(p, '10n', 'BUCK_SS', 'GND', C0603)
p.part(ref('D'), 'Device:D_Schottky', 'MBRS360B', {'K': 'BUCK_SW', 'A': 'GND'}, SMB, 'C59027', 'MBRS360BT3G', 'onsemi')
p.part(ref('L'), 'Device:L', '10u', {'1': 'BUCK_SW', '2': '+3V3_BUCK'}, 'e39logger:L_TDK_SPM10065VT', 'C5119327', 'SPM10065VT-100M-D', 'TDK')
R(p, '100k', '+3V3_BUCK', 'BUCK_FB')
R(p, '29k4', 'BUCK_FB', 'GND', note='0.75 V x (1 + 100/29.4) = 3.30 V')
C22u(p, '+3V3_BUCK')
C22u(p, '+3V3_BUCK')
p.part('U3', NAME + ':TPS2116DRL', 'TPS2116DRLR',
       {'GND': 'GND', 'VOUT': '+3V3', 'VIN1': '+3V3_BUCK', 'PR1': 'MUX_PR1', 'MODE': '+3V3_BUCK', 'VIN2': '+3V3_AON', 'ST': NC},
       'Package_TO_SOT_SMD:SOT-583-8', 'C3235557', 'TPS2116DRLR', 'Texas Instruments')
R(p, '200k', '+3V3_BUCK', 'MUX_PR1', note='Switch to the buck above about 3.0 V')
R(p, '100k', 'MUX_PR1', 'GND')
for _ in range(4):
    C22u(p, '+3V3')
C100n(p, '+3V3')
p.flag('+3V3_BUCK')

p.text('Switched peripheral rail, 5 V for the CAN transceiver, optional LTE supply')
p.part(ref('Q'), 'Transistor_FET:AO3401A', 'AO3401A', {'G': 'PER_G', 'S': '+3V3', 'D': '+3V3_PER'}, 'Package_TO_SOT_SMD:SOT-23', 'C15127', 'AO3401A', 'Alpha & Omega', note='Peripheral rail switch')
R(p, '100k', '+3V3', 'PER_G')
C100n(p, 'PER_G', note='Slows the turn-on to limit inrush')
R(p, '10k', 'PER_G', 'PER_GD')
NFET(p, 'PER_EN', 'PER_GD')
R(p, '100k', 'PER_EN', 'GND')
C22u(p, '+3V3_PER')
p.flag('+3V3_PER')
p.part('U5', NAME + ':TPS7B8250QDGN', 'TPS7B8250QDGNRQ1', {'IN': 'V_LIM', 'EN': '+3V3_PER', 'NC': NC, 'OUT': '+5V_CAN', 'GND': 'GND', 'PAD': 'GND'},
       lcsc='C424924', mpn='TPS7B8250QDGNRQ1', mfr='Texas Instruments')
C1u50(p, 'V_LIM')
C(p, '4u7 16V', '+5V_CAN', 'GND', C0805, 'C90791', 'GCM21BR71C475KA73L', 'Murata')
p.part('U4', NAME + ':LMR14030SQDDA', 'LMR14030SQDDARQ1',
       {'VIN': 'V_LIM', 'EN': 'LTE_EN', 'RT/SYNC': 'LTE_RT', 'SS': 'LTE_SS', 'GND': 'GND', 'PAD': 'GND', 'BOOT': 'LTE_BOOT', 'SW': 'LTE_SW', 'FB': 'LTE_FB'},
       lcsc='C485817', mpn='LMR14030SQDDARQ1', mfr='Texas Instruments', note='LTE option')
C10u50(p, 'V_LIM', note='LTE option')
C10u50(p, 'V_LIM', note='LTE option')
R(p, '100k', 'LTE_EN', 'GND')
R(p, '63k4', 'LTE_RT', 'GND', note='LTE option')
C(p, '10n', 'LTE_SS', 'GND', C0603, note='LTE option')
p.part(ref('D'), 'Device:D_Schottky', 'MBRS360B', {'K': 'LTE_SW', 'A': 'GND'}, SMB, 'C59027', 'MBRS360BT3G', 'onsemi', note='LTE option')
p.part(ref('L'), 'Device:L', '10u', {'1': 'LTE_SW', '2': 'V_LTE'}, 'e39logger:L_TDK_SPM10065VT', 'C5119327', 'SPM10065VT-100M-D', 'TDK', note='LTE option')
R(p, '100k', 'V_LTE', 'LTE_FB', note='LTE option')
R(p, '24k3', 'LTE_FB', 'GND', lcsc='C23348', mpn='0603WAF2432T5E', mfr='Uniroyal', note='3.84 V. LTE option')
C22u(p, 'V_LTE', note='LTE option')
C22u(p, 'V_LTE', note='LTE option')
p.flag('V_LTE')
# boot capacitors sit between BOOT and SW
C(p, '100n', 'BUCK_BOOT', 'BUCK_SW', C0603, 'C14663', 'CC0603KRX7R9BB104', 'Yageo')
C(p, '100n', 'LTE_BOOT', 'LTE_SW', C0603, 'C14663', 'CC0603KRX7R9BB104', 'Yageo', note='LTE option')

# ================================================================== sheet 2: buses
b = d.sheet('buses', 'Bus interfaces: I-bus, K-bus, CAN (receive only) and D-bus')
b.text('I-bus and K-bus receivers: megohm dividers into nano-power comparators, threshold at half the battery voltage. No transmit path exists.')
R(b, '4M7', 'VBAT_P', 'BUS_REF1', R1206, 'C2080736', 'CRCW12064M70FKEA', 'Vishay')
R(b, '4M7', 'BUS_REF1', 'BUS_REF', R1206, 'C2080736', 'CRCW12064M70FKEA', 'Vishay')
R(b, '165k', 'BUS_REF', 'GND')
C100n(b, 'BUS_REF')
for bus in ('IBUS', 'KBUS'):
    R(b, '2M2', bus + '_IN', bus + '_M', R1206, 'C2090939', 'CRCW12062M20FKEA', 'Vishay')
    R(b, '2M2', bus + '_M', bus + '_DIV', R1206, 'C2090939', 'CRCW12062M20FKEA', 'Vishay')
    R(b, '150k', bus + '_DIV', 'GND')
    C(b, '47p', bus + '_DIV', 'GND', C0603)
    b.part(ref('U'), NAME + ':TLV7031QDBV', 'TLV7031QDBVRQ1', {'IN+': bus + '_DIV', 'IN-': 'BUS_REF', 'OUT': bus + '_RX', 'VCC': '+3V3', 'VEE': 'GND'},
           lcsc='C3658921', mpn='TLV7031QDBVRQ1', mfr='Texas Instruments')
    R(b, '22M', bus + '_RX', bus + '_DIV', R0805, 'C34719', '0805W8F2205T5E', 'Uniroyal', note='Hysteresis, about 0.7 V on the bus')
    C100n(b, '+3V3')

b.text('CAN: transceiver wired permanently silent. TXD and S are tied to the supply and go nowhere else.')
R(b, '1k', 'CANH_IN', 'CANH_T', R0603, 'C116692', 'AC0603FR-071KL', 'Yageo')
R(b, '1k', 'CANL_IN', 'CANL_T', R0603, 'C116692', 'AC0603FR-071KL', 'Yageo')
b.part(ref('D'), NAME + ':NUP2105L', 'SZNUP2105L', {'IO1': 'CANH_T', 'IO2': 'CANL_T', 'GND': 'GND'}, lcsc='C233494', mpn='SZNUP2105LT1G', mfr='onsemi')
b.part(ref('U'), NAME + ':TJA1051T-3', 'TJA1051T/3',
       {'TXD': '+3V3_PER', 'S': '+3V3_PER', 'VIO': '+3V3_PER', 'VCC': '+5V_CAN', 'GND': 'GND', 'RXD': 'CAN_RX', 'CANH': 'CANH_T', 'CANL': 'CANL_T'},
       'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'C38695', 'TJA1051T/3/1J', 'NXP')
C100n(b, '+5V_CAN')
C100n(b, '+3V3_PER')

b.text('Switched 12 V input: series diode, small limiter (13 V zener) feeding the D-bus transceiver, and ignition sense')
b.part(ref('Q'), NAME + ':DN2540N8', 'DN2540N8-G', {'G': 'IGL_G', 'D': 'VIGN_P', 'S': 'V_DBUS'}, lcsc='C145573', mpn='DN2540N8-G', mfr='Microchip')
b.part(ref('D'), 'Device:D', 'S3MB', {'A': 'VIGN_IN', 'K': 'VIGN_P'}, SMB, 'C70426', 'S3MB-13-F', 'Diodes Incorporated')
C(b, '100n 250V', 'VIGN_P', 'GND', C1206, 'C5552726', 'AC1206KKX7RYBB104', 'Yageo')
R(b, '1M', 'VIGN_P', 'IGL_G', R1206)
Z(b, '13V', 'IGL_G', 'GND', 'C21570', 'BZT52C13', 'Changjing (CJ)')
Z7V5(b, 'IGL_G', 'IGL_GS')
Z7V5(b, 'V_DBUS', 'IGL_GS')
C(b, '1u 50V', 'V_DBUS', 'GND', C0805, 'C28323', 'CL21B105KBFNNNE', 'Samsung')
R(b, '100k', 'VIGN_P', 'IGN_SENSE')
R(b, '47k', 'IGN_SENSE', 'GND')
C100n(b, 'IGN_SENSE')
b.part(ref('D'), 'Device:D_Schottky', 'B5819W', {'A': 'IGN_SENSE', 'K': '+3V3'}, SOD123, 'C8598', 'B5819W', 'Changjing (CJ)', note='Clamp to 3.3 V')
b.flag('VIGN_IN')
b.flag('VIGN_P')
b.flag('V_DBUS')

b.text('D-bus (diagnostic K-line): the only channel that can transmit, powered from switched 12 V only')
b.part(ref('U'), NAME + ':TJA1027T', 'TJA1027T/20', {'TXD': 'DBUS_TX', 'RXD': 'DBUS_RX', 'SLP_N': 'DBUS_ACT', 'NC': NC, 'VBAT': 'V_DBUS', 'LIN': 'DBUS_IN', 'GND': 'GND'},
       lcsc='C194371', mpn='TJA1027T/20/1J', mfr='NXP')
C100n(b, 'V_DBUS')
C(b, '220p', 'DBUS_IN', 'GND', C0603)
R(b, '10k', '+3V3', 'DBUS_RX')
R(b, '100k', 'DBUS_ACT', 'GND', note='Off by default. Also keeps the strapping pin low at reset.')
b.part(ref('Q'), 'Transistor_BJT:MMBT3906', 'MMBT3906', {'E': 'V_DBUS', 'B': 'DPU_B', 'C': 'DPU_C'}, 'Package_TO_SOT_SMD:SOT-23', 'C53444', 'MMBT3906LT1G', 'onsemi', note='Pull-up switch')
R(b, '100k', 'V_DBUS', 'DPU_B')
R(b, '22k', 'DPU_B', 'DPU_D')
NFET(b, 'DBUS_ACT', 'DPU_D')
b.part(ref('D'), 'Device:D', 'M7', {'A': 'DPU_C', 'K': 'DPU_K'}, 'Diode_SMD:D_SMA', 'C95872', 'M7', 'MDD', note='Stops the bus feeding the switched rail')
R(b, '1k', 'DPU_K', 'DBUS_IN', R1206, note='K-line pull-up. Value provisional until OBD pin 7 is measured.')

# ================================================================== sheet 3: processor
m = d.sheet('mcu', 'Processor, USB and test points')
m.text('ESP32-S3-WROOM-1U-N16R2. Pin map in docs/design-decisions.md')
m.part('U10', 'RF_Module:ESP32-S3-WROOM-1', 'ESP32-S3-WROOM-1U-N16R2', {
    'GND': 'GND', '3V3': '+3V3', 'EN': 'ESP_EN',
    'IO0': 'LED_K', 'IO1': 'VBAT_SENSE', 'IO2': 'IGN_SENSE', 'IO3': 'CAN_RX', 'IO4': 'KBUS_RX', 'IO5': 'IBUS_RX',
    'IO6': 'GPS_BCKP_EN', 'IO7': 'BUCK_EN', 'IO8': 'I2C_SDA', 'IO9': 'I2C_SCL',
    'IO10': 'IMU_CS', 'IO11': 'IMU_MOSI', 'IO12': 'IMU_SCK', 'IO13': 'IMU_MISO', 'IO14': 'PER_EN', 'IO15': 'LIM_TEST', 'IO16': 'IMU_INT',
    'IO17': 'DBUS_TX', 'IO18': 'DBUS_RX', 'USB_D-': 'USB_DM', 'USB_D+': 'USB_DP', 'IO21': 'LTE_EN',
    'IO35': 'MMC_CLK', 'IO36': 'MMC_CMD', 'IO37': 'MMC_D0', 'IO38': 'MMC_D1', 'IO39': 'MMC_D2', 'IO40': 'MMC_D3',
    'IO41': 'LTE_TXD', 'IO42': 'LTE_RXD', 'TXD0': 'TP_IO43', 'RXD0': 'TP_IO44',
    'IO45': 'DBUS_ACT', 'IO46': 'LTE_PWRKEY', 'IO47': 'GPS_PPS', 'IO48': 'TP_IO48'},
    'RF_Module:ESP32-S3-WROOM-1U', 'C3013945', 'ESP32-S3-WROOM-1U-N16R2', 'Espressif')
C22u(m, '+3V3')
C100n(m, '+3V3')
R(m, '10k', '+3V3', 'ESP_EN')
C(m, '1u', 'ESP_EN', 'GND', C0603)
R(m, '1k', '+3V3', 'LED_A')
m.part(ref('D'), 'Device:LED', 'Red', {'A': 'LED_A', 'K': 'LED_K'}, 'LED_SMD:LED_0603_1608Metric', 'C2286', 'KT-0603R', 'Hubei Kento')
R(m, '10k', '+3V3', 'LED_K', note='Keeps GPIO0 high at reset')
R(m, '100k', 'LTE_PWRKEY', 'GND', note='Keeps GPIO46 low at reset')
R(m, '4k7', '+3V3_PER', 'I2C_SDA')
R(m, '4k7', '+3V3_PER', 'I2C_SCL')
for net, lab in (('LED_K', 'BOOT'), ('ESP_EN', 'EN'), ('TP_IO43', 'IO43'), ('TP_IO44', 'IO44'), ('TP_IO48', 'IO48'), ('GND', 'GND'), ('+3V3', '3V3'), ('V_LIM', 'V_LIM')):
    TP(m, net, lab)

m.text('USB-C for flashing and debug. VBUS can also power the board on the bench, through a diode into V_LIM.')
m.part('J2', 'Connector:USB_C_Receptacle_USB2.0_16P', 'USB-C',
       {'GND': 'GND', 'VBUS': 'VBUS', 'CC1': 'USB_CC1', 'CC2': 'USB_CC2', 'D+': 'USB_CDP', 'D-': 'USB_CDM', 'SBU1': NC, 'SBU2': NC, 'SHIELD': 'GND'},
       'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', 'C165948', 'TYPE-C-31-M-12', 'Korean Hroparts')
R(m, '5k1', 'USB_CC1', 'GND')
R(m, '5k1', 'USB_CC2', 'GND')
m.part(ref('U'), 'Power_Protection:USBLC6-2SC6', 'USBLC6-2SC6Y', {'1': 'USB_CDP', '6': 'USB_DP', '3': 'USB_CDM', '4': 'USB_DM', 'GND': 'GND', 'VBUS': 'VBUS'},
       'Package_TO_SOT_SMD:SOT-23-6', 'C2969755', 'USBLC6-2SC6Y', 'STMicroelectronics')
m.part(ref('D'), 'Device:D_Schottky', 'MBRS360B', {'A': 'VBUS', 'K': 'V_LIM'}, SMB, 'C59027', 'MBRS360BT3G', 'onsemi', note='Bench power from USB')
C(m, '4u7 16V', 'VBUS', 'GND', C0805, 'C90791', 'GCM21BR71C475KA73L', 'Murata')
m.flag('VBUS')

for _f in ('sheet_periph.py', 'sheet_lte.py'):
    if os.path.exists(os.path.join(HERE, _f)):
        exec(compile(open(os.path.join(HERE, _f), encoding='utf8').read(), _f, 'exec'))

# ================================================================== additions after the layout review (2026-12-07)
# Reasons and sources are in docs/layout-rules.md.  Kept at the end of the file so that no existing
# reference designator changes: the board has hand-placed parts.
C0402 = 'Capacitor_SMD:C_0402_1005Metric'
C100n(p, 'V_LIM', note='High-frequency bypass at the buck VIN pin (TI LMR14030-Q1 datasheet, layout)')              # C65
C100n(p, 'V_LIM', note='High-frequency bypass at the buck VIN pin. LTE option')                                   # C66
C(q, '10u 25V', '+3V3_PER', 'GND', C0805, 'C15850', 'CL21A106KAYNNNE', 'Samsung', note='Motion sensor VDD: ST asks for 100 nF plus 10 uF.')   # C67
C(q, '2u2 16V', 'MMC_VDDI', 'GND', C0603, 'C23630', 'CL10A225KO8NNNC', 'Samsung', note='eMMC VDDI: brings the total to 3.2 uF.')  # C68
C100n(q, 'MMC_VDDI', note='eMMC VDDI')                                                                              # C69
C(q, '1u', '+3V3_PER', 'GND', C0603, note='eMMC VCCQ, nearest ball C6')                                             # C70
C(t, 'NM', 'LTE_RF', 'GND', C0402, dnp=True, note='LTE option. Antenna matching, not fitted (Quectel pi network).')   # C71
C(t, 'NM', 'LTE_ANT', 'GND', C0402, dnp=True, note='LTE option. Antenna matching, not fitted (Quectel pi network).')  # C72
C100n(t, 'V_LTE', **LTE)                                                                                           # C73, C74, C75: second
C(t, '33p', 'V_LTE', 'GND', C0603, **LTE)                                                                          # decoupling set, at the
C(t, '10p', 'V_LTE', 'GND', C0603, **LTE)                                                                          # modem's VBAT_RF pins

if __name__ == '__main__':
    d.write(PROJ)
    single = d.report()
    print('sheets: %d, parts: %d, nets: %d' % (len(d.sheets), len([r for r in d.refs if not r.startswith('#')]), len(d.nets)))
    print('single-pin nets:', ', '.join(single))
    import csv
    rows = {}
    for r_, c_ in d.refs.items():
        if r_.startswith('#') or r_.startswith('TP'):
            continue
        key = (c_['value'], c_['footprint'], c_['lcsc'], c_['mpn'], c_['mfr'])
        rows.setdefault(key, []).append(r_)
    os.makedirs(os.path.join(PROJ, 'fab'), exist_ok=True)
    with open(os.path.join(PROJ, 'fab', NAME + '-bom.csv'), 'w', newline='', encoding='utf8') as f:
        w = csv.writer(f)
        w.writerow(['Qty', 'References', 'Value', 'Footprint', 'LCSC', 'MPN', 'Manufacturer'])
        for key, refs in sorted(rows.items(), key=lambda kv: kv[1][0]):
            w.writerow([len(refs), ' '.join(refs)] + list(key))
    nolcsc = sum(len(v) for k, v in rows.items() if not k[2])
    print('bom lines: %d, of which without an LCSC number: %d lines / %d parts' % (len(rows), sum(1 for k in rows if not k[2]), nolcsc))

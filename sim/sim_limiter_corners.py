"""Limiter corner checks for docs/review-response.md (added 2026-11-27, review response).

Extends sim_limiter.py without changing it:

A. Highest limiter output in a 101 V load dump across zener voltage, zener temperature drift,
   transistor cut-off spread and load, for the approved BZT52C30 and for lower-voltage zeners
   of the same series (candidates only, not approved).
B. Cranking with a series diode model fitted to the Diodes Inc S3A/B-S3M/B datasheet
   (DS16005 Rev. 18-2, Fig. 2, typical, 25 C) in place of the generic diode of sim_limiter.py,
   and with on-resistance scaled from IXTA3N50D2 Fig. 7.
C. Junction temperature rise in the load dump, by convolving the simulated power with the
   transient thermal impedance read from IXTA3N50D2 Fig. 17.

Every corner value is tagged in the output: DS = datasheet table, GRAPH = read from a datasheet
graph (typical curve), ASSUMED = assumption. The transistor is still a level-1 model with no
subthreshold conduction, so part A understates the light-load output by the subthreshold
term that review-response.md adds by hand.

Run with KiCad's python or any python with numpy:  python sim_limiter_corners.py
"""
import os

import numpy as np

import sim_limiter as base

OUT = os.path.dirname(os.path.abspath(__file__))

DUMP = ('0 13.5 20m 13.5 30m 101 '
        + ' '.join('%gm %g' % (30 + t, 13.5 + 87.5 * np.exp(-t / 100.0)) for t in range(20, 401, 20))
        + ' 600m 13.5')

# --- A. limiter ceiling ------------------------------------------------------------------
# Zener: CJ BZT52C series datasheet Rev. 2.1. Vz max at 2 mA, 25 C (DS). Temperature
# coefficient: upper end of the "typical" range in the table (DS, typical): C30 29.4 mV/K,
# C27 25.3 mV/K, C24 22.0 mV/K. Vz at 70 uA is not specified; Vz(70 uA) <= Vz(2 mA) is used.
ZENERS = {'BZT52C30 (approved)': (32.0, 0.0294),
          'BZT52C27 (candidate)': (28.9, 0.0253),
          'BZT52C24 (candidate)': (25.6, 0.0220)}
# Transistor cut-off: -2.0 to -4.5 V at 250 uA, 25 C (DS). Temperature factor from Fig. 11
# (GRAPH, typical): 0.89 at -40 C, 1.00 at 25 C, 1.13 at 85 C, 1.19 at 105 C.
VGS_T = {25: 1.00, 85: 1.13, 105: 1.19}
LOADS_A = [(0.0003, 'hibernating, about 10 uA'), (1.0, '1 W'), (3.0, '3 W')]


def ceiling():
    rows = []
    for zname, (vz25, tc) in ZENERS.items():
        for temp in (25, 85, 105):
            vz = vz25 + tc * (temp - 25)
            vto = -4.5 * VGS_T[temp]
            cells = []
            for p, _ in LOADS_A:
                d = base.run(DUMP, 0.5, p, ('corner', vto, 3.0, 1.5), '600m', '100u', '200u', vz=vz)
                cells.append(d['v(vlim)'].max())
            rows.append((zname, temp, vz, vto, cells))
    return rows


# --- B. cranking -------------------------------------------------------------------------
# S3MB typical forward voltage read from Fig. 2 (GRAPH): 0.69 V at 10 mA, 0.77 V at 0.1 A,
# 0.82 V at 0.3 A, 0.91 V at 1 A, about 1.0 V at 3 A. Fit: N=1.344, IS=2.4e-11, RS=0.06.
# The datasheet maximum is 1.15 V at 3 A (DS); the "max" diode scales the whole curve by 1.15
# (ASSUMED). Cold adds 0.13 V (ASSUMED, 2 mV/K over 65 K).
DIODE_TYP = '.model DSER D(IS=2.4e-11 N=1.344 RS=0.06 BV=1000 IBV=10u CJO=40p)'
DIODE_MAX = '.model DSER D(IS=2.4e-11 N=1.546 RS=0.069 BV=1000 IBV=10u CJO=40p)'
# On-resistance 1.5 ohm maximum at 25 C (DS), scaled by Fig. 7 (GRAPH): 0.66 at -40 C,
# 1.65 at 100 C, 1.93 at 125 C junction.
CRANK_CASES = [('25 C, typical diode, 1.5 ohm', DIODE_TYP, 1.5, 0.0),
               ('25 C, diode x1.15, 1.5 ohm', DIODE_MAX, 1.5, 0.0),
               ('-40 C, diode x1.15 + 0.13 V, 1.0 ohm', DIODE_MAX, 1.5 * 0.66, 0.13),
               ('junction 100 C, diode x1.15, 2.48 ohm', DIODE_MAX, 1.5 * 1.65, 0.0),
               ('junction 125 C, diode x1.15, 2.9 ohm', DIODE_MAX, 1.5 * 1.93, 0.0)]
LOADS_B = (0.8, 1.0, 1.5, 2.1)
# Board fuse, holder and tracks between the connector and the diode: 0.10 ohm (ASSUMED).
R_BOARD = 0.10


def crank_run(pwl, model, rds, vextra, pload, tstop):
    vto, idon = -2.0, 3.0
    kp = 2 * idon / vto ** 2
    rd = max(rds - 1.0 / (kp * abs(vto)), 0.01)
    net = base.NET.replace('.model DSER D(IS=1u N=1.6 RS=0.15 BV=220 IBV=10u CJO=60p)', model)
    net = net.replace('Rwire c1_l c2 0.15', 'Rwire c1_l c2x %g\nVextra c2x c2 %g' % (R_BOARD - 0.01, vextra))
    assert 'Vextra' in net and model in net
    net = net.format(pwl=pwl, ri=0.01, pload=pload, vz=30, vto=vto, kp=kp, rd=rd,
                     tstep='200u', tstop=tstop, tmax='500u')
    data, log = base.ngs.run(net, ['v(car)', 'v(vlim)'])
    if 'time' not in data:
        raise SystemExit('simulation failed:\n' + '\n'.join(log[-25:]))
    return data


def cranking():
    step = '0 12.5 20m 12.5 25m 6 125m 6 175m 9 600m 9 650m 12.5'
    ramp = '0 9 50m 9 3050m 3'          # slow ramp, 2 V/s, to find the lowest workable input
    rows = []
    for label, model, rds, vx in CRANK_CASES:
        dips, floors = [], []
        for p in LOADS_B:
            d = crank_run(step, model, rds, vx, p, '700m')
            t = d['time']
            dips.append(d['v(vlim)'][(t > 0.03) & (t < 0.125)].min())
            d = crank_run(ramp, model, rds, vx, p, '3050m')
            below = np.nonzero(d['v(vlim)'] < 4.0)[0]
            floors.append(d['v(car)'][below[0]] if len(below) else float('nan'))
        rows.append((label, dips, floors))
    return rows


# --- C. load dump heating ----------------------------------------------------------------
# Maximum transient thermal impedance, junction to case, IXTA3N50D2 Fig. 17 (GRAPH).
ZTH_T = np.array([1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 0.4, 1.0, 10.0])
ZTH_Z = np.array([0.02, 0.063, 0.18, 0.45, 0.78, 0.93, 0.99, 1.00])


def zth(t):
    t = np.maximum(t, 1e-6)
    return np.exp(np.interp(np.log(t), np.log(ZTH_T), np.log(ZTH_Z)))


def heating():
    rows = []
    for vto in (-2.0, -4.5):
        for p in (1.0, 3.0, 9.0):
            d = base.run(DUMP, 0.5, p, ('corner', vto, 3.0, 1.5), '600m', '100u', '200u')
            t = np.linspace(0.0, 0.6, 6001)
            pw = np.interp(t, d['time'], d['v(pm)'])
            dp = np.diff(pw, prepend=pw[0])
            # superposition of power steps: dT(t) = sum dP(tau) * Zth(t - tau)
            rise = 0.0
            for k in range(0, len(t), 20):
                tk = t[k]
                m = t[:k + 1]
                rise = max(rise, float(np.sum(dp[:k + 1] * zth(tk - m)) + pw[0] * zth(tk)))
            rows.append((vto, p, pw.max(), float(np.trapezoid(pw, t)), rise, pw.max() * 0.93))
    return rows


if __name__ == '__main__':
    out = ['# Limiter corner checks', '',
           'Generated by `sim_limiter_corners.py`. Level-1 transistor model, screening quality. '
           'Corner inputs are tagged in the script: datasheet table, datasheet graph (typical) or assumed.', '',
           '## A. Highest limiter output in a 101 V load dump', '',
           'Transistor at its strongest cut-off (-4.5 V at 25 C, scaled with temperature), zener at its maximum '
           'with the upper typical temperature coefficient. The model has no subthreshold conduction: add about '
           '0.3 to 0.4 V at the hibernation load (see review-response.md).', '',
           '| Gate zener | Temperature | Zener voltage used | Cut-off used | ' + ' | '.join(n for _, n in LOADS_A) + ' |',
           '|---|---|---|---|' + '---|' * len(LOADS_A)]
    for zname, temp, vz, vto, cells in ceiling():
        out.append('| %s | %d C | %.1f V | %.2f V | %s |' % (zname, temp, vz, vto, ' | '.join('%.1f V' % c for c in cells)))
    out += ['', '## B. Cranking with the S3MB diode curve', '',
            'Voltage is defined at the board connector, with %.2f ohm assumed for the board fuse, holder and tracks. '
            'Loads are regulator input power.' % R_BOARD, '',
            '### Limiter output with 6.0 V at the connector for 100 ms', '',
            '| Case | ' + ' | '.join('%.1f W' % p for p in LOADS_B) + ' |', '|---|' + '---|' * len(LOADS_B)]
    crank = cranking()
    for label, dips, floors in crank:
        out.append('| %s | %s |' % (label, ' | '.join('%.2f V' % v for v in dips)))
    out += ['', '### Lowest connector voltage that keeps 4.0 V at the regulators (slow ramp)', '',
            '| Case | ' + ' | '.join('%.1f W' % p for p in LOADS_B) + ' |', '|---|' + '---|' * len(LOADS_B)]
    for label, dips, floors in crank:
        out.append('| %s | %s |' % (label, ' | '.join('%.2f V' % v for v in floors)))
    out += ['', '## C. Load dump heating of the transistor', '',
            'Junction rise above the case from the simulated power and the Fig. 17 transient thermal impedance. '
            'The last column is the simple bound: peak power times Zth at 0.4 s (0.93 K/W).', '',
            '| Cut-off | Load | Peak power | Energy | Junction rise above case | Simple bound |', '|---|---|---|---|---|---|']
    for vto, p, pk, e, rise, bound in heating():
        out.append('| %.1f V | %.1f W | %.1f W | %.2f J | %.1f K | %.1f K |' % (vto, p, pk, e, rise, bound))
    open(os.path.join(OUT, 'limiter_corners_results.md'), 'w', encoding='utf8', newline='\n').write('\n'.join(out) + '\n')
    print('\n'.join(out))

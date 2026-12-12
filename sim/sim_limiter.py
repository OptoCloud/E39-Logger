"""Power input limiter simulation.

Chain: car line -> source resistance -> series diode -> VIN node -> depletion MOSFET follower
(gate held by a zener) -> VLIM node -> constant-power load standing in for the regulators.

The selected MOSFET is approximated by a level-1 model, not a vendor model.
The simulated cases are not guaranteed worst-case corners or proof of SOA.
Run with KiCad's python:  python sim_limiter.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngs  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))

NET = """* e39logger limiter
.param ri={ri} pload={pload} vz={vz}
Vcar car 0 PWL({pwl})
Rsrc car c1 {{ri}}
Lwire c1 c1_l 5u
Rwire c1_l c2 0.15
D1 c2 vin DSER
.model DSER D(IS=1u N=1.6 RS=0.15 BV=220 IBV=10u CJO=60p)
* two small surge-rated capacitors; no bulk capacitor is assumed before the limiter
Cin1 vin 0 100n
Cin2 vin e1 100n
Rin2 e1 0 1
* limiter: depletion NMOS source follower, gate fed from VIN and held by a zener
M1 d g s s MDEP
Rd vin d {rd}
.model MDEP NMOS(LEVEL=1 VTO={vto} KP={kp} LAMBDA=0.002 CGSO=0 CGDO=0)
Cgs g s 300p
Cgd g vin 12p
Rg vin g 1meg
Dz 0 g DZ
.model DZ D(BV={{vz}} IBV=50u RS=30)
Dgs1 g gs1 DZG
Dgs2 s gs1 DZG
.model DZG D(BV=12 IBV=50u RS=10)
Vsen s vlim 0
Cout1 vlim 0 10u
Cout2 vlim e2 100u
Rout2 e2 0 0.5
* regulators as a constant-power load, falling away below 3.2 V
Bload vlim 0 I = V(vlim) > 3.2 ? {{pload}}/V(vlim) : {{pload}}/3.2*V(vlim)/3.2
Bp pm 0 V = (V(vin)-V(vlim))*I(Vsen)
Rpm pm 0 1k
.options reltol=1e-3 abstol=1e-9 vntol=1e-5 method=gear
.tran {tstep} {tstop} 0 {tmax}
.end
"""

# Approximate IXTA3N50D2 cases: (label, VGS(off), ID(on), RDS(on)).
# The hot case uses an illustrative 1.6x resistance multiplier.
CORNERS = [('selected, 25 C: -2.0 V, 1.5 ohm', -2.0, 3.0, 1.5),
           ('selected, hot: -2.0 V, 2.4 ohm', -2.0, 3.0, 2.4)]


def run(pwl, ri, pload, corner, tstop, tstep, tmax, vz=30):
    label, vto, idon, rds = corner
    kp = 2 * idon / vto ** 2
    rtri = 1.0 / (kp * abs(vto))
    rd = max(rds - rtri, 0.01)
    net = NET.format(pwl=pwl, ri=ri, pload=pload, vz=vz, vto=vto, kp=kp, rd=rd,
                     tstep=tstep, tstop=tstop, tmax=tmax)
    data, log = ngs.run(net, ['v(car)', 'v(vin)', 'v(vlim)', 'v(pm)', 'i(vsen)', 'v(c2)'])
    if 'time' not in data:
        raise SystemExit('simulation failed:\n' + '\n'.join(log[-25:]))
    return data


def load_dump():
    # Simplified load-dump shape, not a verified standard-compliant waveform.
    pwl = '0 13.5 20m 13.5 30m 101 ' + ' '.join('%gm %g' % (30 + t, 13.5 + 87.5 * np.exp(-t / 100.0)) for t in range(20, 401, 20)) + ' 600m 13.5'
    rows, panels = [], []
    for corner in CORNERS:
        for p in (1.0, 3.0):
            d = run(pwl, 0.5, p, corner, '600m', '100u', '200u')
            t = d['time']
            e = float(np.trapezoid(d['v(pm)'], t))
            rows.append((corner[0], p, d['v(vin)'].max(), d['v(vlim)'].max(), d['v(pm)'].max(), e, d['i(vsen)'].max()))
            if p == 3.0:
                panels.append(dict(ylabel='volts, ' + corner[0], t0=0, t1=0.6, traces=[('car line', t, d['v(car)']), ('regulator input', t, d['v(vlim)'])],
                                   hlines=[(40, '40 V regulator limit')]))
                panels.append(dict(ylabel='watts in transistor', t0=0, t1=0.6, traces=[('3 W load', t, d['v(pm)'])]))
    ngs.plot(os.path.join(OUT, 'limiter_loaddump.png'), 'Load dump 101 V, 0.5 ohm source: limiter output and transistor heating', panels)
    return rows


def cranking():
    # 12.5 V, drop to 6 V in 5 ms, hold 100 ms, recover to 9 V, then 12.5 V
    pwl = '0 12.5 20m 12.5 25m 6 125m 6 175m 9 600m 9 650m 12.5'
    rows, panels = [], []
    for corner in CORNERS:
        tr = []
        for p in (0.5, 1.0, 1.5):
            d = run(pwl, 0.05, p, corner, '700m', '100u', '200u')
            t = d['time']
            m = (t > 0.03) & (t < 0.125)
            rows.append((corner[0], p, d['v(vlim)'][m].min()))
            tr.append(('%.1f W' % p, t, d['v(vlim)']))
        panels.append(dict(ylabel='regulator input, ' + corner[0], t0=0, t1=0.7, traces=tr, hlines=[(4.0, '4 V buck operating minimum')]))
    ngs.plot(os.path.join(OUT, 'limiter_cranking.png'), 'Cranking dip to 6 V at the connector: voltage left for the regulators', panels)
    return rows


def spikes():
    rows = []
    # pulse 2a: +112 V on top of 13.5 V, 1 us rise, 50 us wide, 2 ohm source
    pwl = '0 13.5 1m 13.5 1.001m 125.5 1.05m 13.5'
    for corner in CORNERS:
        d = run(pwl, 2.0, 1.0, corner, '3m', '0.2u', '0.5u')
        rows.append(('2a +112 V 50 us', corner[0], d['v(vin)'].max(), d['v(vlim)'].max(), (d['v(vin)'] - d['v(c2)']).max()))
    # pulse 1: -150 V, 1 us fall, 2 ms wide, 10 ohm source
    pwl = '0 13.5 1m 13.5 1.001m -150 3m -150 3.2m 13.5'
    for corner in CORNERS:
        d = run(pwl, 10.0, 1.0, corner, '6m', '1u', '2u')
        rows.append(('1 -150 V 2 ms', corner[0], d['v(vin)'].max(), d['v(vlim)'].min(), (d['v(vin)'] - d['v(c2)']).max()))
    return rows


if __name__ == '__main__':
    out = ['# Limiter simulation', '',
           'IXTA3N50D2 level-1 corner model, 30 V gate zener, 1 Mohm gate feed, 5 uH cable inductance, and two 100 nF 250 V input capacitors.', '',
           '**Screening only:** these cases are not guaranteed worst-case corners. The zener knee, transistor temperature/SOA, component tolerances and real regulator behavior are not validated. The simplified diode has BV=220 V, not the selected diode rating. No compliance or pass is established.', '',
           'Power is estimated from the voltage across the modeled series path times the sensed output current, not a validated transistor junction-power measurement.', '',
           '## Load dump (101 V peak, 0.5 ohm source, 400 ms)', '',
           '| Transistor case | Load | Peak at input caps | Peak regulator input | Approx. peak series power | Approx. energy | Peak current |',
           '|---|---|---|---|---|---|---|']
    for r in load_dump():
        out.append('| %s | %.1f W | %.1f V | %.1f V | %.2f W | %.2f J | %.0f mA |' % (r[0], r[1], r[2], r[3], r[4], r[5], r[6] * 1e3))
    out += ['', '## Cranking (6 V at the connector for 100 ms)', '', '| Transistor corner | Load | Lowest regulator input |', '|---|---|---|']
    for r in cranking():
        out.append('| %s | %.1f W | %.2f V |' % r)
    out += ['', '## Short pulses', '', '| Pulse | Transistor corner | Peak at input caps | Regulator input (max, or min for pulse 1) | Peak reverse voltage on diode |', '|---|---|---|---|---|']
    for r in spikes():
        out.append('| %s | %s | %.1f V | %.1f V | %.0f V |' % r)
    open(os.path.join(OUT, 'limiter_results.md'), 'w', encoding='utf8', newline='\n').write('\n'.join(out) + '\n')
    print('\n'.join(out))

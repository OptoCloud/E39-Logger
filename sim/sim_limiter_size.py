"""Limiter transistor size screening: cranking at 6 V and load dump.

Models are approximations, not verified worst-case corners. 'hot' multiplies RDS(on)
by an illustrative 1.6; no SOA or transient thermal validation is implied.
Run with KiCad's python:  python sim_limiter_size.py
"""
import os

import numpy as np

import ngs
import sim_limiter as base

OUT = os.path.dirname(os.path.abspath(__file__))

# name: (assumed VGS(off), ID(on), RDS(on) at 25 C)
PARTS = {'IXTY08N50D2': (-2.5, 0.8, 4.6), 'IXTA3N50D2': (-2.0, 3.0, 1.5), 'IXTA6N50D2': (-2.5, 6.0, 0.55), '2x IXTA3N50D2': (-2.0, 6.0, 0.75)}
LOADS = [(1.5, 'logger awake'), (3.5, 'logger + LTE average'), (9.0, 'logger + LTE 2 A burst')]
HOT = 1.6


def run(part, hot, pwl, ri, pload, tstop):
    vto, idon, rds = PARTS[part]
    kp = 2 * idon / vto ** 2
    rtri = 1.0 / (kp * abs(vto))
    rd = max(rds * (HOT if hot else 1.0) - rtri, 0.01)
    net = base.NET.replace('KP={kp}', 'KP=%g' % kp).replace('RS=0.15 BV=220', 'RS=0.07 BV=220')
    net = net.format(pwl=pwl, ri=ri, pload=pload, vz=30, vto=vto, rd=rd, tstep='100u', tstop=tstop, tmax='200u')
    data, log = ngs.run(net, ['v(car)', 'v(vin)', 'v(vlim)', 'v(pm)', 'i(vsen)'])
    if 'time' not in data:
        raise SystemExit('simulation failed:\n' + '\n'.join(log[-25:]))
    return data


if __name__ == '__main__':
    crank = '0 12.5 20m 12.5 25m 6 125m 6 175m 9 600m 9 650m 12.5'
    dump = '0 13.5 20m 13.5 30m 101 ' + ' '.join('%gm %g' % (30 + t, 13.5 + 87.5 * np.exp(-t / 100.0)) for t in range(20, 401, 20)) + ' 600m 13.5'
    out = ['# Limiter transistor size comparison', '',
           '**Screening only:** approximate models, not guaranteed worst-case parts or an SOA pass. The diode, zener knee, temperature behavior, real regulator loads and transient thermal response require validation. "Hot" is an illustrative RDS(on) x %.1f.' % HOT, '',
           '## Cranking: regulator input left with 6 V at the connector', '',
           '| Part | Temperature | ' + ' | '.join('%.1f W (%s)' % l for l in LOADS) + ' |', '|---|---|' + '---|' * len(LOADS)]
    panels = []
    for part in PARTS:
        for hot in (False, True):
            cells, tr = [], []
            for p, name in LOADS:
                d = run(part, hot, crank, 0.05, p, '700m')
                t = d['time']
                m = (t > 0.03) & (t < 0.125)
                v = d['v(vlim)'][m].min()
                cells.append('%.2f V' % v if v > 3.3 else 'collapses (%.1f V)' % v)
                tr.append(('%.1f W' % p, t, d['v(vlim)']))
            out.append('| %s | %s | %s |' % (part, 'hot' if hot else '25 C', ' | '.join(cells)))
            if hot:
                panels.append(dict(ylabel=part + ', hot', t0=0, t1=0.7, traces=tr, hlines=[(4.0, '4 V buck operating minimum')]))
    ngs.plot(os.path.join(OUT, 'limiter_size_cranking.png'), 'Cranking to 6 V: approximate transistor cases', panels)
    out += ['', '## Load dump 101 V: stress on the transistor at 9 W load', '',
            'The following SOA points are specified at 400 V, 5 s and 75 C case; they are not a pass/fail comparison for this waveform.', '',
            '| Part | Peak regulator input | Approx. peak series power | Approx. energy | Published SOA point |', '|---|---|---|---|---|']
    soa = {'IXTY08N50D2': '36 W', 'IXTA3N50D2': '76 W', 'IXTA6N50D2': '180 W', '2x IXTA3N50D2': '76 W each'}
    for part in PARTS:
        d = run(part, False, dump, 0.5, 9.0, '600m')
        out.append('| %s | %.1f V | %.1f W | %.2f J | %s |' % (part, d['v(vlim)'].max(), d['v(pm)'].max(),
                                                         float(np.trapezoid(d['v(pm)'], d['time'])), soa[part]))
    open(os.path.join(OUT, 'limiter_size_results.md'), 'w', encoding='utf8', newline='\n').write('\n'.join(out) + '\n')
    print('\n'.join(out))

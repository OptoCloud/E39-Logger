"""I-bus / K-bus receive-only front end, first-pass simulation.

Bus wire -> two series resistors -> divider -> comparator IN+.  Reference on IN- is a divider from
the protected 12 V node, so the threshold sits at about half the battery voltage.  Hysteresis by a
feedback resistor from the output to IN+.  The comparator is a behavioural model of a TLV7031-Q1
(3 us delay, push-pull to 3.3 V, input diode to ground only, no clamp to the supply).
Run with KiCad's python:  python sim_busrx.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngs  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))

NET = """* e39logger bus receiver
.param vbat={vbat} voff={voff} rscale={rscale}
Vbat bat 0 {{vbat}}
* reference divider from the protected 12 V node (shared by both channels)
Rr1 bat r1 {{rscale*4.7meg}}
Rr2 r1 ref {{rscale*4.7meg}}
Rr3 ref 0 {{rscale*165k}}
Cr ref 0 100n
* bus source: car-side pull-up and a driver that pulls low
Vbus busdrv 0 PWL({pwl})
Rsrc busdrv bus {rsrc}
* receiver input: two series resistors, bottom resistor, small filter capacitor
Rb1 bus b1 {{rscale*2.2meg}}
Rb2 b1 inp {{rscale*2.2meg}}
Rb3 inp 0 {{rscale*150k}}
Cb inp 0 47p
* comparator input structure: diode to ground only
Din 0 inp DESD
.model DESD D(IS=1e-14 N=1 RS=100 CJO=2p)
* behavioural comparator, 3 us delay, 3.3 V push-pull output
Bc c1 0 V = 1.65 + 1.65*tanh((V(inp)-V(ref)-{{voff}})*2000)
Rc c1 c2 30k
Cc c2 0 100p
Bo out 0 V = V(c2) > 1.65 ? 3.3 : 0
Rfb out inp {{rscale*22meg}}
.options reltol=1e-3 abstol=1e-12 vntol=1e-6 method=gear
.tran {tstep} {tstop} 0 {tmax}
.end
"""


def run(vbat, pwl, rsrc, tstop, tstep, tmax, voff=0, rscale=1):
    net = NET.format(vbat=vbat, pwl=pwl, rsrc=rsrc, tstop=tstop, tstep=tstep, tmax=tmax,
                     voff=voff, rscale=rscale)
    d, log = ngs.run(net, ['v(bus)', 'v(inp)', 'v(ref)', 'v(out)'])
    if 'time' not in d:
        raise SystemExit('simulation failed:\n' + '\n'.join(log[-20:]))
    return d


def thresholds(vbat):
    # slow triangle on the bus: where does the output flip, rising and falling?
    pwl = '0 0 50m %g 100m 0' % vbat
    d = run(vbat, pwl, 1, '100m', '10u', '20u')
    t, b, o = d['time'], d['v(bus)'], d['v(out)']
    flips = np.where(np.diff((o > 1.65).astype(int)) != 0)[0]
    return [float(b[i]) for i in flips], d


def data(vbat, vlow):
    # 9600 baud pattern 0x55-like: alternate bits, bus swings between vlow and vbat - 0.7
    bit = 104.17e-6
    hi = vbat - 0.7
    pts = ['0 %g' % hi]
    t = 1e-3
    level = hi
    for i in range(20):
        new = vlow if i % 2 == 0 else hi
        pts.append('%.9g %g' % (t, level))
        pts.append('%.9g %g' % (t + 10e-6, new))   # 10 us edges
        level = new
        t += bit
    d = run(vbat, ' '.join(pts), 1000, '%.6g' % (t + 1e-3), '0.5u', '1u')
    return d, bit


if __name__ == '__main__':
    out = ['# Bus receiver simulation', '',
           'Bus divider 2.2 Mohm + 2.2 Mohm over 150 kohm, reference 4.7 Mohm + 4.7 Mohm over 165 kohm from the 12 V node,',
           'feedback 22 Mohm, 47 pF at the comparator input. Behavioural comparator with illustrative resistor scaling and offsets.', '',
           '**Screening only:** all resistors scale together; independent tolerances, actual input offset over temperature and common-mode range, and actual car bus behavior are not established.', '',
           '## Switching thresholds on the bus wire', '',
           '| Battery | Output goes high at | Output goes low at | Hysteresis | Midpoint as a share of battery |', '|---|---|---|---|---|']
    panels = []
    for vbat in (6.0, 9.0, 12.5, 14.4, 16.0):
        fl, d = thresholds(vbat)
        if len(fl) >= 2:
            up, dn = fl[0], fl[1]
            out.append('| %.1f V | %.2f V | %.2f V | %.2f V | %.0f %% |' % (vbat, up, dn, up - dn, 100 * (up + dn) / 2 / vbat))
        else:
            out.append('| %.1f V | no switching | | | |' % vbat)
    out += ['', '## 9600 baud data, bit timing error at the output', '',
            '| Battery | Bus low level | Bits received | Worst pulse width error |', '|---|---|---|---|']
    for vbat, vlow in ((6.0, 1.0), (6.0, 2.0), (12.5, 1.0), (12.5, 2.5), (16.0, 1.0), (16.0, 3.0)):
        d, bit = data(vbat, vlow)
        t, o = d['time'], d['v(out)']
        edges = t[1:][np.diff((o > 1.65).astype(int)) != 0]
        widths = np.diff(edges)
        err = np.abs(widths - bit).max() if len(widths) else float('nan')
        out.append('| %.1f V | %.1f V | %d of 20 edges | %.1f us (%.0f %% of a bit) |' % (vbat, vlow, len(edges), err * 1e6, 100 * err / bit))
        if (vbat, vlow) == (12.5, 1.0):
            panels.append(dict(ylabel='volts', t0=0.9e-3, t1=2.2e-3, traces=[('bus wire', t, d['v(bus)']), ('output', t, o)]))
            panels.append(dict(ylabel='volts at comparator', t0=0.9e-3, t1=2.2e-3, traces=[('input', t, d['v(inp)']), ('reference', t, d['v(ref)'])]))
    out += ['', '## Threshold sensitivity at 12.5 V', '',
            '| Comparator offset | Resistor scale | Rising threshold | Falling threshold |', '|---|---|---|---|']
    for voff in (-0.008, 0.008):
        for rscale in (0.99, 1.01):
            d = run(12.5, '0 0 50m 12.5 100m 0', 1, '100m', '10u', '20u',
                    voff=voff, rscale=rscale)
            t, b, o = d['time'], d['v(bus)'], d['v(out)']
            flips = np.where(np.diff((o > 1.65).astype(int)) != 0)[0]
            if len(flips) >= 2:
                out.append('| %+0.0f mV | %.0f %% | %.2f V | %.2f V |' %
                           (voff * 1e3, rscale * 100, b[flips[0]], b[flips[1]]))
    ngs.plot(os.path.join(OUT, 'busrx_data.png'), 'Bus receiver at 12.5 V: 9600 baud data', panels)
    out += ['', '## Transients on the bus wire: voltage reaching the comparator input (limits: -0.3 V and +7 V)', '',
            '| Transient on the bus | Peak at comparator input | Lowest at comparator input | Peak current into the board |', '|---|---|---|---|']
    for name, pwl, ts, tm, tst in (('+150 V for 50 us', '0 12 1m 12 1.001m 162 1.05m 12', '3m', '0.2u', '0.1u'),
                                   ('-150 V for 2 ms', '0 12 1m 12 1.001m -150 3m -150 3.01m 12', '5m', '1u', '0.5u'),
                                   ('load dump 101 V for 400 ms', '0 12 10m 12 20m 101 400m 14', '420m', '100u', '50u'),
                                   ('short to 24 V (jump start)', '0 12 1m 24', '20m', '10u', '5u')):
        d = run(12.5, pwl, 10, ts, tst, tm)
        i = (d['v(bus)'] - d['v(inp)']) / 4.4e6
        out.append('| %s | %.2f V | %.2f V | %.0f uA |' % (name, d['v(inp)'].max(), d['v(inp)'].min(), np.abs(i).max() * 1e6))
    open(os.path.join(OUT, 'busrx_results.md'), 'w', encoding='utf8', newline='\n').write('\n'.join(out) + '\n')
    print('\n'.join(out))

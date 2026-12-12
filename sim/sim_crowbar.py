"""Crowbar behind the limiter: screening simulation for docs/blocks/07-crowbar.md.

Chain: car line -> source resistance -> 5 uH cable -> blade fuse (behavioural) -> series diode
-> VIN -> limiter (depletion MOSFET follower, 27 V gate zener, 7.5 V gate-source clamp)
-> V_LIM -> bulk capacitors, load and an SCR crowbar from V_LIM to ground.

Trigger variants (parameter `trig`):
  'string'  the gate zener's anode returns to ground through the SCR gate resistor, so the
            crowbar fires on current in the limiter's own zener string (gate zener plus
            gate-source clamp). No extra path from V_LIM to ground.
  'zener'   classic: an independent zener from V_LIM to the SCR gate.
  'both'    both of the above on one SCR.

EVERYTHING HERE IS BEHAVIOURAL AND SCREENING QUALITY:
  - SCR: two-transistor latch. Gate sensitivity is set by an internal shunt resistor and a
    series gate resistor, on-state drop by a series resistor. No maker's model. dV/dt and
    dI/dt limits of a real thyristor are NOT modelled.
  - Fuse: cold resistance in series, opens when the integral of I^2 reaches the datasheet
    typical I2t (Littelfuse MINI 32V datasheet, revised 09/27/2024). Optional arc: after
    melting the fuse is a fixed arc voltage (ASSUMED) for as long as the source can drive it.
  - Transistor: level-1 model as in sim_limiter.py. Shorted transistor: 10 mohm drain to source.
  - Zeners: SPICE diode breakdown tied to the datasheet 2 mA point, series resistance for the
    dynamic impedance, parallel resistor for the datasheet leakage limit.
  - Series diode: the S3MB fit of sim_limiter_corners.py (fitted up to 3 A; extrapolated above).

Run with KiCad's python:  python sim_crowbar.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngs  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))

# Fuse data: Littelfuse MINI 32V datasheet rev. 09/27/2024 (DS): cold resistance, typical I2t.
# The MINI 58V (0997) datasheet lists the same cold resistance and 2.8 / 9.4 / 25 A2s.
FUSES = {2: (0.0556, 9.0), 3: (0.03375, 20.0), 5: (0.01775, 37.0)}

# SCR gate corners (behavioural). 'sensitive' is used for must-not-fire cases, 'dull' for
# must-fire cases. Figures bracket the BT151 class: IGT 15 mA max, VGT 1.5 V max (to be
# confirmed for the part finally chosen).
SCR_SENS = dict(rsh=1500.0, rgs=1.0)     # fires at about 0.4 mA, 0.55 V
SCR_DULL = dict(rsh=43.0, rgs=47.0)      # fires at about 15 mA, 1.4 V

NET = """* e39logger crowbar screening
Vcar car 0 PWL({pwl})
Rsrc car c1 {ri}
Lwire c1 c1_l 5u
Rwire c1_l f1 0.10
* --- blade fuse: cold resistance until integral(I^2) reaches the I2t figure ---
Vfs f1 f2 0
Bq 0 q I = I(Vfs)*I(Vfs)
Cq q 0 1
Rq q 0 1e12
Bfuse f2 f3 I = V(f2,f3)/{rf} * (V(q) < {i2t} ? 1 : 0) + (V(q) < {i2t} ? 0 : 1) * {arc} * (V(f2,f3) > {varc} ? (V(f2,f3)-{varc})/0.05 : 0) + V(f2,f3)/1e8
Bparc parc 0 V = (V(q) < {i2t} ? 0 : 1) * V(f2,f3) * I(Vfs)
Rparc parc 0 1k
Bvf vf 0 V = V(f2,f3)
Rvf vf 0 1k
D1 f3 vin DSER
.model DSER D(IS=2.4e-11 N=1.344 RS=0.06 BV=1000 IBV=10u CJO=40p)
Cin1 vin 0 100n
Cin2 vin e1 100n
Rin2 e1 0 1
* --- limiter ---
{fet}
Cgs g s 1050p
Cgd g vin 24p
Rg vin g 1meg
* gate zener (27 V class), anode on node zr
Dz zr g DZ
.model DZ D(BV={vz} IBV=2m RS=30 CJO=30p)
Rzleak g zr 189meg
{dz2}
* gate-source clamp, single 7.5 V zener, cathode on the source
Dgs g s DZG
.model DZG D(BV={vclamp} IBV=5m RS=8 CJO=60p)
{zr}
Vsen s vlim 0
* --- behind the limiter ---
Cout1 vlim e3 30u
Rout1 e3 0 0.005
Cout2 vlim e2 100u
Rout2 e2 0 0.028
Bload vlim 0 I = V(vlim) > 3.2 ? {pload}/V(vlim) : {pload}/3.2*V(vlim)/3.2
* --- crowbar ---
Vscr vlim sa 0
Vtr vlim vtr 0
Xscr sa sgk 0 SCRB
Rgk sgk 0 {rgk}
Cgk sgk 0 {cgk}
{dtrig}
.subckt SCRB a g k
Ra a a2 {ron}
Qp gi nb a2 QP
Qn nb gi k QN
Rsh gi k {rsh}
Rgs g gi {rgs}
Roff a k {roff}
.model QN NPN(IS=1e-12 BF=60 TF=30n CJE=1n CJC=150p IKF=300)
.model QP PNP(IS=1e-12 BF=2 TF=150n CJE=1n CJC=150p IKF=300)
.ends
.ic V(q)=0
.nodeset v(sgk)=0 v(xscr.gi)=0
.options reltol=1e-3 abstol=1e-9 vntol=1e-5 method=gear
.tran {tstep} {tstop} 0 {tmax}
.end
"""

FET_OK = ('M1 d g s s MDEP\nRd vin d {rd}\n'
          '.model MDEP NMOS(LEVEL=1 VTO={vto} KP={kp} LAMBDA=0.002 CGSO=0 CGDO=0)')
FET_SHORT = 'Rshort vin s 0.01'
FET_SHORT_ALL = 'Rshort vin s 0.01\nRshortg g s 0.01'

DUMP = ('0 13.5 20m 13.5 30m 101 '
        + ' '.join('%gm %g' % (30 + t, 13.5 + 87.5 * np.exp(-t / 100.0)) for t in range(20, 401, 20))
        + ' 600m 13.5')

VECS = ['v(car)', 'v(vin)', 'v(vlim)', 'i(vfs)', 'i(vscr)', 'v(q)', 'v(sgk)', 'v(vf)', 'v(g)', 'v(parc)', 'i(vtr)']


def run(pwl=DUMP, ri=0.5, pload=0.0003, fet='ok', trig='string', vz=28.9, vclamp=7.5, vto=-4.5,
        fuse=3, scr=SCR_DULL, ron=0.02, rgk=220.0, cgk='100n', vtrig=36.0, dz2=None, zopen=False,
        arc=0, varc=40.0, roff='1e9', tstop='200m', tstep='2u', tmax='20u'):
    rf, i2t = FUSES[fuse]
    idon = 3.0
    kp = 2 * idon / vto ** 2
    rd = max(1.5 - 1.0 / (kp * abs(vto)), 0.01)
    fets = {'ok': FET_OK.format(rd=rd, vto=vto, kp=kp), 'short': FET_SHORT, 'short_all': FET_SHORT_ALL}[fet]
    if trig in ('string', 'both'):
        zr = 'Vzr zr sgk 0'
    else:
        zr = 'Vzr zr 0 0'
    dtrig = ''
    if trig in ('zener', 'both'):
        dtrig = ('Dt sgk tz DZT\nRt tz vtr 10\n.model DZT D(BV=%g IBV=2m RS=40 CJO=20p)\n'
                 'Rtleak vtr sgk 252meg' % vtrig)
    d2 = ''
    if dz2:
        d2 = 'Dz2 zr g DZ2\n.model DZ2 D(BV=%g IBV=2m RS=30 CJO=30p)' % dz2
    net = NET.format(pwl=pwl, ri=ri, rf=rf, i2t=i2t, arc=arc, varc=varc, fet=fets,
                     vz=(1e4 if zopen else vz), dz2=d2, vclamp=vclamp, zr=zr, pload=pload,
                     rgk=rgk, cgk=cgk, dtrig=dtrig, ron=ron, roff=roff,
                     rsh=scr['rsh'], rgs=scr['rgs'], tstep=tstep, tstop=tstop, tmax=tmax)
    data, log = ngs.run(net, VECS)
    if 'time' not in data:
        raise SystemExit('simulation failed:\n' + '\n'.join(log[-25:]))
    return data


def summarize(d, fuse):
    t = d['time']
    i2t = FUSES[fuse][1]
    ifs = d['i(vfs)']
    iscr = d['i(vscr)']
    fired = iscr.max() > 1.0
    res = dict(fired=fired, vlim_max=d['v(vlim)'].max(), ipk=ifs.max(), iscr_pk=iscr.max(),
               vgt_max=d['v(sgk)'].max(), i2t_total=float(d['v(q)'].max()))
    if fired:
        k = int(np.argmax(iscr > 1.0))
        res['t_fire'] = t[k]
        res['vlim_fire'] = d['v(vlim)'][max(k - 1, 0)]
        res['vcar_fire'] = d['v(car)'][k]
    melted = d['v(q)'].max() >= i2t
    res['melted'] = melted
    if melted:
        m = int(np.argmax(d['v(q)'] >= i2t))
        res['t_melt'] = t[m]
        res['vcar_melt'] = d['v(car)'][m]
        res['e_arc'] = float(np.trapezoid(d['v(parc)'][m:], t[m:]))
        late = t > t[m] + 2e-4
        res['i_after'] = float(np.abs(ifs[late]).max()) if late.any() else 0.0
        res['t_end'] = t[-1]
        on = np.nonzero(np.abs(ifs[m:]) > 0.5)[0]
        res['t_arc'] = (t[m + on[-1]] - t[m]) if len(on) else 0.0
    return res


def healthy_cases():
    """Healthy limiter: the crowbar must not fire. Sensitive SCR corner."""
    rows = []
    # hottest corner of sim_limiter_corners.py part A: zener 30.9 V, cut-off -5.35 V (105 C)
    for trig in ('string', 'zener'):
        for label, p in (('hibernating, 0.3 mW', 0.0003), ('1 W', 1.0), ('3 W', 3.0), ('9 W', 9.0)):
            d = run(pload=p, fet='ok', trig=trig, vz=30.9, vclamp=7.9, vto=-5.35, scr=SCR_SENS, vtrig=37.7,
                    tstop='600m', tstep='20u', tmax='100u')
            s = summarize(d, 3)
            rows.append(('load dump 101 V, 0.5 ohm, 105 C corner', trig, label, s))
    # short positive pulse 2a on top of 13.5 V, and on top of the limiter level
    pwl2a = '0 13.5 1m 13.5 1.001m 125.5 1.05m 13.5'
    d = run(pwl=pwl2a, ri=2.0, pload=1.0, fet='ok', trig='string', vz=28.9, vto=-4.5, scr=SCR_SENS,
            tstop='3m', tstep='0.05u', tmax='0.2u')
    rows.append(('pulse 2a, +112 V 50 us, 2 ohm', 'string', '1 W', summarize(d, 3)))
    d = run(pwl=pwl2a, ri=2.0, pload=1.0, fet='ok', trig='zener', vz=28.9, vto=-4.5, scr=SCR_SENS, vtrig=35.3,
            tstop='3m', tstep='0.05u', tmax='0.2u')
    rows.append(('pulse 2a, +112 V 50 us, 2 ohm', 'zener', '1 W', summarize(d, 3)))
    # hot plug: 0 to 16 V in 1 us, and 0 to 27 V (jump start) in 1 us
    for v in (16, 27):
        d = run(pwl='0 0 1m 0 1.001m %g' % v, ri=0.05, pload=0.0003, fet='ok', trig='string', scr=SCR_SENS,
                tstop='6m', tstep='0.05u', tmax='0.5u')
        rows.append(('hot plug 0 to %d V in 1 us' % v, 'string', 'hibernating', summarize(d, 3)))
    return rows


def fault_cases():
    """Shorted limiter transistor in a load dump: the crowbar must fire. Dull SCR corner."""
    rows = []
    for trig in ('string', 'zener'):
        for ri in (0.5, 4.0):
            for fuse in (2, 3, 5):
                d = run(ri=ri, fet='short', trig=trig, vz=28.9, vclamp=7.9, scr=SCR_DULL, fuse=fuse,
                        vtrig=39.7,
                        tstop='300m', tstep='2u', tmax='20u')
                rows.append((trig, ri, fuse, summarize(d, fuse)))
    return rows


def arc_cases():
    rows = []
    for ri in (0.5, 4.0):
        for varc in (30.0, 60.0):
            d = run(ri=ri, fet='short', trig='string', vz=28.9, vclamp=7.9, scr=SCR_DULL, fuse=3,
                    arc=1, varc=varc, tstop='600m', tstep='2u', tmax='20u')
            rows.append((ri, varc, summarize(d, 3)))
    return rows


def other_faults():
    rows = []
    # drain, gate and source all shorted together
    d = run(ri=0.5, fet='short_all', trig='string', scr=SCR_DULL, fuse=3, tstop='300m')
    rows.append(('transistor shorted drain-gate-source, string trigger', summarize(d, 3)))
    # gate zener open, healthy transistor
    d = run(ri=0.5, fet='ok', trig='string', zopen=True, scr=SCR_DULL, fuse=3, pload=1.0,
            tstop='600m', tstep='20u', tmax='100u')
    rows.append(('gate zener open, healthy transistor, string trigger only', summarize(d, 3)))
    d = run(ri=0.5, fet='ok', trig='string', zopen=True, dz2=32.9, vto=-5.35, scr=SCR_SENS, fuse=3, pload=0.0003,
            tstop='600m', tstep='20u', tmax='100u')
    rows.append(('gate zener open, second gate zener fitted (30.9 + 2.0 V hot = 32.9 V), string trigger', summarize(d, 3)))
    d = run(ri=0.5, fet='ok', trig='zener', zopen=True, vtrig=39.7, scr=SCR_DULL, fuse=3, pload=1.0,
            tstop='300m', tstep='2u', tmax='20u')
    rows.append(('gate zener open, healthy transistor, independent zener trigger', summarize(d, 3)))
    # shorted transistor at a 24 V jump start (27 V at the connector as the upper case)
    d = run(pwl='0 13.5 5m 13.5 6m 27 200m 27', ri=0.05, fet='short', trig='both', vtrig=33.0, scr=SCR_SENS,
            fuse=3, pload=1.0, tstop='200m', tstep='20u', tmax='100u')
    rows.append(('shorted transistor, jump start 27 V at the connector, both triggers (sensitive corner)', summarize(d, 3)))
    return rows


def forced_latch():
    """Force the gate once (2 ms, 50 mA) at 13.5 V with a healthy limiter and watch the current."""
    rows = []
    for fuse in (2, 3, 5):
        rf, i2t = FUSES[fuse]
        vto, idon = -2.0, 3.0
        d = run_forced(fuse, vto, idon)
        t = d['time']
        late = t > 0.02
        rows.append((fuse, float(d['i(vfs)'][late].mean()), float(d['v(vlim)'][late].mean()),
                     float(np.interp(0.05, t, d['v(q)']) - np.interp(0.02, t, d['v(q)'])) / 0.03, i2t))
    return rows


def run_forced(fuse, vto, idon):
    rf, i2t = FUSES[fuse]
    kp = 2 * idon / vto ** 2
    rd = max(1.5 - 1.0 / (kp * abs(vto)), 0.01)
    net = NET.format(pwl='0 13.5 1 13.5', ri=0.05, rf=rf, i2t=1e9, arc=0, varc=40, fet=FET_OK.format(rd=rd, vto=vto, kp=kp),
                     vz=28.9, dz2='Ikick 0 sgk PULSE(0 50m 5m 1u 1u 2m 1)', vclamp=7.5, zr='Vzr zr sgk 0', pload=1.0,
                     rgk=220.0, cgk='100n', dtrig='', ron=0.02, roff='1e9',
                     rsh=SCR_DULL['rsh'], rgs=SCR_DULL['rgs'], tstep='2u', tstop='60m', tmax='20u')
    data, log = ngs.run(net, VECS)
    if 'time' not in data:
        raise SystemExit('simulation failed:\n' + '\n'.join(log[-25:]))
    return data


def leakage():
    """Standing current at 13.5 and 16 V: battery current with and without the crowbar parts.

    The zener leakage resistors carry the datasheet maximum (0.1 uA at 18.9 V for the 27 V part,
    0.1 uA at 25.2 V for a 36 V part, CJ Rev. 2.1) as a straight line through zero, which
    overstates the current at 13.5 V. The SCR off-state path is a 1 Gohm placeholder: the real
    figure is not in any thyristor datasheet at this voltage and has to be measured.
    """
    rows = []
    for v in (13.5, 16.0):
        for trig in ('string', 'zener'):
            d = run(pwl='0 %g 1 %g' % (v, v), ri=0.05, fet='ok', trig=trig, scr=SCR_SENS, pload=0.0,
                    tstop='400m', tstep='200u', tmax='2m', roff='1e9')
            i_scr = float(d['i(vscr)'][-1])
            i_tr = float(d['i(vtr)'][-1])
            vl = float(d['v(vlim)'][-1])
            rows.append((v, trig, vl, i_scr + i_tr, i_scr, i_tr))
    return rows


def fmt_ms(x):
    return '%.2f ms' % (x * 1e3)


if __name__ == '__main__':
    out = ['# Crowbar simulation', '',
           'Generated by `sim_crowbar.py`. **Behavioural models, screening quality.** The thyristor is a '
           'two-transistor latch with a gate sensitivity corner, the fuse opens when the integral of I^2 '
           'reaches the datasheet typical I2t, the transistor is the level-1 model of `sim_limiter.py`, and '
           'the series diode fit is extrapolated far above the 3 A it was fitted to. dV/dt and dI/dt behaviour '
           'of a real thyristor, fuse arcing and PCB inductance are not modelled unless a table says so. '
           'Nothing here is a pass.', '',
           'Circuit: 27 V gate zener, 7.5 V gate-source clamp, 1 Mohm gate feed, 130 uF behind the limiter, '
           'SCR from V_LIM to ground, gate resistor 220 ohm with 100 nF. "string" trigger: the gate zener '
           'returns to ground through the SCR gate resistor. "zener" trigger: an independent zener from V_LIM '
           'to the SCR gate, a 2 % 36 V part: 37.7 V (its 105 C minimum) in the must-not-fire rows, 39.7 V (its 105 C maximum) in the must-fire rows.', '',
           '## 1. Healthy limiter: the crowbar must not fire', '',
           'Sensitive thyristor corner (fires at about 0.4 mA, 0.55 V). Zener 30.9 V and cut-off -5.35 V '
           'for the load dump rows (the 105 C corner of `limiter_corners_results.md`).', '',
           '| Event | Trigger | Load | Fired | Peak V_LIM | Peak SCR gate voltage | Peak fuse current |',
           '|---|---|---|---|---|---|---|']
    for ev, trig, load, s in healthy_cases():
        out.append('| %s | %s | %s | %s | %.1f V | %.0f mV | %.2f A |' % (
            ev, trig, load, 'YES' if s['fired'] else 'no', s['vlim_max'], s['vgt_max'] * 1e3, s['ipk']))
    out += ['', '## 2. Shorted limiter transistor in a 101 V load dump', '',
            'Drain to source 10 mohm. Dull thyristor corner (about 15 mA, 1.4 V). Fuse opens cleanly when '
            'its typical I2t is reached (no arc). "Source at melt" is the open-circuit car voltage at that '
            'moment: it is what stands across the open fuse, less about 3 V.', '',
            '| Trigger | Source | Fuse | Fires at V_LIM | Peak V_LIM | Peak fuse and diode current | Peak SCR current (capacitor discharge, no inductance modelled) | Time from firing to melt | I2t let through | Source at melt |',
            '|---|---|---|---|---|---|---|---|---|---|']
    for trig, ri, fuse, s in fault_cases():
        if s['fired'] and s['melted']:
            out.append('| %s | %.1f ohm | %d A | %.1f V | %.1f V | %.0f A | %.0f A | %s | %.1f A2s | %.0f V |' % (
                trig, ri, fuse, s['vlim_fire'], s['vlim_max'], s['ipk'], s['iscr_pk'], fmt_ms(s['t_melt'] - s['t_fire']),
                s['i2t_total'], s['vcar_melt']))
        else:
            out.append('| %s | %.1f ohm | %d A | %.1f V | %.1f V | %.0f A | %.0f A | not melted within 270 ms | %.1f A2s | |' % (
                trig, ri, fuse, s['vlim_fire'], s['vlim_max'], s['ipk'], s['iscr_pk'], s['i2t_total']))
    out += ['', '## 3. If the fuse arcs instead of opening (ASSUMED arc voltage)', '',
            '3 A fuse, string trigger. After melting, the fuse is modelled as a constant arc voltage for as long '
            'as the car voltage exceeds it. The arc voltage of a MINI fuse above its rating is not known: '
            '30 V and 60 V are assumptions that bracket the result.', '',
            '| Source | Assumed arc voltage | Arc lasts | Energy in the fuse | Peak V_LIM |', '|---|---|---|---|---|']
    for ri, varc, s in arc_cases():
        out.append('| %.1f ohm | %.0f V | %.0f ms | %.0f J | %.1f V |' % (ri, varc, s.get('t_arc', 0) * 1e3, s.get('e_arc', 0), s['vlim_max']))
    out += ['', '## 4. Other faults', '', '| Case | Fired | Peak V_LIM | Peak current | Fuse melted |', '|---|---|---|---|---|']
    for label, s in other_faults():
        out.append('| %s | %s | %.1f V | %.1f A | %s |' % (label, 'yes' if s['fired'] else 'no', s['vlim_max'], s['ipk'], 'yes' if s['melted'] else 'no'))
    out += ['', '## 5. Latching: gate forced once at 13.5 V with a healthy limiter', '',
            'A 50 mA, 2 ms gate kick stands in for a false trigger. Fuse opening is disabled in this run so the '
            'steady current can be read. Transistor at the weak corner (-2.0 V, 3 A at zero gate voltage): a '
            'stronger part passes more.', '',
            '| Fuse | Current after the kick | V_LIM | Share of fuse rating | Datasheet opening time at that share |', '|---|---|---|---|---|']
    for fuse, i, v, rate, i2t in forced_latch():
        pct = 100.0 * i / fuse
        if pct >= 600:
            ot = '0.03 to 0.1 s'
        elif pct >= 350:
            ot = '0.08 to 0.5 s'
        elif pct >= 200:
            ot = '0.15 to 5 s'
        elif pct >= 135:
            ot = '0.75 to 600 s'
        else:
            ot = 'may never open (110 %: 100 h minimum)'
        out.append('| %d A | %.1f A | %.1f V | %.0f %% | %s |' % (fuse, i, v, pct, ot))
    out += ['', '## 6. Standing current', '',
            'Current into the crowbar branch at V_LIM with a healthy limiter. The zener leakage is the datasheet '
            'maximum drawn as a resistor, the thyristor off-state path is a 1 Gohm placeholder (not a datasheet figure).', '',
            '| Battery | Trigger | V_LIM | Crowbar branch total | of which placeholder SCR path | of which trigger network |', '|---|---|---|---|---|---|']
    for v, trig, vl, itot, ioff, itrig in leakage():
        out.append('| %.1f V | %s | %.1f V | %.0f nA | %.0f nA | %.0f nA |' % (v, trig, vl, itot * 1e9, ioff * 1e9, itrig * 1e9))
    open(os.path.join(OUT, 'crowbar_results.md'), 'w', encoding='utf8', newline='\n').write('\n'.join(out) + '\n')
    print('\n'.join(out))

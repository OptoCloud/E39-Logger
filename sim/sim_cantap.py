"""CAN tap with series resistors.

Car bus (60 ohm differential, 500 kbit/s) -> series resistor in each wire -> TVS capacitance
-> transceiver input.
Receiver figures from the TJA1051 data sheet as reported in docs/blocks/04-can-receive.md:
differential input resistance 19 kohm minimum, dominant threshold 0.9 V maximum.
Capacitances (30 pF per line for the TVS, 20 pF per pin for the chip) are assumptions.
Run with KiCad's python:  python sim_cantap.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ngs  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
NET = """* CAN tap
Vh canh_src 0 PWL({ph})
Vl canl_src 0 PWL({pl})
RbusH canh_src canh 30
RbusL canl_src canl 30
Rsh canh h1 {rs}
Rsl canl l1 {rs}
Ctvh h1 0 30p
Ctvl l1 0 30p
Cih h1 0 20p
Cil l1 0 20p
Cid h1 l1 10p
* receiver: each pin to the 2.5 V bias through half the differential input resistance
Vb bias 0 2.5
Rih h1 bias {rin}
Ril l1 bias {rin}
.tran 2n 12u 0 5n
.end
"""


def run(rs, rdiff, vdom):
    # one dominant bit of 2 us, 50 ns bus edges
    hi, lo = 2.5 + vdom / 2, 2.5 - vdom / 2
    ph = '0 2.5 2u 2.5 2.05u %g 4u %g 4.05u 2.5' % (hi, hi)
    pl = '0 2.5 2u 2.5 2.05u %g 4u %g 4.05u 2.5' % (lo, lo)
    d, log = ngs.run(NET.format(ph=ph, pl=pl, rs=rs, rin=rdiff / 2.0), ['v(canh)', 'v(canl)', 'v(h1)', 'v(l1)'])
    if 'time' not in d:
        raise SystemExit('\n'.join(log[-15:]))
    t = d['time']
    bus = d['v(canh)'] - d['v(canl)']
    rx = d['v(h1)'] - d['v(l1)']
    def cross(sig, level, rising):
        s = sig > level
        idx = np.where(np.diff(s.astype(int)) == (1 if rising else -1))[0]
        return t[idx[0]] if len(idx) else float('nan')
    d_on = cross(rx, 0.9, True) - cross(bus, 0.9, True)
    d_off = cross(rx, 0.5, False) - cross(bus, 0.5, False)
    return rx.max(), d_on, d_off


if __name__ == '__main__':
    out = ['# CAN tap with series resistors', '',
           'One 2 us dominant bit (500 kbit/s), a 60 ohm differential bus, and receiver input resistance at its 19 kohm minimum and at a typical 30 kohm.',
           'Dominant threshold 0.9 V maximum, recessive threshold 0.5 V minimum.', '',
           '| Series resistor per wire | Bus dominant level | Receiver input resistance | Voltage at receiver | Margin over 0.9 V | Extra delay, turn-on / turn-off |',
           '|---|---|---|---|---|---|']
    for rs in (0, 470, 1000, 2200, 4700):
        for vdom in (1.5, 2.0):
            for rdiff in (19e3, 30e3):
                if rs == 0 and rdiff != 19e3:
                    continue
                v, a, b = run(max(rs, 0.01), rdiff, vdom)
                out.append('| %d ohm | %.1f V | %.0f kohm | %.2f V | %s | %.0f ns / %.0f ns |' % (rs, vdom, rdiff / 1e3, v, ('%.2f V' % (v - 0.9)) if v > 0.9 else 'FAILS', a * 1e9, b * 1e9))
    open(os.path.join(OUT, 'cantap_results.md'), 'w', encoding='utf8', newline='\n').write('\n'.join(out) + '\n')
    print('\n'.join(out))

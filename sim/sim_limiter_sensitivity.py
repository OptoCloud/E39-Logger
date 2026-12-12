"""Screen limiter sensitivity to assumed threshold, gate zener and load.

Run: python sim/sim_limiter_sensitivity.py
These hypothetical model combinations are not guaranteed component corners.
"""
import numpy as np

import sim_limiter as base


def main():
    pwl = (
        '0 13.5 20m 13.5 30m 101 '
        + ' '.join('%gm %g' % (30 + t, 13.5 + 87.5 * np.exp(-t / 100.0))
                   for t in range(20, 401, 20))
        + ' 600m 13.5'
    )
    print('Screening only: hypothetical threshold and zener values, not verified corners.')
    print('The modeled light load is illustrative, not the measured hibernation load.')
    print('VTO (V) | modeled zener (V) | load (W) | peak V_LIM (V)')
    for vto in (-2.0, -4.5):
        for vz in (30.0, 32.0):
            for power in (0.001, 1.0, 3.0):
                corner = ('hypothetical', vto, 3.0, 1.5)
                data = base.run(pwl, 0.5, power, corner, '600m', '100u', '200u', vz=vz)
                print('%7.1f | %17.1f | %8.3f | %14.3f' %
                      (vto, vz, power, data['v(vlim)'].max()))


if __name__ == '__main__':
    main()

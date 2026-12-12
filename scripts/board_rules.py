"""Write the board design rules and net classes into e39logger.kicad_pro.  Close KiCad first.

Limits are set a step inside what JLCPCB lists for multilayer boards (to be re-read from their
capabilities page before ordering).  The widths match scripts/route_pcb.py.  Run:  python board_rules.py
"""
import json
import os

import design

PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
RULES = {
    'min_clearance': 0.127,
    'min_track_width': 0.127,
    'min_through_hole_diameter': 0.15,   # the filled vias in the eMMC's balls: 0.15 mm hole, 0.3 mm pad
    'min_via_diameter': 0.3,
    'min_via_annular_width': 0.07,       # those vias have a 0.075 mm ring
    'min_hole_clearance': 0.2,
    'min_copper_edge_clearance': 0.25,   # the edge-mount SMA pads sit 0.3 mm from the edge
}
# name: (clearance, track width, via diameter, via drill, net name patterns)
CLASSES = {
    'Default': (0.15, 0.15, 0.6, 0.3, []),
    # wires from the car up to the limiters: about 100 V in a load dump.  0.3 mm is what the SOT-89
    # limiter transistor's own pads allow, and is ample under solder mask.
    'VehiclePower': (0.3, 1.0, 0.6, 0.3, ['VBAT_*', 'VIGN_*']),
    'VehicleSignal': (0.3, 0.3, 0.6, 0.3, ['*BUS_IN', 'CAN?_IN', 'LIM_G', 'IGL_G', 'BUS_REF1', '?BUS_M', 'DPU_K', 'DPU_C']),
    # behind the limiters (36 V and 13 V at most) and the regulator outputs
    'Power': (0.15, 0.5, 0.6, 0.3, ['V_LIM', 'V_DBUS', '+3V3*', '+5V_CAN', 'V_LTE', 'VBUS', 'BUCK_SW', 'LTE_SW', 'SIM_VDD']),
    # 50 ohm over layer 2 with JLCPCB's thin (3313, about 0.1 mm) outer prepreg: 0.15 mm on their 4-layer
    # stack of that build.  To be read again from their impedance calculator for the 6-layer stack ordered.
    'RF50': (0.15, 0.15, 0.6, 0.3, ['GPS_ANT', 'GPS_RF', 'WIFI_ANT', 'LTE_RF', 'LTE_ANT']),
}


def main():
    pro = json.load(open(PRO, encoding='utf8'))
    pro['board']['design_settings']['rules'].update(RULES)
    ns = pro['net_settings']
    base = dict(next(c for c in ns['classes'] if c['name'] == 'Default'))
    ns['classes'], ns['netclass_patterns'] = [], []
    for i, (name, (clr, width, via, drill, pats)) in enumerate(CLASSES.items()):
        c = dict(base, name=name, clearance=clr, track_width=width, via_diameter=via, via_drill=drill)
        c['priority'] = 2147483647 if name == 'Default' else i
        ns['classes'].append(c)
        ns['netclass_patterns'] += [{'netclass': name, 'pattern': p} for p in pats]
    json.dump(pro, open(PRO, 'w', encoding='utf8', newline='\n'), indent=2)
    print('rules and %d net classes written to %s' % (len(CLASSES), os.path.basename(PRO)))


if __name__ == '__main__':
    main()

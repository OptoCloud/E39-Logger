"""Compare the netlist KiCad extracts from the drawn schematic with the nets in the design description.

Usage:  python check_netlist.py   (after design.py and `kicad-cli sch export netlist -o fab/e39logger.net`)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design
from sexp import parse, find, first

net = parse(open(os.path.join(design.PROJ, 'fab', design.NAME + '.net'), encoding='utf8').read())
drawn = {}
for n in find(first(net, 'nets'), 'net'):
    name = first(n, 'name')[1]
    for node in find(n, 'node'):
        ref, pin = first(node, 'ref')[1], first(node, 'pin')[1]
        if not ref.startswith('#'):
            drawn[(ref, pin)] = name
want = {}
for name, pins in design.d.nets.items():
    for ref, num, pname in pins:
        if not ref.startswith('#'):
            want[(ref, num)] = name
# group by drawn net and compare partitions
bad = 0
by_drawn, by_want = {}, {}
for k, v in drawn.items():
    by_drawn.setdefault(v, set()).add(k)
for k, v in want.items():
    by_want.setdefault(v, set()).add(k)
for name, pins in sorted(by_want.items()):
    got = {drawn.get(p) for p in pins}
    if len(got) != 1 or None in got:
        bad += 1
        print('SPLIT   %-14s drawn as %s' % (name, sorted(str(g) for g in got)))
        continue
    g = got.pop()
    extra = by_drawn[g] - pins
    if extra:
        bad += 1
        print('MERGED  %-14s also contains %s' % (name, sorted(extra)[:6]))
stray = [k for k in drawn if k not in want and not drawn[k].startswith('unconnected-')]
if stray:
    bad += 1
    print('pins connected in the drawing but not in the design:', sorted(stray)[:10])
print('nets in design: %d, problems: %d' % (len(by_want), bad))

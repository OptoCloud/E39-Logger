"""Check that every footprint named in the design exists and that its pads cover the symbol's pin numbers."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import design
STOCK = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
bad = 0
seen = {}
for ref, c in sorted(design.d.refs.items()):
    if ref.startswith('#'):
        continue
    fp = c['footprint']
    if not fp:
        print('NO FOOTPRINT', ref, c['value']); bad += 1; continue
    lib, name = fp.split(':')
    folder = os.path.join(design.PROJ, 'lib', 'e39logger.pretty') if lib == 'e39logger' else os.path.join(STOCK, lib + '.pretty')
    if fp not in seen:
        try:
            f = pcbnew.FootprintLoad(folder, name)
        except Exception as e:
            f = None
        seen[fp] = None if f is None else {p.GetNumber() for p in f.Pads()}
    pads = seen[fp]
    if pads is None:
        print('MISSING FOOTPRINT', ref, fp); bad += 1; continue
    need = {n for n, net in c['nets'].items()}
    miss = sorted(n for n in need if n not in pads)
    if miss:
        print('PAD MISMATCH', ref, c['value'], fp, 'symbol pins without a pad:', miss); bad += 1
print('checked %d parts, %d problems' % (len([r for r in design.d.refs if not r.startswith('#')]), bad))

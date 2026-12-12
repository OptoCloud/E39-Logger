"""Join supply pins that the rule check reports cut off from their layer 4 track: a via on the layer 4
track near the pin and a short top-layer track from the pin to it.

The supply steps (plane_pcb.py, supply_top_pcb.py) occasionally leave a pin's short top stub a few
millimetres from the end of its layer 4 track with no via between.  For each such pair in the report,
this tries via spots within REACH of the pin, shortest total link first, and keeps the first where the
via, the top track to the pin and a short layer 4 piece to the track all clear everything else.

Run after supply_bridge_pcb.py, with KiCad's bundled python:
    python supply_link_pcb.py <rule check report, json>       then refill.py and the rule check again.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design
from smooth_pcb import Index, clearance

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
T, MM = pcbnew.ToMM, pcbnew.FromMM
X0, Y0 = 100.0, 60.0
COPPER = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu)
REACH = float(os.environ.get("REACH", 4.0))
VIA_R, VIA_DRILL, WIDTH = 0.3, 0.3, 0.3


def main():
    drc = json.load(open(sys.argv[1]))
    board = pcbnew.LoadBoard(BOARD)
    nets = board.GetNetsByName()
    idx = {l: Index() for l in COPPER}
    in3, holes = [], []
    top_pts = []          # (net, x, y): top-layer pad centres and track ends, for the fallback link
    for t in board.GetTracks():
        n = str(t.GetNetname())
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            x, y = T(p.x) - X0, T(p.y) - Y0
            holes.append((x, y))
            for l in COPPER:
                idx[l].add('circ', n, (x, y), T(t.GetWidth(pcbnew.F_Cu)) / 2)
        elif t.GetLayer() in idx:
            a, b = t.GetStart(), t.GetEnd()
            g = (T(a.x) - X0, T(a.y) - Y0, T(b.x) - X0, T(b.y) - Y0)
            idx[t.GetLayer()].add('seg', n, g, T(t.GetWidth()) / 2)
            if t.GetLayer() == pcbnew.In3_Cu:
                in3.append((n, g))
            if t.GetLayer() == pcbnew.F_Cu:
                top_pts += [(n, g[0], g[1]), (n, g[2], g[3])]
    for fp in board.GetFootprints():
        for p in fp.Pads():
            b = p.GetBoundingBox()
            box = (T(b.GetLeft()) - X0, T(b.GetTop()) - Y0, T(b.GetRight()) - X0, T(b.GetBottom()) - Y0)
            for l in COPPER:
                if p.IsOnLayer(l):
                    idx[l].add('box', str(p.GetNetname()), box)
            if p.IsOnLayer(pcbnew.F_Cu):
                top_pts.append((str(p.GetNetname()), (box[0] + box[2]) / 2, (box[1] + box[3]) / 2))
            if p.HasHole():
                holes.append(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2))
    new_vias, new_tracks, new_in3, left = [], [], [], []
    for u in drc.get('unconnected_items', []):
        items = u['items']
        if len(items) != 2:
            continue
        top = [i for i in items if 'on F.Cu' in i['description'] and 'In3' not in i['description']]
        if len(top) != 1 or not any('In3.Cu' in i['description'] for i in items):
            continue
        net = top[0]['description'].split('[')[1].split(']')[0]
        px, py = top[0]['pos']['x'] - X0, top[0]['pos']['y'] - Y0
        cl = clearance(net)
        segs = [g for n, g in in3 if n == net]

        def to_in3(x, y):           # nearest point on the net's layer 4 track
            best = None
            for ax, ay, bx, by in segs:
                dx, dy = bx - ax, by - ay
                L2 = dx * dx + dy * dy
                f = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
                q = (ax + f * dx, ay + f * dy)
                d = math.hypot(q[0] - x, q[1] - y)
                if best is None or d < best[0]:
                    best = (d, q)
            return best
        spots = []
        for i in range(-int(REACH / 0.1), int(REACH / 0.1) + 1):
            for j in range(-int(REACH / 0.1), int(REACH / 0.1) + 1):
                x, y = px + i * 0.1, py + j * 0.1
                d = math.hypot(x - px, y - py)
                if d > REACH:
                    continue
                e, q = to_in3(x, y)
                if e > REACH:
                    continue
                spots.append((d + e, x, y, q))
        done = False
        for _, x, y, q in sorted(spots):
            d = math.hypot(x - px, y - py)
            if any(math.hypot(x - hx, y - hy) < 2 * VIA_R + 0.3 for hx, hy in holes):
                continue
            if not all(idx[l].clear(net, (x, y, x, y), VIA_R + cl) for l in COPPER):
                continue
            if d > 0.05 and not idx[pcbnew.F_Cu].clear(net, (px, py, x, y), WIDTH / 2 + cl):
                continue
            e = math.hypot(q[0] - x, q[1] - y)
            if e > 0.05 and not idx[pcbnew.In3_Cu].clear(net, (x, y, q[0], q[1]), WIDTH / 2 + cl):
                continue
            if e > 0.05:
                new_in3.append((net, x, y, q[0], q[1]))
                idx[pcbnew.In3_Cu].add('seg', net, (x, y, q[0], q[1]), WIDTH / 2)
            new_vias.append((net, x, y))
            holes.append((x, y))
            for l in COPPER:
                idx[l].add('circ', net, (x, y), VIA_R)
            if d > 0.05:
                new_tracks.append((net, px, py, x, y))
                idx[pcbnew.F_Cu].add('seg', net, (px, py, x, y), WIDTH / 2)
            print('  %s: via at %.2f, %.2f, %.1f mm top track from %.2f, %.2f, %.1f mm on layer 4' % (net, x, y, d, px, py, e))
            done = True
            break
        if not done:
            # fallback: a top-layer link from the pin's stub to other top copper of the net nearby, away from the
            # pin's own stub (whose ends lie within 0.6 mm of each other at the pin)
            own = {(round(x, 2), round(y, 2)) for n, x, y in top_pts if n == net and math.hypot(x - px, y - py) < 0.6}
            ends = [(x, y) for n, x, y in top_pts if n == net and math.hypot(x - px, y - py) < 0.6]
            cands = sorted((math.hypot(x - ex, y - ey), ex, ey, x, y) for n, x, y in top_pts if n == net
                           and (round(x, 2), round(y, 2)) not in own and math.hypot(x - px, y - py) <= REACH for ex, ey in ends)
            for d, ex, ey, x, y in cands:
                if idx[pcbnew.F_Cu].clear(net, (ex, ey, x, y), WIDTH / 2 + cl):
                    new_tracks.append((net, ex, ey, x, y))
                    idx[pcbnew.F_Cu].add('seg', net, (ex, ey, x, y), WIDTH / 2)
                    print('  %s: %.1f mm top link from %.2f, %.2f to %.2f, %.2f' % (net, d, ex, ey, x, y))
                    done = True
                    break
        if not done:
            left.append('%s at %.2f, %.2f' % (net, px, py))
    P = lambda x, y: pcbnew.VECTOR2I(MM(x + X0), MM(y + Y0))
    for net, x, y in new_vias:
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetPosition(P(x, y))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetDrill(MM(VIA_DRILL))
        v.SetWidth(pcbnew.F_Cu, MM(2 * VIA_R))
        v.SetNet(nets[net])
        board.Add(v)
    for net, xa, ya, xb, yb, lay in [g + (pcbnew.F_Cu,) for g in new_tracks] + [g + (pcbnew.In3_Cu,) for g in new_in3]:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(xa, ya))
        t.SetEnd(P(xb, yb))
        t.SetWidth(MM(WIDTH))
        t.SetLayer(lay)
        t.SetNet(nets[net])
        board.Add(t)
    keep = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep)
    print('%d joined' % len(new_vias) + ('; not joined: ' + ', '.join(left) if left else ''))


if __name__ == '__main__':
    main()

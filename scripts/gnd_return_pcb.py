"""Ground return for the power parts: several ground vias right at each large ground pad.

The router gives every ground pad one via.  That is enough for a signal part, not for the ground
side of an input capacitor, a catch diode or an output capacitor, where the return current of a
switching loop passes.  Every surface-mount ground pad of at least BIG mm2 gets vias beside it until
it has WANT[size] within REACH of its edge, each joined to the pad by a short 0.5 mm track.

Run after route_pcb.py / smooth_pcb.py and before plane_pcb.py, with KiCad's bundled python:
python gnd_return_pcb.py     then refill.py and the rule check.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design
from smooth_pcb import Index

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
T, MM = pcbnew.ToMM, pcbnew.FromMM
COPPER = (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.B_Cu)
BIG, HUGE = 1.2, 2.5        # mm2 of pad
WANT = {BIG: 2, HUGE: 3}
REACH = 1.0
R, DRILL = 0.3, 0.3
NO_VIA_UNDER = ('U21', 'U22', 'U20', 'U30', 'U10')


def main():
    board = pcbnew.LoadBoard(BOARD)
    tracks = list(board.GetTracks())
    fps = list(board.GetFootprints())
    gnd = board.GetNetsByName()['GND']
    bb = board.GetBoardEdgesBoundingBox()
    e = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
    idx = {l: Index() for l in COPPER}
    vias, pads, nogo, targets = [], [], [], []
    for t in tracks:
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            vias.append((t.GetNetname(), T(p.x), T(p.y)))
            for l in COPPER:
                idx[l].add('circ', t.GetNetname(), (T(p.x), T(p.y)), T(t.GetWidth(pcbnew.F_Cu)) / 2)
        elif t.GetLayer() in idx:
            a, b = t.GetStart(), t.GetEnd()
            idx[t.GetLayer()].add('seg', t.GetNetname(), (T(a.x), T(a.y), T(b.x), T(b.y)), T(t.GetWidth()) / 2)
    for fp in fps:
        for p in fp.Pads():
            b = p.GetBoundingBox()
            box = (T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom()))
            smd = p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
            pads.append(box)
            for l in ([l for l in COPPER if p.IsOnLayer(l)] if smd else COPPER):
                idx[l].add('box', p.GetNetname(), box)
            area = (box[2] - box[0]) * (box[3] - box[1])
            if smd and p.GetNetname() == 'GND' and p.IsOnLayer(pcbnew.F_Cu) and area >= BIG and fp.GetReference()[0] in 'CDLQ':
                targets.append((area, fp.GetReference(), box))
        for z in fp.Zones():
            if z.GetIsRuleArea():
                b = z.GetBoundingBox()
                nogo.append((T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom())))
        if fp.GetReference() in NO_VIA_UNDER:
            b = fp.GetBoundingBox(False)
            nogo.append((T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom())))

    def gap(x, y, b):
        return math.hypot(max(b[0] - x, x - b[2], 0), max(b[1] - y, y - b[3], 0))

    new, stubs, short = [], [], []
    for area, ref, b in sorted(targets, reverse=True):
        want = WANT[HUGE] if area >= HUGE else WANT[BIG]
        have = sum(1 for n, x, y in vias if n == 'GND' and gap(x, y, b) <= REACH + R) + sum(1 for x, y in new if gap(x, y, b) <= REACH + R)
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        cands = []
        for step in range(0, 5):
            d = R + 0.15 + 0.15 * step
            for k in range(-8, 9):
                for x, y in ((b[0] - d, cy + k * (b[3] - b[1]) / 16), (b[2] + d, cy + k * (b[3] - b[1]) / 16),
                             (cx + k * (b[2] - b[0]) / 16, b[1] - d), (cx + k * (b[2] - b[0]) / 16, b[3] + d)):
                    cands.append((d + abs(k) * 0.01, x, y))
        for _, x, y in sorted(cands):
            if have >= want:
                break
            if not (e[0] + 0.8 < x < e[2] - 0.8 and e[1] + 0.8 < y < e[3] - 0.8):
                continue
            if any(q[0] - R - 0.12 < x < q[2] + R + 0.12 and q[1] - R - 0.12 < y < q[3] + R + 0.12 for q in pads):
                continue
            if any(q[0] - R <= x <= q[2] + R and q[1] - R <= y <= q[3] + R for q in nogo):
                continue
            if any(math.hypot(x - vx, y - vy) < 0.85 for _, vx, vy in vias) or any(math.hypot(x - vx, y - vy) < 0.85 for vx, vy in new):
                continue
            px, py = min(max(x, b[0] + 0.25), b[2] - 0.25), min(max(y, b[1] + 0.25), b[3] - 0.25)
            if all(idx[l].clear('GND', (x, y, x, y), R + 0.05) for l in COPPER) and idx[pcbnew.F_Cu].clear('GND', (px, py, x, y), 0.25):
                new.append((x, y))
                stubs.append((px, py, x, y))
                for l in COPPER:
                    idx[l].add('circ', 'GND', (x, y), R)
                have += 1
        if have < want:
            short.append('%s (%d of %d)' % (ref, have, want))
    for x, y in new:
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetDrill(MM(DRILL))
        v.SetWidth(pcbnew.F_Cu, MM(2 * R))
        v.SetNet(gnd)
        board.Add(v)
    for g in stubs:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(MM(g[0]), MM(g[1])))
        t.SetEnd(pcbnew.VECTOR2I(MM(g[2]), MM(g[3])))
        t.SetWidth(MM(0.5))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(gnd)
        board.Add(t)
    keep = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep)
    print('%d large ground pads, %d ground vias added' % (len(targets), len(new)))
    if short:
        print('fewer than wanted at:', ', '.join(short))


if __name__ == '__main__':
    main()

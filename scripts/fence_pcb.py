"""Ground vias along both sides of the antenna lines (a via fence).  Safe to run again.

Every PITCH mm along each top-layer antenna track, OFFSET mm to each side, wherever a via fits:
clear of all other copper on every layer, of every pad, of keep-out areas and of other vias.

Run with KiCad's bundled python:  python fence_pcb.py     then refill.py and the rule check.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design
import board_rules
from smooth_pcb import Index

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
T, MM = pcbnew.ToMM, pcbnew.FromMM
COPPER = (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.B_Cu)
NETS = board_rules.CLASSES['RF50'][4]
PITCH, OFFSET, R, DRILL = 1.5, 0.9, 0.3, 0.3


def main():
    board = pcbnew.LoadBoard(BOARD)
    tracks = list(board.GetTracks())
    fps = list(board.GetFootprints())
    gnd = board.GetNetsByName()['GND']
    bb = board.GetBoardEdgesBoundingBox()
    e = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
    idx = {l: Index() for l in COPPER}
    vias, pads, nogo, lines = [], [], [], []
    for t in tracks:
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            vias.append((T(p.x), T(p.y)))
            for l in COPPER:
                idx[l].add('circ', t.GetNetname(), (T(p.x), T(p.y)), T(t.GetWidth(pcbnew.F_Cu)) / 2)
        elif t.GetLayer() in idx:
            a, b = t.GetStart(), t.GetEnd()
            g = (T(a.x), T(a.y), T(b.x), T(b.y))
            idx[t.GetLayer()].add('seg', t.GetNetname(), g, T(t.GetWidth()) / 2)
            if t.GetNetname() in NETS and t.GetLayer() == pcbnew.F_Cu:
                lines.append(g)
    for fp in fps:
        for p in fp.Pads():
            b = p.GetBoundingBox()
            box = (T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom()))
            pads.append(box)
            for l in (COPPER if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD else [l for l in COPPER if p.IsOnLayer(l)]):
                idx[l].add('box', p.GetNetname(), box)
        for z in fp.Zones():
            if z.GetIsRuleArea():
                b = z.GetBoundingBox()
                nogo.append((T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom())))
    new = []
    for g in lines:
        L = math.hypot(g[2] - g[0], g[3] - g[1])
        if L < 0.8:
            continue
        ux, uy = (g[2] - g[0]) / L, (g[3] - g[1]) / L
        n = max(1, int(L / PITCH))
        for k in range(n + 1):
            d = L * k / n
            for side in (1, -1):
                x, y = g[0] + ux * d - uy * OFFSET * side, g[1] + uy * d + ux * OFFSET * side
                if not (e[0] + 0.8 < x < e[2] - 0.8 and e[1] + 0.8 < y < e[3] - 0.8):
                    continue
                if any(b[0] - R - 0.15 < x < b[2] + R + 0.15 and b[1] - R - 0.15 < y < b[3] + R + 0.15 for b in pads + nogo):
                    continue
                if any(math.hypot(x - vx, y - vy) < 0.8 for vx, vy in vias + new):
                    continue
                if all(idx[l].clear('GND', (x, y, x, y), R + 0.05) for l in COPPER):
                    new.append((x, y))
    for x, y in new:
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetDrill(MM(DRILL))
        v.SetWidth(pcbnew.F_Cu, MM(2 * R))
        v.SetNet(gnd)
        board.Add(v)
    keep = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep)
    print('%d fence vias added along %.1f mm of antenna track' % (len(new), sum(math.hypot(g[2] - g[0], g[3] - g[1]) for g in lines)))


if __name__ == '__main__':
    main()

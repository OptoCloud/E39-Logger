"""Isolation gap around the unfiltered corner of the board, with ground vias on the far side.

Owner's rule, 2026-12-12: the power header and everything on the car's 12 V before the limiters
(place_pcb.DIRTY) is separated from the rest of the board by a gap, and the ground is stitched
along the other side of the gap.

  1. a rule area GAP_W wide along the two inner sides of DIRTY, in which no pour is filled on the
     top layer, layer 3 and the bottom layer.  Tracks may cross it.  Layers 2 and 5 (the ground
     planes) and layer 4 (the supply pours) are left whole: the nets that cross the gap need their
     return path under them (docs/layout-rules.md, one unbroken ground plane).
  2. ground vias every PITCH mm, OFFSET mm beyond the gap on the clean side, wherever a via fits:
     clear of all other copper on every layer, of every pad, of keep-out areas and of other vias.

Safe to run again (the rule area is replaced, vias are only added where none is near).
Run after route_pcb.py and the supply steps, with KiCad's bundled python:
    python gap_pcb.py     then refill.py and the rule check.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design
import place_pcb as pp
from smooth_pcb import Index

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
T, MM = pcbnew.ToMM, pcbnew.FromMM
COPPER = (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.B_Cu)
GAP_LAYERS = (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
NAME = 'isolation gap'
PITCH, OFFSET, R, DRILL = 2.0, 0.7, 0.3, 0.3


def main():
    x0, y0, x1, y1 = pp.DIRTY
    g = pp.GAP_W
    X, Y = pp.X0, pp.Y0
    # first pass, own process: take the old rule area out (after Remove() pcbnew hands back untyped objects)
    board = pcbnew.LoadBoard(BOARD)
    old = [z for z in board.Zones() if str(z.GetZoneName()) == NAME]
    for z in old:
        board.Remove(z)
    z = pcbnew.ZONE(board)
    z.SetZoneName(NAME)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowTracks(False)
    z.SetDoNotAllowVias(False)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for l in GAP_LAYERS:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    o = z.Outline()
    o.NewOutline()
    for x, y in ((x0 - 1, y0 - g), (x1 + g, y0 - g), (x1 + g, y1 + 1), (x1, y1 + 1), (x1, y0), (x0 - 1, y0)):
        o.Append(MM(X + x), MM(Y + y))
    board.Add(z)
    keep = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep)

    board = pcbnew.LoadBoard(BOARD)
    gnd = board.GetNetsByName()['GND']
    bb = board.GetBoardEdgesBoundingBox()
    e = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))
    idx = {l: Index() for l in COPPER}
    vias, pads, nogo = [], [], []
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            vias.append((T(p.x), T(p.y)))
            for l in COPPER:
                idx[l].add('circ', t.GetNetname(), (T(p.x), T(p.y)), T(t.GetWidth(pcbnew.F_Cu)) / 2)
        elif t.GetLayer() in idx:
            a, b = t.GetStart(), t.GetEnd()
            idx[t.GetLayer()].add('seg', t.GetNetname(), (T(a.x), T(a.y), T(b.x), T(b.y)), T(t.GetWidth()) / 2)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            b = p.GetBoundingBox()
            box = (T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom()))
            pads.append(box)
            for l in (COPPER if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD else [l for l in COPPER if p.IsOnLayer(l)]):
                idx[l].add('box', p.GetNetname(), box)
        for zz in fp.Zones():
            if zz.GetIsRuleArea():
                b = zz.GetBoundingBox()
                nogo.append((T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom())))
    # the clean side of the gap: a row above it and a row to the right of it
    ry, rx = Y + y0 - g - OFFSET, X + x1 + g + OFFSET
    spots = [(X + x0 + 1.5 + PITCH * k, ry) for k in range(int((x1 + g + OFFSET - x0 - 1.5) / PITCH) + 1)]
    spots += [(rx, ry + PITCH * k) for k in range(int((y1 - 1.0 - (y0 - g - OFFSET)) / PITCH) + 1)]
    new, have = [], 0
    for x, y in spots:
        if not (e[0] + 0.8 < x < e[2] - 0.8 and e[1] + 0.8 < y < e[3] - 0.8):
            continue
        if any(math.hypot(x - vx, y - vy) < 0.8 for vx, vy in vias + new):
            have += 1
            continue
        if any(b[0] - R - 0.15 < x < b[2] + R + 0.15 and b[1] - R - 0.15 < y < b[3] + R + 0.15 for b in pads + nogo):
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
    print('isolation gap %.1f mm wide along %.0f mm; %d ground vias added on the clean side, %d spots already had one, %d of %d spots blocked'
          % (g, (x1 + g - x0) + (y1 - y0 + g), len(new), have, len(spots) - len(new) - have, len(spots)))


if __name__ == '__main__':
    main()

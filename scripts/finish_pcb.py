"""Finishing steps on the routed board, after route_pcb.py.  Safe to run again.

  1. removes track ends that lead nowhere (escape tracks the router drew and then did not use)
  2. cuts layer 2 away under the centre pad of each edge SMA jack, so the wide pad is not a
     capacitive lump on the 50 ohm line (docs/layout-rules.md section 6)
  3. adds ground vias on a 5 mm grid wherever a via fits inside ground copper on all six layers
  4. fills the pours

Run with KiCad's bundled python:  python finish_pcb.py
"""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
CU = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu)
# stitching pitch: 5 mm right after routing; run again at the end with STITCH=3 for the 3 mm the research report
# asks at 2.7 GHz (it only adds vias where ground copper is free on all six layers)
GRID, VIA_D, VIA_DRILL = float(os.environ.get('STITCH', 5.0)), 0.6, 0.3
SMA = ('J3', 'J4', 'J6')


def key(pt):
    return (round(pt.x, -3), round(pt.y, -3))      # 1 um


def dangling(board, tracks, fps):
    """Works on plain numbers copied out of the board first: this build of pcbnew starts handing back
    untyped objects part-way through a script (after Remove(), HitTest() and others)."""
    info = []       # (track, is via, net, layer, (x, y) start, (x, y) end)
    for t in tracks:
        if t.Type() == pcbnew.PCB_VIA_T:
            q = t.GetPosition()
            info.append((t, True, t.GetNetname(), None, (q.x, q.y), (q.x, q.y)))
        else:
            a, b = t.GetStart(), t.GetEnd()
            info.append((t, False, t.GetNetname(), t.GetLayer(), (a.x, a.y), (b.x, b.y)))
    pads = {}       # net -> [(layers, box)]
    for fp in fps:
        for p in fp.Pads():
            b = p.GetBoundingBox()
            ls = [l for l in CU if p.IsOnLayer(l)]
            pads.setdefault(p.GetNetname(), []).append((ls, (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())))
    k = lambda q: (round(q[0], -3), round(q[1], -3))
    gone = []
    while True:
        ends = {}
        for t, via, net, layer, a, b in info:
            for q in ((a, a) if via else (a, b)):
                ends[k(q)] = ends.get(k(q), 0) + 1
        drop = []
        for item in info:
            t, via, net, layer, a, b = item
            if via:
                continue
            for q in (a, b):
                if ends[k(q)] > 1:
                    continue
                if any(layer in ls and x0 <= q[0] <= x1 and y0 <= q[1] <= y1 for ls, (x0, y0, x1, y1) in pads.get(net, [])):
                    continue
                drop.append(item)
                break
        if not drop:
            break
        for item in drop:
            info.remove(item)
            gone.append(item[0])
    for t in gone:
        tracks.remove(t)
        board.Remove(t)
    return len(gone)


def sma_voids(board, have, fps):
    n = 0
    for ref in SMA:
        name = 'no layer 2 under %s centre pad' % ref
        fp = next((f for f in fps if f.GetReference() == ref), None)
        if fp is None or name in have:
            continue
        pad = next(p for p in fp.Pads() if p.GetNumber() == '1')
        b = pad.GetBoundingBox()
        m = pcbnew.FromMM(0.6)
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowVias(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.In1_Cu)
        z.SetLayerSet(ls)
        o = z.Outline()
        o.NewOutline()
        for x, y in ((b.GetLeft() - m, b.GetTop() - m), (b.GetRight() + m, b.GetTop() - m), (b.GetRight() + m, b.GetBottom() + m), (b.GetLeft() - m, b.GetBottom() + m)):
            o.Append(x, y)
        z.SetZoneName(name)
        board.Add(z)
        n += 1
    return n


def stitch(board, gnd, polys, edge, boxes, holes):
    left, top, right, bottom = edge
    r = pcbnew.FromMM(VIA_D / 2 + 0.1)
    ring = [(0, 0)] + [(int(r * math.cos(a * math.pi / 6)), int(r * math.sin(a * math.pi / 6))) for a in range(12)]
    added = 0
    nx, ny = int(pcbnew.ToMM(right - left) / GRID), int(pcbnew.ToMM(bottom - top) / GRID)
    for i in range(nx + 1):
        for j in range(ny + 1):
            done = False
            # the grid point, or the nearest of a few spots around it
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                x = left + pcbnew.FromMM(GRID / 2 + i * GRID + dx * 0.8)
                y = top + pcbnew.FromMM(GRID / 2 + j * GRID + dy * 0.8)
                if x > right - pcbnew.FromMM(1) or y > bottom - pcbnew.FromMM(1):
                    continue
                if any(a <= x <= c and b <= y <= d for a, b, c, d in boxes):
                    continue
                if any(math.hypot(x - hx, y - hy) < pcbnew.FromMM(1.2) for hx, hy in holes):
                    continue
                if all(any(ps.Contains(pcbnew.VECTOR2I(x + ox, y + oy)) for ps in polys[l]) for l in CU for ox, oy in ring):
                    v = pcbnew.PCB_VIA(board)
                    v.SetViaType(pcbnew.VIATYPE_THROUGH)
                    v.SetPosition(pcbnew.VECTOR2I(x, y))
                    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                    v.SetDrill(pcbnew.FromMM(VIA_DRILL))
                    v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(VIA_D))
                    v.SetNet(gnd)
                    board.Add(v)
                    holes.append((x, y))
                    added += 1
                    done = True
                    break
            if done:
                continue
    return added


def save(board):
    keep = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep)


def main():
    """Two passes, each in its own process and each fetching what it needs from the board before changing
    anything: this build of pcbnew hands back untyped objects once a script has removed items or filled zones."""
    board = pcbnew.LoadBoard(BOARD)
    gnd = board.GetNetsByName()['GND']
    tracks = list(board.GetTracks())
    fps = list(board.GetFootprints())
    zl = list(board.Zones())
    bb = board.GetBoardEdgesBoundingBox()
    edge = (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())
    if '--stitch' not in sys.argv:
        print('layer 2 cut-outs under SMA pads added:', sma_voids(board, {z.GetZoneName() for z in zl}, fps))
        print('track ends leading nowhere removed:', dangling(board, tracks, fps))
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        save(board)
        subprocess.check_call([sys.executable, os.path.abspath(__file__), '--stitch'])
        return
    zones = [z for z in zl if not z.GetIsRuleArea() and z.GetNetname() == 'GND']
    polys = {l: [z.GetFilledPolysList(l) for z in zones if z.IsOnLayer(l)] for l in CU}
    holes = [(t.GetPosition().x, t.GetPosition().y) for t in tracks if t.Type() == pcbnew.PCB_VIA_T]
    boxes = []
    for fp in fps:
        for p in fp.Pads():
            b = p.GetBoundingBox()
            g = pcbnew.FromMM(0.6)
            boxes.append((b.GetLeft() - g, b.GetTop() - g, b.GetRight() + g, b.GetBottom() + g))
    print('stitching vias added:', stitch(board, gnd, polys, edge, boxes, holes))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    save(board)
    print('saved', os.path.basename(BOARD))


if __name__ == '__main__':
    main()

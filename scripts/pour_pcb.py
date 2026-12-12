"""Supply pours on layer 4 (In3.Cu), after route_pcb.py and finish_pcb.py.  Safe to run again.

Owner's rule: supplies are pours on an inner layer, the outer layers carry ground pour only.

  1. every supply net gets a pour on layer 4 that follows its routed tracks and covers its pads,
     widened by MARGIN on each side.  Where pours of two nets meet, the higher priority wins:
     vehicle side first, then the heavy rails, the small local rails, and the two 3.3 V rails last.
  2. the heavy nets, routed on the top layer, get vias down into their pour every STEP mm
  3. ground stitching vias that would sit in the middle of a heavy pour are removed
  4. the pours are filled (ground on layer 4 keeps whatever is left)

The routed tracks stay: they guarantee the connection where a pour is cut by another net.

Run with KiCad's bundled python:  python pour_pcb.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
LAYER = pcbnew.In3_Cu
MM = pcbnew.FromMM

# net: (priority, margin mm, zone clearance mm, add vias from the top tracks)
VEH = dict(prio=40, margin=1.5, clr=0.5, vias=True)
HEAVY = dict(prio=30, margin=2.0, clr=0.25, vias=True)
LOCAL = dict(prio=20, margin=1.5, clr=0.2, vias=False)
RAIL = dict(prio=10, margin=2.5, clr=0.2, vias=False)
POURS = {
    'VBAT_IN': VEH, 'VBAT_P': VEH, 'VIGN_IN': VEH, 'VIGN_P': VEH,
    'V_LIM': HEAVY, 'V_LTE': HEAVY, '+3V3_BUCK': HEAVY, 'VBUS': HEAVY,
    'V_DBUS': LOCAL, '+5V_CAN': LOCAL, 'SIM_VDD': LOCAL, '+3V3_AON': LOCAL,
    '+3V3_PER': dict(RAIL, prio=11), '+3V3': RAIL,
}
STEP = 2.5                  # mm between the added supply vias along a top track
VIA_D, VIA_DRILL = 0.6, 0.3
NO_VIA_UNDER = ('U21', 'U22', 'U20', 'U30', 'U10')
PREFIX = 'supply pour '


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    d2 = dx * dx + dy * dy
    t = 0 if d2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / d2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def box_dist(px, py, box):
    x0, y0, x1, y1 = box
    return math.hypot(max(x0 - px, 0, px - x1), max(y0 - py, 0, py - y1))


def main():
    board = pcbnew.LoadBoard(BOARD)
    nets = board.GetNetsByName()
    tracks = list(board.GetTracks())
    fps = list(board.GetFootprints())
    zl = list(board.Zones())
    bb = board.GetBoardEdgesBoundingBox()
    edge = (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())
    old = [z for z in zl if z.GetZoneName().startswith(PREFIX)]
    netobj = {n: nets[n] for n in POURS if nets.has_key(n)}

    # ---- everything is copied out of the board before it is changed (see finish_pcb.py)
    segs, vias = [], []     # (net, layer, ax, ay, bx, by, half width) / (object, net, x, y, radius)
    for t in tracks:
        if t.Type() == pcbnew.PCB_VIA_T:
            q = t.GetPosition()
            vias.append((t, t.GetNetname(), q.x, q.y, t.GetWidth(pcbnew.F_Cu) / 2))
        else:
            a, b = t.GetStart(), t.GetEnd()
            segs.append((t.GetNetname(), t.GetLayer(), a.x, a.y, b.x, b.y, t.GetWidth() / 2))
    pads, keep = [], []     # (net, box) / boxes where no via may go
    for fp in fps:
        for p in fp.Pads():
            b = p.GetBoundingBox()
            pads.append((p.GetNetname(), (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())))
        for z in fp.Zones():
            b = z.GetBoundingBox()
            keep.append((b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom()))
        if fp.GetReference() in NO_VIA_UNDER:
            b = fp.GetBoundingBox(False)
            keep.append((b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom()))

    # ---- pour outlines: the net's tracks, vias and pads, widened
    err = MM(0.02)
    outlines = {}           # net -> [[(x, y)]]
    shapes = {}             # net -> SHAPE_POLY_SET
    for net, o in POURS.items():
        if net not in netobj:
            print('  no such net:', net)
            continue
        ps = pcbnew.SHAPE_POLY_SET()
        m = MM(o['margin'])
        for t in tracks:
            if t.GetNetname() == net:
                t.TransformShapeToPolygon(ps, t.GetLayer() if t.Type() != pcbnew.PCB_VIA_T else pcbnew.F_Cu, m, err, pcbnew.ERROR_OUTSIDE)
        for fp in fps:
            for p in fp.Pads():
                if p.GetNetname() == net:
                    lay = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
                    p.TransformShapeToPolygon(ps, lay, m, err, pcbnew.ERROR_OUTSIDE)
        ps.Simplify()
        shapes[net] = ps
        outlines[net] = []
        for i in range(ps.OutlineCount()):
            c = ps.Outline(i)
            pts = [(c.CPoint(j).x, c.CPoint(j).y) for j in range(c.PointCount())]
            pts = [(min(max(x, edge[0] + MM(0.4)), edge[2] - MM(0.4)), min(max(y, edge[1] + MM(0.4)), edge[3] - MM(0.4))) for x, y in pts]
            outlines[net].append(pts)

    # ---- ground stitching vias in the middle of a heavy pour: out
    ends = set()
    for n, l, ax, ay, bx, by, w in segs:
        if n == 'GND':
            ends.add((round(ax, -3), round(ay, -3)))
            ends.add((round(bx, -3), round(by, -3)))
    gndpads = [b for n, b in pads if n == 'GND']
    drop = []
    for v, n, x, y, r in vias:
        if n != 'GND' or (round(x, -3), round(y, -3)) in ends:
            continue
        if any(box_dist(x, y, b) < MM(1.0) for b in gndpads):
            continue
        if any(POURS[net]['vias'] and shapes[net].Contains(pcbnew.VECTOR2I(x, y)) for net in shapes):
            drop.append(v)
    vias = [v for v in vias if v[0] not in drop]

    # ---- supply vias along the top tracks of the heavy nets
    new = []                # (net, x, y)
    R = MM(VIA_D / 2)

    def fits(net, x, y):
        if not (edge[0] + MM(1) < x < edge[2] - MM(1) and edge[1] + MM(1) < y < edge[3] - MM(1)):
            return False
        if any(a <= x <= c and b <= y <= d for a, b, c, d in keep):
            return False
        gap = MM(0.55 if POURS[net] is VEH else 0.35)
        for n, b in pads:
            if box_dist(x, y, b) < R + (MM(0.2) if n == net else gap):
                return False
        for v, n, vx, vy, r in vias:
            if math.hypot(x - vx, y - vy) < (MM(1.2) if n == net else R + r + gap):
                return False
        for n, vx, vy in new:
            if math.hypot(x - vx, y - vy) < (MM(1.2) if n == net else 2 * R + gap):
                return False
        for n, l, ax, ay, bx, by, w in segs:
            if n != net and seg_dist(x, y, ax, ay, bx, by) < R + w + gap:
                return False
        return True

    for net, o in POURS.items():
        if not o['vias'] or net not in netobj:
            continue
        run = STEP / 2
        for n, l, ax, ay, bx, by, w in segs:
            if n != net or l != pcbnew.F_Cu or w < MM(0.4):
                continue
            length = pcbnew.ToMM(math.hypot(bx - ax, by - ay))
            pos = STEP - run
            while pos <= length:
                f = pos / length if length else 0
                x, y = int(ax + f * (bx - ax)), int(ay + f * (by - ay))
                if fits(net, x, y):
                    new.append((net, x, y))
                    pos += STEP
                    run = 0
                else:
                    pos += 0.25
            run = min(run + length, STEP)

    # ---- now change the board
    for z in old:
        board.Remove(z)
    for v in drop:
        board.Remove(v)
    for net, x, y in new:
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetPosition(pcbnew.VECTOR2I(x, y))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetDrill(MM(VIA_DRILL))
        v.SetWidth(pcbnew.F_Cu, MM(VIA_D))
        v.SetNet(netobj[net])
        board.Add(v)
    nz = 0
    for net, polys in outlines.items():
        o = POURS[net]
        for pts in polys:
            z = pcbnew.ZONE(board)
            ls = pcbnew.LSET()
            ls.AddLayer(LAYER)
            z.SetLayerSet(ls)
            z.SetNet(netobj[net])
            z.SetZoneName(PREFIX + net)
            z.SetAssignedPriority(o['prio'])
            z.SetLocalClearance(MM(o['clr']))
            z.SetMinThickness(MM(0.2))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
            z.SetThermalReliefGap(MM(0.25))
            z.SetThermalReliefSpokeWidth(MM(0.5))
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
            ol = z.Outline()
            ol.NewOutline()
            for x, y in pts:
                ol.Append(x, y)
            board.Add(z)
            nz += 1
    print('supply pours on layer 4: %d outlines for %d nets' % (nz, len(outlines)))
    print('supply vias added:', len(new), dict((n, sum(1 for a in new if a[0] == n)) for n in sorted({a[0] for a in new})))
    print('ground stitching vias removed from heavy pours:', len(drop))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    keep_pro = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep_pro)
    print('saved', os.path.basename(BOARD))


if __name__ == '__main__':
    main()

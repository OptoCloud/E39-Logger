"""Planned supply layer: on layer 4 (In3.Cu) every supply net becomes one joined piece.

Owner's rule: supplies are pours on an inner layer, the outer layers carry ground pour only.

  1. for every net in pour_pcb.POURS, all its vias and through-hole pins are joined on layer 4 by
     tracks (vehicle side and heavy rails 1.0 mm, the others 0.5 mm; narrower where that does not
     fit), routed around everything else on that layer.  What cannot be joined is listed.
  2. the old supply pours are removed and new ones drawn around the layer 4 copper of each net,
     widened by the margin in pour_pcb.POURS.  Where two pours meet, the higher priority wins;
     the tracks keep each net in one piece regardless.

Safe to run again.  Run refill.py and the rule check afterwards.  This replaces pour_pcb.py, which
must not be run any more (it shaped the pours from top-layer tracks).

Run with KiCad's bundled python:  python plane_pcb.py [--dry]
"""
import heapq
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import pcbnew
import design
from pour_pcb import POURS, VEH, HEAVY, PREFIX
from smooth_pcb import clearance, pt_seg

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
T, MM = pcbnew.ToMM, pcbnew.FromMM
LAYER = pcbnew.In3_Cu
RES = 0.2                   # mm, routing grid
SLACK = 0.16                # mm beyond the rule clearance (covers the grid)
EDGE = 0.6


def main():
    board = pcbnew.LoadBoard(BOARD)
    tracks = list(board.GetTracks())
    fps = list(board.GetFootprints())
    zones = list(board.Zones())
    nets = board.GetNetsByName()
    netobj = {n: nets[n] for n in POURS if nets.has_key(n)}
    bb = board.GetBoardEdgesBoundingBox()
    X0, Y0, W, H = T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetWidth()), T(bb.GetHeight())
    nx, ny = int(round(W / RES)) + 1, int(round(H / RES)) + 1
    gx = np.arange(nx) * RES
    gy = np.arange(ny) * RES

    # ---- plain copies: what is on layer 4
    vias, pins, segs, keep = [], [], [], []     # (net, x, y, r) / (net, box, cx, cy) / (net, g, hw) / box
    for t in tracks:
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            vias.append((t.GetNetname(), T(p.x) - X0, T(p.y) - Y0, T(t.GetWidth(LAYER)) / 2))
        elif t.GetLayer() == LAYER:
            a, b = t.GetStart(), t.GetEnd()
            segs.append((t.GetNetname(), (T(a.x) - X0, T(a.y) - Y0, T(b.x) - X0, T(b.y) - Y0), T(t.GetWidth()) / 2))
    for fp in fps:
        for p in fp.Pads():
            if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                b = p.GetBoundingBox()
                q = p.GetPosition()
                pins.append((p.GetNetname(), (T(b.GetLeft()) - X0, T(b.GetTop()) - Y0, T(b.GetRight()) - X0, T(b.GetBottom()) - Y0), T(q.x) - X0, T(q.y) - Y0))
        for z in fp.Zones():
            if z.GetIsRuleArea() and z.IsOnLayer(LAYER):
                b = z.GetBoundingBox()
                keep.append((T(b.GetLeft()) - X0, T(b.GetTop()) - Y0, T(b.GetRight()) - X0, T(b.GetBottom()) - Y0))
    old_zones = [z for z in zones if z.GetZoneName().startswith(PREFIX)]

    def window(x0, y0, x1, y1):
        return max(0, int(math.floor(x0 / RES))), max(0, int(math.floor(y0 / RES))), min(nx - 1, int(math.ceil(x1 / RES))), min(ny - 1, int(math.ceil(y1 / RES)))

    def blocked_for(net, hw):
        m = np.zeros((ny, nx), bool)
        e = EDGE + hw
        m[:, gx < e] = True
        m[:, gx > W - e] = True
        m[gy < e, :] = True
        m[gy > H - e, :] = True
        c0 = clearance(net)

        def infl(onet):
            return hw + max(c0, clearance(onet)) + SLACK
        for onet, x, y, r in vias:
            if onet != net:
                d = r + infl(onet)
                a, b, c, e2 = window(x - d, y - d, x + d, y + d)
                m[b:e2 + 1, a:c + 1] |= (gx[None, a:c + 1] - x) ** 2 + (gy[b:e2 + 1, None] - y) ** 2 < d * d
        for onet, box, _, _ in pins:
            if onet != net:
                d = infl(onet)
                a, b, c, e2 = window(box[0] - d, box[1] - d, box[2] + d, box[3] + d)
                m[b:e2 + 1, a:c + 1] = True
        for box in keep:
            a, b, c, e2 = window(box[0] - hw, box[1] - hw, box[2] + hw, box[3] + hw)
            m[b:e2 + 1, a:c + 1] = True
        for onet, g, ohw in segs:
            if onet != net:
                d = ohw + infl(onet)
                a, b, c, e2 = window(min(g[0], g[2]) - d, min(g[1], g[3]) - d, max(g[0], g[2]) + d, max(g[1], g[3]) + d)
                px, py = gx[None, a:c + 1], gy[b:e2 + 1, None]
                dx, dy = g[2] - g[0], g[3] - g[1]
                L2 = dx * dx + dy * dy
                t = np.clip(((px - g[0]) * dx + (py - g[1]) * dy) / L2, 0, 1) if L2 else 0
                m[b:e2 + 1, a:c + 1] |= (px - g[0] - t * dx) ** 2 + (py - g[1] - t * dy) ** 2 < d * d
        return m

    def cell(x, y):
        return min(nx - 1, max(0, int(round(x / RES)))), min(ny - 1, max(0, int(round(y / RES))))

    new = []                # (net, g, hw)
    total = dict(joined=0, failed=0)
    # vehicle side first, then the two 3.3 V rails (they reach everywhere), then the rest
    order = sorted(POURS, key=lambda n: (0 if POURS[n] is VEH else 1 if n.startswith('+3V3') and n != '+3V3_BUCK' and n != '+3V3_AON' else 2, -POURS[n]['prio']))
    if '--rails-first' not in sys.argv:      # by priority joins more (tried both, 2026-12-08)
        order = sorted(POURS, key=lambda n: -POURS[n]['prio'])
    for net in order:
        o = POURS[net]
        if net not in netobj:
            continue
        heavy = o is VEH or o is HEAVY
        # the net's things on layer 4, and which of them are already joined there
        items = [('via', x, y, r) for n, x, y, r in vias if n == net] + [('pin', cx, cy, box) for n, box, cx, cy in pins if n == net]
        items += [('seg', g, hw) for n, g, hw in segs if n == net]
        par = list(range(len(items)))

        def find(a):
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a

        def touches(s, it):
            g = s[1]
            for k in (0, 2):
                x, y = g[k], g[k + 1]
                if it[0] == 'via' and math.hypot(x - it[1], y - it[2]) < it[3]:
                    return True
                if it[0] == 'pin' and it[3][0] <= x <= it[3][2] and it[3][1] <= y <= it[3][3]:
                    return True
                if it[0] == 'seg' and pt_seg(x, y, *it[1]) <= it[2]:
                    return True
            return False
        for i, a in enumerate(items):
            if a[0] != 'seg':
                continue
            for j, b in enumerate(items):
                if i != j and (touches(a, b) or (b[0] == 'seg' and touches(b, a))):
                    par[find(i)] = find(j)
        seeds = {}          # cell -> (component, exact point)
        for i, it in enumerate(items):
            if it[0] == 'seg':
                g = it[1]
                n = max(1, int(math.hypot(g[2] - g[0], g[3] - g[1]) / (RES / 2)))
                for k in range(n + 1):
                    x, y = g[0] + (g[2] - g[0]) * k / n, g[1] + (g[3] - g[1]) * k / n
                    seeds.setdefault(cell(x, y), (i, (x, y)))
            else:
                seeds[cell(it[1], it[2])] = (i, (it[1], it[2]))
        comps = {find(i) for i in range(len(items))}
        if len(comps) < 2:
            print('%-10s already one piece on layer 4 (%d vias and pins)' % (net, sum(1 for it in items if it[0] != 'seg')))
            continue
        size = {c: sum(1 for i in range(len(items)) if find(i) == c) for c in comps}
        root = max(comps, key=lambda c: size[c])
        start, joined, failed = len(comps), 0, set()
        for hw in ((0.5, 0.25, 0.15) if heavy else (0.25, 0.15)):
            failed, walled = set(), set()
            root = max({find(i) for i in range(len(items))}, key=lambda c: sum(1 for i in range(len(items)) if find(i) == c))
            blk = blocked_for(net, hw)
            for (cx, cy), (i, pt) in seeds.items():     # a track no wider than the thing it ends on always fits there
                it = items[i] if i < len(items) else None
                own = hw if it is None else it[3] if it[0] == 'via' else it[2] if it[0] == 'seg' else min(it[3][2] - it[3][0], it[3][3] - it[3][1]) / 2
                if hw <= own + 1e-6:
                    blk[cy, cx] = False
            flat = blk.ravel().tolist()
            while True:
                root = find(root)
                todo = {find(i) for i in range(len(items))} - {root} - walled
                if not todo:
                    break
                # from the tree outwards to the nearest cell of any piece not yet joined
                dist, prev, h = {}, {}, []
                target = {}
                for c, (i, pt) in seeds.items():
                    k = c[1] * nx + c[0]
                    if find(i) == root and not flat[k]:
                        h.append((0.0, k, -1))
                    elif find(i) in todo and find(i) != root:
                        target[k] = i
                heapq.heapify(h)
                hit = None
                while h:
                    d, k, p = heapq.heappop(h)
                    if k in dist:
                        continue
                    dist[k], prev[k] = d, p
                    if k in target:
                        hit = k
                        break
                    x, y = k % nx, k // nx
                    for ddx, ddy, w in ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
                        u, v = x + ddx, y + ddy
                        if 0 <= u < nx and 0 <= v < ny:
                            k2 = v * nx + u
                            if k2 not in dist and not flat[k2] and (not ddx or not ddy or not (flat[y * nx + u] and flat[v * nx + x])):
                                heapq.heappush(h, (d + w, k2, k))
                if hit is None:             # this group reaches no further: go on from the largest piece left
                    walled.add(root)
                    root = max(todo, key=lambda c: sum(1 for i in range(len(items)) if find(i) == c))
                    continue
                path, k = [], hit
                while k != -1:
                    path.append((k % nx, k // nx))
                    k = prev[k]
                # the route stays on the grid; a last short piece at each end reaches the exact point
                line = [seeds[path[0]][1], (path[0][0] * RES, path[0][1] * RES)]
                for a, b, c in zip(path, path[1:], path[2:]):
                    if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
                        line.append((b[0] * RES, b[1] * RES))
                line += [(path[-1][0] * RES, path[-1][1] * RES), seeds[path[-1]][1]]
                for a, b in zip(line, line[1:]):
                    if math.hypot(b[0] - a[0], b[1] - a[1]) > 0.002:
                        s = (net, (a[0], a[1], b[0], b[1]), hw)
                        new.append(s)
                        segs.append(s)
                for c in path[1:-1]:
                    seeds.setdefault(c, (target[hit], (c[0] * RES, c[1] * RES)))
                par[find(target[hit])] = root
                joined += 1
            failed = {find(c) for c in walled}
            if not failed:
                break
        total['joined'] += joined
        total['failed'] += len(failed)
        print('%-10s %2d separate pieces on layer 4, %2d joins made, %d left apart' % (net, start, joined, len(failed)))
        for c in failed:
            it = next(items[i] for i in range(len(items)) if find(i) == c)
            print('             not joined: piece at %.1f, %.1f' % ((it[1], it[2]) if it[0] != 'seg' else it[1][:2]))
    print('%d joins made (%d track pieces, %.0f mm), %d pieces left apart' % (total['joined'], len(new), sum(math.hypot(g[2] - g[0], g[3] - g[1]) for _, g, _ in new), total['failed']))
    if '--dry' in sys.argv:
        return

    # ---- new tracks, then pour outlines around the layer 4 copper of each net
    made = []
    for net, g, hw in new:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(MM(g[0] + X0), MM(g[1] + Y0)))
        t.SetEnd(pcbnew.VECTOR2I(MM(g[2] + X0), MM(g[3] + Y0)))
        t.SetWidth(MM(2 * hw))
        t.SetLayer(LAYER)
        t.SetNet(netobj[net])
        made.append(t)
    err = MM(0.02)
    e0, e1, e2, e3 = MM(X0 + 0.4), MM(Y0 + 0.4), MM(X0 + W - 0.4), MM(Y0 + H - 0.4)
    outlines = {}
    for net, o in POURS.items():
        if net not in netobj:
            continue
        ps = pcbnew.SHAPE_POLY_SET()
        m = MM(o['margin'])
        for t in tracks + made:
            if t.GetNetname() == net and (t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() == LAYER):
                t.TransformShapeToPolygon(ps, LAYER if t.Type() != pcbnew.PCB_VIA_T else pcbnew.F_Cu, m, err, pcbnew.ERROR_OUTSIDE)
        for fp in fps:
            for p in fp.Pads():
                if p.GetNetname() == net and p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                    p.TransformShapeToPolygon(ps, pcbnew.F_Cu, m, err, pcbnew.ERROR_OUTSIDE)
        ps.Simplify()
        outlines[net] = []
        for i in range(ps.OutlineCount()):
            c = ps.Outline(i)
            outlines[net].append([(min(max(c.CPoint(j).x, e0), e2), min(max(c.CPoint(j).y, e1), e3)) for j in range(c.PointCount())])
    for t in made:
        board.Add(t)
    for z in old_zones:
        board.Remove(z)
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
    keep_pro = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep_pro)
    print('%d supply pour outlines drawn, saved %s' % (nz, os.path.basename(BOARD)))


if __name__ == '__main__':
    main()

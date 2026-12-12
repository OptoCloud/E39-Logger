"""Straighten the routed tracks: fewer bends, no staircases, no doubled tracks.  Safe to run again.

Works on the top layer, layer 3 and the bottom layer.  Layer 4 is left alone (its tracks shape the
supply pours), and so are the antenna lines and the USB and CAN pairs.

  1. a track that lies wholly inside a wider track of the same net is removed
  2. every run of track between two fixed points (pad, via, branch, change of width) is replaced by
     the shortest run of one or two 45-degree pieces that keeps the clearance to everything else.
     Where the whole run cannot be replaced, the longest part of it that can is.

Fixed points do not move, so nothing is disconnected.  Run refill.py and the rule check afterwards.

Run with KiCad's bundled python:  python smooth_pcb.py [--dry]
"""
import fnmatch
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design
import board_rules

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
T, MM = pcbnew.ToMM, pcbnew.FromMM
LAYERS = (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
SKIP = board_rules.CLASSES['RF50'][4] + ['USB_*', 'CAN?_*', 'CAN[HL]*']
NO_TOP = ('U22', 'U21')     # as in route_pcb.py: nothing new on the top layer under these
MARGIN = 0.03               # mm kept beyond the rule clearance
CELL = 2.0


def clearance(net):
    for name, (clr, _, _, _, pats) in board_rules.CLASSES.items():
        if any(fnmatch.fnmatchcase(net, p) for p in pats):
            return clr
    return board_rules.CLASSES['Default'][0]


def pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    d2 = dx * dx + dy * dy
    t = 0 if d2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / d2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def cross(ox, oy, ax, ay, bx, by):
    return (ax - ox) * (by - oy) - (ay - oy) * (bx - ox)


def seg_seg(a, b):
    ax, ay, bx, by = a
    cx, cy, dx, dy = b
    d1, d2 = cross(cx, cy, dx, dy, ax, ay), cross(cx, cy, dx, dy, bx, by)
    d3, d4 = cross(ax, ay, bx, by, cx, cy), cross(ax, ay, bx, by, dx, dy)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(pt_seg(ax, ay, cx, cy, dx, dy), pt_seg(bx, by, cx, cy, dx, dy), pt_seg(cx, cy, ax, ay, bx, by), pt_seg(dx, dy, ax, ay, bx, by))


def seg_box(s, box):
    x0, y0, x1, y1 = box
    if x0 <= s[0] <= x1 and y0 <= s[1] <= y1 or x0 <= s[2] <= x1 and y0 <= s[3] <= y1:
        return 0.0
    return min(seg_seg(s, e) for e in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)))


class Index:
    """Copper of one layer, in cells.  Items: [alive, kind, net, geometry, half width]."""

    def __init__(self):
        self.cells = {}

    def add(self, kind, net, geo, hw=0.0):
        item = [True, kind, net, geo, hw]
        if kind == 'circ':
            x0, y0, x1, y1 = geo[0] - hw, geo[1] - hw, geo[0] + hw, geo[1] + hw
        else:
            x0, y0, x1, y1 = min(geo[0], geo[2]) - hw, min(geo[1], geo[3]) - hw, max(geo[0], geo[2]) + hw, max(geo[1], geo[3]) + hw
        for i in range(int(x0 // CELL), int(x1 // CELL) + 1):
            for j in range(int(y0 // CELL), int(y1 // CELL) + 1):
                self.cells.setdefault((i, j), []).append(item)
        return item

    def near(self, s, reach):
        x0, y0, x1, y1 = min(s[0], s[2]) - reach, min(s[1], s[3]) - reach, max(s[0], s[2]) + reach, max(s[1], s[3]) + reach
        seen = set()
        for i in range(int(x0 // CELL), int(x1 // CELL) + 1):
            for j in range(int(y0 // CELL), int(y1 // CELL) + 1):
                for it in self.cells.get((i, j), ()):
                    if it[0] and id(it) not in seen:
                        seen.add(id(it))
                        yield it

    def clear(self, net, s, hw):
        need0 = clearance(net)
        for alive, kind, onet, geo, ohw in self.near(s, hw + 1.0):
            if onet == net:
                continue
            if kind == 'seg':
                d = seg_seg(s, geo)
            elif kind == 'circ':
                d = pt_seg(geo[0], geo[1], *s)
            else:
                d = seg_box(s, geo)
            if d - hw - ohw < max(need0, clearance(onet)) + MARGIN:
                return False
        return True


def main():
    board = pcbnew.LoadBoard(BOARD)
    tracks = list(board.GetTracks())
    fps = list(board.GetFootprints())
    netobj = board.GetNetsByName()
    netobj = {str(n): netobj[n] for n in netobj.keys()}

    # ---- plain copies of everything
    segs, vias, pads = [], [], []
    for t in tracks:
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            vias.append((t.GetNetname(), T(p.x), T(p.y), T(t.GetWidth(pcbnew.F_Cu)) / 2))
        else:
            a, b = t.GetStart(), t.GetEnd()
            segs.append(dict(obj=t, net=t.GetNetname(), layer=t.GetLayer(), a=(a.x, a.y), b=(b.x, b.y), w=T(t.GetWidth()), alive=True))
    keep = []
    for fp in fps:
        for p in fp.Pads():
            b = p.GetBoundingBox()
            box = (T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom()))
            pads.append((p.GetNetname(), box, [l for l in LAYERS if p.IsOnLayer(l)] if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD else list(LAYERS)))
        for z in fp.Zones():
            if z.GetIsRuleArea():
                b = z.GetBoundingBox()
                keep.append(((T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom())), [l for l in LAYERS if z.IsOnLayer(l)]))
        if fp.GetReference() in NO_TOP:
            b = fp.GetBoundingBox(False)
            keep.append(((T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom())), [pcbnew.F_Cu]))

    def mm(p):
        return p[0] / 1e6, p[1] / 1e6

    def geo(s):
        return mm(s['a']) + mm(s['b'])

    def length(s):
        g = geo(s)
        return math.hypot(g[2] - g[0], g[3] - g[1])

    # ---- 1. tracks that lie inside a wider track of the same net
    by = {}
    for s in segs:
        by.setdefault((s['net'], s['layer']), []).append(s)
    doubled = 0
    for group in by.values():
        if group[0]['layer'] not in LAYERS:
            continue
        for s in sorted(group, key=lambda s: s['w']):
            g = geo(s)
            for o in group:
                if o is s or not o['alive'] or o['w'] < s['w'] or (o['w'] == s['w'] and length(o) <= length(s)):
                    continue
                slack = (o['w'] - s['w']) / 2 + 0.002
                if pt_seg(g[0], g[1], *geo(o)) <= slack and pt_seg(g[2], g[3], *geo(o)) <= slack:
                    s['alive'] = False
                    doubled += 1
                    break

    idx = {l: Index() for l in LAYERS}
    for net, x, y, r in vias:
        for l in LAYERS:
            idx[l].add('circ', net, (x, y), r)
    for net, box, layers in pads:
        for l in layers:
            idx[l].add('box', net, box)
    for box, layers in keep:
        for l in layers:
            idx[l].add('box', '\0keep', box)
    for s in segs:
        if s['alive'] and s['layer'] in LAYERS:
            s['item'] = idx[s['layer']].add('seg', s['net'], geo(s), s['w'] / 2)

    stats = dict(runs=0, changed=0, before=0, after=0)

    def one_pass():
        live = [s for s in segs if s['alive'] and s['layer'] in LAYERS]
        nodes = {}
        for s in live:
            for end in ('a', 'b'):
                nodes.setdefault((s['net'], s['layer'], s[end]), []).append(s)
        grid = {}
        for s in live:
            g = geo(s)
            for i in range(int(min(g[0], g[2]) // CELL), int(max(g[0], g[2]) // CELL) + 1):
                for j in range(int(min(g[1], g[3]) // CELL), int(max(g[1], g[3]) // CELL) + 1):
                    grid.setdefault((s['net'], s['layer'], i, j), []).append(s)
        fixed, pinned = set(), set()
        for key, inc in nodes.items():
            net, layer, p = key
            x, y = mm(p)
            if len(inc) != 2 or inc[0]['w'] != inc[1]['w'] or inc[0] is inc[1]:
                fixed.add(key)
            if any(n == net and math.hypot(x - vx, y - vy) < r for n, vx, vy, r in vias):
                fixed.add(key)
            if any(n == net and layer in ls and b[0] - 0.05 <= x <= b[2] + 0.05 and b[1] - 0.05 <= y <= b[3] + 0.05 for n, b, ls in pads):
                fixed.add(key)
            if any(layer in ls and b[0] <= x <= b[2] and b[1] <= y <= b[3] for b, ls in keep):
                fixed.add(key)
            if len(inc) == 1:                   # a track end that lands on another track of its net
                for o in grid.get((net, layer, int(x // CELL), int(y // CELL)), ()):
                    if o['a'] != p and o['b'] != p and pt_seg(x, y, *geo(o)) <= o['w'] / 2 + 0.01:
                        pinned.add(id(o))
        for (net, layer, i, j), group in grid.items():      # tracks of one net that cross without a shared point
            for u in range(len(group)):
                for v in range(u + 1, len(group)):
                    a, b = group[u], group[v]
                    if not {a['a'], a['b']} & {b['a'], b['b']} and seg_seg(geo(a), geo(b)) == 0:
                        pinned.add(id(a))
                        pinned.add(id(b))
        for s in live:
            g = geo(s)
            for n, vx, vy, r in vias:
                if n == s['net'] and pt_seg(vx, vy, *g) < r and math.hypot(vx - g[0], vy - g[1]) >= r and math.hypot(vx - g[2], vy - g[3]) >= r:
                    pinned.add(id(s))
            for n, b, ls in pads:
                if n == s['net'] and s['layer'] in ls and seg_box(g, b) == 0 and not any(b[0] <= g[k] <= b[2] and b[1] <= g[k + 1] <= b[3] for k in (0, 2)):
                    pinned.add(id(s))
        for s in live:
            if id(s) in pinned or any(fnmatch.fnmatchcase(s['net'], p) for p in SKIP):
                fixed.add((s['net'], s['layer'], s['a']))
                fixed.add((s['net'], s['layer'], s['b']))

        done, changed = set(), 0
        for key in list(fixed):
            net, layer, p0 = key
            for first in nodes[key]:
                if id(first) in done or not first['alive']:
                    continue
                run, pts, s, p = [], [p0], first, p0
                while True:
                    run.append(s)
                    done.add(id(s))
                    p = s['b'] if s['a'] == p else s['a']
                    pts.append(p)
                    k = (net, layer, p)
                    if k in fixed:
                        break
                    s = nodes[k][0] if nodes[k][1] is s else nodes[k][1]
                if len(run) < 2 or any(id(s) in pinned for s in run):
                    continue
                stats['runs'] += 1
                w = run[0]['w']
                P = [mm(q) for q in pts]
                for s in run:
                    s['item'][0] = False        # the run does not block its own replacement
                out, i, n = [pts[0]], 0, len(pts) - 1
                while i < n:
                    hit = None
                    for j in range(n, i + 1, -1):
                        old = sum(math.hypot(P[k + 1][0] - P[k][0], P[k + 1][1] - P[k][1]) for k in range(i, j))
                        (x0, y0), (x1, y1) = P[i], P[j]
                        dx, dy = x1 - x0, y1 - y0
                        m, rest = min(abs(dx), abs(dy)), abs(abs(dx) - abs(dy))
                        if m < 0.08 or rest < 0.08:
                            cands = [[]]
                        else:
                            sx, sy = math.copysign(m, dx), math.copysign(m, dy)
                            c1 = (round((x0 + sx) * 1e6), round((y0 + sy) * 1e6))           # diagonal first
                            c2 = (round((x1 - sx) * 1e6), round((y1 - sy) * 1e6))           # diagonal last
                            cands = [[c1], [c2]]
                        for mid in cands:
                            path = [pts[i]] + mid + [pts[j]]
                            new = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:])) / 1e6
                            if new > old + 0.01 or not (len(path) - 1 < j - i or new < old - 0.05):
                                continue
                            if all(idx[layer].clear(net, mm(a) + mm(b), w / 2) for a, b in zip(path, path[1:])):
                                hit = (j, mid)
                                break
                        if hit:
                            break
                    if hit:
                        out += hit[1] + [pts[hit[0]]]
                        i = hit[0]
                    else:
                        out.append(pts[i + 1])
                        i += 1
                if out == pts:
                    for s in run:
                        s['item'][0] = True
                    continue
                changed += 1
                stats['before'] += len(run)
                stats['after'] += len(out) - 1
                for s in run:
                    s['alive'] = False
                for a, b in zip(out, out[1:]):
                    s = dict(obj=None, net=net, layer=layer, a=a, b=b, w=w, alive=True)
                    s['item'] = idx[layer].add('seg', net, geo(s), w / 2)
                    segs.append(s)
        return changed

    for _ in range(4):
        c = one_pass()
        stats['changed'] += c
        if not c:
            break

    dead = [s['obj'] for s in segs if not s['alive'] and s['obj'] is not None]
    new = [s for s in segs if s['alive'] and s['obj'] is None]
    print('tracks inside a wider one removed: %d' % doubled)
    print('runs straightened: %d (%d pieces became %d)' % (stats['changed'], stats['before'], stats['after']))
    print('track pieces: %d before, %d after' % (len([s for s in segs if s['obj'] is not None]), len([s for s in segs if s['alive']])))
    if '--dry' in sys.argv:
        return
    for s in new:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(int(s['a'][0]), int(s['a'][1])))
        t.SetEnd(pcbnew.VECTOR2I(int(s['b'][0]), int(s['b'][1])))
        t.SetWidth(MM(s['w']))
        t.SetLayer(s['layer'])
        t.SetNet(netobj[s['net']])
        board.Add(t)
    for t in dead:
        board.Remove(t)
    keep_pro = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep_pro)
    print('saved', os.path.basename(BOARD))


if __name__ == '__main__':
    main()

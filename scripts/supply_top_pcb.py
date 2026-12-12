"""Take the supply nets off the top layer, now that layer 4 carries them as pours.

Owner's rule: supplies are pours on an inner layer, the outer layers carry ground pour only.
For every net that has a pour (pour_pcb.POURS) the top-layer tracks are reduced to:

  - local links: tracks joining two pads of the net that are at most LOCAL mm of track apart
    (a decoupling capacitor at its pin, the capacitors at a regulator: these loops stay short)
  - stubs: from each group of linked pads to its nearest vias, at most STUB mm of track away

Everything else on the top layer is removed; the current goes through the pour.  A group with too
few vias gets new ones beside its largest pad: 1 for the light rails, 2 for the heavy and
vehicle-side nets, 4 where the group has a large power pad.  Through-hole pins need none.
Vias that end up joined to nothing but the pour are removed.

After this, pour_pcb.py must NOT be run again: it shapes the pours from the tracks, and the
tracks that gave the pours their shape are gone.  Run refill.py and the rule check afterwards.

Run with KiCad's bundled python:  python supply_top_pcb.py [--dry] [net to leave alone ...]
"""
import heapq
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design
from pour_pcb import POURS, VEH, HEAVY, NO_VIA_UNDER, VIA_D, VIA_DRILL
from smooth_pcb import Index, pt_seg, seg_box

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
T, MM = pcbnew.ToMM, pcbnew.FromMM
COPPER = (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.B_Cu)
LOCAL, STUB = 2.0, 3.0
SMALL_PAD = 1.2             # mm2: a group of only such pads carries little, one via will do
BIG_PAD = 6.0               # mm2
R = VIA_D / 2


def inside(pts, x, y):
    c = False
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def ends_in(g, b):
    return any(b[0] <= g[k] <= b[2] and b[1] <= g[k + 1] <= b[3] for k in (0, 2))


def ends_on(g, v):
    return any(math.hypot(g[k] - v['x'], g[k + 1] - v['y']) < v['r'] - 0.005 for k in (0, 2))


def main():
    leave = [a for a in sys.argv[1:] if not a.startswith('--')]
    board = pcbnew.LoadBoard(BOARD)
    tracks = list(board.GetTracks())
    fps = list(board.GetFootprints())
    zones = list(board.Zones())
    nets = board.GetNetsByName()
    netobj = {n: nets[n] for n in POURS if nets.has_key(n)}
    bb = board.GetBoardEdgesBoundingBox()
    edge = (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))

    # ---- plain copies
    idx = {l: Index() for l in COPPER}
    top, other, vias, pads, nogo = {}, {}, [], [], []
    for t in tracks:
        net = t.GetNetname()
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            v = dict(obj=t, net=net, x=T(p.x), y=T(p.y), r=T(t.GetWidth(pcbnew.F_Cu)) / 2)
            vias.append(v)
            for l in COPPER:
                idx[l].add('circ', net, (v['x'], v['y']), v['r'])
        else:
            a, b = t.GetStart(), t.GetEnd()
            s = dict(obj=t, net=net, g=(T(a.x), T(a.y), T(b.x), T(b.y)), w=T(t.GetWidth()), len=T(t.GetLength()))
            if t.GetLayer() in idx:
                idx[t.GetLayer()].add('seg', net, s['g'], s['w'] / 2)
            (top if t.GetLayer() == pcbnew.F_Cu else other).setdefault(net, []).append(s)
    for fp in fps:
        for p in fp.Pads():
            b = p.GetBoundingBox()
            box = (T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom()))
            smd = p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
            layers = [l for l in COPPER if p.IsOnLayer(l)] if smd else list(COPPER)
            pads.append(dict(ref=fp.GetReference(), net=p.GetNetname(), box=box, smd=smd, top=pcbnew.F_Cu in layers,
                             area=(box[2] - box[0]) * (box[3] - box[1])))
            for l in layers:
                idx[l].add('box', p.GetNetname(), box)
        for z in fp.Zones():
            if z.GetIsRuleArea():
                b = z.GetBoundingBox()
                nogo.append((T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom())))
        if fp.GetReference() in NO_VIA_UNDER:
            b = fp.GetBoundingBox(False)
            nogo.append((T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom())))
    pours = []              # (net, priority, outline points)
    for z in zones:
        if z.GetZoneName().startswith('supply pour '):
            o = z.Outline().Outline(0)
            pours.append((z.GetNetname(), z.GetAssignedPriority(), [(T(o.CPoint(i).x), T(o.CPoint(i).y)) for i in range(o.PointCount())]))

    def in_own_pour(net, x, y):
        pts5 = [(x, y), (x + R, y), (x - R, y), (x, y + R), (x, y - R)]
        prio = POURS[net]['prio']
        if not any(n == net and all(inside(o, *q) for q in pts5) for n, p, o in pours):
            return False
        return not any(n != net and p > prio and any(inside(o, *q) for q in pts5) for n, p, o in pours)

    def via_fits(net, x, y, new):
        if not (edge[0] + 1 < x < edge[2] - 1 and edge[1] + 1 < y < edge[3] - 1):
            return False
        if any(b[0] - R <= x <= b[2] + R and b[1] - R <= y <= b[3] + R for b in nogo):
            return False
        if any(p['top'] and p['box'][0] - R - 0.1 < x < p['box'][2] + R + 0.1 and p['box'][1] - R - 0.1 < y < p['box'][3] + R + 0.1 for p in pads):
            return False                                    # not in or against any pad
        if any(v['net'] == net and v.get('alive', True) and math.hypot(x - v['x'], y - v['y']) < 0.9 for v in vias + new):
            return False
        if not in_own_pour(net, x, y):
            return False
        return all(idx[l].clear(net, (x, y, x, y), R + 0.05) for l in COPPER)

    report, add_vias, add_segs, dead_segs, dead_vias = [], [], [], [], []
    for net, o in POURS.items():
        if net not in netobj or net in leave or net not in top:
            continue
        S = top[net]
        npads = [p for p in pads if p['net'] == net and p['top']]
        nvias = [v for v in vias if v['net'] == net]
        n = len(S)
        adj = [[] for _ in range(n)]
        for i in range(n):
            gi = S[i]['g']
            for j in range(i + 1, n):
                gj = S[j]['g']
                if min(pt_seg(gi[0], gi[1], *gj), pt_seg(gi[2], gi[3], *gj)) <= S[j]['w'] / 2 - 0.005 or \
                   min(pt_seg(gj[0], gj[1], *gi), pt_seg(gj[2], gj[3], *gi)) <= S[i]['w'] / 2 - 0.005:
                    adj[i].append(j)
                    adj[j].append(i)
        # KiCad joins a track to a pad or via only where the track ends on it
        at_pad = [[i for i in range(n) if ends_in(S[i]['g'], p['box'])] for p in npads]
        at_via = [[i for i in range(n) if ends_on(S[i]['g'], v)] for v in nvias]
        keep = set()
        for i in range(n):          # pad-entry pieces that lie wholly on pads
            g = S[i]['g']
            if all(any(p['box'][0] <= g[k] <= p['box'][2] and p['box'][1] <= g[k + 1] <= p['box'][3] for p in npads) for k in (0, 2)):
                keep.add(i)

        def dijkstra(src):
            dist, prev = {}, {}
            h = [(0.0 if i in keep else S[i]['len'], i, -1) for i in src]
            heapq.heapify(h)
            while h:
                d, i, p = heapq.heappop(h)
                if i in dist:
                    continue
                dist[i], prev[i] = d, (None if p == -1 else p)
                for j in adj[i]:
                    if j not in dist:
                        heapq.heappush(h, (d + (0.0 if j in keep else S[j]['len']), j, i))
            return dist, prev

        def keep_path(prev, i):
            while i is not None:
                keep.add(i)
                i = prev[i]

        # local links
        group = list(range(len(npads)))

        def find(a):
            while group[a] != a:
                a = group[a]
            return a
        for a in range(len(npads)):
            if not at_pad[a]:
                continue
            dist, prev = dijkstra(at_pad[a])
            for b in range(a + 1, len(npads)):
                best = min(((dist[i], i) for i in at_pad[b] if i in dist), default=None)
                if best and best[0] <= LOCAL:
                    keep_path(prev, best[1])
                    group[find(a)] = find(b)
        # stubs to vias
        added = 0
        for g in sorted({find(a) for a in range(len(npads))}):
            members = [a for a in range(len(npads)) if find(a) == g]
            if not any(npads[a]['smd'] for a in members):
                continue                                    # through-hole pins reach the pour themselves
            want = 0 if any(not npads[a]['smd'] for a in members) else \
                (4 if max(npads[a]['area'] for a in members) >= BIG_PAD else 1 if max(npads[a]['area'] for a in members) < SMALL_PAD else 2) if o is VEH or o is HEAVY else 1
            src = [i for a in members for i in at_pad[a]]
            dist, prev = dijkstra(src) if src else ({}, {})
            reach = []
            for k, v in enumerate(nvias):
                if any(npads[a]['box'][0] <= v['x'] <= npads[a]['box'][2] and npads[a]['box'][1] <= v['y'] <= npads[a]['box'][3] for a in members):
                    reach.append((0.0, k, None))
                    continue
                best = min(((dist[i], i) for i in at_via[k] if i in dist), default=None)
                if best and best[0] <= STUB:
                    reach.append((best[0], k, best[1]))
            reach.sort(key=lambda r: r[0])
            for d, k, i in reach[:max(want, 1)]:
                nvias[k]['used'] = True
                if i is not None:
                    keep_path(prev, i)
            have = min(len(reach), max(want, 1))
            # new vias beside the largest pads
            for a in sorted((a for a in members if npads[a]['smd']), key=lambda a: -npads[a]['area']):
                if have >= want:
                    break
                b = npads[a]['box']
                cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                sw = min(1.0 if o is VEH else 0.5, b[2] - b[0], b[3] - b[1])
                cands = []
                for step in range(0, 14):
                    d = R + 0.15 + 0.2 * step
                    for k in range(-8, 9):
                        for x, y in ((b[0] - d, cy + k * (b[3] - b[1]) / 16), (b[2] + d, cy + k * (b[3] - b[1]) / 16),
                                     (cx + k * (b[2] - b[0]) / 16, b[1] - d), (cx + k * (b[2] - b[0]) / 16, b[3] + d)):
                            cands.append((d + abs(k) * 0.02, x, y))
                for _, x, y in sorted(cands):
                    if have >= want:
                        break
                    px, py = min(max(x, b[0] + sw / 2), b[2] - sw / 2), min(max(y, b[1] + sw / 2), b[3] - sw / 2)
                    if via_fits(net, x, y, add_vias) and idx[pcbnew.F_Cu].clear(net, (px, py, x, y), sw / 2):
                        add_vias.append(dict(net=net, x=x, y=y, r=R))
                        add_segs.append((net, (px, py, x, y), sw))
                        for l in COPPER:
                            idx[l].add('circ', net, (x, y), R)
                        idx[pcbnew.F_Cu].add('seg', net, (px, py, x, y), sw / 2)
                        have += 1
                        added += 1
            if have < want:
                report.append('  %s: group at %s has %d of %d vias' % (net, '/'.join(sorted({npads[a]['ref'] for a in members})), have, want))
        gone = [S[i] for i in range(n) if i not in keep]
        dead_segs += gone
        left = [S[i] for i in range(n) if i in keep] + other.get(net, [])
        orphans = 0
        for v in nvias:
            if any(ends_on(s['g'], v) for s in left):
                continue
            if any(p['box'][0] <= v['x'] <= p['box'][2] and p['box'][1] <= v['y'] <= p['box'][3] for p in npads):
                continue
            v['alive'] = False
            dead_vias.append(v)
            orphans += 1
        print('%-10s top track %6.1f mm -> %5.1f mm, %d vias added, %d vias left without a track removed'
              % (net, sum(s['len'] for s in S), sum(S[i]['len'] for i in keep), added, orphans))
    for r in report:
        print(r)
    if '--dry' in sys.argv:
        return
    for a in add_vias:
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetPosition(pcbnew.VECTOR2I(MM(a['x']), MM(a['y'])))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetDrill(MM(VIA_DRILL))
        v.SetWidth(pcbnew.F_Cu, MM(VIA_D))
        v.SetNet(netobj[a['net']])
        board.Add(v)
    for net, g, w in add_segs:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(MM(g[0]), MM(g[1])))
        t.SetEnd(pcbnew.VECTOR2I(MM(g[2]), MM(g[3])))
        t.SetWidth(MM(w))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(netobj[net])
        board.Add(t)
    for s in dead_segs:
        board.Remove(s['obj'])
    for v in dead_vias:
        board.Remove(v['obj'])
    keep_pro = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep_pro)
    print('saved', os.path.basename(BOARD))


if __name__ == '__main__':
    main()

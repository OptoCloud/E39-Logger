"""After supply_top_pcb.py: put back the top-layer supply tracks that turn out to be needed.

Where a pour on layer 4 is in separate pieces, the top track that joined the pieces has to stay.
This reads the rule check's list of missing connections, and for each one restores the shortest
run of the removed top track (and its vias) that joined the two items in the board from before.

python supply_bridge_pcb.py <board from before supply_top_pcb.py> <rule check report, json>
Returns the number of runs restored.  Run refill.py and the rule check again afterwards, and repeat.
"""
import heapq
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design
from pour_pcb import POURS
from smooth_pcb import pt_seg

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
T, MM = pcbnew.ToMM, pcbnew.FromMM


def read(path):
    b = pcbnew.LoadBoard(path)
    segs, vias = [], []
    for t in b.GetTracks():
        if t.GetNetname() not in POURS:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            vias.append((t.GetNetname(), T(p.x), T(p.y), T(t.GetWidth(pcbnew.F_Cu)) / 2))
        elif t.GetLayer() == pcbnew.F_Cu:
            a, e = t.GetStart(), t.GetEnd()
            segs.append((t.GetNetname(), (T(a.x), T(a.y), T(e.x), T(e.y)), T(t.GetWidth())))
    return b, segs, vias


def key(s):
    g = [round(v, 3) for v in s[1]]
    return (s[0], tuple(sorted([(g[0], g[1]), (g[2], g[3])])), round(s[2], 3))


def main():
    _, old_segs, old_vias = read(sys.argv[1])
    board, now_segs, now_vias = read(BOARD)
    have = {key(s) for s in now_segs}
    have_v = {(n, round(x, 3), round(y, 3)) for n, x, y, r in now_vias}
    nets = board.GetNetsByName()
    drc = json.load(open(sys.argv[2]))
    add, addv, runs = {}, {}, 0
    for u in drc.get('unconnected_items', []):
        m = re.search(r'\[([^\]]+)\]', u['items'][0]['description'])
        net = m.group(1) if m else None
        if net not in POURS:
            continue
        S = [s for s in old_segs if s[0] == net]
        pts = [(i['pos']['x'], i['pos']['y']) for i in u['items']]

        def near(p):
            d = sorted((pt_seg(p[0], p[1], *s[1]), k) for k, s in enumerate(S))
            return [k for dist, k in d if dist <= max(0.6, d[0][0] + 0.05)] if d and d[0][0] < 6 else []
        A, B = near(pts[0]), set(near(pts[1]))
        dist, prev = {}, {}
        h = [(0.0 if key(S[k]) in have else math.hypot(S[k][1][2] - S[k][1][0], S[k][1][3] - S[k][1][1]), k, -1) for k in A]
        heapq.heapify(h)
        end = None
        while h:
            d, i, p = heapq.heappop(h)
            if i in dist:
                continue
            dist[i], prev[i] = d, p
            if i in B:
                end = i
                break
            gi = S[i][1]
            for j, s in enumerate(S):
                if j in dist:
                    continue
                gj = s[1]
                if min(pt_seg(gi[0], gi[1], *gj), pt_seg(gi[2], gi[3], *gj)) <= s[2] / 2 or min(pt_seg(gj[0], gj[1], *gi), pt_seg(gj[2], gj[3], *gi)) <= S[i][2] / 2:
                    heapq.heappush(h, (d + (0.0 if key(s) in have else math.hypot(gj[2] - gj[0], gj[3] - gj[1])), j, i))
        if end is None:
            print('  no old top track joins', net, [(round(x - 100, 2), round(y - 60, 2)) for x, y in pts])
            continue
        runs += 1
        i = end
        while i != -1:
            if key(S[i]) not in have:
                add[key(S[i])] = S[i]
            g = S[i][1]
            for v in old_vias:
                if v[0] == net and (v[0], round(v[1], 3), round(v[2], 3)) not in have_v and any(math.hypot(g[k] - v[1], g[k + 1] - v[2]) < v[3] for k in (0, 2)):
                    addv[(v[0], v[1], v[2])] = v
            i = prev[i]
    for net, g, w in add.values():
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(MM(g[0]), MM(g[1])))
        t.SetEnd(pcbnew.VECTOR2I(MM(g[2]), MM(g[3])))
        t.SetWidth(MM(w))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(nets[net])
        board.Add(t)
    for net, x, y, r in addv.values():
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetDrill(MM(0.3))
        v.SetWidth(pcbnew.F_Cu, MM(2 * r))
        v.SetNet(nets[net])
        board.Add(v)
    keep = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep)
    print('%d runs restored: %d track pieces, %.1f mm, %d vias' % (runs, len(add), sum(math.hypot(g[2] - g[0], g[3] - g[1]) for _, g, _ in add.values()), len(addv)))


if __name__ == '__main__':
    main()

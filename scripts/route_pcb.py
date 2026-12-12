"""Grid router for e39logger.  Follows docs/layout-rules.md; grown from ..\\upsbridge\\scripts\\route.py.

Reads the placed board, routes every net with an A* search on a 0.05 mm grid, puts a ground via
beside every surface-mount ground pad, pours ground on all six layers and saves the board.

Layers (docs/design-decisions.md):  1 top: parts and tracks    2 ground, nothing else
                                    3 tracks                    4 supply tracks, ground elsewhere
                                    5 ground, nothing else      6 bottom: tracks
Vias go through the whole board.  No via is put in or against a small part's pad.  Exceptions, which
rely on JLCPCB filling and capping vias in pads on six layers: the eMMC's balls and the modem's
ground pads.

The placed board is kept as archive/e39logger-placed.kicad_pcb and every run starts from that copy,
so the router can be run again.  It refuses to overwrite a routed board unless --reroute is given:
once the board has been edited by hand in KiCad, do not run this again.

Run with KiCad's bundled python:  python route_pcb.py [--reroute] [net ...]
"""
import fnmatch
import heapq
import math
import os
import shutil
import sys
import time

import numpy as np
import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PLACED = os.path.join(design.PROJ, 'archive', design.NAME + '-placed.kicad_pcb')
X0, Y0 = 100.0, 60.0
RES = 0.05
CL = 0.15 + 0.035               # clearance kept by the router: net class clearance plus grid slack
VEH = 0.18                      # extra clearance around nets on the vehicle side of the limiters (0.3 in all, plus slack)
EDGE = 0.3
VIA_D, VIA_DRILL = 0.6, 0.3
UVIA_D, UVIA_DRILL = 0.3, 0.15  # via in an eMMC ball
LAYERS = [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.B_Cu]      # the four layers that carry tracks
NL = len(LAYERS)
ALL = tuple(range(NL))
# obstacle maps by "reach": half the track width plus any extra clearance the track needs
REACH = {'s': 0.075, 'p': 0.25, 'v': 0.30, 'w': 0.5, 'vp': 0.65}
# kind of net: (track width, map, extra clearance for others, cost of each layer, narrower kind to fall back on)
KINDS = {
    's': (0.15, 's', 0.0, (1.0, 1.1, 2.5, 1.1), None),
    'rf': (0.15, 's', 0.0, (1.0, 99, 99, 99), None),
    'p': (0.5, 'p', 0.0, (2.0, 1.6, 1.0, 1.6), 's'),
    'w': (1.0, 'w', 0.0, (1.0, 1.6, 1.0, 1.3), 'p'),
    'vs': (0.3, 'v', VEH, (1.0, 1.1, 2.5, 1.1), None),
    'vp': (1.0, 'vp', VEH, (1.0, 1.6, 1.3, 1.2), 'vs'),
}
if '--join' in sys.argv:     # no new tracks on layer 4 (the supply pours); vias may pass, the pours make room on refill
    KINDS = {k: v[:3] + (tuple(99 if i == 2 else c for i, c in enumerate(v[3])),) + v[4:] for k, v in KINDS.items()}
NETKIND = [
    ('vs', ['VBAT_SENSE']),     # a divider tap, not a supply
    ('vp', ['VBAT_*', 'VIGN_*']),
    ('vs', ['*BUS_IN', 'CAN?_IN', 'LIM_G', 'IGL_G', 'BUS_REF1', '?BUS_M', 'DPU_K', 'DPU_C']),
    ('rf', ['GPS_ANT', 'GPS_RF', 'WIFI_ANT', 'LTE_RF', 'LTE_ANT']),
    ('w', ['V_LIM', 'V_LTE', 'BUCK_SW', 'LTE_SW', '+3V3_BUCK']),
    ('p', ['V_DBUS', '+3V3*', '+5V_CAN', 'VBUS', 'SIM_VDD']),
]
HOLES = [(4, 4), (116, 4), (4, 70), (116, 70)]
IN_PAD = {'U30'}                # ground pads that may take a via in the pad
BGA = {'U20'}
FANOUT = []                     # parts whose signal pads all get a short track and a via before anything else
# nets that end up walled in when left for later (found by running the router): routed early
FIRST = ['IMU_*', '*_DIV', 'MMC_*', 'USB_*', 'I2C_*', 'CAN_RX', 'CAN_TX', 'DBUS_*']
NO_TOP = ['U22', 'U21']         # nothing but their own pads' tracks on the top layer under these (ST TN0018, u-blox)

# --join NET ...: add the named nets to the finished board (pours, planes and vias kept), for the few connections
# the full run and the supply steps leave open.  Layer 4 (In3) is left alone: it carries the supply pours.
JOIN = '--join' in sys.argv
if JOIN and '--keep' not in sys.argv:
    # take the named nets up first, in a separate process (after Remove() pcbnew hands back untyped objects)
    import subprocess
    RIP = ('import sys, pcbnew\n'
           'b = pcbnew.LoadBoard(sys.argv[1]); nets = set(sys.argv[2:])\n'
           'gone = [t for t in b.GetTracks() if str(t.GetNetname()) in nets]\n'
           'for t in gone: b.Remove(t)\n'
           'pcbnew.SaveBoard(sys.argv[1], b)\n')
    _pro = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
    _keep = open(_pro, encoding='utf8').read()
    subprocess.check_call([sys.executable, '-c', RIP, BOARD] + [a for a in sys.argv[1:] if not a.startswith('--')])
    open(_pro, 'w', encoding='utf8', newline='\n').write(_keep)
board = pcbnew.LoadBoard(BOARD if JOIN or not os.path.exists(PLACED) else PLACED)
bb = board.GetBoardEdgesBoundingBox()
W, H = round(pcbnew.ToMM(bb.GetWidth()) - 0.1, 3), round(pcbnew.ToMM(bb.GetHeight()) - 0.1, 3)
NX, NY = int(round(W / RES)) + 1, int(round(H / RES)) + 1
own = {c: [np.zeros((NY, NX), np.int16) for _ in ALL] for c in REACH}
holeblock = np.zeros((NY, NX), bool)
YY, XX = np.mgrid[0:NY, 0:NX]


def kind_of(net):
    for k, pats in NETKIND:
        if any(fnmatch.fnmatchcase(net, p) for p in pats):
            return k
    return 's'


def window(x0, y0, x1, y1):
    return (max(0, int(math.floor(x0 / RES))), max(0, int(math.floor(y0 / RES))),
            min(NX - 1, int(math.ceil(x1 / RES))), min(NY - 1, int(math.ceil(y1 / RES))))


def mark(shape, layers, net, extra=0.0):
    """shape: ('rect', x0,y0,x1,y1) | ('circ', x,y,r) | ('seg', x0,y0,x1,y1,half width).  net -1 blocks everyone."""
    for c, reach in REACH.items():
        infl = CL + reach + extra
        if shape[0] == 'rect':
            _, x0, y0, x1, y1 = shape
            ix0, iy0, ix1, iy1 = window(x0 - infl, y0 - infl, x1 + infl, y1 + infl)
        elif shape[0] == 'circ':
            _, x, y, r = shape
            ix0, iy0, ix1, iy1 = window(x - r - infl, y - r - infl, x + r + infl, y + r + infl)
        else:
            _, x0, y0, x1, y1, r = shape
            ix0, iy0, ix1, iy1 = window(min(x0, x1) - r - infl, min(y0, y1) - r - infl, max(x0, x1) + r + infl, max(y0, y1) + r + infl)
        if ix1 < ix0 or iy1 < iy0:
            continue
        sl = (slice(iy0, iy1 + 1), slice(ix0, ix1 + 1))
        px, py = XX[sl] * RES, YY[sl] * RES
        if shape[0] == 'rect':
            m = np.hypot(np.maximum(np.maximum(x0 - px, px - x1), 0), np.maximum(np.maximum(y0 - py, py - y1), 0)) <= infl
        elif shape[0] == 'circ':
            m = np.hypot(px - x, py - y) <= r + infl
        else:
            vx, vy = x1 - x0, y1 - y0
            ll = vx * vx + vy * vy
            if ll == 0:
                d = np.hypot(px - x0, py - y0)
            else:
                t = np.clip(((px - x0) * vx + (py - y0) * vy) / ll, 0, 1)
                d = np.hypot(px - (x0 + t * vx), py - (y0 + t * vy))
            m = d <= r + infl
        for l in layers:
            a = own[c][l][sl]
            if net < 0:
                a[m] = -1
            else:
                a[m & (a != net) & (a != 0)] = -1
                a[m & (a == 0)] = net


def block_hole(x, y, r):
    ix0, iy0, ix1, iy1 = window(x - r, y - r, x + r, y + r)
    sl = (slice(iy0, iy1 + 1), slice(ix0, ix1 + 1))
    holeblock[sl] |= np.hypot(XX[sl] * RES - x, YY[sl] * RES - y) <= r


def cell(x, y):
    return int(round(y / RES)), int(round(x / RES))


# ------------------------------------------------------------------ board model
for z in list(board.Zones()):
    if not JOIN:
        board.Remove(z)
netcode, netobj = {}, {}
for name, ni in board.GetNetsByName().items():
    if str(name):
        netcode[str(name)] = ni.GetNetCode() + 1
        netobj[str(name)] = ni
extra_of = {n: KINDS[kind_of(n)][2] for n in netcode}
pads = []           # dicts
tracks, vias = [], []       # new copper: (net, layer, x0, y0, x1, y1, width), (net, x, y, diameter, drill)
tree = {}           # net -> set of (layer, iy, ix) already joined
failed = []


def bmm(v, o):
    return pcbnew.ToMM(v) - o


for fp in board.GetFootprints():
    ref = fp.GetReference()
    for pad in fp.Pads():
        b = pad.GetBoundingBox()
        x0, y0, x1, y1 = bmm(b.GetLeft(), X0), bmm(b.GetTop(), Y0), bmm(b.GetRight(), X0), bmm(b.GetBottom(), Y0)
        cx, cy = bmm(pad.GetPosition().x, X0), bmm(pad.GetPosition().y, Y0)
        attr = pad.GetAttribute()
        tht = attr in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        drill = pcbnew.ToMM(pad.GetDrillSize().x) if tht else 0
        if attr == pcbnew.PAD_ATTRIB_NPTH:
            keep = 3.3 if ref.startswith('H') else drill / 2 + 0.3
            mark(('circ', cx, cy, keep), ALL, -1, extra=-CL)
            block_hole(cx, cy, keep + VIA_D / 2)
            continue
        layers = ALL if tht else tuple(i for i, l in enumerate(LAYERS) if pad.IsOnLayer(l))
        if not layers:
            continue
        net = str(pad.GetNetname())
        code = netcode.get(net, -1)
        round_ = pad.GetShape(pcbnew.F_Cu if 0 in layers else pcbnew.B_Cu) == pcbnew.PAD_SHAPE_CIRCLE
        shape = ('circ', cx, cy, (x1 - x0) / 2) if round_ else ('rect', x0, y0, x1, y1)
        mark(shape, layers, code, extra=extra_of.get(net, 0.0))
        if tht:
            block_hole(cx, cy, drill / 2 + 0.45 + VIA_DRILL / 2)
        else:
            g = VIA_D / 2 + 0.15        # the via's hole stays 0.3 mm clear of every surface-mount pad
            ix0, iy0, ix1, iy1 = window(x0 - g, y0 - g, x1 + g, y1 + g)
            holeblock[iy0:iy1 + 1, ix0:ix1 + 1] = True
        if net:
            pads.append(dict(ref=ref, num=pad.GetNumber(), x=cx, y=cy, layers=layers, net=net, box=(x0, y0, x1, y1), tht=tht))

# board edge
for c, reach in REACH.items():
    e = EDGE + reach
    m = (XX * RES < e) | (XX * RES > W - e) | (YY * RES < e) | (YY * RES > H - e)
    for l in ALL:
        own[c][l][m] = -1
# top layer under the motion sensor and the GPS module: only what belongs to their own pads
for ref in NO_TOP:
    fp = board.FindFootprintByReference(ref)
    b = fp.GetBoundingBox(False)
    x0, y0, x1, y1 = bmm(b.GetLeft(), X0), bmm(b.GetTop(), Y0), bmm(b.GetRight(), X0), bmm(b.GetBottom(), Y0)
    ps = [p for p in pads if p['ref'] == ref]
    ix0 = min(p['box'][2] for p in ps if p['box'][2] < (x0 + x1) / 2)
    ix1 = max(p['box'][0] for p in ps if p['box'][0] > (x0 + x1) / 2)
    if ref == 'U22':
        iy0 = min(p['box'][3] for p in ps if p['box'][3] < (y0 + y1) / 2)
        iy1 = max(p['box'][1] for p in ps if p['box'][1] > (y0 + y1) / 2)
    else:
        iy0, iy1 = y0, y1
    mark(('rect', ix0 + 0.3, iy0 + 0.3, ix1 - 0.3, iy1 - 0.3), (0,), -1, extra=-CL)
    a, b_, c_, d = window(x0, y0, x1, y1)
    holeblock[b_:d + 1, a:c_ + 1] = True
# keep-out areas that footprints bring along (the U.FL socket has one under its body)
for fp in board.GetFootprints():
    for z in fp.Zones():
        if z.GetIsRuleArea() and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias()):
            b = z.GetBoundingBox()
            x0, y0, x1, y1 = bmm(b.GetLeft(), X0), bmm(b.GetTop(), Y0), bmm(b.GetRight(), X0), bmm(b.GetBottom(), Y0)
            mark(('rect', x0, y0, x1, y1), [i for i, l in enumerate(LAYERS) if z.IsOnLayer(l)], -1, extra=-CL)
            a, b_, c_, d = window(x0 - VIA_D / 2, y0 - VIA_D / 2, x1 + VIA_D / 2, y1 + VIA_D / 2)
            holeblock[b_:d + 1, a:c_ + 1] = True
# tracks already on the board (drawn by the owner) stay, and count as joined
for t in board.GetTracks():
    net = str(t.GetNetname())
    l = LAYERS.index(t.GetLayer())
    xa, ya, xb, yb = bmm(t.GetStart().x, X0), bmm(t.GetStart().y, Y0), bmm(t.GetEnd().x, X0), bmm(t.GetEnd().y, Y0)
    if t.Type() == pcbnew.PCB_VIA_T:
        mark(('circ', xa, ya, pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2), ALL, netcode[net], extra=extra_of[net])
        block_hole(xa, ya, pcbnew.ToMM(t.GetDrillValue()) / 2)
    else:
        mark(('seg', xa, ya, xb, yb, pcbnew.ToMM(t.GetWidth()) / 2), (l,), netcode[net], extra=extra_of[net])
HAND = len(board.GetTracks())

DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
TURN = 4


WHY = ['']


def astar(net, cmap, starts, targets, hint, lcost, allow_via=True, via_cost=300, margin=6.0, limit=250000, goal=None,
          strict=True, viamap='v', weight=13):
    """starts: [(layer, iy, ix)], targets: set of the same.  Search stays inside a window around starts and hint.
    goal(l, iy, ix), if given, replaces the target test (used to find a via site).
    strict: the track must fit at both its ends as well.  Otherwise it may end on a pad or track of its own
    net where a neighbour is nearer than the clearance (only used as a last resort, and reported)."""
    code = netcode[net]
    xs = [s[2] for s in starts] + [int(round(h[0] / RES)) for h in hint]
    ys = [s[1] for s in starts] + [int(round(h[1] / RES)) for h in hint]
    m = int(margin / RES)
    wx0, wx1 = max(0, min(xs) - m), min(NX - 1, max(xs) + m)
    wy0, wy1 = max(0, min(ys) - m), min(NY - 1, max(ys) + m)
    ww = wx1 - wx0 + 1
    sl = (slice(wy0, wy1 + 1), slice(wx0, wx1 + 1))
    free = []
    for l in ALL:
        a = own[cmap][l][sl]
        free.append(((a == 0) | (a == code)).tobytes())
    if allow_via:
        ok = ~holeblock[sl]
        for l in ALL:
            a = own[viamap][l][sl]
            ok &= (a == 0) | (a == code)
        viaok = ok.tobytes()
    hp = [(int(round(h[0] / RES)), int(round(h[1] / RES))) for h in hint]

    def h(iy, ix):
        best = 1 << 30
        for tx, ty in hp:
            dx, dy = abs(tx - ix), abs(ty - iy)
            d = 10 * max(dx, dy) + 4 * min(dx, dy)
            if d < best:
                best = d
        return best * weight // 10 if hp else 0
    openq, g, parent, closed = [], {}, {}, set()
    for (l, iy, ix) in starts:
        if strict and not free[l][(iy - wy0) * ww + ix - wx0]:
            continue
        s = (l, iy, ix, -1)
        g[s] = 0
        heapq.heappush(openq, (h(iy, ix), 0, s))
    count = 0
    WHY[0] = 'walled in'
    while openq:
        f, gc, s = heapq.heappop(openq)
        if s in closed:
            continue
        closed.add(s)
        l, iy, ix, d = s
        if (goal(l, iy, ix) if goal else (l, iy, ix) in targets):
            path = [s]
            while s in parent:
                s = parent[s]
                path.append(s)
            return [(p[0], p[1], p[2]) for p in reversed(path)]
        count += 1
        if count > limit:
            WHY[0] = 'search limit'
            return None
        pm = free[l]
        lc = lcost[l]
        for nd, (dx, dy) in enumerate(DIRS):
            jx, jy = ix + dx, iy + dy
            if jx < wx0 or jy < wy0 or jx > wx1 or jy > wy1:
                continue
            if not pm[(jy - wy0) * ww + jx - wx0] and (strict or (l, jy, jx) not in targets):
                continue
            step = (14 if dx and dy else 10) * lc
            if d != -1 and nd != d:
                dd = abs(nd - d)
                dd = min(dd, 8 - dd)
                step += TURN * dd * dd
            ns = (l, jy, jx, nd)
            ng = gc + step
            if ng < g.get(ns, 1 << 60):
                g[ns] = ng
                parent[ns] = s
                heapq.heappush(openq, (ng + h(jy, jx), ng, ns))
        if allow_via and viaok[(iy - wy0) * ww + ix - wx0]:
            for l2 in ALL:
                if l2 == l or lcost[l2] > 50:
                    continue
                ns = (l2, iy, ix, -1)
                ng = gc + via_cost
                if ng < g.get(ns, 1 << 60):
                    g[ns] = ng
                    parent[ns] = s
                    heapq.heappush(openq, (ng + h(iy, ix), ng, ns))
    return None


def add_via(net, x, y, dia=VIA_D, drill=VIA_DRILL):
    vias.append((net, x, y, dia, drill))
    mark(('circ', x, y, dia / 2), ALL, netcode[net], extra=extra_of[net])
    block_hole(x, y, drill / 2 + 0.3 + VIA_DRILL / 2)


def commit(net, path, width, pad_from=None, pad_to=None):
    """Turn a node path into track segments and vias and mark them as obstacles."""
    code = netcode[net]
    t = tree.setdefault(net, set())
    pts = [(l, ix * RES, iy * RES) for (l, iy, ix) in path]
    t.update(path)
    segs = []
    if pad_from is not None and 1e-6 < math.hypot(pad_from['x'] - pts[0][1], pad_from['y'] - pts[0][2]) < 0.06:
        segs.append((pts[0][0], pad_from['x'], pad_from['y'], pts[0][1], pts[0][2]))
    i = 0
    while i < len(pts) - 1:
        l, x, y = pts[i]
        l2, x2, y2 = pts[i + 1]
        if l2 != l:
            if not any(abs(v[1] - x) < 1e-6 and abs(v[2] - y) < 1e-6 for v in vias):
                add_via(net, x, y)
            for ll in ALL:
                t.add((ll, int(round(y / RES)), int(round(x / RES))))
            i += 1
            continue
        j = i + 1
        dx, dy = round(x2 - x, 6), round(y2 - y, 6)
        while j + 1 < len(pts) and pts[j + 1][0] == l and (round(pts[j + 1][1] - pts[j][1], 6), round(pts[j + 1][2] - pts[j][2], 6)) == (dx, dy):
            j += 1
        segs.append((l, x, y, pts[j][1], pts[j][2]))
        i = j
    if pad_to is not None and (abs(pad_to['x'] - pts[-1][1]) > 1e-6 or abs(pad_to['y'] - pts[-1][2]) > 1e-6):
        segs.append((pts[-1][0], pts[-1][1], pts[-1][2], pad_to['x'], pad_to['y']))
    for (l, xa, ya, xb, yb) in segs:
        tracks.append((net, l, xa, ya, xb, yb, width))
        mark(('seg', xa, ya, xb, yb, width / 2), (l,), code, extra=extra_of[net])
    for (l, x, y) in (pts[0], pts[-1]):
        split_at(net, l, x, y)


def split_at(net, l, x, y):
    """Where a new path lands in the middle of an existing segment, split it (KiCad wants end-to-end joints)."""
    for i, (n, tl, xa, ya, xb, yb, w) in enumerate(tracks):
        if n != net or tl != l:
            continue
        vx, vy = xb - xa, yb - ya
        ll = vx * vx + vy * vy
        if ll < 1e-9:
            continue
        t = ((x - xa) * vx + (y - ya) * vy) / ll
        if t <= 1e-6 or t >= 1 - 1e-6 or math.hypot(xa + t * vx - x, ya + t * vy - y) > 1e-6:
            continue
        tracks[i] = (n, tl, xa, ya, x, y, w)
        tracks.append((n, tl, x, y, xb, yb, w))
        return


def pad_nodes(p):
    iy, ix = cell(p['x'], p['y'])
    nodes = [(l, iy, ix) for l in p['layers']]
    if 'esc' in p:
        nodes.append((p['layers'][0],) + cell(*p['esc']))
    if 'fan' in p:
        iy, ix = cell(*p['fan'])
        nodes += [(l, iy, ix) for l in ALL]
    return nodes


def reserve():
    """Keep room for a via at the end of every signal pad, on all layers, before anything is routed.
    Without it the first net to arrive runs round the end of its neighbour's pad and walls it in
    (seen at the FRAM, where SCL closed off SDA).  Nothing is drawn: the spot is only kept free for the
    pad's own net.  Pads closer together than about 0.9 mm cannot each have one and get none."""
    count = {}
    for p in pads:
        count[p['ref']] = count.get(p['ref'], 0) + 1
    centre = {}
    for p in pads:
        c = centre.setdefault(p['ref'], [0.0, 0.0])
        c[0] += p['x'] / count[p['ref']]
        c[1] += p['y'] / count[p['ref']]
    n = 0
    for p in pads:
        if p['tht'] or p['ref'] in BGA or p['ref'] in IN_PAD or kind_of(p['net']) not in ('s', 'vs') or p['net'] == 'GND':
            continue
        if any(q['ref'] == p['ref'] and q is not p and math.hypot(q['x'] - p['x'], q['y'] - p['y']) < 0.9 for q in pads):
            continue        # fine pitch: a via spot here would wall in the neighbours instead
        code = netcode[p['net']]
        bx0, by0, bx1, by1 = p['box']
        cx, cy = centre[p['ref']]
        if count[p['ref']] <= 2:
            along_x = abs(p['x'] - cx) > abs(p['y'] - cy)      # two-pin part: away from the other pad
        else:
            along_x = (bx1 - bx0) > (by1 - by0)
        out = (1 if p['x'] > cx else -1) if along_x else (1 if p['y'] > cy else -1)
        for sgn in ((out,) if count[p['ref']] <= 2 else (out, -out)):
            if along_x:
                vx, vy = (bx1 if sgn > 0 else bx0) + sgn * 0.55, p['y']
            else:
                vx, vy = p['x'], (by1 if sgn > 0 else by0) + sgn * 0.55
            iy, ix = cell(vx, vy)
            if not (0 < ix < NX - 1 and 0 < iy < NY - 1) or holeblock[iy, ix] or any(own['v'][l][iy, ix] not in (0, code) for l in ALL):
                continue
            mark(('circ', ix * RES, iy * RES, VIA_D / 2), ALL, code)
            n += 1
            break
    print('  room for a via kept at %d pads' % n)


def escapes():
    """Fine-pitch parts (pads under 0.9 mm apart: motion sensor, level shifter, USB socket): a short track
    outward from every pad that has a net, drawn before anything else, so that no pad can be walled in by
    its neighbours' tracks.  In rows of up to four pads the tracks fan out to 1.05 mm apart and room is kept
    for a via at each end.  In longer rows they run straight for 0.6 mm."""
    count, centre, rows = {}, {}, {}
    for p in pads:
        count[p['ref']] = count.get(p['ref'], 0) + 1
    for p in pads:
        c = centre.setdefault(p['ref'], [0.0, 0.0])
        c[0] += p['x'] / count[p['ref']]
        c[1] += p['y'] / count[p['ref']]
    for p in pads:
        if p['tht'] or p['ref'] in BGA or p['ref'] in IN_PAD:
            continue
        if not any(q['ref'] == p['ref'] and q is not p and math.hypot(q['x'] - p['x'], q['y'] - p['y']) < 0.9 for q in pads):
            continue
        bx0, by0, bx1, by1 = p['box']
        cx, cy = centre[p['ref']]
        along_x = (bx1 - bx0) > (by1 - by0)
        sgn = (1 if p['x'] > cx else -1) if along_x else (1 if p['y'] > cy else -1)
        rows.setdefault((p['ref'], along_x, sgn), []).append(p)
    n = 0

    def free_line(l0, code, xa, ya, xb, yb):
        steps = max(1, int(math.hypot(xb - xa, yb - ya) / (RES / 2)))
        a = own['s'][l0]
        for k in range(steps + 1):
            iy, ix = cell(xa + (xb - xa) * k / steps, ya + (yb - ya) * k / steps)
            if not (0 <= iy < NY and 0 <= ix < NX) or a[iy, ix] not in (0, code):
                return False
        return True
    for (ref, along_x, sgn), row in rows.items():
        perp = [(p['y'] if along_x else p['x']) for p in row]
        mean = sum(perp) / len(perp)
        spread = len(row) <= 4
        offs = [(v - mean) * 1.1 if spread else 0.0 for v in perp]      # 0.5 mm pitch becomes 1.05 mm at the ends
        far = max(abs(o) for o in offs)
        for p, off in zip(row, offs):
            if p['net'] == 'GND':
                continue
            code = netcode[p['net']]
            bx0, by0, bx1, by1 = p['box']
            l0 = p['layers'][0]
            end = (bx1 if sgn > 0 else bx0) if along_x else (by1 if sgn > 0 else by0)
            pv = p['y'] if along_x else p['x']
            # along the pad's axis: pad centre, 0.3 beyond the pad end, after the diagonal, the end
            pts = [(end + sgn * 0.3, pv), (end + sgn * (0.3 + abs(off)), pv + off), (end + sgn * (0.3 + far + (0.0 if spread else 0.3)), pv + off)]
            pts = [(round(a / RES) * RES, b) if k == 2 else (a, b) for k, (a, b) in enumerate(pts)]
            pts[2] = (pts[2][0], round(pts[2][1] / RES) * RES) if abs(off) < 1e-9 or True else pts[2]
            pts[1] = (pts[1][0], pts[2][1])
            xy = [(a, b) if along_x else (b, a) for a, b in pts]
            path = [(p['x'], p['y'])] + xy
            path = [q for k, q in enumerate(path) if k == 0 or math.hypot(q[0] - path[k - 1][0], q[1] - path[k - 1][1]) > 1e-6]
            if not all(free_line(l0, code, *path[k], *path[k + 1]) for k in range(len(path) - 1)):
                continue
            for k in range(len(path) - 1):
                tracks.append((p['net'], l0, path[k][0], path[k][1], path[k + 1][0], path[k + 1][1], 0.15))
                mark(('seg', path[k][0], path[k][1], path[k + 1][0], path[k + 1][1], 0.075), (l0,), code, extra=extra_of[p['net']])
            tx, ty = path[-1]
            iy, ix = cell(tx, ty)
            p['esc'] = (ix * RES, iy * RES)
            if math.hypot(tx - ix * RES, ty - iy * RES) > 1e-6:
                tracks.append((p['net'], l0, tx, ty, ix * RES, iy * RES, 0.15))
            n += 1
            if spread and not holeblock[iy, ix] and all(own['v'][l][iy, ix] in (0, code) for l in ALL):
                mark(('circ', ix * RES, iy * RES, VIA_D / 2), ALL, code)
    print('  %d fine-pitch pads given a way out' % n)


def fanout(ref):
    """A short track and a via at the end of every signal pad of a part, outward if there is room, else inward."""
    ps = [p for p in pads if p['ref'] == ref]
    cx, cy = sum(p['x'] for p in ps) / len(ps), sum(p['y'] for p in ps) / len(ps)
    n = 0
    for p in ps:
        if p['net'] == 'GND' or kind_of(p['net']) != 's' or p['tht'] or len([q for q in pads if q['net'] == p['net']]) < 2:
            continue
        code = netcode[p['net']]
        bx0, by0, bx1, by1 = p['box']
        along_x = (bx1 - bx0) > (by1 - by0)
        out = (1 if p['x'] > cx else -1) if along_x else (1 if p['y'] > cy else -1)
        for sgn in (out, -out):
            if along_x:
                vx, vy = (bx1 if sgn > 0 else bx0) + sgn * 0.55, p['y']
            else:
                vx, vy = p['x'], (by1 if sgn > 0 else by0) + sgn * 0.55
            iy, ix = cell(vx, vy)
            vx, vy = ix * RES, iy * RES
            if holeblock[iy, ix] or any(own['v'][l][iy, ix] not in (0, code) for l in ALL):
                continue
            tracks.append((p['net'], p['layers'][0], p['x'], p['y'], vx, vy, 0.15))
            mark(('seg', p['x'], p['y'], vx, vy, 0.075), p['layers'][:1], code)
            add_via(p['net'], vx, vy)
            p['fan'] = (vx, vy)
            n += 1
            break
    print('  %s: %d pads fanned out' % (ref, n))


def connect(net, p, hint, kind, final=False):
    """Join pad p to the tree of its net.  Falls back to a narrower track where the wide one does not fit."""
    t = tree[net]
    starts = pad_nodes(p)
    vm = 'vp' if kind in ('vp', 'vs') else 'v'
    k, why = kind, set()
    tries = ((60.0, 5000000, 20),) if final else ((4.0, 120000, 13), (12.0, 400000, 13), (40.0, 1500000, 16))
    while k:
        width, cmap, _, lcost, narrower = KINDS[k]
        for strict in ((True, False) if narrower is None else (True,)):
            for margin, limit, weight in tries:
                path = astar(net, cmap, starts, t, hint, lcost, allow_via=(k != 'rf'), margin=margin, limit=limit, strict=strict, viamap=vm, weight=weight)
                if path:
                    commit(net, path, width, pad_from=p)
                    t.update(starts)
                    if k != kind:
                        print('    %s: %s.%s joined with a %.2f mm track' % (net, p['ref'], p['num'], width))
                    if not strict:
                        print('    %s: %s.%s joined, but an end of the track is close to a neighbour: check' % (net, p['ref'], p['num']))
                    return True
                why.add(WHY[0])
        k = narrower
    if final:
        failed.append((net, p))
        print('  FAILED %s: %s.%s at %.2f, %.2f (%s)' % (net, p['ref'], p['num'], p['x'], p['y'], ', '.join(sorted(why))))
    else:
        again.append((net, p, hint, kind))
        print('  put off %s: %s.%s at %.2f, %.2f (%s)' % (net, p['ref'], p['num'], p['x'], p['y'], ', '.join(sorted(why))))
    return False


again = []


def route_net(net):
    plist = [p for p in pads if p['net'] == net]
    if len(plist) < 2:
        return
    kind = kind_of(net)
    t = tree.setdefault(net, set())
    # start from the pad nearest the middle of the net, then always the pad nearest to what is joined
    mx, my = sum(p['x'] for p in plist) / len(plist), sum(p['y'] for p in plist) / len(plist)
    first = min(plist, key=lambda p: abs(p['x'] - mx) + abs(p['y'] - my))
    done, rest = [first], [p for p in plist if p is not first]
    base, moved = set(t), 0
    t.update(pad_nodes(first))
    while rest:
        d, i, j = min((math.hypot(q['x'] - c['x'], q['y'] - c['y']), i, j) for i, q in enumerate(rest) for j, c in enumerate(done))
        q, c = rest.pop(i), done[j]
        if not any(s in t for s in pad_nodes(q)):
            ok = connect(net, q, [(c['x'], c['y'])], kind)
            if not ok and len(done) == 1 and moved < 4 and WHY[0] == 'search limit' and again and again[-1][1] is q:
                # nothing has reached the starting pad yet, and this pad could leave but not arrive: the starting
                # pad is probably the one that is shut in.  Start from this pad, the old start becomes one more pad to join.
                again.pop()
                old = done[0]
                t.clear()
                t.update(base)
                t.update(pad_nodes(q))
                done, moved = [q], moved + 1
                rest.append(old)
                print('    %s: start moved from %s.%s to %s.%s' % (net, old['ref'], old['num'], q['ref'], q['num']), flush=True)
                continue
        else:
            t.update(pad_nodes(q))
        # only a pad that is joined may serve as the aiming point for the next one: aiming at a pad that was put
        # off keeps the search window away from the tree, and every pad after it fails in turn
        if any(s in t for s in pad_nodes(q)):
            done.append(q)


def netlength(net):
    pts = [(p['x'], p['y']) for p in pads if p['net'] == net]
    done, rest, total = [pts[0]], pts[1:], 0.0
    while rest:
        d, q = min((min(abs(a[0] - b[0]) + abs(a[1] - b[1]) for b in done), a) for a in rest)
        total += d
        done.append(q)
        rest.remove(q)
    return total


def bga_vias():
    """A filled via in every used eMMC ball that cannot leave on the top layer."""
    for p in pads:
        if p['ref'] in BGA:
            vias.append((p['net'], p['x'], p['y'], UVIA_D, UVIA_DRILL))
            mark(('circ', p['x'], p['y'], UVIA_D / 2), ALL, netcode[p['net']])
            block_hole(p['x'], p['y'], UVIA_DRILL / 2 + 0.25 + VIA_DRILL / 2)
            p['layers'] = ALL
            p['via'] = True


def inpad_vias(net='GND'):
    """Ground vias in the modem's ground pads, before anything is routed."""
    n = 0
    for p in pads:
        bx0, by0, bx1, by1 = p['box']
        if p['net'] == net and not p['tht'] and p['ref'] in IN_PAD and min(bx1 - bx0, by1 - by0) >= 0.65:
            add_via(net, p['x'], p['y'])
            p['via'] = True
            n += 1
    print('  %d ground vias in pads' % n)


def ground_vias(net='GND'):
    """A via to the ground layers for every other surface-mount ground pad, at the nearest free spot,
    joined by a short track."""
    code = netcode[net]
    n = 0
    tht = {(p['ref'], p['num']) for p in pads if p['tht']}
    for p in pads:
        if p['net'] != net or p['tht'] or p.get('via') or (p['ref'], p['num']) in tht:
            continue
        bx0, by0, bx1, by1 = p['box']
        l0 = p['layers'][0]
        lcost = tuple(1.0 if l == l0 else 99 for l in ALL)

        def goal(l, iy, ix, r=VIA_D / 2 + 0.1, far=99.0):
            if holeblock[iy, ix]:
                return False
            for ll in ALL:
                a = own['v'][ll][iy, ix]
                if a != 0 and a != code:
                    return False
            x, y = ix * RES, iy * RES
            d = math.hypot(max(bx0 - x, x - bx1, 0), max(by0 - y, y - by1, 0))
            return r <= d <= far
        # ground by a via right at the pad (research report rules 8 and 27): first look within 1 mm of the pad,
        # only then further, so a ground track never wanders past other parts' pads to find a spot
        path = None
        for far, margin in ((VIA_D / 2 + 0.6, 1.6), (VIA_D / 2 + 1.2, 2.5), (99.0, 5.0)):
            path = astar(net, 's', pad_nodes(p)[:1], set(), [], lcost, allow_via=False, margin=margin, limit=150000,
                         goal=lambda l, iy, ix, far=far: goal(l, iy, ix, far=far), strict=False)
            if path is not None:
                break
        if path is None:
            failed.append((net, p))
            print('  no ground via site for %s.%s at %.2f, %.2f' % (p['ref'], p['num'], p['x'], p['y']))
            continue
        commit(net, path, 0.3 if kind_ok(path) else 0.15, pad_from=p)
        add_via(net, path[-1][2] * RES, path[-1][1] * RES)
        n += 1
    print('  %d ground vias beside pads' % n)


def kind_ok(path):
    """True if a 0.3 mm track fits along the whole path."""
    l = path[0][0]
    a = own['v'][l]
    code = netcode['GND']
    return all(a[iy, ix] in (0, code) for _, iy, ix in path[2:])


def write_board():
    def P(x, y):
        return pcbnew.VECTOR2I(pcbnew.FromMM(x + X0), pcbnew.FromMM(y + Y0))
    for (net, l, xa, ya, xb, yb, w) in tracks:
        if abs(xa - xb) < 1e-6 and abs(ya - yb) < 1e-6:
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(xa, ya))
        t.SetEnd(P(xb, yb))
        t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(LAYERS[l])
        t.SetNet(netobj[net])
        board.Add(t)
    ends = {(round(a, 3), round(b, 3)) for (n, l, xa, ya, xb, yb, w) in tracks if l != 0 for a, b in ((xa, ya), (xb, yb))}
    for (net, x, y, dia, drill) in vias:
        if dia == UVIA_D and net != 'GND' and (round(x, 3), round(y, 3)) not in ends:
            continue        # an eMMC ball that was reached on the top layer after all: no via needed
        v = pcbnew.PCB_VIA(board)
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetPosition(P(x, y))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetDrill(pcbnew.FromMM(drill))
        v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(dia))
        v.SetNet(netobj[net])
        board.Add(v)
    if not JOIN:        # a finished board keeps its own pours
        # ground on all six layers
        z = pcbnew.ZONE(board)
        ls = pcbnew.LSET()
        for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu):
            ls.AddLayer(l)
        z.SetLayerSet(ls)
        z.SetNet(netobj['GND'])
        o = z.Outline()
        o.NewOutline()
        for x, y in ((0, 0), (W, 0), (W, H), (0, H)):
            o.Append(pcbnew.FromMM(x + X0), pcbnew.FromMM(y + Y0))
        z.SetLocalClearance(pcbnew.FromMM(0.2))
        z.SetMinThickness(pcbnew.FromMM(0.15))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)     # solid on surface-mount pads, spokes on through-hole pins
        z.SetThermalReliefGap(pcbnew.FromMM(0.25))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetZoneName('GND')
        board.Add(z)
    pro = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
    keep = open(pro, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(pro, 'w', encoding='utf8', newline='\n').write(keep)
    # the pours are filled in a new process, with the board loaded from the project folder: only then do
    # the net class clearances apply.  finish_pcb.py also tidies and adds the stitching vias.
    import subprocess
    subprocess.check_call([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'refill.py' if JOIN else 'finish_pcb.py')])


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not os.path.exists(PLACED):
        if len(board.GetTracks()) > 20:
            raise SystemExit('the board is routed and there is no archive copy of the placed board to start from')
        os.makedirs(os.path.dirname(PLACED), exist_ok=True)
        shutil.copyfile(BOARD, PLACED)
    elif not JOIN and '--reroute' not in sys.argv and len(pcbnew.LoadBoard(BOARD).GetTracks()) > 20:
        raise SystemExit('the board is already routed.  --reroute discards that routing and starts again from ' + os.path.relpath(PLACED, design.PROJ))
    t0 = time.time()
    if JOIN:
        for n in args:
            route_net(n)
        print('%d tracks, %d vias, %d not joined' % (len(tracks), len(vias), len(failed)))
        write_board()
        return
    bga_vias()
    if not args:
        inpad_vias()
    for ref in FANOUT:
        fanout(ref)
    escapes()
    reserve()
    names = [n for n in netcode if n != 'GND' and sum(1 for p in pads if p['net'] == n) > 1]
    if args:
        names = [n for n in names if n in args]
    length = {n: netlength(n) for n in names}
    rank = {'rf': 0, 'vp': 1, 'w': 1, 'vs': 2}

    def phase(title, sel):
        ns = sorted(sel, key=lambda n: length[n])
        print('%s: %d nets (%.0f s so far)' % (title, len(ns), time.time() - t0), flush=True)
        for n in ns:
            route_net(n)
            names.remove(n)
    phase('antenna lines', [n for n in names if kind_of(n) == 'rf'])
    # ground vias right after the antenna lines: every ground pad gets its via at the pad before signals take the room
    print('ground')
    if not args:
        ground_vias()
    phase('heavy supply and vehicle-side nets', [n for n in names if kind_of(n) in ('vp', 'w', 'vs')])
    # a heavy supply net that cannot be laid is a placement fault: say so now, not after an hour of retries
    off = sorted({n for n, _, _, _ in again if kind_of(n) in ('vp', 'w')})
    n_off = sum(1 for n, _, _, _ in again if kind_of(n) in ('vp', 'w'))
    if n_off > 3 and '--carry-on' not in sys.argv:
        print('stopped: %d connections of heavy supply nets could not be made (%s).' % (n_off, ', '.join(off)))
        print('The placement has to change.  --carry-on routes the rest anyway.  Nothing was saved.')
        sys.exit(2)
    phase('nets that are easily walled in', [n for n in names if kind_of(n) == 's' and any(fnmatch.fnmatchcase(n, f) for f in FIRST)])
    phase('short nets', [n for n in names if kind_of(n) == 's' and length[n] < 8])
    phase('supply rails', [n for n in names if kind_of(n) == 'p'])
    phase('other nets', list(names))
    if again:
        print('second round: %d connections' % len(again))
        for net, p, hint, kind in again:
            if not any(n in tree[net] for n in pad_nodes(p)):
                connect(net, p, hint, kind, final=True)
    print('%d tracks, %d vias, %d not joined, %.0f s' % (len(tracks), len(vias), len(failed), time.time() - t0))
    if '--dry' not in sys.argv:
        write_board()
        print('saved', os.path.basename(BOARD))


if __name__ == '__main__':
    main()

"""Search for a better placement: all parts at once, every rotation, scored on current loops.

place_pcb.py puts parts down one at a time, each against what is already there.  That never
turns a part round for the sake of a later one and knows nothing of where current flows.
This script starts from that placement and searches (simulated annealing, several runs, best
kept) over position and rotation of every part that is not a floor-plan anchor.  The score:

  loops   for every switching regulator, found from the netlist: input capacitor, VIN pin, SW pin,
          catch diode and back through ground; SW, inductor, output capacitor and back; and the
          ground pads of all of these as one group.  The shorter the loop, the better.
  chains  short vehicle-side and heavy supply nets (connector to diode to transistor): pad to pad.
  caps    a decoupling capacitor at the supply pin and the ground pin of its IC.
  nets    every signal net by the size of the box around its pads; high-impedance nets count triple.
  quiet   sensitive parts (QUIET) lose points within their distance of a switch node or inductor.
  room    courtyards 0.3 mm apart; power parts 0.6 mm (room for ground vias); leadless packages
          0.75 mm (JLCPCB asks 1.0 mm pad to pad).
  blocks  every block of the circuit has a region: a rectangle sized from its parts (PACK times their
          area).  A part outside its region costs by the distance, and regions that overlap cost by
          the overlapping area.  The regions themselves move and change shape during the search,
          starting from place_pcb.AREAS.  Nothing here is a wall.

Hard limits, never traded against the score: the board edge, the mounting holes' room, and the
unfiltered corner (place_pcb.DIRTY): its blocks stay inside it and nothing else enters it or the
isolation gap beside it.

The runs are separate processes, JOBS at a time, each with its own random path; the best is kept.

Reads and writes archive/e39logger-placed.kicad_pcb (tracks and zones removed: the router starts
from it).  Run with KiCad's bundled python:  python optimize_pcb.py [runs] [--dry]     (8 runs if not given)
"""
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design
import place_pcb as pp
from place_pcb import rot_xy, rot_box, ANCHORS, AREAS, RAILS, HIZ, W, H, EDGE

PLACED = os.path.join(design.PROJ, 'archive', design.NAME + '-placed.kicad_pcb')
FIXED_EXTRA = ('C57', 'C51', 'L3', 'C71', 'R57', 'C72')     # bulk capacitor at the modem, parts in the antenna lines
# part: centre distance in mm to keep from switch nodes, catch diodes, inductors and regulators.  No source gives
# a measured distance; these follow the research report's estimate (several inductor body lengths), scaled to the board.
QUIET = {'U22': 22.0, 'U21': 20.0, 'U24': 15.0, 'U6': 12.0, 'U7': 12.0}
IMU_FROM_CONNECTORS = 15.0     # ST TN1383: 10 mm from connectors and other force points (centre distance here)
INDUCTORS_APART = 17.0         # centre distance: one body height (6.5 mm) between 10 mm bodies
DIVIDER = re.compile(r'_(DIV|SENSE)$')    # divider nodes: the whole divider sits at the pin it feeds
LEADLESS = re.compile(r'LGA|QFN|DFN|BGA|ublox|Quectel|MicroCrystal|ESP32')
GAP, GAP_POWER, GAP_LEADLESS = 0.3, 0.6, 0.75
ITER = 9000                 # moves per movable part and run
RF = ('GPS_ANT', 'GPS_RF', 'LTE_RF', 'LTE_ANT', 'WIFI_ANT')
PACK = 1.8                  # region area = PACK x the courtyard area of the block's parts, gaps included
W_REGION = 10.0             # per mm that a part reaches outside its block's region
W_OVERLAP = 0.4             # per mm2 that two regions overlap
JOBS = max(1, (os.cpu_count() or 4) - 2)    # runs going at the same time


def main():
    random.seed(1)
    worker = '--worker' in sys.argv         # one run, started by the main process: seed and result file follow
    if worker:
        w_seed, w_out = int(sys.argv[sys.argv.index('--worker') + 1]), sys.argv[sys.argv.index('--worker') + 2]
        runs = 1
    else:
        runs = next((int(a) for a in sys.argv[1:] if a.isdigit()), 8)
    board = pcbnew.LoadBoard(PLACED)
    tracks = list(board.GetTracks())
    zones = list(board.Zones())
    holes = {fp.GetReference(): fp for fp in board.GetFootprints() if fp.GetReference().startswith('H')}
    names = {fp.GetReference(): fp.GetFPID().GetUniStringLibItemName() for fp in board.GetFootprints()}
    pl = pp.Placer(board)
    parts = pl.parts
    refs = sorted(parts)
    fixed = {r for r in refs if r in ANCHORS or r in FIXED_EXTRA or r in pp.BUCK_CELLS}
    mov = [r for r in refs if r not in fixed]

    OFF, BOX, CEN = {}, {}, {}
    for r in refs:
        p = parts[r]
        OFF[r] = {rot: [rot_xy(px, py, rot) for _, _, px, py in p.pads] for rot in (0, 90, 180, 270)}
        BOX[r] = {rot: rot_box(p.box, rot) for rot in (0, 90, 180, 270)}
        CEN[r] = {rot: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for rot, b in BOX[r].items()}
    X = {r: parts[r].old[0] for r in refs}
    Y = {r: parts[r].old[1] for r in refs}
    R = {r: int(round(parts[r].old[2])) % 360 for r in refs}
    netpads = {}
    for r in refs:
        for i, (num, net, _, _) in enumerate(parts[r].pads):
            if net:
                netpads.setdefault(net, []).append((r, i))

    def pads_on(r, net):
        return [(r, i) for i, (_, n, _, _) in enumerate(parts[r].pads) if n == net]

    def other_net(r, net):
        return next((n for _, n, _, _ in parts[r].pads if n and n != net), None)

    def two_pin(r):
        return parts[r].npins == 2

    # ---- what is scored
    terms = []              # (kind, weight, data, label)
    power = set()
    for sw in sorted(n for n in netpads if n.endswith('_SW')):
        on = {r for r, _ in netpads[sw]}
        ic = next((r for r in on if parts[r].npins >= 3), None)
        dio = next((r for r in on if two_pin(r) and other_net(r, sw) == 'GND'), None)
        ind = next((r for r in on if two_pin(r) and other_net(r, sw) in RAILS), None)
        if not (ic and dio and ind):
            continue
        out = other_net(ind, sw)
        vin = next(n for _, n, _, _ in parts[ic].pads if n in RAILS and n != out)
        cin = [r for r in refs if r[0] == 'C' and two_pin(r) and pads_on(r, vin) and pads_on(r, 'GND') and pl.owner.get(r) == ic]
        cout = [r for r in refs if r[0] == 'C' and two_pin(r) and pads_on(r, out) and pads_on(r, 'GND') and pl.owner.get(r) == ic]
        big = sorted(cin, key=lambda r: -(parts[r].box[2] - parts[r].box[0]))
        for c in big:
            terms.append(('loop', 30.0, [pads_on(c, vin), pads_on(ic, vin), pads_on(ic, sw), pads_on(dio, sw), pads_on(dio, 'GND'), pads_on(c, 'GND')], 'loops'))
            terms.append(('pair', 20.0, (pads_on(c, vin), pads_on(ic, vin)), 'loops'))      # input capacitor at the VIN pin
        for c in cout:
            terms.append(('loop', 15.0, [pads_on(ic, sw), pads_on(ind, sw), pads_on(ind, out), pads_on(c, out), pads_on(c, 'GND'), pads_on(dio, 'GND')], 'loops'))
            terms.append(('pair', 10.0, (pads_on(c, out), pads_on(ind, out)), 'loops'))     # output capacitor at the inductor
        # the switch node itself: inductor and diode pad to pad with the SW pin, bootstrap capacitor across BOOT and SW
        terms.append(('pair', 25.0, (pads_on(ic, sw), pads_on(ind, sw)), 'loops'))
        terms.append(('pair', 25.0, (pads_on(ic, sw), pads_on(dio, sw)), 'loops'))
        boot = [r for r in on if r[0] == 'C' and two_pin(r) and other_net(r, sw) not in RAILS and other_net(r, sw) != 'GND' and pads_on(ic, other_net(r, sw))]
        for c in boot:
            terms.append(('pair', 25.0, (pads_on(c, other_net(c, sw)), pads_on(ic, other_net(c, sw))), 'loops'))
            terms.append(('pair', 12.0, (pads_on(c, sw), pads_on(ic, sw)), 'loops'))
        gnd = [pads_on(c, 'GND') for c in big[:2]] + [pads_on(dio, 'GND')] + [pads_on(c, 'GND') for c in cout] + [pads_on(ic, 'GND')]
        terms.append(('loop', 10.0, gnd, 'loops'))
        power |= {ic, dio, ind} | set(cin) | set(cout) | set(boot)
        print('regulator %s: switch node %s, diode %s, inductor %s, boot %s, in %s (%s), out %s (%s)' % (ic, sw, dio, ind, ' '.join(boot), vin, ' '.join(big), out, ' '.join(cout)))
    for net, pads in netpads.items():
        if net == 'GND':
            continue
        if net in RAILS or net.endswith('_SW'):
            if re.match(r'V(BAT|IGN)_', net) or net.endswith('_SW'):
                # vehicle-side current path: the series parts on it (diode, transistor) pad to pad, whatever
                # else hangs on the net (clamps, small capacitors, dividers) pulled in more lightly
                series = sorted({r for r, _ in pads if r[0] in 'FDQ' and not DIVIDER.search(' '.join(n for _, n, _, _ in parts[r].pads))})
                for i, a in enumerate(series):
                    for b in series[i + 1:]:
                        if parts[a].npins <= 3 and parts[b].npins <= 3 or 'F' in (a[0], b[0]) or 'Q' in (a[0], b[0]):
                            terms.append(('pair', 6.0, (pads_on(a, net), pads_on(b, net)), 'chains'))
                terms.append(('hp', 1.0, pads, 'chains'))
                power |= {r for r, _ in pads if not r.startswith(('J', 'F'))}
            continue
        if len(pads) > 1:
            terms.append(('hp', 3.0 if HIZ.match(net) else 1.0, pads, 'nets'))
    for r in refs:
        own = pl.owner.get(r)
        if own and pl.is_decoupling(r) and r not in power:
            rail = next(n for _, n, _, _ in parts[r].pads if n in RAILS)
            pin = pp.PIN.get(r)
            a = [(own, i) for i, (num, n, _, _) in enumerate(parts[own].pads) if n == rail and (pin is None or num == pin)]
            g = pads_on(own, 'GND')
            if a:
                terms.append(('pair', 3.0, (pads_on(r, rail), a), 'caps'))
            if g:
                terms.append(('pair', 1.5, (pads_on(r, 'GND'), g), 'caps'))
    at_pin = {}
    for net, pads in netpads.items():  # a divider belongs to the pin it feeds, not to the rail it measures
        if not DIVIDER.search(net):
            continue
        ics = sorted({r for r, _ in pads if parts[r].npins >= 3})
        if len(ics) != 1:
            continue
        pin = pads_on(ics[0], net)
        for r in sorted({r for r, _ in pads if two_pin(r)}):
            terms.append(('pair', 15.0, (pads_on(r, net), pin), 'dividers'))
            at_pin[r] = ics[0]
        print('divider %s: %s at %s' % (net, ' '.join(sorted(r for r in at_pin if at_pin[r] == ics[0] and pads_on(r, net))), ics[0]))
    for rf in RF:                       # nothing should have to cross an antenna line
        if rf not in netpads or len(netpads[rf]) < 2:
            continue
        for net, pads in netpads.items():
            if net != 'GND' and net not in RF and 1 < len(pads) <= 6 and net not in RAILS:
                terms.append(('cross', 40.0, (netpads[rf], pads), 'crossing'))
    noisy = sorted({r for n in netpads if n.endswith('_SW') for r, _ in netpads[n] if parts[r].npins >= 3 or r[0] in 'LD'})
    for q, dist in QUIET.items():
        for n in noisy:
            if q in parts:
                terms.append(('quiet', 6.0, (q, n, dist), 'quiet'))
    noisy_set = set(noisy)
    for j in refs:
        if j.startswith('J') and 'U22' in parts:
            terms.append(('quiet', 6.0, ('U22', j, IMU_FROM_CONNECTORS), 'quiet'))
    inds = sorted(r for r in noisy_set if r.startswith('L'))
    for a in inds:
        for b in inds:
            if a < b:
                terms.append(('quiet', 6.0, (a, b, INDUCTORS_APART), 'quiet'))
    for r, pt in pp.HINTS.items():
        if r in parts and r.startswith('TP'):
            terms.append(('hint', 1.0, (r, pt), 'nets'))
    want = {r: GAP_LEADLESS if LEADLESS.search(names.get(r, '')) else GAP_POWER if r in power else GAP for r in refs}

    of = {r: [] for r in refs}
    for k, (kind, w, data, _) in enumerate(terms):
        if kind == 'hp':
            rs = {r for r, _ in data}
        elif kind == 'pair':
            rs = {r for r, _ in data[0] + data[1]}
        elif kind == 'loop':
            rs = {r for g in data for r, _ in g}
        elif kind == 'quiet':
            rs = {data[0], data[1]}
        elif kind == 'cross':
            rs = {r for r, _ in data[0] + data[1]}
        else:
            rs = {data[0]}
        for r in rs:
            of[r].append(k)

    def pos(r, i):
        o = OFF[r][R[r]][i]
        return X[r] + o[0], Y[r] + o[1]

    def centre(r):
        c = CEN[r][R[r]]
        return X[r] + c[0], Y[r] + c[1]

    def term(k):
        kind, w, data, _ = terms[k]
        if kind == 'hp':
            xs, ys = zip(*(pos(r, i) for r, i in data))
            return w * (max(xs) - min(xs) + max(ys) - min(ys))
        if kind == 'pair':
            pa = [pos(r, i) for r, i in data[0]]
            pb = [pos(r, i) for r, i in data[1]]
            return w * min(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a in pa for b in pb)
        if kind == 'loop':
            pts = []
            for g in data:
                ps = [pos(r, i) for r, i in g]
                pts.append((sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps)))
            return w * sum(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(pts, pts[1:] + pts[:1]))
        if kind == 'cross':
            line = [pos(r, i) for r, i in data[0]]
            a = min(line)
            b = max(line)
            dx, dy = b[0] - a[0], b[1] - a[1]
            L2 = dx * dx + dy * dy
            if L2 < 0.01:
                return 0.0
            sides = set()
            for r, i in data[1]:
                p = pos(r, i)
                t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2
                d = ((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / math.sqrt(L2)
                if -0.1 < t < 1.1 and abs(d) < 8.0:
                    sides.add(d > 0)
            return w if len(sides) == 2 else 0.0
        if kind == 'quiet':
            a, b = centre(data[0]), centre(data[1])
            return w * max(0.0, data[2] - math.hypot(a[0] - b[0], a[1] - b[1])) ** 2
        c = centre(data[0])
        return w * (abs(c[0] - data[1][0]) + abs(c[1] - data[1][1]))

    def rect(r):
        b = BOX[r][R[r]]
        return X[r] + b[0], Y[r] + b[1], X[r] + b[2], Y[r] + b[3]

    CROWD = [300.0]
    hole_rects = [(x - pp.HOLE_KEEP, y - pp.HOLE_KEEP, x + pp.HOLE_KEEP, y + pp.HOLE_KEEP) for x, y in pp.HOLES]
    hole_rects += list(pp.CHANNELS)
    rects = {r: rect(r) for r in refs}

    def crowd(r, rc):
        pen = 0.0
        g0 = want[r]
        for o, q in rects.items():
            if o is r or o == r:
                continue
            g = g0 if g0 > want[o] else want[o]
            if rc[0] - q[2] >= g or q[0] - rc[2] >= g or rc[1] - q[3] >= g or q[1] - rc[3] >= g:
                continue
            pen += g - max(rc[0] - q[2], q[0] - rc[2], rc[1] - q[3], q[1] - rc[3])
        for q in hole_rects:
            s = max(rc[0] - q[2], q[0] - rc[2], rc[1] - q[3], q[1] - rc[3])
            if s < 0:
                pen += -s
        return CROWD[0] * pen

    # ---- hard limits
    board_lim = (EDGE, EDGE, W - EDGE, H - EDGE)
    wall = pp.GAP_W + 1.2                   # the gap and its row of ground vias
    keep_out = (pp.DIRTY[0] - 1, pp.DIRTY[1] - wall, pp.DIRTY[2] + wall, pp.DIRTY[3] + 1)
    blk_of = {r: (None if r in at_pin else pl.block.get(r)) for r in mov}     # divider parts: no block, pulled to their pin
    is_dirty = {r: blk_of[r] in pp.DIRTY_BLOCKS for r in mov}

    def apart(rc, k):
        return rc[0] >= k[2] or rc[2] <= k[0] or rc[1] >= k[3] or rc[3] <= k[1]

    def inside(rc, a):
        return rc[0] >= a[0] and rc[1] >= a[1] and rc[2] <= a[2] and rc[3] <= a[3]

    def allowed(r, rc):
        if is_dirty[r]:
            return inside(rc, pp.DIRTY_AREA)
        return inside(rc, board_lim) and apart(rc, keep_out)

    # ---- soft regions, one per block outside the unfiltered corner
    blocks = sorted({b for b in blk_of.values() if b and b not in pp.DIRTY_BLOCKS}, key=str)
    members = {b: [r for r in mov if blk_of[r] == b] for b in blocks}
    REG, REGR, SMALLEST = {}, {}, {}

    def reg_set(b, v):
        """Take the region if it lies on the board and clear of the unfiltered corner."""
        cx, cy, w, h = v
        if w < SMALLEST[b] or h < SMALLEST[b] or w > board_lim[2] - board_lim[0] or h > board_lim[3] - board_lim[1]:
            return False
        cx = min(max(cx, board_lim[0] + w / 2), board_lim[2] - w / 2)
        cy = min(max(cy, board_lim[1] + h / 2), board_lim[3] - h / 2)
        q = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        if not apart(q, keep_out):
            return False
        REG[b], REGR[b] = [cx, cy, w, h], q
        return True

    for b in blocks:
        dims = [(BOX[r][0][2] - BOX[r][0][0] + 2 * want[r], BOX[r][0][3] - BOX[r][0][1] + 2 * want[r]) for r in members[b]]
        area = PACK * sum(w * h for w, h in dims)
        SMALLEST[b] = max(max(d) for d in dims) + 1.0
        seed = AREAS.get(b)
        if seed:
            cx, cy = (seed[0] + seed[2]) / 2, (seed[1] + seed[3]) / 2
            asp = min(2.5, max(0.4, (seed[2] - seed[0]) / (seed[3] - seed[1])))
        else:
            cx = sum(X[r] + CEN[r][R[r]][0] for r in members[b]) / len(members[b])
            cy = sum(Y[r] + CEN[r][R[r]][1] for r in members[b]) / len(members[b])
            asp = 1.0
        w = max(math.sqrt(area * asp), SMALLEST[b])
        h = max(area / w, SMALLEST[b])
        w, h = min(w, board_lim[2] - board_lim[0]), min(h, board_lim[3] - board_lim[1])
        if not reg_set(b, (cx, cy, w, h)):
            # the starting point reaches into the unfiltered corner: slide it right, then up, until it is clear
            for step in range(1, 200):
                if reg_set(b, (cx + step, cy, w, h)) or reg_set(b, (cx, cy - step, w, h)):
                    break
            else:
                raise SystemExit('no room on the board for the region of block %s' % (b,))

    def reg_pen(r, rc):
        b = blk_of.get(r)
        if b not in REGR:
            return 0.0
        q = REGR[b]
        d = 0.0
        if rc[0] < q[0]:
            d += q[0] - rc[0]
        if rc[2] > q[2]:
            d += rc[2] - q[2]
        if rc[1] < q[1]:
            d += q[1] - rc[1]
        if rc[3] > q[3]:
            d += rc[3] - q[3]
        return W_REGION * d

    def reg_overlap(b):
        q = REGR[b]
        a = 0.0
        for o, p in REGR.items():
            if o != b:
                ox, oy = min(q[2], p[2]) - max(q[0], p[0]), min(q[3], p[3]) - max(q[1], p[1])
                if ox > 0 and oy > 0:
                    a += ox * oy
        return W_OVERLAP * a

    for r in mov:
        if allowed(r, rects[r]):
            continue
        # not where it may be (first placement had no room, or the part now belongs elsewhere): start it in the
        # middle of its region and let the search push the crowd apart
        q = pp.DIRTY_AREA if is_dirty[r] else REGR.get(blk_of[r], board_lim)
        for attempt in range(400):
            spread = 3 + attempt / 10.0
            cx, cy = (q[0] + q[2]) / 2 + random.uniform(-spread, spread), (q[1] + q[3]) / 2 + random.uniform(-spread, spread)
            c = CEN[r][R[r]]
            X[r], Y[r] = round((cx - c[0]) / 0.05) * 0.05, round((cy - c[1]) / 0.05) * 0.05
            if allowed(r, rect(r)):
                break
        else:
            raise SystemExit('no allowed starting spot for %s' % r)
        rects[r] = rect(r)

    def total():
        by = {}
        for k in range(len(terms)):
            by[terms[k][3]] = by.get(terms[k][3], 0.0) + term(k)
        by['room'] = sum(crowd(r, rects[r]) for r in refs) / 2
        by['blocks'] = sum(reg_pen(r, rects[r]) for r in mov) + sum(reg_overlap(b) for b in blocks) / 2
        return sum(by.values()), by

    CROWD[0] = 400.0
    start = (dict(X), dict(Y), dict(R), {b: list(v) for b, v in REG.items()})
    c0, by0 = total()
    print('%d parts, %d free to move, %d scored items' % (len(refs), len(mov), len(terms)))
    print('before: %.0f  ' % c0 + '  '.join('%s %.0f' % kv for kv in sorted(by0.items())))
    same = {}
    for r in mov:
        same.setdefault(tuple(round(v, 2) for v in parts[r].box), []).append(r)
    def anneal(seed):
        random.seed(seed)
        X.update(start[0]); Y.update(start[1]); R.update(start[2])
        for b0, v in start[3].items():
            reg_set(b0, v)
        for r in refs:
            rects[r] = rect(r)
        n = ITER * len(mov)
        t0 = time.time()
        for it in range(n):
            f = it / n
            temp = 40.0 * (0.001 ** f)
            if it % 2000 == 0:
                CROWD[0] = 20.0 * (20.0 ** min(1.0, f * 1.6))    # crowding costs little at first, the full price later
            sig = 6.0 * (0.03 ** f)
            if blocks and random.random() < 0.03:       # move or reshape one block's region
                b0 = random.choice(blocks)
                was = list(REG[b0])
                before = sum(reg_pen(g, rects[g]) for g in members[b0]) + reg_overlap(b0)
                if random.random() < 0.7:
                    new = (was[0] + random.gauss(0, 2 * sig), was[1] + random.gauss(0, 2 * sig), was[2], was[3])
                else:
                    k = math.exp(random.gauss(0, 0.15))
                    new = (was[0], was[1], was[2] * k, was[3] / k)
                if not reg_set(b0, new):
                    continue
                d = sum(reg_pen(g, rects[g]) for g in members[b0]) + reg_overlap(b0) - before
                if d > 0 and random.random() >= math.exp(-d / temp):
                    reg_set(b0, was)
                continue
            r = random.choice(mov)
            m = random.random()
            group = [r]
            old = [(X[r], Y[r], R[r])]
            if m < 0.6:
                X[r] = round((X[r] + random.gauss(0, sig)) / 0.05) * 0.05
                Y[r] = round((Y[r] + random.gauss(0, sig)) / 0.05) * 0.05
            elif m < 0.8:
                c = centre(r)
                R[r] = random.choice([a for a in (0, 90, 180, 270) if a != R[r]])
                n2 = CEN[r][R[r]]
                X[r], Y[r] = round((c[0] - n2[0]) / 0.05) * 0.05, round((c[1] - n2[1]) / 0.05) * 0.05
            elif m < 0.9:
                o = random.choice(same[tuple(round(v, 2) for v in parts[r].box)])
                if o == r:
                    continue
                group.append(o)
                old.append((X[o], Y[o], R[o]))
                X[r], Y[r], R[r], X[o], Y[o], R[o] = X[o], Y[o], R[o], X[r], Y[r], R[r]
            else:                       # jump next to something it connects to
                ks = [k for k in of[r] if terms[k][0] in ('hp', 'pair')]
                if not ks:
                    continue
                d = terms[random.choice(ks)][2]
                cand = [q for q in (d if isinstance(d, list) else d[0] + d[1]) if q[0] != r]
                if not cand:
                    continue
                tx, ty = pos(*random.choice(cand))
                c = CEN[r][R[r]]
                X[r] = round((tx + random.uniform(-3, 3) - c[0]) / 0.05) * 0.05
                Y[r] = round((ty + random.uniform(-3, 3) - c[1]) / 0.05) * 0.05
            ks = set()
            ok = True
            before = 0.0
            for g, (ox, oy, orot) in zip(group, old):
                if not allowed(g, rect(g)):
                    ok = False
                ks.update(of[g])
            if ok:
                after = sum(term(k) for k in ks)
                new = [(X[g], Y[g], R[g]) for g in group]
                for g, (ox, oy, orot) in zip(group, old):
                    X[g], Y[g], R[g] = ox, oy, orot
                before = sum(term(k) for k in ks) + sum(crowd(g, rects[g]) + reg_pen(g, rects[g]) for g in group)
                for g, (nx, ny, nr) in zip(group, new):
                    X[g], Y[g], R[g] = nx, ny, nr
                keep = {g: rects[g] for g in group}
                for g in group:
                    rects[g] = rect(g)
                after += sum(crowd(g, rects[g]) + reg_pen(g, rects[g]) for g in group)
                d = after - before
                if d <= 0 or random.random() < math.exp(-d / temp):
                    continue
                for g in group:
                    rects[g] = keep[g]
            for g, (ox, oy, orot) in zip(group, old):
                X[g], Y[g], R[g] = ox, oy, orot
        CROWD[0] = 400.0
        c, by = total()
        return c, by, time.time() - t0

    def line(k, c, by, secs):
        return 'run %d: %.0f  ' % (k + 1, c) + '  '.join('%s %.0f' % kv for kv in sorted(by.items())) + '  (%.0f s)' % secs

    if worker:
        c, by, secs = anneal(w_seed)
        json.dump({'c': c, 'by': by, 'secs': secs, 'X': X, 'Y': Y, 'R': R, 'REG': [REG[b0] for b0 in blocks]}, open(w_out, 'w'))
        return
    best = None
    tmp = tempfile.mkdtemp(prefix='optimize_pcb_')
    waiting, going, t_all = list(range(runs)), [], time.time()
    while waiting or going:
        while waiting and len(going) < JOBS:
            k = waiting.pop(0)
            out = os.path.join(tmp, 'run%d.json' % k)
            err = open(os.path.join(tmp, 'run%d.err' % k), 'w')
            going.append((k, out, err, subprocess.Popen([sys.executable, os.path.abspath(__file__), '--worker', str(1000 + k), out],
                                                        stdout=subprocess.DEVNULL, stderr=err)))
        time.sleep(1.0)
        for job in list(going):
            k, out, err, proc = job
            if proc.poll() is None:
                continue
            going.remove(job)
            err.close()
            if proc.returncode != 0 or not os.path.exists(out):
                print('run %d failed:' % (k + 1), open(err.name).read()[-600:])
                continue
            res = json.load(open(out))
            print(line(k, res['c'], res['by'], res['secs']), flush=True)
            if best is None or res['c'] < best[0]:
                best = (res['c'], res['X'], res['Y'], res['R'], res['by'], res['REG'])
    if runs:
        print('%d runs, %d at a time, %.0f s in all' % (runs, min(runs, JOBS), time.time() - t_all))
    if best is None:                    # 0 runs: only settle the placement as it is
        c, by = total()
        best = (c, dict(X), dict(Y), dict(R), by, [REG[b0] for b0 in blocks])
    c, bx, by_, br, parts_cost, breg = best
    X.update(bx); Y.update(by_); R.update(br)
    for b0, v in zip(blocks, breg):
        reg_set(b0, v)
    for r in refs:
        rects[r] = rect(r)
    # settle: any part still too close to another moves to the best nearby spot where it fits, any rotation
    CROWD[0] = 1e5
    for sweep in range(6):
        crowded = sorted((r for r in mov if crowd(r, rects[r]) > 0), key=lambda r: (parts[r].box[2] - parts[r].box[0]) * (parts[r].box[3] - parts[r].box[1]))
        if not crowded:
            break
        for r in crowded:
            if crowd(r, rects[r]) <= 0:
                continue
            ox, oy, orot = X[r], Y[r], R[r]
            c0 = centre(r)
            best_here = None
            for ring in range(0, 161):
                rad = ring * 0.1
                for k in range(max(1, int(rad * 6))):
                    ang = 2 * math.pi * k / max(1, int(rad * 6))
                    for rot in (0, 90, 180, 270):
                        R[r] = rot
                        cc = CEN[r][rot]
                        X[r] = round((c0[0] + rad * math.cos(ang) - cc[0]) / 0.05) * 0.05
                        Y[r] = round((c0[1] + rad * math.sin(ang) - cc[1]) / 0.05) * 0.05
                        rc = rect(r)
                        if not allowed(r, rc) or crowd(r, rc) > 0:
                            continue
                        v = sum(term(k2) for k2 in of[r]) + reg_pen(r, rc)
                        if best_here is None or v < best_here[0]:
                            best_here = (v, X[r], Y[r], rot)
                if best_here and ring % 10 == 9:
                    break
            if best_here:
                _, X[r], Y[r], R[r] = best_here
            else:
                if sweep == 0:
                    X[r], Y[r], R[r] = ox, oy, orot
                    print('  no spot for %s: block %s, centre %.1f %.1f, crowding by %s' % (r, blk_of[r], c0[0], c0[1], ' '.join(o for o, q in rects.items() if o != r and not (rects[r][0] - q[2] >= 0.3 or q[0] - rects[r][2] >= 0.3 or rects[r][1] - q[3] >= 0.3 or q[1] - rects[r][3] >= 0.3))))
                X[r], Y[r], R[r] = ox, oy, orot
            rects[r] = rect(r)
    left = sorted(r for r in mov if crowd(r, rects[r]) > 0)
    CROWD[0] = 400.0
    c, parts_cost = total()
    if left:
        print('still crowded after settling:', ' '.join(left))
    for b0 in blocks:
        q = REGR[b0]
        out = sorted(r for r in members[b0] if reg_pen(r, rects[r]) > 0)
        print('  region %-16s %5.1f %5.1f to %5.1f %5.1f, %2d parts%s' % (b0, q[0], q[1], q[2], q[3], len(members[b0]), (', outside it: ' + ' '.join(out)) if out else ''))
    turned = [r for r in mov if R[r] != int(round(parts[r].old[2])) % 360]
    print('best: %.0f.  %d parts turned, room left to settle: %.2f mm' % (c, len(turned), parts_cost['room'] / 400.0))
    if '--dry' in sys.argv:
        return
    for r in refs:
        parts[r].pos = (X[r], Y[r], R[r])
    pl.moves = []
    pl.apply()
    for t in tracks:
        board.Remove(t)
    for z in zones:
        board.Remove(z)
    pp.add_holes(board, holes)
    pcbnew.SaveBoard(PLACED, board)
    print('saved', os.path.basename(PLACED), '(no tracks, no zones)')


if __name__ == '__main__':
    main()

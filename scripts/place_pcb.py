"""Place the footprints of e39logger.kicad_pcb.  Works on the existing board: it moves footprints
(and adds any that design.py has and the board lacks), it does not rebuild the board, so tracks
and anything drawn by hand are kept.  The rules it follows are in docs/layout-rules.md.

How it places:
  1. ANCHORS: connectors, modules and the main power parts get fixed positions (the floor plan).
  2. Cells: the two buck regulators, the antenna lines and the processor decoupling are placed
     part by part at fixed offsets from their IC, so the switching loops and RF lines come out
     the same every time.
  3. RIGID: clusters the owner placed and routed by hand are moved as one piece, tracks included.
  4. Every other part goes to the free spot, inside the area of its block, that gives the shortest
     connections to parts already placed.  Decoupling capacitors go first and are pulled to the
     supply pin AND the ground pin of their IC.  High-impedance and RF nets pull three times as
     hard as ordinary signals.
  5. HINTS pull a part towards a point, for parts that would otherwise drift along a long net.

All coordinates are mm from the top-left board corner.  Rotation is KiCad's (counter-clockwise).
Run with KiCad's bundled python:  python place_pcb.py [--force] [--dry]
  --force  run even though the board already has routing beyond the hand-routed clusters
  --dry    report only, do not save
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import design
import schgen

STOCK = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
X0, Y0 = 100.0, 60.0
W, H = 120.0, 74.0
EDGE = 1.0          # courtyard to board edge, for parts that are not edge connectors
GAP = 0.3           # between courtyards of parts placed automatically
GROUND = {'GND'}
RAILS = set(design.RAILS)
# Unfiltered zone (owner's rule, 2026-12-12): the power header and everything on the car's 12 V before the
# limiters sits in this corner.  gap_pcb.py draws the isolation gap along its two inner sides, GAP_W wide,
# with ground vias on the far side.  No other block's area reaches into it.
DIRTY = (0.0, 40.0, 46.0, H)        # x0, y0, x1, y1
GAP_W = 1.0
DIRTY_AREA = (13.9, 41, 45, 73)     # where the parts of the unfiltered blocks may sit: a hard limit
DIRTY_BLOCKS = {('power', 0), ('buses', 2)}
# Strips kept free of parts so that tracks can leave fine-pitch pin rows (found by routing: with parts in them the
# router could not join the clock chip under the processor, nor the USB socket's pins).  x0, y0, x1, y1
CHANNELS = [(50.0, 24.2, 70.0, 28.4),       # below the processor module's bottom pin row
            (46.3, 7.5, 50.3, 24.2),        # beside its left pin column, below its two decoupling capacitors
            (69.8, 9.0, 73.8, 24.2),        # beside its right pin column, below the sense dividers at IO1 and IO2
            (106.6, 40.3, 111.4, 51.0)]     # between the modem and the USB socket
# nets where every millimetre counts: megohm divider nodes, feedback and timing pins, RF, reset
HIZ = re.compile(r'.*_(DIV|FB|SS|RT|BOOT)$|^BUS_REF1?$|^ESP_EN$|^GPS_(RF|ANT|BIAS|VRF)$|^LTE_(RF|ANT)$|^(LIM|IGL)_GS?$|^MUX_PR1$|^MMC_(CLK_R|VDDI)$')

HOLES = [(4, 4), (116, 4), (4, 70), (116, 70)]      # M3 mounting holes
HOLE_KEEP = 3.6                                     # half-width of the square kept free around each

# ref: (rotation, {how to position}).  Keys: at=(x, y) puts the footprint origin there;
# cx/cy put the courtyard centre; left/right/top/bottom put that courtyard side.
ANCHORS = {
    # left edge: bus header at the top, power header at the bottom (owner's placement, 2026-12-12), far apart.
    # The fuses are inline in the car's wiring, not on the board.
    'J8': (90, dict(left=0, top=12)),
    'J1': (90, dict(left=0, top=48.6)),
    # right edge: antenna jacks 12 mm apart (board edge is 2.4 mm beyond the centre pad) and USB
    'J3': (0, dict(at=(W - 2.4, 12))),
    'J4': (0, dict(at=(W - 2.4, 24))),
    'J6': (0, dict(at=(W - 2.4, 36))),
    'J2': (90, dict(right=W + 0.9, cy=45.6)),
    # SIM holder, push-in, card slot at the board edge.  Its shell tabs end 0.3 mm from the edge.
    'J7': (90, dict(at=(W - 7.42, 58.8))),
    'J5': (180, dict(at=(108.5, 24))),         # signal pad towards its jack: the footprint forbids tracks under the body
    # processor, storage, GPS, modem.  GPS RF_IN and the modem's antenna pad are level with their jacks.
    'U10': (0, dict(cx=60, cy=14)),             # 1 mm down from the edge: room above its IO1 and IO2 pins for the sense dividers
    'U20': (0, dict(cx=82, cy=12.5)),           # 1.5 mm right: a channel beside the processor's IO1 and IO2 pins
    'U21': (0, dict(cx=103.25, cy=8.7)),
    'U30': (270, dict(cx=94.5, cy=41.25)),     # leaves a 4.8 mm channel to the USB socket for the USB lines
    'C57': (0, dict(cx=95, cy=56.6)),          # 470 uF below the modem, between its two supply pin groups
    # everything else is placed by the search (optimize_pcb.py), from its current loops
}


def buck(u, x, y, cin1, cin2, hf, d, boot, ren, rrt, css, rfb_top, rfb_bot, l, cout1, cout2):
    """LMR14030 cell, IC at (x, y), rotation 0 (VIN left, SW top right).  The input capacitor, the IC
    and the catch diode form one tight loop above the IC: cin1 +, VIN pin, SW pin, diode, cin1 ground."""
    return {
        u: (0, dict(at=(x, y))),
        cin1: (0, dict(at=(x - 1.5, y - 6.2))),         # + at the left, ground beside the diode anode
        cin2: (180, dict(at=(x - 6.5, y - 6.2))),       # + beside cin1's +
        d: (180, dict(at=(x + 4.9, y - 6.2))),          # anode left (ground, beside cin1), cathode right (SW)
        boot: (0, dict(at=(x - 0.4, y - 3.6))),               # between BOOT (pin 1) and SW (pin 8)
        hf: (180, dict(at=(x - 5.6, y - 0.75))),        # 100 nF with its + against VIN (pin 2)
        ren: (180, dict(at=(x - 5.6, y + 0.85))),
        rrt: (180, dict(at=(x - 5.6, y + 2.45))),
        css: (270, dict(at=(x + 4.75, y + 1.3))),       # SS pad up, against pin 6
        rfb_bot: (180, dict(at=(x + 1.9, y + 4.1))),    # FB pad directly below pin 5
        rfb_top: (180, dict(at=(x + 5.1, y + 4.1))),
        l: (0, dict(at=(x + 13.0, y + 2.0))),
        cout1: (0, dict(at=(x + 21.7, y + 0.3))),       # output capacitors against the inductor's output pad
        cout2: (0, dict(at=(x + 21.7, y + 3.7))),
    }


# The two buck regulators are fixed cells again (2026-12-12): the search left their input capacitors, diode and
# inductor 6 to 13 mm from the IC.  Both face the same way: 12 V in from the left (the gap to the unfiltered
# corner is at x = 46), output to the right (modem and 3.3 V loads).  Inductor centres 17 mm apart.
CELLS = {}
CELLS.update(buck('U4', 58, 47.5, 'C22', 'C23', 'C66', 'D7', 'C28', 'R15', 'R16', 'C24', 'R17', 'R18', 'L2', 'C25', 'C26'))
CELLS.update(buck('U2', 58, 64.5, 'C8', 'C9', 'C65', 'D6', 'C27', 'R6', 'R7', 'C10', 'R8', 'R9', 'L1', 'C11', 'C12'))
BUCK_CELLS = frozenset(CELLS)
BUCK_LTE = ['U4', 'C22', 'C23', 'C66', 'D7', 'C28', 'R15', 'R16', 'C24', 'R17', 'R18', 'L2', 'C25', 'C26']
CELLS.update({
    # GPS antenna line, straight from RF_IN (108.0, 12.0) to the jack: DC block in line, bias inductor's hot pad
    # on the line itself (no stub), cold end pointing away from it
    'C51': (180, dict(at=(110.2, 12.0))),
    'L3': (270, dict(at=(111.8, 11.5))),
    # LTE antenna line, straight from the modem pad (105.5, 36.0) to the jack: shunt, series, shunt
    'C71': (270, dict(at=(109.3, 36.48))),
    'R57': (0, dict(at=(111.5, 36.0))),
    'C72': (270, dict(at=(113.6, 36.48))),
    # processor supply pin 2 (51.25, 5.86) with ground pin 1 above it: 100 nF and 22 uF stand beside the two pins
    'C42': (90, dict(at=(49.3, 5.2))),
    'C41': (90, dict(at=(46.6, 5.2))),
})

# clusters placed and routed by hand: key part, new origin of the key part, members, nets of their tracks
RIGID = []

# (sheet, section) -> (x0, y0, x1, y1): this placer keeps the automatically placed parts of a block inside.
# optimize_pcb.py takes these only as the starting point of each block's region: there the regions are sized
# from the parts, move and change shape during the search, and are soft.  Only DIRTY_AREA is a hard limit.
AREAS = {
    # floor plan: vehicle input on the left edge, limiter and both buck regulators along the bottom edge, away
    # from the motion sensor, clock, GPS and comparators (docs/layout-rules.md, reports/Mixed signal PCB layout rules.md)
    # (areas may overlap: each only bounds its own parts)
    ('power', 0): DIRTY_AREA,                  # limiter
    ('power', 'lte'): (48.5, 42, 78, 73),        # modem buck regulator
    ('power', 1): (66, 42, 104, 73),           # 3.3 V buck, always-on regulator and multiplexer
    ('power', 2): (48.5, 23.6, 92, 57.5),        # peripheral rail switch
    ('buses', 0): (35, 1, 50.2, 31),           # I-bus / K-bus receivers
    ('buses', 1): (13.9, 1, 38, 41),           # CAN
    ('buses', 2): DIRTY_AREA,                  # switched 12 V
    ('buses', 3): (13.9, 1, 42, 41),           # D-bus
    ('mcu', 0): (35, 1, 74, 34),               # processor
    ('mcu', 1): (82, 38, 119.5, 73),           # USB
    ('periph', 0): (69.9, 1, 92, 26),          # eMMC
    ('periph', 1): (90, 1, 119, 31),           # GPS and antennas
    ('periph', 3): (37, 23.6, 86, 31.2),       # FRAM and clock
    ('lte', 0): (76, 24, 119.5, 57.5),         # modem
    ('lte', 1): (70, 23.6, 94, 34),           # level shifter
}
# parts that belong with another block than the one they are listed in
BLOCK = {'C20': ('buses', 1), 'C21': ('buses', 1), 'C65': ('power', 1), 'C27': ('power', 1), 'C67': ('periph', 3), 'C68': ('periph', 0),
         'C69': ('periph', 0), 'C70': ('periph', 0), 'C73': ('lte', 0), 'C74': ('lte', 0), 'C75': ('lte', 0),
         'R19': ('power', 0), 'R22': ('buses', 1), 'R26': ('buses', 1),
         # not part of the unfiltered corner: kept on the clean side of the gap, in the regulator strip
         'D16': ('power', 'lte'), 'TP6': ('power', 'lte'), 'TP7': ('power', 'lte'), 'TP8': ('power', 'lte')}
BLOCK.update({r: ('power', 'lte') for r in BUCK_LTE})
# the IC a capacitor decouples, where design order does not say it, and the exact pin where the IC has several
OWNER = {'C65': 'U2', 'C66': 'U4', 'C20': 'U5', 'C21': 'U5', 'C67': 'U22', 'C68': 'U20', 'C69': 'U20', 'C70': 'U20', 'C45': 'U20',
         'C73': 'U30', 'C74': 'U30', 'C75': 'U30', 'C19': 'Q3', 'C4': 'Q1', 'C1': 'Q1', 'C2': 'Q1', 'C36': 'Q5', 'C37': 'Q5'}
PIN = {'C70': 'C6', 'C58': '32', 'C59': '32', 'C60': '33', 'C61': '33', 'C73': '52', 'C74': '53', 'C75': '53'}

# strong pulls towards a point
HINTS = {
    'Q2': (40, 66),                         # limiter self-test transistor: at the limiter gate, not at the processor
    'Q3': (89, 54), 'Q4': (89, 50),         # peripheral rail switch and its driver: at the 3.3 V bulk capacitors
    'U3': (88, 60.5),                       # supply multiplexer: at the buck output capacitors
    'U11': (102, 54.5),                     # USB protection: nearest free spot to the socket
    'D16': (51, 45),                        # bench-power diode from USB: at the V_LIM end, the USB end is crowded
    'R22': (17, 20), 'R26': (17, 22),       # first megohm of each bus divider: at the vehicle connector, so that
                                            # nothing beyond it carries more than microamps
    'TP6': (51, 71), 'TP7': (54.5, 71), 'TP8': (58, 71),
}


def rot_xy(x, y, rot):
    r = rot % 360
    if r == 0:
        return x, y
    if r == 90:
        return y, -x
    if r == 180:
        return -x, -y
    return -y, x


def rot_box(b, rot):
    xs, ys = zip(*(rot_xy(x, y, rot) for x in (b[0], b[2]) for y in (b[1], b[3])))
    return min(xs), min(ys), max(xs), max(ys)


class P:
    """One footprint: courtyard box and pads in its own frame, and where it has been put."""

    def __init__(self, fp):
        self.fp, self.ref = fp, fp.GetReference()
        self.old = (pcbnew.ToMM(fp.GetPosition().x) - X0, pcbnew.ToMM(fp.GetPosition().y) - Y0, fp.GetOrientationDegrees())
        fp.SetOrientationDegrees(0)
        fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        fp.BuildCourtyardCaches()
        c = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = c.BBox() if c.OutlineCount() else fp.GetBoundingBox(False)
        self.box = tuple(pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
        self.pads = [(p.GetNumber(), p.GetNetname(), pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for p in fp.Pads()]
        self.npins = len({n for n, _, _, _ in self.pads if n})
        self.pos = None     # (x, y, rot) of the footprint origin

    def rect(self, x, y, rot):
        b = rot_box(self.box, rot)
        return x + b[0], y + b[1], x + b[2], y + b[3]

    def padpos(self, x, y, rot):
        for num, net, px, py in self.pads:
            dx, dy = rot_xy(px, py, rot)
            yield num, net, x + dx, y + dy


def overlap(a, b, gap):
    return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


class Placer:
    def __init__(self, board):
        self.board = board
        self.parts = {}
        for fp in board.GetFootprints():
            if fp.GetReference().startswith('H'):
                continue
            self.parts[fp.GetReference()] = P(fp)
        self.rects = [(x - HOLE_KEEP, y - HOLE_KEEP, x + HOLE_KEEP, y + HOLE_KEEP) for x, y in HOLES]
        self.netpads = {}      # net -> [(x, y, ref, pad number)] of placed pads
        # design order, block and "owner" (the IC a part was listed after) of every part
        self.order, self.block, self.owner = {}, {}, {}
        i = 0
        for sh in design.d.sheets:
            sec, last_ic = -1, None
            for e in sh.entries:
                if isinstance(e, tuple):
                    sec, last_ic = sec + 1, None
                    continue
                if e.ref not in self.parts:
                    continue
                self.order[e.ref] = i
                self.block[e.ref] = BLOCK.get(e.ref, (sh.name, max(sec, 0)))
                i += 1
                if self.parts[e.ref].npins >= 3:
                    last_ic = e.ref
                else:
                    self.owner[e.ref] = last_ic
        self.owner.update(OWNER)

    def is_decoupling(self, ref):
        p = self.parts[ref]
        nets = {n for _, n, _, _ in p.pads}
        return ref.startswith('C') and p.npins == 2 and 'GND' in nets and bool(nets & RAILS)

    def put(self, ref, x, y, rot):
        p = self.parts[ref]
        p.pos = (x, y, rot)
        self.rects.append(p.rect(x, y, rot))
        for num, net, px, py in p.padpos(x, y, rot):
            if net:
                self.netpads.setdefault(net, []).append((px, py, ref, num))

    def anchor(self, ref, rot, how):
        p = self.parts[ref]
        b = rot_box(p.box, rot)
        if 'at' in how:
            x, y = how['at']
        else:
            x = how['cx'] - (b[0] + b[2]) / 2 if 'cx' in how else how['left'] - b[0] if 'left' in how else how['right'] - b[2]
            y = how['cy'] - (b[1] + b[3]) / 2 if 'cy' in how else how['top'] - b[1] if 'top' in how else how['bottom'] - b[3]
        rc = p.rect(x, y, rot)
        for o in self.rects:
            if overlap(rc, o, 0.0):
                print('  note: fixed part %s overlaps something already placed' % ref)
                break
        self.put(ref, x, y, rot)

    def targets(self, ref):
        """[(pad index, weight, [(x, y)] candidates to be near)] for a part not yet placed."""
        p = self.parts[ref]
        out = []
        own = self.owner.get(ref)
        dec = self.is_decoupling(ref)
        for i, (num, net, px, py) in enumerate(p.pads):
            if not net:
                continue
            placed = self.netpads.get(net, [])
            if net in GROUND:
                # a decoupling capacitor's ground pad belongs at a ground pin of its IC
                if dec and own:
                    pts = [(x, y) for x, y, r, n in placed if r == own]
                    if pts:
                        out.append((i, 0.5, pts))
            elif net in RAILS:
                pts = [(x, y) for x, y, r, n in placed if r == own and (ref not in PIN or n == PIN[ref])]
                if not pts:
                    pts = [(x, y) for x, y, r, n in placed if self.block.get(r) == self.block.get(ref)]
                if pts:
                    out.append((i, 2.0 if dec else 0.6, pts))
            elif placed:
                out.append((i, 3.0 if HIZ.match(net) else 1.0, [(x, y) for x, y, r, n in placed]))
        if ref in HINTS:
            out.append((None, 5.0, [HINTS[ref]]))
        return out

    def place(self, ref):
        p = self.parts[ref]
        tg = [t for t in self.targets(ref)]
        main = [t for t in tg if t[1] >= 0.6] or tg
        area = AREAS.get(self.block.get(ref)) if self.block.get(ref) else None
        lim = area or (EDGE, EDGE, W - EDGE, H - EDGE)
        lim = (max(lim[0], EDGE), max(lim[1], EDGE), min(lim[2], W - EDGE), min(lim[3], H - EDGE))
        if not tg:              # nothing placed yet pulls on it: the middle of its area will do
            tg = main = [(None, 1.0, [((lim[0] + lim[2]) / 2, (lim[1] + lim[3]) / 2)])]
        # start the search at the weighted mean of the nearest target points, pulled inside the area
        sw = sum(w for _, w, _ in main)
        cx = min(max(sum(w * pts[0][0] for _, w, pts in main) / sw, lim[0]), lim[2])
        cy = min(max(sum(w * pts[0][1] for _, w, pts in main) / sw, lim[1]), lim[3])
        best = None
        found = 0
        step = 0.25
        r = 0.0
        while r <= 70 and (found < 80 or r < 3):
            n = int(round(r / step))
            ring = [(0, 0)] if n == 0 else [(i, s * n) for i in range(-n, n + 1) for s in (-1, 1)] + [(s * n, i) for i in range(-n + 1, n) for s in (-1, 1)]
            for ix, iy in ring:
                for rot in (0, 90, 180, 270):
                    b = rot_box(p.box, rot)
                    ccx, ccy = cx + ix * step, cy + iy * step       # courtyard centre
                    x, y = ccx - (b[0] + b[2]) / 2, ccy - (b[1] + b[3]) / 2
                    rc = (x + b[0], y + b[1], x + b[2], y + b[3])
                    if rc[0] < lim[0] or rc[1] < lim[1] or rc[2] > lim[2] or rc[3] > lim[3]:
                        continue
                    if any(overlap(rc, o, GAP) for o in self.rects):
                        continue
                    found += 1
                    cost = 0.0
                    for i, w, pts in tg:
                        if i is None:
                            ax, ay = ccx, ccy
                        else:
                            dx, dy = rot_xy(p.pads[i][2], p.pads[i][3], rot)
                            ax, ay = x + dx, y + dy
                        cost += w * min(abs(ax - tx) + abs(ay - ty) for tx, ty in pts)
                    if best is None or cost < best[0] - 1e-9:
                        best = (cost, x, y, rot)
            r += step if r < 8 else 0.5
        if best is None and area:
            print('  note: no room for %s in the area of its block %s, placed outside it' % (ref, self.block.get(ref)))
            self.block[ref] = None
            return self.place(ref)
        if best is None:
            raise SystemExit('no room for %s anywhere' % ref)
        self.put(ref, best[1], best[2], best[3])

    def run(self):
        for table in (ANCHORS, CELLS):
            for ref, (rot, how) in table.items():
                self.anchor(ref, rot, how)
        self.moves = []
        for key, (nx, ny), members, nets in RIGID:
            k = self.parts[key]
            dx, dy = nx - k.old[0], ny - k.old[1]
            for ref in [key] + members:
                o = self.parts[ref].old
                self.put(ref, o[0] + dx, o[1] + dy, int(round(o[2])))
            self.moves.append((nets, dx, dy))
        todo = [r for r in sorted(self.parts, key=lambda r: self.order.get(r, 999)) if self.parts[r].pos is None]
        size = lambda r: (self.parts[r].box[2] - self.parts[r].box[0]) * (self.parts[r].box[3] - self.parts[r].box[1])
        while todo:
            ready = [r for r in todo if self.targets(r)]
            if not ready:
                raise SystemExit('nothing pulls on: ' + ' '.join(todo))
            pull = lambda r: sum(w for _, w, _ in self.targets(r))
            # 1. decoupling capacitors of an IC that is in place, smallest first (it goes nearest the pin)
            dec = [r for r in ready if self.is_decoupling(r) and self.owner.get(r) and self.parts[self.owner[r]].pos]
            ics = [r for r in ready if self.parts[r].npins >= 3]
            hiz = [r for r in ready if any(HIZ.match(n) for _, n, _, _ in self.parts[r].pads if n)]
            if dec:
                pick = min(dec, key=lambda r: (self.order[self.owner[r]], size(r), self.order[r]))
            elif ics:           # 2. ICs, strongest pull first
                pick = max(ics, key=lambda r: (pull(r), -self.order[r]))
            elif hiz:           # 3. parts on high-impedance and RF nets
                pick = max(hiz, key=lambda r: (pull(r), -self.order[r]))
            else:               # 4. the rest in design order
                pick = ready[0]
            self.place(pick)
            todo.remove(pick)

    def wirelength(self):
        """Sum over nets of the minimum spanning tree length, ground and supply nets left out."""
        total = 0.0
        for net, pads in self.netpads.items():
            if net in GROUND or net in RAILS or len(pads) < 2:
                continue
            pts = [(x, y) for x, y, _, _ in pads]
            done, rest = [pts[0]], pts[1:]
            while rest:
                d, q = min((min(abs(a[0] - b[0]) + abs(a[1] - b[1]) for b in done), a) for a in rest)
                total += d
                done.append(q)
                rest.remove(q)
        return total

    def apply(self):
        for p in self.parts.values():
            x, y, rot = p.pos
            p.fp.SetOrientationDegrees(rot)
            p.fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x + X0), pcbnew.FromMM(y + Y0)))
            p.fp.BuildCourtyardCaches()
            c = p.fp.GetCourtyard(pcbnew.F_CrtYd)
            if c.OutlineCount():
                bb = c.BBox()
                got = tuple(pcbnew.ToMM(v) for v in (bb.GetLeft() - pcbnew.FromMM(X0), bb.GetTop() - pcbnew.FromMM(Y0), bb.GetRight() - pcbnew.FromMM(X0), bb.GetBottom() - pcbnew.FromMM(Y0)))
                want = p.rect(x, y, rot)
                assert max(abs(a - b) for a, b in zip(got, want)) < 0.02, (p.ref, got, want)
        for nets, dx, dy in self.moves:
            for t in self.board.GetTracks():
                if t.GetNetname() in nets:
                    t.Move(pcbnew.VECTOR2I(pcbnew.FromMM(dx), pcbnew.FromMM(dy)))


def sync(board):
    """Add the footprints design.py has and the board lacks.  Returns the references added."""
    d = design.d
    have = {fp.GetReference() for fp in board.GetFootprints()}
    sheets = {sh.name: sh for sh in d.sheets}
    nets = {n.GetNetname(): n for n in board.GetNetInfo().NetsByName().values()}
    added = []
    for ref, c in d.refs.items():
        if ref.startswith('#'):
            continue
        lib, name = c['footprint'].split(':')
        if ref in have:
            old = board.FindFootprintByReference(ref)
            if str(old.GetFPID().GetLibItemName()) == name:
                continue
            board.Remove(old)       # the design names another footprint for this part: exchange it
        folder = os.path.join(design.PROJ, 'lib', 'e39logger.pretty') if lib == 'e39logger' else os.path.join(STOCK, lib + '.pretty')
        fp = pcbnew.FootprintLoad(folder, name)
        fp.SetReference(ref)
        fp.SetValue(c['value'])
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetPath(pcbnew.KIID_PATH('/%s/%s' % (sheets[c['sheet']].uuid, schgen.uid('sym-' + ref))))
        for k, field in (('lcsc', 'LCSC'), ('mpn', 'MPN'), ('mfr', 'Manufacturer')):
            if c.get(k):
                fp.SetField(field, c[k])
        if c.get('dnp'):
            fp.SetDNP(True)
        for f in fp.GetFields():
            if f.GetName() not in ('Reference', 'Value'):
                f.SetVisible(False)
        for pad in fp.Pads():
            n = c['nets'].get(pad.GetNumber())
            if n and n != schgen.NC:
                if n not in nets:
                    nets[n] = pcbnew.NETINFO_ITEM(board, n)
                    board.Add(nets[n])
                pad.SetNet(nets[n])
        board.Add(fp)
        added.append(ref)
    return added


def outline(board):
    for dr in list(board.GetDrawings()):
        if dr.GetLayer() in (pcbnew.Edge_Cuts, pcbnew.Dwgs_User):
            board.Remove(dr)
    pts = [(X0, Y0), (X0 + W, Y0), (X0 + W, Y0 + H), (X0, Y0 + H), (X0, Y0)]
    for a, b in zip(pts, pts[1:]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
        s.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b[0]), pcbnew.FromMM(b[1])))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.1))
        board.Add(s)


def add_holes(board, existing):
    folder = os.path.join(STOCK, 'MountingHole.pretty')
    for i, (x, y) in enumerate(HOLES, 1):
        ref = 'H%d' % i
        fp = existing.get(ref)      # looked up before the board was changed: later lookups come back untyped
        if fp is None:
            fp = pcbnew.FootprintLoad(folder, 'MountingHole_3.2mm_M3')
            fp.SetReference(ref)
            fp.SetValue('M3')
            fp.SetFPID(pcbnew.LIB_ID('MountingHole', 'MountingHole_3.2mm_M3'))
            fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
            for f in fp.GetFields():
                f.SetVisible(False)
            board.Add(fp)
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x + X0), pcbnew.FromMM(y + Y0)))


def main():
    board = pcbnew.LoadBoard(BOARD)
    hand_nets = {n for _, _, _, nets in RIGID for n in nets}
    other = [t for t in board.GetTracks() if t.GetNetname() not in hand_nets]
    if (other or len(board.Zones())) and '--force' not in sys.argv:
        raise SystemExit('the board has %d tracks outside the hand-routed clusters and %d zones: placement would tear them up. Use --force to run anyway.' % (len(other), len(board.Zones())))
    holes = {fp.GetReference(): fp for fp in board.GetFootprints() if fp.GetReference().startswith('H')}
    added = sync(board)
    if added:
        print('added to the board:', ' '.join(added))
    pl = Placer(board)
    pl.run()
    print('placed %d parts on %g x %g mm, signal wire length %.0f mm' % (len(pl.parts), W, H, pl.wirelength()))
    if '--dry' in sys.argv:
        return
    pl.apply()
    outline(board)
    add_holes(board, holes)
    pcbnew.SaveBoard(BOARD, board)
    print('saved', os.path.basename(BOARD))
    # the router (route_pcb.py) starts from this copy of the placed, unrouted board
    placed = os.path.join(design.PROJ, 'archive', design.NAME + '-placed.kicad_pcb')
    os.makedirs(os.path.dirname(placed), exist_ok=True)
    import shutil
    shutil.copyfile(BOARD, placed)


if __name__ == '__main__':
    main()

"""Create e39logger.kicad_pcb from the design description: every footprint with its nets, a 6-layer
outline, and the parts loosely grouped by function inside the outline.

Each functional block (one schematic section) gets a region of the board and its parts are packed
into it, biggest first.  Every block is also a KiCad group, so it can be dragged as one.
This is a starting arrangement for placement, not a finished layout: nothing is routed.
It builds the board from nothing, so it refuses to overwrite an existing board unless --force is
given.  Placement proper is done on the existing board by place_pcb.py.
Run with KiCad's bundled python:  python make_pcb.py [--force]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
import design
import schgen

STOCK = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
OUT = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
W, H = 120.0, 74.0
X0, Y0 = 100.0, 60.0
GAP = 0.8

# (sheet, section index) -> (label, x, y, w, h) in mm from the top-left board corner
REGIONS = {
    ('power', 0): ('12 V input, limiter', 2, 2, 48, 42),
    ('power', 1): ('3.3 V regulators', 51, 2, 32, 24),
    ('power', 2): ('Peripheral rail, 5 V, LTE supply', 51, 27, 32, 18),
    ('buses', 0): ('I-bus / K-bus receivers', 37, 45, 13, 24),
    ('buses', 1): ('CAN', 37, 70, 13, 18),
    ('buses', 2): ('Switched 12 V input', 2, 45, 34, 29),
    ('buses', 3): ('D-bus', 2, 75, 34, 13),
    ('mcu', 0): ('Processor', 51, 46, 32, 28),
    ('mcu', 1): ('USB', 51, 75, 32, 13),
    ('periph', 0): ('eMMC', 85, 69, 26, 19),
    ('periph', 1): ('GPS and antennas', 85, 2, 43, 16),
    ('periph', 2): ('Motion sensor', 110, 59, 18, 9),
    ('periph', 3): ('FRAM and clock', 112, 69, 16, 19),
    ('lte', 0): ('LTE modem', 85, 19, 43, 30),
    ('lte', 1): ('LTE level shifter', 110, 50, 18, 8),
    ('lte', 2): ('SIM', 85, 50, 24, 18),
}


def mm(v):
    return pcbnew.FromMM(v)


def line(board, a, b, layer, width=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1])))
    s.SetEnd(pcbnew.VECTOR2I(mm(b[0]), mm(b[1])))
    s.SetLayer(layer)
    s.SetWidth(mm(width))
    board.Add(s)
    return s


def main():
    if os.path.exists(OUT) and '--force' not in sys.argv:
        raise SystemExit(OUT + ' exists: rebuilding it would discard its placement and routing. Use --force to do that.')
    d = design.d
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(6)
    pts = [(X0, Y0), (X0 + W, Y0), (X0 + W, Y0 + H), (X0, Y0 + H), (X0, Y0)]
    for a, b in zip(pts, pts[1:]):
        line(board, a, b, pcbnew.Edge_Cuts)
    nets = {}

    def net(name):
        if name not in nets:
            n = pcbnew.NETINFO_ITEM(board, name)
            board.Add(n)
            nets[name] = n
        return nets[name]
    # which section each part belongs to
    where = {}
    for sh in d.sheets:
        sec = -1
        for e in sh.entries:
            if isinstance(e, tuple):
                sec += 1
            else:
                where[e.ref] = (sh.name, max(sec, 0))
    sheets = {sh.name: sh for sh in d.sheets}
    blocks = {}
    for ref, c in d.refs.items():
        if ref.startswith('#'):
            continue
        lib, name = c['footprint'].split(':')
        folder = os.path.join(design.PROJ, 'lib', 'e39logger.pretty') if lib == 'e39logger' else os.path.join(STOCK, lib + '.pretty')
        fp = pcbnew.FootprintLoad(folder, name)
        fp.SetReference(ref)
        fp.SetValue(c['value'])
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        sh = sheets[c['sheet']]
        fp.SetPath(pcbnew.KIID_PATH('/%s/%s' % (sh.uuid, schgen.uid('sym-' + ref))))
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
                pad.SetNet(net(n))
        board.Add(fp)
        blocks.setdefault(where[ref], []).append(fp)
    count = 0
    for key, fps in blocks.items():
        label, rx, ry, rw, rh = REGIONS[key]
        rx, ry = X0 + rx, Y0 + ry
        grp = pcbnew.PCB_GROUP(board)
        grp.SetName(label)
        board.Add(grp)
        # outline and name of the block on a drawing layer
        c = [(rx, ry), (rx + rw, ry), (rx + rw, ry + rh), (rx, ry + rh), (rx, ry)]
        for a, b in zip(c, c[1:]):
            line(board, a, b, pcbnew.Dwgs_User, 0.05)
        t = pcbnew.PCB_TEXT(board)
        t.SetText(label)
        t.SetLayer(pcbnew.Dwgs_User)
        t.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
        t.SetTextThickness(mm(0.12))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        t.SetPosition(pcbnew.VECTOR2I(mm(rx + 0.5), mm(ry + rh - 0.9)))
        board.Add(t)
        # shelf packing, biggest first
        sized = []
        for fp in fps:
            bb = fp.GetBoundingBox(False)
            sized.append((pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()), fp))
        sized.sort(key=lambda s: -(s[0] * s[1]))
        cx, cy, rowh = 0.0, 0.0, 0.0
        for w, h, fp in sized:
            if cx + w > rw and cx > 0:
                cx, cy, rowh = 0.0, cy + rowh + GAP, 0.0
            bb = fp.GetBoundingBox(False)
            off = fp.GetPosition() - bb.GetCenter()
            fp.SetPosition(pcbnew.VECTOR2I(mm(rx + cx + w / 2), mm(ry + cy + h / 2)) + off)
            cx += w + GAP
            rowh = max(rowh, h)
            grp.AddItem(fp)
            count += 1
    pcbnew.SaveBoard(OUT, board)
    print('wrote %s: %d footprints in %d groups, %d nets, outline %g x %g mm, 6 copper layers' % (os.path.basename(OUT), count, len(blocks), len(nets), W, H))


if __name__ == '__main__':
    main()

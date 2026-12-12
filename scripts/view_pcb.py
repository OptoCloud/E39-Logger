"""Draw part of the board as a PNG for checking placement: courtyards, pads coloured by kind of net
with their net names, reference designators, the unrouted connections of signal nets, tracks
(top red, layer 3 green, layer 4 yellow, bottom blue) and vias (white rings).

python view_pcb.py <out.png> [x0 y0 x1 y1 in mm from the top-left board corner] [pixels per mm]
Run with KiCad's bundled python (needs pcbnew and PIL).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from PIL import Image, ImageDraw, ImageFont
import design

X0, Y0 = 100.0, 60.0
RAILS = set(design.RAILS)


def main():
    out = sys.argv[1]
    board = pcbnew.LoadBoard(os.environ.get('VIEW_BOARD') or os.path.join(design.PROJ, design.NAME + '.kicad_pcb'))
    bb = board.GetBoardEdgesBoundingBox()
    full = [0, 0, pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())]
    x0, y0, x1, y1 = [float(v) for v in sys.argv[2:6]] if len(sys.argv) > 5 else [full[0] - 2, full[1] - 2, full[2] + 2, full[3] + 2]
    k = float(sys.argv[6]) if len(sys.argv) > 6 else min(40.0, 2400 / (x1 - x0))
    img = Image.new('RGB', (int((x1 - x0) * k), int((y1 - y0) * k)), (18, 40, 30))
    dr = ImageDraw.Draw(img)
    try:
        small = ImageFont.truetype('arial.ttf', max(9, int(k * 0.45)))
        big = ImageFont.truetype('arialbd.ttf', max(11, int(k * 0.8)))
    except OSError:
        small = big = ImageFont.load_default()

    def px(x, y):
        return (x - x0) * k, (y - y0) * k

    def mm(v, off):
        return pcbnew.ToMM(v) - off

    dr.rectangle([px(0, 0), px(full[2], full[3])], outline=(230, 230, 60), width=2)
    netpads = {}
    for fp in board.GetFootprints():
        fp.BuildCourtyardCaches()
        c = fp.GetCourtyard(pcbnew.F_CrtYd)
        if c.OutlineCount():
            b = c.BBox()
            dr.rectangle([px(mm(b.GetLeft(), X0), mm(b.GetTop(), Y0)), px(mm(b.GetRight(), X0), mm(b.GetBottom(), Y0))], outline=(150, 150, 150))
    for fp in board.GetFootprints():
        for p in fp.Pads():
            b = p.GetBoundingBox()
            net = p.GetNetname()
            col = (110, 110, 110) if net == 'GND' else (200, 60, 60) if net in RAILS else (70, 70, 70) if not net else (60, 120, 220)
            box = [px(mm(b.GetLeft(), X0), mm(b.GetTop(), Y0)), px(mm(b.GetRight(), X0), mm(b.GetBottom(), Y0))]
            dr.rectangle(box, fill=col)
            if net:
                netpads.setdefault(net, []).append((mm(p.GetPosition().x, X0), mm(p.GetPosition().y, Y0)))
            if net and net != 'GND' and k >= 14 and (b.GetWidth() > pcbnew.FromMM(0.5) or len(fp.Pads()) <= 8):
                dr.text((box[0][0], box[0][1] - 1), net, fill=(255, 255, 255), font=small)
    for net, pts in netpads.items():
        if net == 'GND' or net in RAILS or len(pts) < 2:
            continue
        done, rest = [pts[0]], pts[1:]
        while rest:
            d, a, q = min((abs(a[0] - q[0]) + abs(a[1] - q[1]), a, q) for a in done for q in rest)
            dr.line([px(*a), px(*q)], fill=(240, 200, 80), width=1)
            done.append(q)
            rest.remove(q)
    LC = {pcbnew.F_Cu: (230, 70, 70), pcbnew.In2_Cu: (80, 200, 120), pcbnew.In3_Cu: (220, 180, 60), pcbnew.B_Cu: (90, 140, 255)}
    for t in sorted(board.GetTracks(), key=lambda t: -t.GetLayer()):
        if t.Type() == pcbnew.PCB_VIA_T:
            c, r = px(mm(t.GetPosition().x, X0), mm(t.GetPosition().y, Y0)), pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) * k / 2
            dr.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=(255, 255, 255))
            continue
        dr.line([px(mm(t.GetStart().x, X0), mm(t.GetStart().y, Y0)), px(mm(t.GetEnd().x, X0), mm(t.GetEnd().y, Y0))], fill=LC.get(t.GetLayer(), (200, 200, 200)), width=max(1, int(pcbnew.ToMM(t.GetWidth()) * k)))
    for fp in board.GetFootprints():
        c = fp.GetCourtyard(pcbnew.F_CrtYd)
        b = c.BBox() if c.OutlineCount() else fp.GetBoundingBox(False)
        dr.text(px(mm(b.GetLeft(), X0) + 0.1, mm(b.GetBottom(), Y0) - 0.95), fp.GetReference(), fill=(255, 240, 120), font=big)
    for g in range(0, int(full[2]) + 1, 10):
        dr.text(px(g, y0 + 0.1), str(g), fill=(230, 230, 60), font=small)
    for g in range(0, int(full[3]) + 1, 10):
        dr.text(px(x0 + 0.1, g), str(g), fill=(230, 230, 60), font=small)
    img.save(out)
    print(img.size)


if __name__ == '__main__':
    main()

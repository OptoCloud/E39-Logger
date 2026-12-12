"""Tidy the reference designators on the top silkscreen.  The bottom silkscreen is not touched.

Every designator is set to 0.8 mm text and moved to the nearest free spot beside its part: clear of
pads, of other parts' bodies, of the designators already placed, of the mounting holes and of the
board edge.  Where no such spot exists within REACH, the designator is hidden (it stays on the
fabrication layer for the assembly drawing).  Safe to run again.

Run with KiCad's bundled python:  python silk_pcb.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
T, MM = pcbnew.ToMM, pcbnew.FromMM
SIZE, THICK = 0.8, 0.12
GAP = 0.25                  # text to its own part
PAD_GAP, BODY_GAP, TEXT_GAP, EDGE_GAP = 0.2, 0.1, 0.15, 0.6
REACH = 2.6                 # mm from the part's outline
REACH_FIRST = 7.0           # the same for the kinds of part listed in FIRST
FIRST = ('TP', 'J', 'F', 'U', 'Q', 'D', 'L')   # these get their spot before the rest


def box(b):
    return (T(b.GetLeft()), T(b.GetTop()), T(b.GetRight()), T(b.GetBottom()))


def hits(a, b, gap):
    return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


def main():
    board = pcbnew.LoadBoard(BOARD)
    fps = [f for f in board.GetFootprints() if f.GetLayer() == pcbnew.F_Cu]
    e = box(board.GetBoardEdgesBoundingBox())
    pads, bodies = [], {}
    for f in fps:
        for p in f.Pads():
            pads.append(box(p.GetBoundingBox()))
        f.BuildCourtyardCaches()
        c = f.GetCourtyard(pcbnew.F_CrtYd)
        bodies[f.GetReference()] = box(c.BBox()) if c.OutlineCount() else box(f.GetBoundingBox(False))

    def rank(f):
        r = f.GetReference()
        b = bodies[r]
        pre = next((i for i, p in enumerate(FIRST) if r.startswith(p)), len(FIRST))
        return (pre, -(b[2] - b[0]) * (b[3] - b[1]))

    placed, shown, hidden = [], 0, []
    for f in sorted(fps, key=rank):
        ref = f.Reference()
        name = f.GetReference()
        if name.startswith('H') or ref.GetLayer() != pcbnew.F_SilkS:
            continue
        ref.SetTextSize(pcbnew.VECTOR2I(MM(SIZE), MM(SIZE)))
        ref.SetTextThickness(MM(THICK))
        ref.SetVisible(True)
        ref.SetTextAngleDegrees(0)
        ref.SetPosition(f.GetPosition())
        tb = box(ref.GetBoundingBox())
        w, h = tb[2] - tb[0], tb[3] - tb[1]
        ox, oy = (tb[0] + tb[2]) / 2 - T(f.GetPosition().x), (tb[1] + tb[3]) / 2 - T(f.GetPosition().y)
        b = bodies[name]
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        cands = []
        d = GAP
        while d <= (REACH_FIRST if name.startswith(FIRST) else REACH):
            slides = [0.0] + [s * k for k in (0.5, 1.0, 1.5, 2.0, 3.0) for s in (1, -1)]
            for s in slides:
                if abs(s) <= (b[2] - b[0]) / 2 + w / 2:
                    cands.append((d + abs(s) * 0.5, cx + s, b[1] - d - h / 2, 0))        # above
                    cands.append((d + abs(s) * 0.5 + 0.01, cx + s, b[3] + d + h / 2, 0))  # below
                if abs(s) <= (b[3] - b[1]) / 2 + h / 2:
                    cands.append((d + abs(s) * 0.5 + 0.02, b[2] + d + w / 2, cy + s, 0))  # right
                    cands.append((d + abs(s) * 0.5 + 0.03, b[0] - d - w / 2, cy + s, 0))  # left
                if abs(s) <= (b[3] - b[1]) / 2 + w / 2:
                    cands.append((d + abs(s) * 0.5 + 0.3, b[2] + d + h / 2, cy + s, 90))  # right, upright
                    cands.append((d + abs(s) * 0.5 + 0.31, b[0] - d - h / 2, cy + s, 90))  # left, upright
            d += 0.4
        best = None
        for cost, x, y, rot in sorted(cands):
            tw, th = (w, h) if rot == 0 else (h, w)
            t = (x - tw / 2, y - th / 2, x + tw / 2, y + th / 2)
            if t[0] < e[0] + EDGE_GAP or t[1] < e[1] + EDGE_GAP or t[2] > e[2] - EDGE_GAP or t[3] > e[3] - EDGE_GAP:
                continue
            if any(hits(t, p, PAD_GAP) for p in pads) or any(hits(t, q, BODY_GAP) for q in bodies.values()) or any(hits(t, q, TEXT_GAP) for q in placed):
                continue
            best = (x, y, rot, t)
            break
        if best is None:
            ref.SetVisible(False)
            hidden.append(name)
            continue
        x, y, rot, t = best
        ref.SetTextAngleDegrees(rot)
        ref.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        got = box(ref.GetBoundingBox())             # move by whatever the text's own anchor is off-centre
        ref.SetPosition(pcbnew.VECTOR2I(MM(x + x - (got[0] + got[2]) / 2), MM(y + y - (got[1] + got[3]) / 2)))
        placed.append(t)
        shown += 1
    keep = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep)
    print('%d designators placed, %d hidden: %s' % (shown, len(hidden), ' '.join(sorted(hidden))))


if __name__ == '__main__':
    main()

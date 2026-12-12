"""Owner-requested artwork on the bottom silkscreen (deliberately terrible), as in the sister project.

"slopped by claude, hope my car doesnt explode", crooked, in Microsoft Sans Serif, beside a drawing
of the car doing exactly that.  The bottom side has no parts, so nothing else lives on that layer:
running this again first removes everything on the bottom silkscreen, then draws it anew.

Coordinates below are as seen looking at the bottom of the board (x to the right), in mm from the
board's corner.  Close KiCad first.  Run with KiCad's bundled python:  python art_pcb.py
"""
import math
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
X0, Y0, W = 100.0, 60.0, 120.0
SHIFT = -3.0                    # the drawing was laid out for a 126 mm board: moved to stay centred
LAYER = 'B.SilkS'
FACE = 'Microsoft Sans Serif'
OUT = []


def P(x, y):
    return (X0 + W - (x + SHIFT), Y0 + y)


def line(a, b, w=0.35):
    (x0, y0), (x1, y1) = P(*a), P(*b)
    OUT.append('\t(gr_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %.2f) (type solid)) (layer "%s") (uuid "%s"))' % (x0, y0, x1, y1, w, LAYER, uuid.uuid4()))


def poly(pts, w=0.35, close=False):
    pts = list(pts) + ([pts[0]] if close else [])
    for a, b in zip(pts, pts[1:]):
        line(a, b, w)


def circle(c, r, w=0.35):
    x, y = P(*c)
    OUT.append('\t(gr_circle (center %.3f %.3f) (end %.3f %.3f) (stroke (width %.2f) (type solid)) (fill no) (layer "%s") (uuid "%s"))' % (x, y, x + r, y, w, LAYER, uuid.uuid4()))


def text(s, x, y, h, tilt, bold=False):
    """tilt: degrees anticlockwise as seen from the bottom."""
    bx, by = P(x, y)
    OUT.append('\t(gr_text "%s" (at %.3f %.3f %g) (layer "%s") (uuid "%s")\n\t\t(effects (font (face "%s") (size %.2f %.2f) (thickness %.2f)%s) (justify mirror))\n\t)'
               % (s, bx, by, -tilt, LAYER, uuid.uuid4(), FACE, h, h, h * 0.15, ' (bold yes)' if bold else ''))


def placed(cx, cy, k, tilt):
    """Local drawing coordinates (x right, y down) to the board view: scaled, tilted, moved."""
    c, s = math.cos(math.radians(-tilt)), math.sin(math.radians(-tilt))
    return lambda x, y: (cx + k * (x * c - y * s), cy + k * (x * s + y * c))


def arc(T, cx, cy, r, a0, a1, n=10):
    return [T(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def draw():
    # ---- the words, a column on the left, each line a different size and lean
    text('sLoPpEd', 28, 12, 6.5, 5, bold=True)
    text('bY cLaUdE', 28, 22, 5.0, -3)
    text('hope my car', 28, 31.5, 4.3, 3)
    text('doesnt', 29, 42, 6.0, -6)
    text('eXpLoDe', 27, 55.5, 7.5, 7, bold=True)

    # ---- the car, the main thing, on the right: a crooked saloon, nose in the air
    K = 1.3                 # size of the whole drawing
    S = K / 0.9
    T = placed(83, 50, K, 11)
    body = [(-16, 2.3), (-16.6, -1.5), (-13.5, -3.2), (-8.6, -3.6), (-5.2, -8.3), (4.6, -8.0), (8.8, -3.4), (14.2, -2.8), (16.4, -1.2), (16.2, 2.2)]
    poly([T(*p) for p in body], 0.45)
    poly([T(-16, 2.3)] + arc(T, -9.6, 2.3, 3.0, 180, 360) + arc(T, 9.6, 2.3, 3.0, 180, 360) + [T(16.2, 2.2)], 0.45)
    poly([T(-12.6, 2.3), T(-6.6, 2.3)], 0.25)
    poly([T(-6.6, 2.3), T(6.6, 2.3)], 0.45)
    poly([T(*p) for p in [(-7.6, -4.0), (-4.7, -7.4), (-0.6, -7.3), (-0.6, -4.0)]], 0.35, close=True)      # rear window
    poly([T(*p) for p in [(0.6, -4.0), (0.6, -7.3), (4.2, -7.1), (7.2, -3.9)]], 0.35, close=True)          # front window
    poly([T(0, -3.6), T(0.2, 2.2)], 0.3)                                                                   # door
    poly([T(-3.2, -2.2), T(-1.6, -2.2)], 0.35)
    poly([T(1.8, -2.2), T(3.4, -2.2)], 0.35)
    circle(T(-9.6, 2.6), K * 2.3, 0.45)                                                                    # the wheel that stayed
    circle(T(-9.6, 2.6), K * 0.7, 0.35)
    for ex in (12.0, 14.4):                                                                                # dead eyes
        poly([T(ex - 0.7, -1.9), T(ex + 0.7, -0.5)], 0.35)
        poly([T(ex - 0.7, -0.5), T(ex + 0.7, -1.9)], 0.35)
    poly([T(11.6, 1.2), T(12.6, 0.5), T(14.0, 0.5), T(15.0, 1.3)], 0.35)                                   # unhappy mouth
    poly([T(-16.6, -0.4), T(-18.2, -0.2), T(-18.0, 0.8), T(-16.4, 0.7)], 0.3)                              # exhaust
    for i, r in enumerate((0.7, 1.0, 1.3)):
        circle(T(-20.0 - 2.1 * i, 0.4 - 0.9 * i), K * r, 0.3)

    # ---- the bang, where the engine was
    bx, by = T(11.5, -9.5)
    spikes = [9.0, 4.2, 7.4, 3.8, 9.6, 4.4, 6.8, 3.6, 8.8, 4.6, 7.8, 3.9, 9.3, 4.1, 7.0, 3.7]
    star = [(bx + S * r * math.cos(math.radians(i * 22.5 + (4 if i % 3 else -5))), by + S * r * math.sin(math.radians(i * 22.5 + (4 if i % 3 else -5)))) for i, r in enumerate(spikes)]
    poly(star, 0.5, close=True)
    inner = [(bx + S * 0.42 * r * math.cos(math.radians(i * 22.5 + 11)), by + S * 0.42 * r * math.sin(math.radians(i * 22.5 + 11))) for i, r in enumerate(spikes)]
    poly(inner, 0.3, close=True)
    for deg, r0, r1 in ((200, 10.4, 12.2), (228, 10.0, 11.4), (250, 10.4, 11.6), (318, 10.2, 11.3), (338, 10.2, 11.2)):       # sparks
        a = math.radians(deg)
        line((bx + S * r0 * math.cos(a), by + S * r0 * math.sin(a)), (bx + S * r1 * math.cos(a), by + S * r1 * math.sin(a)), 0.35)
    # bonnet, leaving
    H = placed(bx - 8.5 * S, by - 12.5 * S, K, 38)
    poly([H(-3.6, 0.4), H(-2.4, -0.5), H(3.2, -0.3), H(3.8, 0.5), H(-3.6, 0.4)], 0.35)
    for d in (1.4, 2.6):
        poly([H(-2.0, d), H(1.6, d + 0.1)], 0.25)
    # front wheel, also leaving
    wx, wy = bx + 6.2, by - 20.0
    circle((wx, wy), 2.6, 0.45)
    circle((wx, wy), 0.8, 0.35)
    for d in (-1.3, 0.2, 1.7):
        line((wx - 3.6, wy + 3.6 + d), (wx - 5.8, wy + 5.8 + d), 0.25)
    # smoke
    for cx, cy, r in ((bx - 3.0 * S, by - 12.3 * S, 1.5 * S), (bx - 1.2 * S, by - 15.0 * S, 1.9 * S), (bx - 3.6 * S, by - 18.0 * S, 2.3 * S)):
        circle((cx, cy), r, 0.3)

    text('bOoM?', 65, 24, 5.0, -8, bold=True)
    text('it ran fine before the logger', 82, 66, 2.2, -3)
    text('(wheel)', wx, wy - 5.0, 1.7, 12)


def main():
    board = pcbnew.LoadBoard(BOARD)
    old = [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.B_SilkS]
    if old:
        for d in old:
            board.Remove(d)
        keep = open(PRO, encoding='utf8').read()
        pcbnew.SaveBoard(BOARD, board)
        open(PRO, 'w', encoding='utf8', newline='\n').write(keep)
    draw()
    s = open(BOARD, encoding='utf8').read().rstrip()
    assert s.endswith(')')
    s = s[:-1].rstrip() + '\n' + '\n'.join(OUT) + '\n)\n'
    open(BOARD, 'w', encoding='utf8', newline='\n').write(s)
    print('%d old items removed, %d drawn on the bottom silkscreen' % (len(old), len(OUT)))


if __name__ == '__main__':
    main()

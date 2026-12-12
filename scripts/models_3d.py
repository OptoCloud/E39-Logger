"""3D models for the parts that had none, for the 3D viewer and renders only.  Safe to run again.

KiCad's own model library is used where it has the package.  For the rest, simple block models are
written to lib/3d/*.wrl from the footprint's own outline (fabrication layer) and the height in the
part's datasheet.  They show size and height, not detail.

Run with KiCad's bundled python:  python models_3d.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pcbnew
import design

BOARD = os.path.join(design.PROJ, design.NAME + '.kicad_pcb')
PRO = os.path.join(design.PROJ, design.NAME + '.kicad_pro')
OUT = os.path.join(design.PROJ, 'lib', '3d')
LIB = os.path.join(design.PROJ, 'lib', 'e39logger.pretty')
K = 1 / 2.54                # KiCad reads VRML in units of 0.1 inch

SILVER, GOLD, BLACK, GREY = (0.55, 0.55, 0.54), (0.86, 0.70, 0.30), (0.10, 0.10, 0.10), (0.30, 0.30, 0.32)
BASE, RED, WHITE = (0.05, 0.22, 0.12), (0.80, 0.10, 0.10), (0.9, 0.9, 0.88)


def box(x0, y0, x1, y1, z0, z1, col):
    """Footprint coordinates (y down), z up from the board's top face."""
    p = [(x0, -y0), (x1, -y0), (x1, -y1), (x0, -y1)]
    pts = [(x, y, z0) for x, y in p] + [(x, y, z1) for x, y in p]
    faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return pts, faces, col


def barrel(x0, x1, cy, cz, r, col, n=28):
    """Cylinder along x."""
    pts, faces = [], []
    for x in (x0, x1):
        for i in range(n):
            a = 2 * math.pi * i / n
            pts.append((x, -cy + r * math.cos(a), cz + r * math.sin(a)))
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    faces.append(tuple(range(n)))
    faces.append(tuple(range(n, 2 * n)))
    return pts, faces, col


def inset(f, d):
    return (f[0] + d, f[1] + d, f[2] - d, f[3] - d)


def outward(pts, faces):
    """Triangles, each wound so that its front faces away from the middle of the (convex) shape."""
    c = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    tris = []
    for f in faces:
        for k in range(1, len(f) - 1):
            a, b, d = pts[f[0]], pts[f[k]], pts[f[k + 1]]
            u = [b[i] - a[i] for i in range(3)]
            v = [d[i] - a[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            out = sum(n[i] * (a[i] - c[i]) for i in range(3))
            tris.append((f[0], f[k], f[k + 1]) if out >= 0 else (f[0], f[k + 1], f[k]))
    return tris


def write(name, shapes):
    out = ['#VRML V2.0 utf8', '# made by scripts/models_3d.py']
    for pts, faces, col in shapes:
        faces = outward(pts, faces)
        metal = col in (SILVER, GOLD)
        out.append('Shape { appearance Appearance { material Material { diffuseColor %.2f %.2f %.2f specularColor %s shininess %s } }' % (col + (('0.25 0.25 0.25', '0.4') if metal else ('0.1 0.1 0.1', '0.1'))))
        out.append(' geometry IndexedFaceSet { coord Coordinate { point [ %s ] }' % ', '.join('%.4f %.4f %.4f' % (x * K, y * K, z * K) for x, y, z in pts))
        out.append('  coordIndex [ %s ] } }' % ' '.join(' '.join(str(i) for i in f) + ' -1' for f in faces))
    open(os.path.join(OUT, name + '.wrl'), 'w', encoding='utf8', newline='\n').write('\n'.join(out) + '\n')


def module(f, base, can, height):
    """A module: its small board, with a shield can on it."""
    return [box(*f, 0, base, BASE), box(*inset(f, can), base, height, SILVER)]


# footprint name -> function(local fabrication outline) -> shapes.  Heights from the datasheets.
def sma(f):
    s = []
    for y in (-2.55, 2.55):
        s.append(box(-1.6, y - 0.45, 2.4, y + 0.45, 0, 0.8, GOLD))             # top legs
        s.append(box(-1.6, y - 0.45, 2.4, y + 0.45, -2.4, -1.6, GOLD))         # bottom legs
    s.append(box(-1.6, -0.475, 2.4, 0.475, 0, 0.5, GOLD))                      # centre pin
    s.append(box(2.4, -3.25, 3.9, 3.25, -4.05, 2.45, GOLD))                    # flange
    s.append(barrel(3.9, 11.9, 0, -0.8, 3.125, GOLD))                          # threaded barrel
    return s


def fuse(f):
    return [box(-4.826, -0.711, 12.446, 10.789, 0, 8.0, BLACK),                # holder
            box(-1.69, 10.789, 9.31, 18.161, 2.2, 5.8, RED),                   # MINI blade fuse
            box(-1.2, 9.0, 8.8, 10.789, 8.0, 8.2, GREY)]


MODELS = {
    'SMA_Edge_BWSMA-KE-P001': sma,
    'Fuseholder_Littelfuse_01530007Z': fuse,
    'nanoSIM_GCT_SIM8066-6-1-14-01': lambda f: [box(-6.145, -6.86, 6.145, 6.86, 0, 1.44, SILVER)],
    'L_TDK_SPM10065VT': lambda f: [box(*f, 0, 6.5, GREY), box(*inset(f, 1.5), 6.5, 6.55, BLACK)],
    'Quectel_EG915U_LGA-126': lambda f: module(f, 0.6, 0.9, 2.4),
    'ublox_MAX': lambda f: module(f, 0.5, 0.4, 2.5),
    'LFBGA-153_11.5x13mm_Layout14x14_P0.5mm': lambda f: [box(*f, 0.2, 1.0, BLACK)],
    'MicroCrystal_C7_3.2x1.5mm': lambda f: [box(*f, 0, 0.7, WHITE), box(*inset(f, 0.12), 0.7, 0.8, GOLD)],
    'USB_C_Receptacle_HRO_TYPE-C-31-M-12': lambda f: [box(*f, 0, 3.2, SILVER)],
    'Molex_Micro-Fit_3.0_43045-1000_2x05_P3.00mm_Horizontal': lambda f: [box(*f, 0, 9.9, BLACK)],
}
# footprint name -> model in KiCad's library
# Espressif's own model (github.com/espressif/kicad-libraries), with the offset their footprint uses
VENDOR = {'ESP32-S3-WROOM-1U': ('${KIPRJMOD}/lib/3d/vendor/ESP32-S3-WROOM-1U.STEP', (-9, -9.75, 0))}
STOCK = {'TI_SO-PowerPAD-8_ThermalVias': '${KICAD10_3DMODEL_DIR}/Package_SO.3dshapes/HTSOP-8-1EP_3.9x4.9mm_P1.27mm.step'}


def local_fab(fp):
    """Fabrication-layer outline in the footprint's own coordinates."""
    pos = fp.GetPosition()
    th = math.radians(fp.GetOrientationDegrees())
    c, s = round(math.cos(th)), round(math.sin(th))
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.Type() == pcbnew.PCB_SHAPE_T and g.GetLayer() == pcbnew.F_Fab:
            b = g.GetBoundingBox()
            for x in (b.GetLeft(), b.GetRight()):
                for y in (b.GetTop(), b.GetBottom()):
                    dx, dy = pcbnew.ToMM(x - pos.x), pcbnew.ToMM(y - pos.y)
                    xs.append(dx * c - dy * s)
                    ys.append(dx * s + dy * c)
    w = 0.05        # half the outline's line width
    return (min(xs) + w, min(ys) + w, max(xs) - w, max(ys) - w)


def main():
    os.makedirs(OUT, exist_ok=True)
    board = pcbnew.LoadBoard(BOARD)
    done = {}
    n = 0
    for fp in list(board.GetFootprints()):
        name = fp.GetFPID().GetUniStringLibItemName()
        if name in MODELS:
            if name not in done:
                write(name, MODELS[name](local_fab(fp)))
                done[name] = '${KIPRJMOD}/lib/3d/%s.wrl' % name
            path = done[name]
        elif name in STOCK:
            path = STOCK[name]
        elif name in VENDOR:
            path = VENDOR[name][0]
        else:
            continue
        fp.Models().clear()
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = path
        if name in VENDOR:
            m.m_Offset = pcbnew.VECTOR3D(*VENDOR[name][1])
        fp.Models().push_back(m)
        n += 1
    keep = open(PRO, encoding='utf8').read()
    pcbnew.SaveBoard(BOARD, board)
    open(PRO, 'w', encoding='utf8', newline='\n').write(keep)
    # the project's own footprints get the model too, so a footprint update keeps it
    for name, path in done.items():
        f = os.path.join(LIB, name + '.kicad_mod')
        if os.path.exists(f):
            s = open(f, encoding='utf8').read()
            if '(model ' not in s:
                s = s.rstrip().rstrip(')').rstrip() + '\n\t(model "%s"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 0))\n\t)\n)\n' % path
                open(f, 'w', encoding='utf8', newline='\n').write(s)
    print('%d models written, %d footprints on the board given a model' % (len(done), n))


if __name__ == '__main__':
    main()

"""Render part of a page of the schematic PDF to a PNG (needs PyMuPDF in the system python).

python render.py <page index, 1 = first sheet> <x0> <y0> <x1> <y1 in mm> <out.png> [zoom]
"""
import os
import sys

import pymupdf

here = os.path.dirname(os.path.abspath(__file__))
doc = pymupdf.open(os.path.join(os.path.dirname(here), 'docs', 'e39logger-schematic.pdf'))
page = doc[int(sys.argv[1])]
k = 72 / 25.4
x0, y0, x1, y1 = [float(v) * k for v in sys.argv[2:6]]
zoom = float(sys.argv[7]) if len(sys.argv) > 7 else 2.0
pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=pymupdf.Rect(x0, y0, x1, y1))
pix.save(sys.argv[6])
print(pix.width, pix.height)

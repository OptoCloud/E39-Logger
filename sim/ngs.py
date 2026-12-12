"""Minimal driver for the ngspice shared library that ships with KiCad, plus an SVG/PNG plotter.

run(netlist_text, vectors) -> (dict of numpy arrays incl. 'time', list of log lines)
"""
import ctypes
import os
import re
import sys
import tempfile

import numpy as np

KICAD_BIN = r"C:\Program Files\KiCad\10.0\bin"
_lib = None
_log = []
_keep = []


def _load():
    global _lib
    if _lib is not None:
        return _lib
    os.add_dll_directory(KICAD_BIN)
    os.environ['SPICE_LIB_DIR'] = os.path.join(os.path.dirname(KICAD_BIN), 'share', 'ngspice')
    lib = ctypes.CDLL(os.path.join(KICAD_BIN, 'ngspice.dll'))
    CHAR = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    EXIT = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    BG = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)

    def on_char(s, i, p):
        _log.append(s.decode('utf8', 'replace'))
        return 0

    def on_stat(s, i, p):
        return 0

    def on_exit(a, b, c, d, p):
        _log.append('ngspice requested exit %d' % a)
        return 0

    def on_bg(a, b, p):
        return 0
    cbs = (CHAR(on_char), CHAR(on_stat), EXIT(on_exit), BG(on_bg))
    _keep.extend(cbs)
    lib.ngSpice_Init.argtypes = [ctypes.c_void_p] * 7
    lib.ngSpice_Command.argtypes = [ctypes.c_char_p]
    lib.ngSpice_Init(ctypes.cast(cbs[0], ctypes.c_void_p), ctypes.cast(cbs[1], ctypes.c_void_p),
                     ctypes.cast(cbs[2], ctypes.c_void_p), None, None, ctypes.cast(cbs[3], ctypes.c_void_p), None)
    _lib = lib
    return lib


def cmd(c):
    return _load().ngSpice_Command(c.encode('utf8'))


def run(netlist, vectors):
    """Run a netlist that contains its own .tran line. Returns (data, log)."""
    del _log[:]
    d = tempfile.mkdtemp(prefix='ngs_')
    cir = os.path.join(d, 'c.cir')
    out = os.path.join(d, 'o.txt')
    open(cir, 'w', encoding='ascii').write(netlist)
    cmd('destroy all')
    cmd('remcirc')
    cmd('source ' + cir.replace('\\', '/'))
    cmd('run')
    cmd('set wr_singlescale')
    cmd('set wr_vecnames')
    cmd('wrdata %s %s' % (out.replace('\\', '/'), ' '.join(vectors)))
    data = {}
    if os.path.exists(out):
        arr = np.loadtxt(out, skiprows=1, ndmin=2)
        data['time'] = arr[:, 0]
        for i, v in enumerate(vectors):
            data[v] = arr[:, i + 1]
    return data, list(_log)


def meas(log):
    """Collect '.meas' results printed by ngspice: name = value."""
    res = {}
    for line in log:
        m = re.match(r'^(?:stdout\s+)?([a-z_0-9]+)\s+=\s+([-+0-9.eE]+)', line.strip())
        if m:
            res[m.group(1)] = float(m.group(2))
    return res


COLORS = ['#1f77b4', '#d62728', '#2ca02c', '#9467bd', '#ff7f0e', '#8c564b', '#17becf']


def plot(path, title, panels, width=1300, ph=250):
    """panels: list of dict(ylabel, t0, t1, tscale, tunit, traces=[(label, t, y)], hlines=[(y, label)])."""
    try:
        import wx
    except ImportError:
        print('Plot skipped (wx unavailable); existing file may be stale: ' + path, file=sys.stderr)
        return
    if not wx.GetApp():
        _keep.append(wx.App(False))
    left, right, top, gap = 80, 20, 44, 50
    H = top + len(panels) * (ph + gap) + 10
    bmp = wx.Bitmap(width, H)
    dc = wx.MemoryDC(bmp)
    dc.SetBackground(wx.Brush(wx.Colour(255, 255, 255)))
    dc.Clear()
    f = wx.Font(wx.FontInfo(10).FaceName('Arial'))
    fb = wx.Font(wx.FontInfo(13).FaceName('Arial').Bold())
    dc.SetFont(fb)
    dc.DrawText(title, left, 10)
    dc.SetFont(f)
    W = width - left - right
    for pi, p in enumerate(panels):
        y0 = top + pi * (ph + gap)
        t0, t1 = p['t0'], p['t1']
        ys = []
        sel = []
        for (lab, t, y) in p['traces']:
            m = (t >= t0) & (t <= t1)
            tt, yy = t[m], y[m]
            if len(tt) > 6000:      # min/max decimation keeps spikes visible
                n = len(tt) // 3000
                k = (len(tt) // n) * n
                a = yy[:k].reshape(-1, n)
                ta = tt[:k].reshape(-1, n)
                tt = np.column_stack([ta[:, 0], ta[:, n // 2]]).ravel()
                yy = np.column_stack([a.min(1), a.max(1)]).ravel()
            sel.append((lab, tt, yy))
            if len(yy):
                ys += [yy.min(), yy.max()]
        for (hv, hl) in p.get('hlines', []):
            ys.append(hv)
        lo, hi = min(ys), max(ys)
        if hi - lo < 1e-9:
            hi = lo + 1
        pad = 0.10 * (hi - lo)
        lo, hi = lo - pad, hi + 1.6 * pad

        def X(t):
            return int(round(left + (t - t0) / (t1 - t0) * W))

        def Y(v):
            return int(round(y0 + ph - (v - lo) / (hi - lo) * ph))
        step = 10 ** np.floor(np.log10((hi - lo) / 4))
        for mult in (1, 2, 5, 10):
            if (hi - lo) / (step * mult) <= 7:
                step *= mult
                break
        v = np.ceil(lo / step) * step
        while v <= hi:
            dc.SetPen(wx.Pen(wx.Colour(225, 225, 225), 1))
            dc.DrawLine(left, Y(v), left + W, Y(v))
            lab = '%g' % round(v, 6)
            tw, th = dc.GetTextExtent(lab)
            dc.DrawText(lab, left - 6 - tw, Y(v) - th // 2)
            v += step
        ts = p.get('tscale', 1e3)
        for i in range(11):
            t = t0 + (t1 - t0) * i / 10
            dc.SetPen(wx.Pen(wx.Colour(235, 235, 235), 1))
            dc.DrawLine(X(t), y0, X(t), y0 + ph)
            lab = '%.4g' % (t * ts)
            tw, th = dc.GetTextExtent(lab)
            dc.DrawText(lab, X(t) - tw // 2, y0 + ph + 4)
        unit = 'time, ' + p.get('tunit', 'ms')
        tw, th = dc.GetTextExtent(unit)
        dc.DrawText(unit, left + W - tw, y0 + ph + 22)
        tw, th = dc.GetTextExtent(p['ylabel'])
        dc.DrawRotatedText(p['ylabel'], 8, y0 + ph // 2 + tw // 2, 90)
        dc.SetPen(wx.Pen(wx.Colour(70, 70, 70), 1))
        dc.SetBrush(wx.TRANSPARENT_BRUSH)
        dc.DrawRectangle(left, y0, W, ph)
        for (hv, hl) in p.get('hlines', []):
            dc.SetPen(wx.Pen(wx.Colour(130, 130, 130), 1, wx.PENSTYLE_SHORT_DASH))
            dc.DrawLine(left, Y(hv), left + W, Y(hv))
            tw, th = dc.GetTextExtent(hl)
            dc.SetTextForeground(wx.Colour(90, 90, 90))
            dc.DrawText(hl, left + W - tw - 4, Y(hv) - th - 1)
            dc.SetTextForeground(wx.Colour(0, 0, 0))
        lx = left + 10
        for i, (lab, tt, yy) in enumerate(sel):
            c = wx.Colour(COLORS[i % len(COLORS)])
            dc.SetPen(wx.Pen(c, 2))
            if len(tt) > 1:
                dc.DrawLines([wx.Point(X(a), Y(b)) for a, b in zip(tt, yy)])
            dc.SetBrush(wx.Brush(c))
            dc.SetPen(wx.Pen(c, 1))
            dc.DrawRectangle(lx, y0 + 9, 16, 5)
            dc.SetBrush(wx.TRANSPARENT_BRUSH)
            dc.DrawText(lab, lx + 21, y0 + 3)
            lx += 21 + dc.GetTextExtent(lab)[0] + 22
    dc.SelectObject(wx.NullBitmap)
    bmp.ConvertToImage().SaveFile(path, wx.BITMAP_TYPE_PNG)

"""Schematic generator for KiCad: parts and nets in, wired schematic sheets out.

A design is a list of sheets, each a list of parts with a pin -> net map.  Layout rules:

* Project box symbols with wide pin spacing are "anchors".  Two-pin parts (resistors, capacitors,
  diodes, coils, fuses) that hang on an anchor pin are drawn wired to it: parts to ground hang down
  with a ground symbol, parts to a supply rail hang up with a supply symbol, parts in series continue
  the wire outward.  A net label is drawn only where a net carries on to somewhere else.
* Everything else (stock symbols, dense boxes, leftover two-pin parts) gets a short stub per pin with
  a net label, or a supply/ground symbol for power nets.

Run with KiCad's bundled python.
"""
import copy
import os
import uuid

from sexp import Sym, parse, dump, find, first

S = Sym
SYMDIR = r"C:\Program Files\KiCad\10.0\share\kicad\symbols"
NS = uuid.UUID('7b1d0c56-51a0-4f6e-9c2e-653339306c67')
G = 2.54
NC = '-'
WIDE = 9 * G          # pin spacing of anchor symbols
COL = 5 * G           # horizontal step between hanging parts


def uid(key):
    return str(uuid.uuid5(NS, key))


def font(size=1.27, justify=None, hide=False):
    e = [S('effects'), [S('font'), [S('size'), size, size]]]
    if justify:
        e.append([S('justify')] + [S(j) for j in justify.split()])
    if hide:
        e.append([S('hide'), S('yes')])
    return e


def prop(name, value, x=0, y=0, ang=0, hide=False, justify=None):
    return [S('property'), name, value, [S('at'), round(x, 4), round(y, 4), ang], font(justify=justify, hide=hide)]


def xf(px, py, rot):
    """Library offset (y up) -> sheet offset (y down) for a symbol rotation."""
    return {0: (px, -py), 90: (-py, -px), 180: (-px, py), 270: (py, px)}[rot]


# ---------------------------------------------------------------- libraries
_libs = {}
CUSTOM = {}
WIDE_SYMS = set()


def _lib(name):
    if name not in _libs:
        _libs[name] = parse(open(os.path.join(SYMDIR, name + '.kicad_sym'), encoding='utf8').read())
    return _libs[name]


def _flatten(libname, sname):
    for s in find(_lib(libname), 'symbol'):
        if s[1] == sname:
            s = copy.deepcopy(s)
            break
    else:
        raise KeyError(libname + ':' + sname)
    ext = first(s, 'extends')
    if not ext:
        return s
    base = _flatten(libname, ext[1])
    props = {p[1]: p for p in find(s, 'property')}
    out = []
    for item in base:
        if isinstance(item, list) and item and item[0] == 'property':
            out.append(props.pop(item[1], item))
        elif isinstance(item, list) and item and item[0] == 'symbol':
            item[1] = sname + item[1][len(base[1]):]
            out.append(item)
        else:
            out.append(item)
    idx = next(i for i, it in enumerate(out) if isinstance(it, list) and it and it[0] == 'symbol')
    out[idx:idx] = list(props.values())
    out[1] = sname
    return out


def box(name, left, right, ref='U', footprint='', desc='', width=None, pitch=WIDE):
    """Box symbol.  left/right: lists of (numbers, pin name, electrical type); 'numbers' may be
    'a,b,c' for pads that share one pin position.  pitch=WIDE makes it an anchor."""
    rows = max(len(left), len(right), 1)
    longest = max([len(p[1]) for p in left + right if p] + [1])
    w = width or max(6, int((longest * 2 * 1.2 + 8) / G + 0.999)) * G
    if int(round(w / G)) % 2:
        w += G
    h = (rows - 1) * pitch + 4 * G
    top = round((h / 2) / G) * G
    s = [S('symbol'), name, [S('exclude_from_sim'), S('no')], [S('in_bom'), S('yes')], [S('on_board'), S('yes')],
         prop('Reference', ref, -w / 2, top + 1.27, justify='left'),
         prop('Value', name, -w / 2, top - h - 1.27, justify='left'),
         prop('Footprint', footprint, 0, 0, hide=True),
         prop('Datasheet', '', 0, 0, hide=True),
         prop('Description', desc, 0, 0, hide=True)]
    body = [S('symbol'), name + '_0_1',
            [S('rectangle'), [S('start'), -w / 2, top], [S('end'), w / 2, top - h],
             [S('stroke'), [S('width'), 0.254], [S('type'), S('default')]], [S('fill'), [S('type'), S('background')]]]]
    pins = [S('symbol'), name + '_1_1']
    for side, lst in (('l', left), ('r', right)):
        for i, p in enumerate(lst):
            if not p:
                continue
            nums, pname, et = p
            y = top - 2 * G - i * pitch
            x, ang = (-w / 2 - G, 0) if side == 'l' else (w / 2 + G, 180)
            for k, num in enumerate(str(nums).split(',')):
                pin = [S('pin'), S(et), S('line'), [S('at'), x, y, ang], [S('length'), G]]
                if k:
                    pin.append([S('hide'), S('yes')])
                pin += [[S('name'), pname, font()], [S('number'), num.strip(), font()]]
                pins.append(pin)
    s += [body, pins]
    CUSTOM[name] = s
    if pitch >= WIDE:
        WIDE_SYMS.add(name)
    return s


def power_symbol(net):
    """Supply symbol for a rail (arrow up).  The net name is the symbol's value."""
    if net in CUSTOM:
        return
    s = _flatten('power', '+3V3')
    s[1] = net
    for item in s:
        if isinstance(item, list) and item and item[0] == 'property':
            if item[1] == 'Value':
                item[2] = net
            if item[1] == 'Description':
                item[2] = 'Power symbol creates a global label with name "%s"' % net
        if isinstance(item, list) and item and item[0] == 'symbol':
            item[1] = net + item[1][len('+3V3'):]
    CUSTOM[net] = s


def libsym(lib_id, project):
    l, n = lib_id.split(':')
    if l == project:
        return copy.deepcopy(CUSTOM[n])
    return _flatten(l, n)


# ---------------------------------------------------------------- sheets
class Part:
    pass


class Sheet:
    def __init__(self, design, name, title, paper='A1'):
        self.design, self.name, self.title, self.paper = design, name, title, paper
        self.uuid = uid('sheet-' + name)
        self.items, self.used = [], {}
        self.pw, self.ph = {'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594), 'A0': (1189, 841)}[paper]
        self.entries = []          # ('text', str) or Part
        self.npwr = 0

    def text(self, t):
        self.entries.append(('text', t))

    def _sym(self, lib_id):
        return self.used.setdefault(lib_id, libsym(lib_id, self.design.name))

    def _pins(self, lib_id):
        s = self._sym(lib_id)
        out = []
        for u in find(s, 'symbol'):
            for p in find(u, 'pin'):
                at = first(p, 'at')
                out.append((first(p, 'number')[1], first(p, 'name')[1], float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0))
        return s, out

    def part(self, ref, lib_id, value, nets, footprint='', lcsc='', mpn='', mfr='', dnp=False, note=''):
        d = self.design
        assert ref not in d.refs, 'duplicate reference ' + ref
        s, pins = self._pins(lib_id)
        byname = {}
        for num, name, *_ in pins:
            byname.setdefault(name, []).append(num)
        numbers = {p[0] for p in pins}
        pinnet = {}
        for key, net in nets.items():
            key = str(key)
            if key in numbers:
                pinnet[key] = net
            elif key in byname:
                for num in byname[key]:
                    pinnet[num] = net
            else:
                raise KeyError('%s (%s): no pin %r. Pins: %s' % (ref, lib_id, key, sorted(byname)))
        missing = numbers - set(pinnet)
        assert not missing, '%s (%s): pins without a net or NC: %s' % (ref, lib_id, sorted(missing))
        lp = {p[1]: p for p in find(s, 'property')}
        p = Part()
        p.ref, p.lib_id, p.value, p.pins, p.pinnet, p.dnp, p.note = ref, lib_id, value, pins, pinnet, dnp, note
        p.footprint = footprint or (lp['Footprint'][2] if 'Footprint' in lp else '')
        p.lcsc, p.mpn, p.mfr = lcsc, mpn, mfr
        p.lp = lp
        p.placed = False
        self.entries.append(p)
        d.refs[ref] = dict(sheet=self.name, lib_id=lib_id, value=value, footprint=p.footprint, lcsc=lcsc, mpn=mpn, mfr=mfr, dnp=dnp, nets=dict(pinnet))
        for num, name, *_ in pins:
            if pinnet[num] != NC:
                d.nets.setdefault(pinnet[num], []).append((ref, num, name))
        return p

    def flag(self, net):
        self.design.nflag += 1
        self.part('#FLG%02d' % self.design.nflag, 'power:PWR_FLAG', 'PWR_FLAG', {'1': net})

    # ------------------------------------------------------------ drawing primitives (relative coordinates)
    def _two_pin(self, p):
        """True if the part has two pins on one axis."""
        pts = {}
        for num, name, px, py, ang in p.pins:
            pts.setdefault((px, py), num)
        if len(p.pins) != 2 or len(pts) != 2:
            return False
        a, b = list(pts)
        return a[0] == b[0] or a[1] == b[1]

    def _place_two(self, prims, p, near_num, x, y, direction):
        """Place a two-pin part with pin near_num at (x, y), the other pin in 'direction'.  Returns the far point."""
        pos = {num: (px, py) for num, name, px, py, ang in p.pins}
        far_num = next(n for n in pos if n != near_num)
        for rot in (0, 90, 180, 270):
            n = xf(*pos[near_num], rot)
            f = xf(*pos[far_num], rot)
            vx, vy = f[0] - n[0], f[1] - n[1]
            L = abs(vx) + abs(vy)
            if abs(vx / L - direction[0]) < 1e-6 and abs(vy / L - direction[1]) < 1e-6:
                prims.append(('sym', p, x - n[0], y - n[1], rot))
                p.placed = True
                return (x + vx, y + vy)
        raise ValueError(p.ref)

    def _end(self, prims, net, x, y, ang):
        d = self.design
        if net == NC:
            prims.append(('nc', x, y))
        elif net in d.grounds or net in d.rails:
            prims.append(('pwr', net, x, y))
        else:
            prims.append(('label', net, x, y, ang))

    def _stub(self, prims, net, x, y, pin_ang, length=2 * G):
        if net == NC:
            prims.append(('nc', x, y))
            return
        dx, dy, lang = {0: (-1, 0, 180), 180: (1, 0, 0), 90: (0, 1, 270), 270: (0, -1, 90)}[pin_ang]
        x2, y2 = x + dx * length, y + dy * length
        prims.append(('wire', x, y, x2, y2))
        self._end(prims, net, x2, y2, lang)

    # ------------------------------------------------------------ groups
    def _lane(self, prims, pool, anchor, net, x, y, sx, covered, own):
        """Draw the two-pin parts hanging on 'net' outward from (x, y); sx = -1 left, +1 right.
        Parts are taken through a signal net from anywhere in the section, but through a supply rail
        only from the anchor's own block (the parts declared right after it)."""
        d = self.design
        anchor_nets = set(anchor.pinnet.values())
        while True:
            if net in d.grounds:
                mine = []
            elif net in d.rails:
                mine = [p for p in own if not p.placed and net in p.pinnet.values() and self._two_pin(p)]
            else:
                mine = [p for p in pool if not p.placed and net in p.pinnet.values() and self._two_pin(p)]
            shunts, series = [], None
            for p in mine:
                near = next(n for n, v in p.pinnet.items() if v == net)
                other = next(v for n, v in p.pinnet.items() if n != near)
                if other == net:
                    continue
                more = [q for q in pool if q is not p and not q.placed and other in q.pinnet.values()]
                if other in d.rails:
                    more = [q for q in own if q is not p and not q.placed and other in q.pinnet.values() and self._two_pin(q)]
                    power = not more
                else:
                    power = other in d.grounds
                if not power and other not in anchor_nets and other != NC and series is None and (more or len(d.nets.get(other, [])) > 1):
                    series = (p, near, other)
                else:
                    shunts.append((p, near, other))
            if not shunts and not series:
                break
            for p, near, other in shunts:
                x2 = x + sx * COL
                prims.append(('wire', x, y, x2, y))
                up = other in d.rails
                fx, fy = self._place_two(prims, p, near, x2, y, (0, -1 if up else 1))
                covered.add((p.ref, near))
                if other in d.grounds or other in d.rails:
                    prims.append(('pwr', other, fx, fy))
                else:
                    prims.append(('wire', fx, fy, fx, fy + G))
                    prims.append(('label', other, fx, fy + G, 270))
                prims.append(('junc', x2, y))
                x = x2
            if not series:
                break
            p, near, other = series
            # the net carries on elsewhere as well: mark it before the series part
            rest = [t for t in d.nets.get(net, []) if (t[0], t[1]) not in covered and t[0] != p.ref]
            if net in d.rails:
                prims.append(('pwr', net, x, y))
            else:       # always named, also when the net ends here: see the note at the end of this function
                prims.append(('wire', x, y, x, y - 2 * G))
                prims.append(('label', net, x, y - 2 * G, 90))
                prims.append(('junc', x, y))
            x2 = x + sx * G
            prims.append(('wire', x, y, x2, y))
            fx, fy = self._place_two(prims, p, near, x2, y, (sx, 0))
            covered.add((p.ref, near))
            covered.add((p.ref, next(n for n in p.pinnet if n != near)))
            x, net = fx, other
        rest = [t for t in d.nets.get(net, []) if (t[0], t[1]) not in covered]
        if net in d.grounds or net in d.rails or rest:
            x2 = x + sx * 2 * G
            prims.append(('wire', x, y, x2, y))
            self._end(prims, net, x2, y, 180 if sx < 0 else 0)
        else:
            if prims and prims[-1][0] == 'junc':
                prims.pop()
            # a net that lives wholly in this lane still gets its name, so that KiCad's netlist uses the
            # design's net names and not "Net-(U2-SS)": the board's net classes go by name
            if net != NC:
                prims.append(('label', net, x, y, 180 if sx < 0 else 0))

    def _group(self, anchor, pool):
        prims = [('sym', anchor, 0.0, 0.0, 0)]
        anchor.placed = True
        wide = anchor.lib_id.split(':')[1] in WIDE_SYMS
        seen = {}
        for num, name, px, py, ang in anchor.pins:
            net = anchor.pinnet[num]
            key = (px, py)
            if key in seen:
                assert seen[key] == net, '%s: stacked pins on different nets' % anchor.ref
                continue
            seen[key] = net
            x, y = px, -py
            if net == NC:
                prims.append(('nc', x, y))
            elif ang in (0, 180) and (wide or not any(q[4] == ang and (q[2], q[3]) != (px, py) and abs(q[3] - py) < WIDE - 0.01 for q in anchor.pins)):
                covered = {(anchor.ref, n) for n, v in anchor.pinnet.items() if v == net}
                self._lane(prims, pool, anchor, net, x, y, -1 if ang == 0 else 1, covered, anchor.own)
            else:
                self._stub(prims, net, x, y, ang)
        return prims

    def _single(self, p):
        prims = [('sym', p, 0.0, 0.0, 0)]
        p.placed = True
        seen = set()
        for num, name, px, py, ang in p.pins:
            if (px, py) in seen:
                continue
            seen.add((px, py))
            self._stub(prims, p.pinnet[num], px, -py, ang)
        return prims

    # ------------------------------------------------------------ emit
    def _bbox(self, prims):
        xs, ys = [], []

        def add(x, y):
            xs.append(x)
            ys.append(y)
        for pr in prims:
            k = pr[0]
            if k == 'sym':
                p, ox, oy, rot = pr[1:]
                for num, name, px, py, ang in p.pins:
                    dx, dy = xf(px, py, rot)
                    add(ox + dx, oy + dy)
                s = self._sym(p.lib_id)
                for u in find(s, 'symbol'):
                    for r in find(u, 'rectangle'):
                        for c in (first(r, 'start'), first(r, 'end')):
                            dx, dy = xf(float(c[1]), float(c[2]), rot)
                            add(ox + dx, oy + dy)
                add(ox - 4, oy - 4)
                add(ox + 4 + len(p.value) * 1.1, oy + 4)
            elif k == 'wire':
                add(pr[1], pr[2])
                add(pr[3], pr[4])
            elif k == 'label':
                net, x, y, ang = pr[1:]
                L = len(net) * 1.6 + 5
                dx, dy = {0: (L, 0), 180: (-L, 0), 90: (0, -L), 270: (0, L)}[ang]
                add(x, y - 1.5)
                add(x + dx, y + dy + 1.5)
            elif k == 'pwr':
                net, x, y = pr[1:]
                add(x - 3 - len(net) * 0.6, y - 5)
                add(x + 3 + len(net) * 0.6, y + 5)
            else:
                add(pr[1], pr[2])
        return min(xs), min(ys), max(xs), max(ys)

    def _emit(self, prims, dx, dy):
        d = self.design
        for pr in prims:
            k = pr[0]
            if k == 'sym':
                self._emit_sym(pr[1], pr[2] + dx, pr[3] + dy, pr[4])
            elif k == 'wire':
                a = (round(pr[1] + dx, 4), round(pr[2] + dy, 4))
                b = (round(pr[3] + dx, 4), round(pr[4] + dy, 4))
                if a != b:
                    self.items.append([S('wire'), [S('pts'), [S('xy'), a[0], a[1]], [S('xy'), b[0], b[1]]],
                                       [S('stroke'), [S('width'), 0], [S('type'), S('default')]], [S('uuid'), uid('w-%s-%s-%s' % (self.name, a, b))]])
            elif k == 'junc':
                x, y = round(pr[1] + dx, 4), round(pr[2] + dy, 4)
                self.items.append([S('junction'), [S('at'), x, y], [S('diameter'), 0], [S('color'), 0, 0, 0, 0], [S('uuid'), uid('j-%s-%s-%s' % (self.name, x, y))]])
            elif k == 'nc':
                x, y = round(pr[1] + dx, 4), round(pr[2] + dy, 4)
                self.items.append([S('no_connect'), [S('at'), x, y], [S('uuid'), uid('nc-%s-%s-%s' % (self.name, x, y))]])
            elif k == 'label':
                net, x, y, ang = pr[1], round(pr[2] + dx, 4), round(pr[3] + dy, 4), pr[4]
                just = 'left' if ang in (0, 90) else 'right'
                self.items.append([S('global_label'), net, [S('shape'), S('passive')], [S('at'), x, y, ang],
                                   [S('effects'), [S('font'), [S('size'), 1.27, 1.27]], [S('justify'), S(just)]],
                                   [S('uuid'), uid('gl-%s-%s-%s-%s' % (self.name, net, x, y))],
                                   [S('property'), 'Intersheetrefs', '${INTERSHEET_REFS}', [S('at'), 0, 0, 0], font(hide=True)]])
            elif k == 'pwr':
                net, x, y = pr[1], round(pr[2] + dx, 4), round(pr[3] + dy, 4)
                self.npwr += 1
                d.npwr += 1
                lib_id = 'power:GND' if net in d.grounds else d.name + ':' + net
                s = self._sym(lib_id)
                lp = {p[1]: p for p in find(s, 'property')}
                ref = '#PWR%03d' % d.npwr
                va = first(lp['Value'], 'at')
                c = [S('symbol'), [S('lib_id'), lib_id], [S('at'), x, y, 0], [S('unit'), 1],
                     [S('exclude_from_sim'), S('no')], [S('in_bom'), S('yes')], [S('on_board'), S('yes')], [S('dnp'), S('no')],
                     [S('uuid'), uid('pwr-%s-%d' % (self.name, self.npwr))],
                     prop('Reference', ref, x, y, hide=True),
                     prop('Value', net, x + float(va[1]), y - float(va[2])),
                     prop('Footprint', '', x, y, hide=True), prop('Datasheet', '', x, y, hide=True),
                     prop('Description', '', x, y, hide=True),
                     [S('pin'), '1', [S('uuid'), uid('pwrpin-%s-%d' % (self.name, self.npwr))]],
                     [S('instances'), [S('project'), d.name, [S('path'), '/%s/%s' % (d.root_uuid, self.uuid), [S('reference'), ref], [S('unit'), 1]]]]]
                self.items.append(c)

    def _emit_sym(self, p, ox, oy, rot):
        d = self.design
        ox, oy = round(ox, 4), round(oy, 4)
        c = [S('symbol'), [S('lib_id'), p.lib_id], [S('at'), ox, oy, rot], [S('unit'), 1],
             [S('exclude_from_sim'), S('no')], [S('in_bom'), S('yes')], [S('on_board'), S('yes')],
             [S('dnp'), S('yes' if p.dnp else 'no')], [S('uuid'), uid('sym-' + p.ref)]]
        hidden = p.ref.startswith('#')
        two = len(p.pins) == 2 and not hidden
        tang = 90 if rot in (90, 270) else 0
        if two:
            pts = [xf(px, py, rot) for num, name, px, py, ang in p.pins]
            if abs(pts[0][0] - pts[1][0]) < 1e-6:
                c.append(prop('Reference', p.ref, ox + 2.2, oy - 1.1, tang, justify='left'))
                c.append(prop('Value', p.value, ox + 2.2, oy + 1.1, tang, justify='left'))
            else:
                c.append(prop('Reference', p.ref, ox, oy - 3.2, tang))
                c.append(prop('Value', p.value, ox, oy + 3.2, tang))
        else:
            for pname, val in (('Reference', p.ref), ('Value', p.value)):
                a = first(p.lp[pname], 'at')
                eff = first(p.lp[pname], 'effects')
                j = first(eff, 'justify') if eff else None
                c.append(prop(pname, val, ox + float(a[1]), oy - float(a[2]), int(float(a[3])) if len(a) > 3 else 0,
                              hide=hidden and pname == 'Reference', justify=' '.join(str(t) for t in j[1:]) if j else None))
        c.append(prop('Footprint', p.footprint, ox, oy, hide=True))
        c.append(prop('Datasheet', p.lp['Datasheet'][2] if 'Datasheet' in p.lp else '', ox, oy, hide=True))
        c.append(prop('Description', p.lp['Description'][2] if 'Description' in p.lp else '', ox, oy, hide=True))
        for k, v in (('LCSC', p.lcsc), ('MPN', p.mpn), ('Manufacturer', p.mfr), ('Note', p.note)):
            if v:
                c.append(prop(k, v, ox, oy, hide=True))
        for num in sorted({q[0] for q in p.pins}):
            c.append([S('pin'), num, [S('uuid'), uid('pin-%s-%s' % (p.ref, num))]])
        c.append([S('instances'), [S('project'), d.name, [S('path'), '/%s/%s' % (d.root_uuid, self.uuid), [S('reference'), p.ref], [S('unit'), 1]]]])
        self.items.append(c)

    def layout(self):
        sections, cur = [], [None, []]
        for e in self.entries:
            if isinstance(e, tuple):
                sections.append(cur)
                cur = [e[1], []]
            else:
                cur[1].append(e)
        sections.append(cur)
        cx, cy, rowh = 20.0, 20.0, 0.0
        for title, parts in sections:
            if not parts and not title:
                continue
            cy += rowh + (10 if rowh else 0)
            cx, rowh = 20.0, 0.0
            if title:
                self.items.append([S('text'), title, [S('exclude_from_sim'), S('no')], [S('at'), cx, cy, 0],
                                   [S('effects'), [S('font'), [S('size'), 2.5, 2.5]], [S('justify'), S('left'), S('bottom')]],
                                   [S('uuid'), uid('t-%s-%s' % (self.name, title))]])
                cy += 6
            groups = []
            anchors = [p for p in parts if len(p.pins) > 2 or (len(p.pins) == 2 and not self._two_pin(p))]
            cur_anchor = None
            for p in parts:
                if p in anchors:
                    cur_anchor = p
                    p.own = []
                elif cur_anchor is not None:
                    cur_anchor.own.append(p)
            for a in anchors:
                groups.append(self._group(a, parts))
            for p in parts:
                if not p.placed:
                    groups.append(self._single(p))
            for prims in groups:
                x0, y0, x1, y1 = self._bbox(prims)
                w, h = x1 - x0 + 10, y1 - y0 + 10
                if cx + w > self.pw - 15 and rowh:
                    cx, cy, rowh = 20.0, cy + rowh, 0.0
                dx = round((cx - x0 + 5) / G) * G
                dy = round((cy - y0 + 5) / G) * G
                assert cy + h < self.ph - 10, 'sheet %s is full (%d of %d mm)' % (self.name, cy + h, self.ph)
                self._emit(prims, dx, dy)
                cx += w
                rowh = max(rowh, h)

    def write(self, folder):
        d = self.design
        self.layout()
        ls = [S('lib_symbols')]
        for lib_id, s in self.used.items():
            s = copy.deepcopy(s)
            s[1] = lib_id
            ls.append(s)
        sch = [S('kicad_sch'), [S('version'), 20250114], [S('generator'), 'eeschema'], [S('generator_version'), '9.0'],
               [S('uuid'), self.uuid], [S('paper'), self.paper],
               [S('title_block'), [S('title'), d.title + ': ' + self.title], [S('date'), d.date], [S('rev'), d.rev]],
               ls] + self.items + [[S('embedded_fonts'), S('no')]]
        open(os.path.join(folder, '%s-%s.kicad_sch' % (d.name, self.name)), 'w', encoding='utf8', newline='\n').write(dump(sch) + '\n')


class Design:
    def __init__(self, name, title, date, rev, rails=(), grounds=('GND',)):
        self.name, self.title, self.date, self.rev = name, title, date, rev
        self.root_uuid = uid('root')
        self.sheets, self.refs, self.nets, self.nflag, self.npwr = [], {}, {}, 0, 0
        self.rails, self.grounds = set(rails), set(grounds)
        for r in rails:
            power_symbol(r)

    def sheet(self, name, title, paper='A0'):
        s = Sheet(self, name, title, paper)
        self.sheets.append(s)
        return s

    def write(self, folder):
        os.makedirs(os.path.join(folder, 'lib'), exist_ok=True)
        items = []
        for i, sh in enumerate(self.sheets):
            x, y = 25.4 + (i % 4) * 63.5, 38.1 + (i // 4) * 38.1
            fn = '%s-%s.kicad_sch' % (self.name, sh.name)
            items.append([S('sheet'), [S('at'), x, y], [S('size'), 50.8, 25.4], [S('exclude_from_sim'), S('no')], [S('in_bom'), S('yes')],
                          [S('on_board'), S('yes')], [S('dnp'), S('no')],
                          [S('stroke'), [S('width'), 0.1524], [S('type'), S('solid')]], [S('fill'), [S('color'), 0, 0, 0, 0.0]],
                          [S('uuid'), sh.uuid],
                          [S('property'), 'Sheetname', sh.title, [S('at'), x, y - 0.8, 0], font(justify='left bottom')],
                          [S('property'), 'Sheetfile', fn, [S('at'), x, y + 26.2, 0], font(justify='left top')],
                          [S('instances'), [S('project'), self.name, [S('path'), '/' + self.root_uuid, [S('page'), str(i + 2)]]]]])
            sh.write(folder)
        libf = [S('kicad_symbol_lib'), [S('version'), 20241209], [S('generator'), 'e39logger_gen'], [S('generator_version'), '9.0']] + list(CUSTOM.values())
        open(os.path.join(folder, 'lib', self.name + '.kicad_sym'), 'w', encoding='utf8', newline='\n').write(dump(libf) + '\n')
        root = [S('kicad_sch'), [S('version'), 20250114], [S('generator'), 'eeschema'], [S('generator_version'), '9.0'],
                [S('uuid'), self.root_uuid], [S('paper'), 'A4'],
                [S('title_block'), [S('title'), self.title], [S('date'), self.date], [S('rev'), self.rev]],
                [S('lib_symbols')]] + items + [[S('sheet_instances'), [S('path'), '/', [S('page'), '1']]], [S('embedded_fonts'), S('no')]]
        open(os.path.join(folder, self.name + '.kicad_sch'), 'w', encoding='utf8', newline='\n').write(dump(root) + '\n')

    def report(self):
        return sorted(n for n, pins in self.nets.items() if len(pins) == 1)

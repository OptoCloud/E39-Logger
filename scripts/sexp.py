"""Minimal S-expression reader/writer for KiCad files."""
import re

BS = chr(92)
DQ = chr(34)


class Sym(str):
    """Unquoted token."""


_tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')


def _unesc(s):
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == BS and i + 1 < len(s):
            n = s[i + 1]
            out.append({'n': chr(10), 't': chr(9)}.get(n, n))
            i += 2
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def parse(text):
    stack = [[]]
    pos = 0
    while True:
        m = _tok.match(text, pos)
        if not m:
            break
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            x = stack.pop()
            stack[-1].append(x)
        elif m.group(3) is not None:
            stack[-1].append(_unesc(m.group(3)))
        else:
            stack[-1].append(Sym(m.group(4)))
    return stack[0][0]


def q(s):
    return DQ + s.replace(BS, BS + BS).replace(DQ, BS + DQ).replace(chr(10), BS + 'n') + DQ


def fmt(v):
    if isinstance(v, bool):
        return 'yes' if v else 'no'
    if isinstance(v, int):
        return str(v)
    s = ('%.6f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def dump(x, ind=0):
    if isinstance(x, Sym):
        return str(x)
    if isinstance(x, str):
        return q(x)
    if isinstance(x, (int, float)):
        return fmt(x)
    if all(not isinstance(i, list) for i in x):
        return '(' + ' '.join(dump(i) for i in x) + ')'
    out = '(' + dump(x[0])
    brk = False
    for i in x[1:]:
        if isinstance(i, list) or brk:
            brk = True
            out += '\n' + '\t' * (ind + 1) + dump(i, ind + 1)
        else:
            out += ' ' + dump(i)
    return out + '\n' + '\t' * ind + ')'


def find(x, name):
    return [i for i in x[1:] if isinstance(i, list) and i and i[0] == name]


def first(x, name):
    r = find(x, name)
    return r[0] if r else None

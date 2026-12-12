"""JLCPCB assembly files from fab/e39logger-bom.csv and KiCad's position file.

Writes fab/jlcpcb/bom-jlcpcb.csv (Comment, Designator, Footprint, LCSC Part #) and
fab/jlcpcb/cpl-jlcpcb.csv (Designator, Mid X, Mid Y, Layer, Rotation).  Parts marked NM (not
fitted) and parts without a JLCPCB number are left out of both and listed.  Rotations are KiCad's:
JLCPCB's own part orientations differ for some packages and must be checked in their preview.

python jlc_files.py   (any python 3)
"""
import csv
import os

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fab = os.path.join(here, 'fab')
out = os.path.join(fab, 'jlcpcb')
rows = list(csv.DictReader(open(os.path.join(fab, 'e39logger-bom.csv'), encoding='utf8')))
fitted, left = set(), []
with open(os.path.join(out, 'bom-jlcpcb.csv'), 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f)
    w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for r in rows:
        refs = r['References'].split()
        if r['Value'] == 'NM' or not r['LCSC']:
            left += refs
            continue
        fitted |= set(refs)
        w.writerow([r['Value'], ','.join(refs), r['Footprint'].split(':')[-1], r['LCSC']])
n = 0
with open(os.path.join(out, 'cpl-jlcpcb.csv'), 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f)
    w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    seen = set()
    for r in csv.DictReader(open(os.path.join(out, 'pos-kicad.csv'), encoding='utf8')):
        if r['Ref'] in fitted:
            w.writerow([r['Ref'], '%.4fmm' % float(r['PosX']), '%.4fmm' % float(r['PosY']), 'Top' if r['Side'] == 'top' else 'Bottom', '%g' % float(r['Rot'])])
            seen.add(r['Ref'])
            n += 1
print('parts list: %d lines, %d parts; placement: %d parts' % (len(rows) - len({r['References'] for r in rows if r['Value'] == 'NM' or not r['LCSC']}), len(fitted), n))
print('left out (not fitted or no number):', ' '.join(left))
print('in the parts list but without a position:', ' '.join(sorted(fitted - seen)))

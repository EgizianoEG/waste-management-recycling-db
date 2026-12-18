# -*- coding: utf-8 -*-
"""Check 4/4: verify every relationship appears on exactly one A3 sheet and no attribute/entity is dropped."""
import glob
import io
import re
import sys

sys.path.insert(0, 'build')
from erdgen import ASSOCIATIVE, AUDIT, MODULE, parse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ents, rels = parse()
sheets = ['build/out_map.dot'] + sorted(glob.glob('build/out_M[1-6].dot'))
txt = {f: open(f, encoding='utf-8').read() for f in sheets}

fails = []
# --- relationships: each must be drawn on exactly one sheet ---
loc = {}
for r in rels:
    if 'specialization' in r['card']:
        sid = 'spec_%s' % r['left']
        on = [f for f in sheets if re.search(r'^\s*%s -- %s \[' % (sid, re.escape(r['right'])), txt[f], re.M)]
    else:
        on = [f for f in sheets if re.search(r'^\s*%s \[' % r['id'], txt[f], re.M)]
    loc[r['id']] = on
    if len(on) == 0: fails.append('%s (%s) appears on NO sheet' % (r['id'], r['desc'][:45]))
    elif len(on) > 1: fails.append('%s appears on %d sheets: %s' % (r['id'], len(on), on))
print('relationships in catalog      :', len(rels))
print('drawn exactly once            :', sum(1 for v in loc.values() if len(v) == 1))
print('  on module map               :', sum(1 for v in loc.values() if v and 'out_map' in v[0]))
print('  on a module detail sheet    :', sum(1 for v in loc.values() if len(v) == 1 and v[0] != 'build/out_map.dot'))

# --- attributes: each must appear on at least one sheet ---
expect = set()
for e, cols in ents.items():
    for c in cols:
        n, k = c['name'], c['key']
        if n in AUDIT or '/' in n: continue
        if e in ASSOCIATIVE:
            if not k.startswith('PK'): expect.add((e, n))
            continue
        if 'FK' in k: continue
        expect.add((e, n))
allt = '\n'.join(txt.values())
missing = []
for e, n in sorted(expect):
    if not re.search(r'[>"]%s[<"&]' % re.escape(n), allt):
        missing.append('%s.%s' % (e, n))
print('attributes expected on sheets :', len(expect))
print('attributes missing everywhere :', missing if missing else 'NONE')
if missing: fails.append('attributes missing from every sheet: %s' % missing)

# --- every entity box appears somewhere ---
boxed = set()
for f in sheets:
    boxed |= set(re.findall(r'^\s*([a-z_]+) \[label=<<B>', txt[f], re.M))
exp_boxes = {e for e in ents if e not in ASSOCIATIVE}
nb = sorted(exp_boxes - boxed)
print('entities never drawn as a box :', nb if nb else 'NONE')
if nb: fails.append('entities missing: %s' % nb)
print()
print('RESULT:', 'PASS' if not fails else 'FAIL')
for f in fails: print('  -', f)
sys.exit(1 if fails else 0)

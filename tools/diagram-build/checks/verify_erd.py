# -*- coding: utf-8 -*-
"""Check 2/4: verify generated ERD DOT attributes, boxes, FK omissions, and key notation against the catalog."""
import io
import os
import re
import sys

sys.path.insert(0, 'build')
from erdgen import ASSOCIATIVE, AUDIT, DERIVED, PARTIAL_KEY, WEAK, parse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

dotf = sys.argv[1]
ents, rels = parse()

def labels_by_shape(path):
    """Scan a generated DOT file tracking the active default `node [shape=...]` state.

    Returns a dict mapping shape name ('ellipse', 'box', 'diamond', 'circle') to
    tuples of (node_id, clean_label, is_partial_key, raw_attr_body).
    """
    shape = 'ellipse'
    res = {'ellipse': [], 'box': [], 'diamond': [], 'circle': []}
    for line in open(path, encoding='utf-8'):
        s = line.strip()
        m = re.match(r'^node \[(.*)\];$', s)
        if m:
            sm = re.search(r'shape=([a-z]+)', m.group(1))
            if sm: shape = sm.group(1)
            continue
        m = re.match(r'^([A-Za-z0-9_]+) \[(.*)\];$', s)
        if not m: continue
        if m.group(1) in ('graph','node','edge'): continue
        nid, body = m.group(1), m.group(2)
        own = re.search(r'shape=([a-z]+)', body)
        sh = own.group(1) if own else shape
        lm = re.search(r'label=<(.*?)>\s*(?:,|$)', body) or re.search(r'label="([^"]*)"', body)
        if not lm: continue
        lab = re.sub(r'<[^>]*>', '', lm.group(1))
        lab = lab.replace('&nbsp;', '').strip()
        is_partial = lab.endswith('*')
        lab = lab.rstrip('*').strip()
        if lab: res.setdefault(sh, []).append((nid, lab, is_partial, body))
    return res

L = labels_by_shape(dotf)
ovals = {lab for _, lab, _, _ in L['ellipse']}
boxes = {nid for nid, _, _, _ in L['box']}
partials = {lab for _, lab, p, _ in L['ellipse'] if p}
dashed_italic = {lab for _, lab, _, b in L['ellipse'] if 'dashed' in b and lab not in partials}

expect = set()
for e, cols in ents.items():
    if e in ASSOCIATIVE:
        for c in cols:
            if c['name'] not in AUDIT and '/' not in c['name'] and not c['key'].startswith('PK'):
                expect.add(c['name'])
        continue
    for c in cols:
        n, k = c['name'], c['key']
        if n in AUDIT or '/' in n: continue
        if 'FK' in k: continue
        expect.add(n)
expect |= {'full_name', 'address'}

fkcols = {c['name'] for e, cs in ents.items() for c in cs
          if 'FK' in c['key'] and not c['key'].startswith('PK')}
expect_boxes = {e for e in ents if e not in ASSOCIATIVE}

fails = []
print('=== ERD vs CATALOG :', dotf, '===')
print('attribute ovals expected : %d   found: %d' % (len(expect), len(ovals & expect)))
miss = sorted(expect - ovals); ex = sorted(ovals - expect)
print('  MISSING :', miss if miss else 'NONE')
print('  EXTRA   :', ex if ex else 'NONE')
if miss: fails.append('missing attributes')
if ex: fails.append('extra attributes')
print('entity boxes : %d (expect %d) -> %s' % (len(boxes), len(expect_boxes),
      'MATCH' if boxes == expect_boxes else 'MISMATCH %s / %s' %
      (sorted(expect_boxes - boxes), sorted(boxes - expect_boxes))))
if boxes != expect_boxes: fails.append('entity boxes')
# an oval is a leak only if it is an FK *of the entity it hangs off*
fk_by_ent = {e: {c['name'] for c in cs if 'FK' in c['key'] and not c['key'].startswith('PK')}
             for e, cs in ents.items()}
leak = sorted({lab for nid, lab, _, _ in L['ellipse']
               for e in [nid.split('__')[0]] if e in fk_by_ent and lab in fk_by_ent[e]})
print('FK ovals leaked :', leak if leak else 'NONE  (correct: FKs are not Chen attributes)')
if leak: fails.append('FK ovals leaked')
print('partial keys marked :', sorted(partials), '-> %s' %
      ('OK' if partials == PARTIAL_KEY else 'EXPECTED %s' % sorted(PARTIAL_KEY)))
if partials != PARTIAL_KEY: fails.append('partial keys')
print('derived (dashed+italic) :', sorted(dashed_italic), '-> %s' %
      ('OK' if dashed_italic == DERIVED else 'EXPECTED %s' % sorted(DERIVED)))
if dashed_italic != DERIVED: fails.append('derived attrs')
print('weak entity boxes (peripheries=2) :', sorted(
      nid for nid, _, _, b in L['box'] if 'peripheries=2' in b))
ident = [lab for _, lab, _, b in L['diamond'] if 'peripheries=2' in b]
print('identifying (double) diamonds :', sorted(ident))
print('specialization circles        :', [lab for _, lab, _, _ in L['circle']])
print()
print('RESULT:', 'PASS' if not fails else 'FAIL -> ' + ', '.join(fails))
sys.exit(1 if fails else 0)

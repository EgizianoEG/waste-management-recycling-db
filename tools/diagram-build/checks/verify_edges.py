# -*- coding: utf-8 -*-
"""Check 3/4: verify cardinality, participation, EER specialization arcs, and recursive role labels."""
import io
import re
import sys

sys.path.insert(0, 'build')
from erdgen import ASSOCIATIVE, parse

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
dotf = sys.argv[1]
dot = open(dotf, encoding='utf-8').read()
ents, rels = parse()
fails = []
print('=== RELATIONSHIP EDGES vs CATALOG :', dotf, '===')
for r in rels:
    rid, l, rt = r['id'], r['left'], r['right']
    if 'specialization' in r['card']:
        sid = 'spec_%s' % l
        e_l = re.search(r'^\s*%s -- %s \[([^\]]*)\];' % (re.escape(l), sid), dot, re.M)
        e_r = re.search(r'^\s*%s -- %s \[([^\]]*)\];' % (sid, re.escape(rt)), dot, re.M)
        if not (e_l and e_r):
            fails.append('%s %s: specialization edge(s) missing' % (rid, r['desc'][:40])); continue
        dl, br = 'black:black' in e_l.group(1), e_r.group(1)
        if dl != r['lp']:
            fails.append('%s %s--%s: superclass participation drawn %s, catalog says %s'
                         % (rid, l, rt, 'TOTAL' if dl else 'partial', 'total' if r['lp'] else 'partial'))
        if '8834' not in br:
            fails.append('%s: subtype arc missing subset symbol' % rid)
        if 'black:black' in br:
            fails.append('%s: subtype arc should be single line (double line belongs on superclass side)' % rid)
        continue
    # find both edges of this relationship
    e_l = re.search(r'^\s*%s -- %s \[([^\]]*)\];' % (re.escape(l), rid), dot, re.M) or \
          re.search(r'^\s*%s -- %s \[([^\]]*)\];' % (rid, re.escape(l)), dot, re.M)
    e_r = re.search(r'^\s*%s -- %s \[([^\]]*)\];' % (rid, re.escape(rt)), dot, re.M) or \
          re.search(r'^\s*%s -- %s \[([^\]]*)\];' % (re.escape(rt), rid), dot, re.M)
    if not (e_l and e_r):
        fails.append('%s %s: edge(s) missing' % (rid, r['desc'][:40])); continue
    bl, br = e_l.group(1), e_r.group(1)
    dl, dr = 'black:black' in bl, 'black:black' in br
    if dl != r['lp']:
        fails.append('%s %s--%s: left participation drawn %s, catalog says %s'
                     % (rid, l, rt, 'TOTAL' if dl else 'partial', 'total' if r['lp'] else 'partial'))
    if dr != r['rp']:
        fails.append('%s %s--%s: right participation drawn %s, catalog says %s'
                     % (rid, l, rt, 'TOTAL' if dr else 'partial', 'total' if r['rp'] else 'partial'))
    if 'specialization' in r['card']:
        if '8834' not in br: fails.append('%s: subtype arc missing subset symbol' % rid)
        continue
    want = ('M', 'N') if r['card'].startswith('M:N') else (('1', '1') if r['card'] == '1:1' else ('1', 'N'))
    def card_of(body):
        m = re.search(r'label="([^"]*)"', body)
        if m: return m.group(1)
        m = re.search(r'label=<(.*?)>\s*(?:,|$)', body)          # HTML label
        if m:
            txt = re.sub(r'<[^>]*>', ' ', m.group(1)).strip()
            mm = re.match(r'([1NM])\b', txt)
            return mm.group(1) if mm else txt
        return '?'
    g = (card_of(bl), card_of(br))
    if g != want:
        fails.append('%s %s--%s: cardinality drawn %s, catalog says %s (%s)'
                     % (rid, l, rt, g, want, r['card']))
print('relationships checked :', len(rels))
# mixed notation check
mixed = re.findall(r'label="(0\.\.\d|\d\.\.\d)"', dot)
if mixed: fails.append('mixed (min,max) notation present: %s' % set(mixed))
# recursive role labels
rec = [r for r in rels if 'unary' in r['card']]
for r in rec:
    seg = re.findall(r'^\s*(?:%s -- %s|%s -- %s) \[([^\]]*)\];' %
                     (r['left'], r['id'], r['id'], r['right']), dot, re.M)
    if not any('label' in x and ('original' in x or 'duplicate' in x) for x in seg):
        fails.append('%s recursive relationship lacks role labels (Lecture 3 "Role")' % r['id'])
    else:
        print('recursive %s role labels : present' % r['id'])
print()
if fails:
    print('FAILURES (%d):' % len(fails))
    for f in fails: print('  -', f)
else:
    print('RESULT: PASS - every cardinality and participation matches the catalog')
sys.exit(1 if fails else 0)

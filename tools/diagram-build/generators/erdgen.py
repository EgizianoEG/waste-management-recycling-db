# -*- coding: utf-8 -*-
"""Generate Chen-notation ERD .dot files from 12_entity_catalog_28.md.

Single source of truth: the entity catalog. Invoked from the temporary staging directory
created by build.py, supporting modes: full, a3, map, and modules.
"""
import io
import os
import platform
import re
import sys

if __name__ == '__main__':
    # Force UTF-8 on Windows consoles so Unicode symbols in log lines do not fail.
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

_SYS = platform.system()
SYM_FONT = 'Segoe UI Symbol' if _SYS == 'Windows' else ('Apple Symbols' if _SYS == 'Darwin' else 'DejaVu Sans')

CAT = '12_entity_catalog_28.md'
AUDIT = {'created_at', 'deleted_at', 'created_at / deleted_at'}
DERIVED = {'total_cost_egp', 'net_weight_kg', 'accepted_weight_kg', 'sla_due_at', 'is_sla_met'}
PARTIAL_KEY = {'reading_at', 'output_line_no', 'history_seq_no', 'otp_seq_no'}
ASSOCIATIVE = {'truck_stream_compatibility', 'route_bin_stop', 'trip_bin_pickup'}
WEAK = {'bin_sensor_reading', 'processed_material_output', 'request_status_history', 'otp_verification'}
SUBTYPE = {'driver': 'employee', 'facility_inspector': 'employee'}
# composite attributes: parent -> children (children must exist as columns)
COMPOSITE = {'employee': {'full_name': ['first_name', 'last_name']},
             'citizen': {'full_name': ['first_name', 'last_name'],
                         'address': ['street', 'city']}}
MODULE = {}

def parse():
    """Parse entities, columns, modules, and the 42 relationships from the markdown catalog.

    Returns:
        tuple[dict, list]: (entities_by_name, relationships_list)
    """
    s = open(CAT, encoding='utf-8').read()
    body = s.split('## Entity list by module')[1].split('## Structural totals')[0]
    ents, cur, mod = {}, None, None
    for line in body.split('\n'):
        # Match module headings such as: "### M1: Geography & Smart Bins (5 entities)"
        m = re.match(r'^### (M\d)\s*[:—]\s*(.+?) \(\d+ entit', line)
        if m:
            mod = (m.group(1), m.group(2))
            continue
        # Match numbered entity headings such as: "#### 1. `waste_code`"
        m = re.match(r'^#### \d+\. `([a-z_]+)`', line)
        if m:
            cur = m.group(1)
            ents[cur] = []
            MODULE[cur] = mod
            continue
        # Parse markdown table rows whose first cell starts with a backtick-quoted column name.
        if cur and line.startswith('| `'):
            p = [x.strip() for x in line.strip('|').split('|')]
            if len(p) >= 4:
                ents[cur].append({
                    'name': p[0].strip('`'),
                    'key': p[3],
                    'null': p[2],
                    'notes': ' '.join(p[4:]),
                })

    # Parse the 6-column Relationship summary table (R1..R42).
    blk = s[s.index('## Relationship summary'):s.index('### Relationship totals')]
    rels = []
    for m in re.finditer(
        r'^\| R(\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|',
        blk,
        re.M,
    ):
        rid, desc, card, fk, lp, rp = [g.strip() for g in m.groups()]
        dm = re.match(r'^([a-z_]+) \*\*([A-Za-z_]+)\*\* ([a-z_]+)', desc)
        if not dm:
            continue
        rels.append({
            'id': 'R' + rid,
            'left': dm.group(1),
            'verb': dm.group(2),
            'right': dm.group(3),
            'card': card,
            'fk': fk,
            'lp': 'total' in lp.lower(),
            'rp': 'total' in rp.lower(),
            'desc': desc,
        })
    return ents, rels

def attrs_for(ent, cols):
    """Attribute ovals for an entity box: no FK-only columns, no audit columns."""
    out = []
    comp = COMPOSITE.get(ent, {})
    childset = {c for ch in comp.values() for c in ch}
    for c in cols:
        n, k = c['name'], c['key']
        if n in AUDIT or '/' in n: continue
        is_pk = k.startswith('PK')
        is_fk = 'FK' in k
        if is_fk and not is_pk: continue           # S5: no FK ovals in a Chen ERD
        if is_pk and is_fk: continue               # weak owner-FK: carried by the identifying diamond
        if n in childset: continue                 # emitted under its composite parent
        out.append({'name': n, 'pk': is_pk, 'partial': n in PARTIAL_KEY,
                    'derived': n in DERIVED,
                    'ak': k.startswith('UQ') and c['null'] == 'N'})
    for parent, children in comp.items():
        out.append({'name': parent, 'pk': False, 'partial': False, 'derived': False,
                    'ak': False, 'children': children})
    return out

def oval(nid, a):
    lab, style, extra = a['name'], [], ''
    if a['pk'] and not a['partial']:
        lab = (
            '<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="1">'
            '<TR><TD BORDER="1" SIDES="B">%s</TD></TR></TABLE>>' % a['name']
        )
    elif a['partial']:
        lab = (
            '<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="1">'
            '<TR><TD BORDER="1" SIDES="B">%s</TD><TD>&nbsp;*</TD></TR></TABLE>>' % a['name']
        )
    elif a['derived']:
        lab = '<<I>%s</I>>' % a['name']; style.append('dashed')
    elif a['ak']:
        lab = '<<B>%s</B>>' % a['name']
    else:
        lab = '"%s"' % a['name']
    st = ',style="%s"' % ','.join(style) if style else ''
    return '    %s [label=%s%s%s];' % (nid, lab, st, extra)

HDR_LEGEND = (
 '<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="5" CELLPADDING="5">'
 '<TR><TD BGCOLOR="#F4F6FA" BORDER="1" COLOR="#1F4E79"><B>Regular entity</B></TD>'
 '<TD BGCOLOR="#FFF2E6" BORDER="1" COLOR="#CC5500">Weak entity (double box)</TD>'
 '<TD BGCOLOR="#FFF2CC" BORDER="1" COLOR="#A66F00">Diamond: relationship</TD>'
 '<TD BGCOLOR="#F8CBAD" BORDER="1" COLOR="#CC5500">Double: identifying</TD></TR>'
 '<TR><TD ALIGN="LEFT" COLSPAN="2">Oval: attribute &#183; <U>key</U> &#183; <U>partial</U>* &#183; <B>alternate</B></TD>'
 '<TD ALIGN="LEFT" COLSPAN="2"><I>Derived attribute</I>: dashed oval | 1 / N / M: cardinality</TD></TR>'
 '<TR><TD ALIGN="LEFT" COLSPAN="2">Single: partial | Double: total</TD>'
 '<TD ALIGN="LEFT" COLSPAN="2">Purple (d): disjoint specialization</TD></TR>'
 '</TABLE>')

NOTE_FK = ('<FONT POINT-SIZE="11" COLOR="#555555">'
  'Relationships map to foreign keys or junction tables. Audit columns are omitted.</FONT>')

def entity_node_keys(e, cols):
    """A3 overview: box shows entity name + PK + alternate keys only."""
    weak = e in WEAK
    rows = ['<B>%s</B>' % e.upper()]
    pk = [c['name'] for c in cols if c['key'].startswith('PK')]
    if weak:
        own = [c['name'] for c in cols if c['key'].startswith('PK') and 'FK' in c['key']]
        par = [c['name'] for c in cols if c['key'].startswith('PK') and 'FK' not in c['key']]
        rows.append('<U>%s</U>, <U>%s</U>*' % (', '.join(own), ', '.join(par)))
    else:
        rows.append('<U>%s</U>' % ', '.join(pk))
    ak = [c['name'] for c in cols if c['key'].startswith('UQ') and c['null'] == 'N']
    if ak: rows.append('<B>%s</B>' % ', '.join(ak))
    style = ('peripheries=2,fillcolor="#FFF2E6",color="#CC5500"' if weak
             else 'fillcolor="#F4F6FA",color="#1F4E79"')
    return ('    %s [label=<%s>,shape=box,style=filled,%s,penwidth=1.6,fontsize=11];'
            % (e, '<BR/>'.join(rows), style))

def entity_node(e, cols):
    weak = e in WEAK
    lab = '<<B>%s</B>>' % e.upper().replace('_', '_<BR/>') if len(e) > 17 else '<<B>%s</B>>' % e.upper()
    style = ('peripheries=2,fillcolor="#FFF2E6",color="#CC5500"' if weak
             else 'fillcolor="#F4F6FA",color="#1F4E79"')
    return '    %s [label=%s,shape=box,style=filled,%s,penwidth=1.6,fontsize=12];' % (e, lab, style)

def emit(entities, rels, ents_cols, fname, title, subtitle, engine='neato',
         with_attrs=True, size=None, extra_graph=''):
    L = ['// GENERATED by build/erdgen.py from %s - do not hand-edit' % CAT,
         'graph ERD {']
    g = ['  layout=%s' % engine, 'overlap=false', 'splines=true', 'sep="+9"',
         'fontname="Helvetica"', 'labelloc="t"',
         'label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="1">'
         '<TR><TD ALIGN="LEFT"><FONT POINT-SIZE="18"><B>%s</B></FONT></TD></TR>'
         '<TR><TD ALIGN="LEFT"><FONT POINT-SIZE="12">%s</FONT></TD></TR>'
         '<TR><TD ALIGN="LEFT">%s</TD></TR>'
         '<TR><TD ALIGN="LEFT">%s</TD></TR></TABLE>>'
         % (title, subtitle, HDR_LEGEND, NOTE_FK)]
    if size: g.append('size="%s"' % size); g.append('ratio=compress')
    if extra_graph: g.append(extra_graph)
    L.append('  graph [%s];' % ', '.join(g))
    L.append('  node [fontname="Helvetica", fontsize=10];')
    L.append('  edge [fontname="Helvetica", fontsize=10, color="#444444", len=1.0];')
    L.append('')
    shown = [e for e in entities if e not in ASSOCIATIVE]
    for e in shown:
        L.append(entity_node(e, ents_cols[e]) if with_attrs
                 else entity_node_keys(e, ents_cols[e]))
    L.append('')
    if with_attrs:
        L.append('  node [shape=ellipse,style="",fillcolor=white,color="#555555",'
                 'penwidth=1.0,peripheries=1,fontsize=10,width=0.5,height=0.28];')
        for e in shown:
            aa = attrs_for(e, ents_cols[e])
            if not aa: continue
            L.append('  // ---- %s ----' % e)
            ids = []
            for i, a in enumerate(aa):
                nid = '%s__%d' % (e, i)
                L.append(oval(nid, a).replace('    ', '  '))
                ids.append((nid, a))
            L.append('  %s -- { %s };' % (e, ' '.join(n for n, _ in ids)))
            for nid, a in ids:
                if 'children' in a:
                    for j, ch in enumerate(a['children']):
                        cid = '%s_c%d' % (nid, j)
                        L.append('  %s [label="%s"];' % (cid, ch))
                        L.append('  %s -- %s;' % (nid, cid))
            L.append('')
    return L

# Graphviz draws two parallel lines when a colon-separated color pair is given.
# In Chen notation, a double line indicates total participation.
DOUBLE = 'color="black:black"'

def rel_attrs(assoc, ents_cols):
    """Non-key, non-audit columns of an associative entity -> ovals on the diamond."""
    out = []
    for c in ents_cols.get(assoc, []):
        if c['name'] in AUDIT or '/' in c['name']: continue
        if c['key'].startswith('PK'): continue
        out.append({'name': c['name'], 'pk': False, 'partial': False,
                    'derived': c['name'] in DERIVED,
                    'ak': c['key'].startswith('UQ')})
    return out

def emit_rels(L, rels, ents_cols, only=None):
    L.append('  // ================= RELATIONSHIPS =================')
    L.append('  node [shape=diamond,style=filled,fillcolor="#FFF2CC",color="#A66F00",'
             'penwidth=1.3,peripheries=1,fontsize=10,width=1.0,height=0.55];')
    assoc_by_pair = {}
    for a in ASSOCIATIVE:
        pk = [c['name'] for c in ents_cols.get(a, []) if c['key'].startswith('PK')]
        assoc_by_pair[a] = pk
    # Track superclasses that already emitted a shared (d) specialization circle so
    # multiple subtypes (e.g. driver, facility_inspector) branch from one circle per Elmasri Ch. 4.
    seen_spec = set()
    for r in rels:
        l, rt = r['left'], r['right']
        if only and (l not in only or rt not in only): continue
        rid, card = r['id'], r['card']
        # --- EER specialization: ONE shared circle (d) per superclass + subset symbol ---
        if 'specialization' in card:
            sid = 'spec_%s' % l
            if sid not in seen_spec:
                seen_spec.add(sid)
                L.append('  %s [shape=circle,label="d",width=0.34,height=0.34,fixedsize=true,'
                         'fillcolor="#E1D5E7",color="#663399",fontsize=12,peripheries=1];' % sid)
                L.append('  %s -- %s [len=0.8,weight=6%s];'
                         % (l, sid, ', ' + DOUBLE if r['lp'] else ''))
            L.append('  %s -- %s [headlabel=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" '
                     'CELLPADDING="1" BGCOLOR="white"><TR><TD><FONT FACE="%s" POINT-SIZE="13">'
                     '&#8834;</FONT></TD></TR></TABLE>>,labeldistance=2.35,labelangle=26,len=0.8,weight=6]; // %s'
                     % (sid, rt, SYM_FONT, rid))
            continue
        # --- M:N with an associative entity: diamond + its attribute ovals ---
        is_mn = card.startswith('M:N')
        is_weak = 'identifying' in card
        peri = 2 if is_weak else 1
        fill = '#F8CBAD' if is_weak else '#FFF2CC'
        edge = '#CC5500' if is_weak else '#A66F00'
        L.append('  %s [label="%s",peripheries=%d,fillcolor="%s",color="%s"];'
                 % (rid, r['verb'], peri, fill, edge))
        if r['id'] == 'R35':   # recursive role labels on distinct port-to-port branches
            L.append(
                '  %s -- %s [headlabel=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" '
                'CELLPADDING="1" BGCOLOR="white"><TR><TD>1&nbsp;&nbsp;<I>original</I></TD></TR></TABLE>>,'
                'tailport=w,headport=w,len=2.2,fontsize=10,labeldistance=3,labelangle=20];' % (l, rid)
            )
            L.append(
                '  %s -- %s [taillabel=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" '
                'CELLPADDING="1" BGCOLOR="white"><TR><TD>N&nbsp;&nbsp;<I>duplicate</I></TD></TR></TABLE>>,'
                'tailport=e,headport=e,len=2.2,fontsize=10,labeldistance=3,labelangle=-20];' % (rid, rt)
            )
            continue
        lc, rc = ('M', 'N') if is_mn else (('1', '1') if card == '1:1' else ('1', 'N'))
        L.append(
            '  %s -- %s [label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" '
            'CELLPADDING="1" BGCOLOR="white"><TR><TD>%s</TD></TR></TABLE>>%s];'
            % (l, rid, lc, ', ' + DOUBLE if r['lp'] else '')
        )
        L.append(
            '  %s -- %s [label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" '
            'CELLPADDING="1" BGCOLOR="white"><TR><TD>%s</TD></TR></TABLE>>%s];'
            % (rid, rt, rc, ', ' + DOUBLE if r['rp'] else '')
        )
        if is_mn:
            assoc = None
            for a, pk in assoc_by_pair.items():
                tgt = {l, rt}
                if a == 'truck_stream_compatibility' and tgt == {'truck', 'waste_stream'}: assoc = a
                if a == 'route_bin_stop' and tgt == {'collection_route', 'smart_bin'}: assoc = a
                if a == 'trip_bin_pickup' and tgt == {'collection_trip', 'smart_bin'}: assoc = a
            if assoc:
                aa = rel_attrs(assoc, ents_cols)
                if aa:
                    L.append('  node [shape=ellipse,style="",fillcolor=white,color="#A66F00",'
                             'penwidth=1.0,peripheries=1,fontsize=10,width=0.5,height=0.28];')
                    ids = []
                    for i, a in enumerate(aa):
                        nid = '%s_a%d' % (rid, i)
                        L.append(oval(nid, a).replace('    ', '  '))
                        ids.append(nid)
                    L.append('  %s -- { %s } [color="#A66F00",style=dotted,len=0.55,weight=4];'
                             % (rid, ' '.join(ids)))
                    L.append('  node [shape=diamond,style=filled,fillcolor="#FFF2CC",'
                             'color="#A66F00",peripheries=1,width=1.0,height=0.55];')
    L.append('}')
    return L

if __name__ == '__main__':
    ents_cols, rels = parse()
    names = list(ents_cols)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'full'
    if mode == 'full':
        L = emit(names, rels, ents_cols, None,
                 'Waste Management &amp; Recycling System | Full Chen ERD',
                 '25 entity boxes and 3 M:N relationships map to 28 relations.',
                 engine='neato', with_attrs=True)
        emit_rels(L, rels, ents_cols)
        open('build/out_full.dot', 'w', encoding='utf-8').write('\n'.join(L))
        print('wrote build/out_full.dot')
    elif mode == 'a3':
        L = emit(names, rels, ents_cols, None,
                 'Waste Management &amp; Recycling System | Chen ERD (R#2)',
                 '25 entity boxes and 3 M:N relationships map to 28 relations. '
                 'Attribute detail on the six module sheets.',
                 engine='dot', with_attrs=False, size='15.8,10.8',
                 extra_graph='rankdir=LR, nodesep=0.22, ranksep=0.65, concentrate=false')
        emit_rels(L, rels, ents_cols)
        open('build/out_a3.dot', 'w', encoding='utf-8').write('\n'.join(L))
        print('wrote build/out_a3.dot')
    elif mode == 'map':
        inter = [r for r in rels
                 if MODULE.get(r['left'], (None,))[0] != MODULE.get(r['right'], (None,))[0]]
        touched = {e for r in inter for e in (r['left'], r['right'])}
        mods = {}
        for e, m in MODULE.items():
            if m and e in touched and e not in ASSOCIATIVE: mods.setdefault(m, []).append(e)
        L = ['// GENERATED by build/erdgen.py - do not hand-edit', 'graph ERDMAP {']
        L.append('  graph [layout=dot, rankdir=LR, nodesep=0.20, ranksep=0.85, overlap=false, '
                 'splines=true, fontname="Helvetica", labelloc="t", compound=true, '
                 'label=<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="1">'
                 '<TR><TD ALIGN="LEFT"><FONT POINT-SIZE="18"><B>Chen ERD | Module Map</B></FONT></TD></TR>'
                 '<TR><TD ALIGN="LEFT"><FONT POINT-SIZE="12">%d inter-module relationships. '
                 'Find the other %d on the six module sheets.</FONT></TD></TR>'
                 '<TR><TD ALIGN="LEFT">%s</TD></TR></TABLE>>];'
                 % (len(inter), len(rels) - len(inter), HDR_LEGEND))
        L.append('  node [fontname="Helvetica", fontsize=11];')
        L.append('  edge [fontname="Helvetica", fontsize=10, color="#444444"];')
        for i, ((mid, mname), es) in enumerate(sorted(mods.items())):
            L.append('  subgraph cluster_%s {' % mid)
            L.append('    label=<<B>%s</B> &#183; %s>; fontsize=13; style="rounded,filled"; '
                     'fillcolor="#FBFBFD"; color="#9AA7B8";' % (mid, mname.replace('&', '&amp;')))
            for e in es:
                L.append('  ' + entity_node_keys(e, ents_cols[e]).strip().replace('fontsize=11', 'fontsize=11'))
            L.append('  }')
        emit_rels(L, inter, ents_cols)
        open('build/out_map.dot', 'w', encoding='utf-8').write('\n'.join(L))
        print('wrote build/out_map.dot (%d inter-module relationships, %d entities)'
              % (len(inter), len(touched)))
    elif mode == 'modules':
        mods = {}
        for e, m in MODULE.items():
            if m: mods.setdefault(m, []).append(e)
        for (mid, mname), es in sorted(mods.items()):
            # include neighbours referenced by this module's relationships, as context
            core = set(es)
            ctx = set()
            for r in rels:
                if r['left'] in core or r['right'] in core:
                    ctx |= {r['left'], r['right']}
            show = [e for e in names if e in core]
            L = emit(show, rels, ents_cols, None,
                     'ERD | Module %s: %s' % (mid, mname.replace('&','&amp;')),
                     'Full Chen attribute detail. Inter-module links are shown on the module map sheet.',
                     engine='neato', with_attrs=True, size='16.0,11.0')
            emit_rels(L, rels, ents_cols, only=core)
            open('build/out_%s.dot' % mid, 'w', encoding='utf-8').write('\n'.join(L))
            print('wrote build/out_%s.dot  (%d entities)' % (mid, len(show)))

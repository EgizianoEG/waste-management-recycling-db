# -*- coding: utf-8 -*-
"""Rebuild the BEFORE-normalization ERD from src_erd_before_normalization.dot.

Drops out-of-scope entities (fee_payment, notification per SRS.md §1.3).
Default mode keeps only key and violating attribute ovals so sheet 09 reads at A2;
pass `full` to retain every attribute for the single-image PNG (image 2).
"""
import io
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
FULL = (len(sys.argv) > 1 and sys.argv[1] == 'full')
s = open('src_erd_before_normalization.dot', encoding='utf-8').read()
DROP = {'FEE_PAYMENT', 'NOTIFICATION'}

head, rest = s.split('// ========== ATTRIBUTE OVALS ==========', 1)
attr_part, rel_part = rest.split('// ========== RELATIONSHIPS', 1)
rel_part = '// ========== RELATIONSHIPS' + rel_part

# --- entity declarations ---
head = head.replace('CITIZEN; SERVICE_REQUEST [label="SERVICE_\\nREQUEST"]; FEE_PAYMENT;',
                    'CITIZEN; SERVICE_REQUEST [label="SERVICE_\\nREQUEST"];')
head = head.replace('ROLE_E [label="ROLE"]; USER_ACCOUNT; AUDIT_LOG; NOTIFICATION;',
                    'ROLE_E [label="ROLE"]; USER_ACCOUNT; AUDIT_LOG;')
head = head.replace('21 entities', '19 entities')
head = head.replace('// Entity count: 21 (vs 30 in AFTER)', '// Entity count: 19 (vs 28 in AFTER)')
head = head.replace(
    'ATTRIBUTE_SCOPE',
    'All modeled attributes shown.' if FULL else
    'Problematic attributes and keys shown. Clean entities appear without ovals.',
)

# --- attribute blocks, parsed properly ---
blocks = re.split(r'\n(?=    // ---------- )', attr_part)
kept = []
for b in blocks:
    m = re.search(r'// ---------- ([A-Z_]+)', b)
    if not m:
        kept.append(b); continue
    ent = m.group(1)
    if ent in DROP:
        continue
    # the comment name and the node id differ for abbreviated entities
    # (// ---------- VEHICLE_MAINTENANCE_ORDER ----  vs  node id VMO)
    idm = re.search(r'^\s*([A-Z][A-Z_0-9]*) -- \{', b, re.M)
    node_id = idm.group(1) if idm else ent
    declared = dict(re.findall(r'^\s*([a-z][a-z0-9_]*) (\[label=.*?\];)\s*$', b, re.M))
    # multi-declaration lines: id [..]; id [..];
    for mm in re.finditer(r'([a-z][a-z0-9_]*) (\[label=(?:[^\[\]]|\[[^\]]*\])*?\]);', b):
        declared[mm.group(1)] = mm.group(2) + ';'
    violating = {k for k, v in declared.items() if 'FFCDD2' in v or 'FFE0B2' in v}
    keyish = {k for k, v in declared.items() if '<U>' in v}
    # FK ovals are dashed-and-unfilled in the source. Drop them for the same reason the
    # AFTER ERD does: a FK is not a Chen attribute, and a dashed oval means "derived".
    fk_only = {k for k, v in declared.items()
               if 'style=dashed' in v and 'fillcolor' not in v and k not in violating}
    keep_ids = (set(declared) if FULL else (violating | keyish)) - fk_only
    if not violating and not FULL:         # clean entity: box only
        kept.append('    // ---------- %s (clean on this sheet - attribute ovals omitted) ----------' % ent)
        continue
    out = ['    // ---------- %s ----------' % ent]
    for k in declared:
        if k in keep_ids:
            out.append('    %s %s' % (k, declared[k]))
    out.append('    %s -- { %s };' % (node_id, ' '.join(k for k in declared if k in keep_ids)))
    kept.append('\n'.join(out))
attr_part = '\n'.join(kept)

# --- relationships involving dropped entities ---
rel_part = re.sub(r'\n[^\n]*(?:FEE_PAYMENT|NOTIFICATION)[^\n]*', '', rel_part)
rel_part = re.sub(r'R_pays\s*\[label="pays"\];\s*', '', rel_part)
rel_part = re.sub(r'R_notified\s*\[label="notified"\];\s*', '', rel_part)
rel_part = re.sub(r'(?<![A-Za-z_])R_pays(?![A-Za-z_])\s*', '', rel_part)
rel_part = re.sub(r'(?<![A-Za-z_])R_notified(?![A-Za-z_])\s*', '', rel_part)

# Put cardinalities on the two branches adjoining each diamond, where they
# avoid the more congested entity and attribute clusters. White cell fills
# protect the figures where another edge crosses nearby.
_label = (
    r'<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" '
    r'CELLPADDING="1" BGCOLOR="white"><TR><TD>\2</TD></TR></TABLE>>'
)
rel_part = re.sub(
    r'(\b[A-Z][A-Z_0-9]* -- R_\w+\s*\[)label="(1|N|0\.\.1)"',
    r'\1labeldistance=2.0, labelangle=30, headlabel=' + _label,
    rel_part,
)
rel_part = re.sub(
    r'(\bR_\w+ -- [A-Z][A-Z_0-9]*\s*\[)label="(1|N|0\.\.1)"',
    r'\1labeldistance=2.0, labelangle=-30, taillabel=' + _label,
    rel_part,
)

out = head + '// ========== ATTRIBUTE OVALS ==========\n' + attr_part + '\n' + rel_part
# Keep the print sheet compact and give the complete view more breathing room.
out = (out.replace('sep="+12"', 'sep="+14"').replace('len=0.9', 'len=1.15') if FULL
       else out.replace('sep="+12"', 'sep="+10"').replace('len=0.9', 'len=0.65')
       .replace('layout=neato,', 'layout=neato, start=305,'))
open('build/out_before_full.dot' if FULL else 'build/out_before.dot', 'w', encoding='utf-8').write(out)

# Integrity check: ensure every node referenced in an edge was actually declared above
# (Graphviz silently creates blank default ovals for undeclared node IDs).
decl = set()
for mm in re.finditer(r'([A-Za-z][A-Za-z0-9_]*) \[label=', out): decl.add(mm.group(1))
# bare entity declarations: "WASTE_CODE; ZONE; ..." in the rectangles block
rect = out.split('ENTITY RECTANGLES')[1].split('ATTRIBUTE OVALS')[0]
for mm in re.finditer(r'\b([A-Z][A-Z_0-9]*)\b\s*(?=[;\n])', rect): decl.add(mm.group(1))
used = set()
for m in re.finditer(r'--\s*\{([^}]*)\}', out):
    used |= {x for x in m.group(1).split() if re.match(r'^[A-Za-z][A-Za-z0-9_]*$', x)}
for m in re.finditer(r'^\s*([A-Za-z][A-Za-z0-9_]*) -- ([A-Za-z][A-Za-z0-9_]*)', out, re.M):
    used |= {m.group(1), m.group(2)}
phantom = sorted(u for u in used - decl if not u.startswith('R_'))
print('wrote build/out_before%s.dot' % ('_full' if FULL else ''))
print('phantom oval references :', phantom if phantom else 'NONE')
ents = len(re.findall(r'\b[A-Z][A-Z_0-9]*\b(?=;)', head.split('ENTITY RECTANGLES')[1]))
print('dropped entities still referenced :',
      [d for d in DROP if d in out] or 'NONE')
sys.exit(1 if phantom else 0)

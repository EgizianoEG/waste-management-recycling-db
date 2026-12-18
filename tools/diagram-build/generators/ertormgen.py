# -*- coding: utf-8 -*-
"""Split the Lecture-5 7-step mapping walkthrough into two A3-legible sheets.

Sheet 1 contains steps 1-4; sheet 2 contains steps 5-7 plus the final summary table.
An invisible edge chain forces Graphviz `dot` to stack clusters vertically top-to-bottom.
"""
import io
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

src = open('src_er_to_rm_mapping_steps.dot', encoding='utf-8').read()
head, rest = src.split('    subgraph cluster_s1 {', 1)
rest = '    subgraph cluster_s1 {' + rest

# Extract each top-level cluster block (cluster_s1..cluster_s7 and cluster_sum).
blocks = re.findall(r'(    subgraph cluster_(s\d|sum) \{.*?\n    \}\n)', rest, re.S)

SHEETS = {
    '1': ['s1', 's2', 's3', 's4'],
    '2': ['s5', 's6', 's7', 'sum'],
}

for sheet, want in SHEETS.items():
    keep = [b for b, n in blocks if n in want]
    h = head.replace(
        '(Lecture 5, Elmasri Ch. 9 · 7 steps)',
        '(Lecture 5, Elmasri Ch. 9 · 7 steps) — sheet %s of 2' % sheet,
    )
    nodes = [n for _, n in blocks if n in want]

    # Invisible backbone chaining the left-hand ER cards so each step renders below the last.
    chain = (
        '    edge [style=invis, penwidth=0, arrowhead=none, minlen=1];\n    '
        + ' '.join(
            '%s_er -> %s_er;' % (nodes[i], nodes[i + 1])
            for i in range(len(nodes) - 1)
            if nodes[i + 1] != 'sum'
        )
    )
    if 'sum' in nodes:
        prev = nodes[nodes.index('sum') - 1]
        chain += ' %s_er -> summary;' % prev

    out = h + ''.join(keep) + '\n' + chain + '\n}\n'
    fn = 'build/out_ertorm_s%s.dot' % sheet
    open(fn, 'w', encoding='utf-8').write(out)
    print('wrote %s : steps %s' % (fn, ', '.join(want)))

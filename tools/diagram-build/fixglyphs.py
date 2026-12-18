# -*- coding: utf-8 -*-
"""Wrap glyphs that Helvetica lacks in a symbol font, inside HTML-like labels only.
Verified visually: Helvetica renders these as .notdef boxes. Graphviz reports the same
estimated text width either way, so this cannot be detected programmatically."""
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
RISKY = '\u25C7\u222A\u27F7\u2299\u2282\u2286\u2705'   # diamond union longarrow circleddot subset subseteq check
FACE = 'Segoe UI Symbol'

def fix(text):
    out, i, n, hits = [], 0, len(text), 0
    while i < n:
        m = re.compile(r'label\s*=\s*<').search(text, i)
        if not m:
            out.append(text[i:]); break
        out.append(text[i:m.end()])
        depth, j = 1, m.end()
        while j < n and depth:
            if text[j] == '<': depth += 1
            elif text[j] == '>': depth -= 1
            j += 1
        body = text[m.end():j-1]
        def wrap(mo):
            return '<FONT FACE="%s">%s</FONT>' % (FACE, mo.group(0))
        # don't re-wrap something already inside a FACE= span
        if 'FACE="%s"' % FACE not in body:
            body, k = re.subn('[' + RISKY + ']+', wrap, body)
            hits += k
        out.append(body + '>')
        i = j
    return ''.join(out), hits

if __name__ == '__main__':
    total = 0
    for f in sys.argv[1:]:
        s = open(f, encoding='utf-8').read()
        # any risky char sitting in a plain quoted label would be a problem we cannot fix
        for q in re.finditer(r'label\s*=\s*"([^"]*)"', s):
            bad = [c for c in q.group(1) if c in RISKY]
            if bad: print('  WARNING %s: risky glyph %r in a quoted label' % (f, bad))
        new, k = fix(s)
        if k:
            open(f, 'w', encoding='utf-8').write(new)
            print('  %-42s wrapped %d glyph run(s)' % (f, k))
        total += k
    print('total glyph runs wrapped:', total)

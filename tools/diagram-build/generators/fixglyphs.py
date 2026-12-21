# -*- coding: utf-8 -*-
"""Wrap glyphs that Helvetica lacks in a symbol font, inside HTML-like labels only.

Helvetica renders certain Unicode math/diagram glyphs as missing-glyph (.notdef) boxes,
while Graphviz still estimates normal widths for them (making the bug invisible to checks).
A bracket-depth scan is used instead of a regex because DOT HTML labels can contain
nested tags such as `<<B>text</B>>`.
"""
import io
import platform
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Glyphs missing from Helvetica: diamond, union, long double arrow, circled dot,
# subset and subset-or-equal.
RISKY = '\u25C7\u222A\u27F7\u2299\u2282\u2286'
_SYS = platform.system()
FACE = 'Segoe UI Symbol' if _SYS == 'Windows' else ('Apple Symbols' if _SYS == 'Darwin' else 'DejaVu Sans')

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
        # Leave room below a key when another line follows in the same cell.
        # Keep this idempotent because "all" prepares both paper and PNG jobs.
        new = re.sub(
            r'(</U>(?:(?!<BR|</TD).)*?<BR[^>]*/>)(?!<FONT POINT-SIZE="4">)',
            r'\1<FONT POINT-SIZE="4">&#160;</FONT><BR ALIGN="LEFT"/>',
            new,
        )
        if new != s:
            open(f, 'w', encoding='utf-8').write(new)
            print('  %-42s wrapped %d glyph run(s)' % (f, k))
        total += k
    print('total glyph runs wrapped:', total)

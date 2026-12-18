# Diagram and document generators

These build the diagrams in [`docs/erd/`](../../docs/erd/) (`pdf/`, `svg/`, `png/`) and
[`docs/design/ENTITY_REFERENCE.md`](../../docs/design/ENTITY_REFERENCE.md) from a single source of
truth: [`docs/design/12_entity_catalog_28.md`](../../docs/design/12_entity_catalog_28.md).

They are committed so the diagrams are reproducible and auditable rather than hand-drawn artefacts
nobody can regenerate.

## Why they exist

An earlier revision kept the ERD, the relational-schema diagram, the mapping document and the
normalization proof as four hand-maintained files. They drifted into mutual contradiction:
`trip_bin_pickup` had two incompatible column sets across four files, `route_bin_stop` had three
different names for one column plus a minutes-versus-seconds unit conflict, and five foreign keys
disagreed about whether they pointed at `employee` or at the `driver` subtype. Each file was
individually plausible, which is why nobody caught it.

Generating everything from the catalog makes that class of error structurally impossible.

## What each script does

| Script | Output |
| --- | --- |
| `erdgen.py` | Chen ERD — `full` (one sheet), `map` (inter-module), `modules` (six per-module sheets) |
| `schemagen.py` | relational-schema diagram; `compact` for the keys-only overview |
| `normgen.py` | the 14 BEFORE→AFTER normalization strips; `1` / `2` split them across two A3 sheets |
| `beforegen.py` | the pre-normalization ERD; `full` keeps every attribute, default trims to keys + violations for A3 |
| `ertormgen.py` | splits the Lecture-5 7-step walkthrough across two A3 sheets |
| `rationalegen.py` | `ENTITY_REFERENCE.md` — per-entity, per-relationship, per-FK rationale |
| `readmegen.py` | the measured print-size table in `docs/erd/README.md` |
| `fixglyphs.py` | wraps glyphs Helvetica lacks (`◇ ∪ ⟷ ⊙ ⊂`) in a symbol font |
| `build_all.sh` | regenerates and renders everything as SVG + PDF |
| `make_images.sh` | renders the six single-image PNGs |
| `verify_all.sh` | the four consistency checks below |

`src_*.dot` are the three diagrams written by hand rather than generated: the pre-normalization ERD,
the UNF→1NF→2NF→3NF method walkthrough, and the ER→RM step walkthrough.

## The four checks

`verify_all.sh` exits non-zero if any of these fail. All four pass for the committed diagrams.

1. **`verify_docs.py`** — the catalog, the ER→RM mapping document and the normalization proof name the
   identical 28 entities.
2. **`verify_erd.py`** — every catalog attribute appears as an oval and nothing extra does; no
   foreign-key ovals leak in; partial keys and derived attributes are correctly marked.
3. **`verify_edges.py`** — all 42 cardinalities and *both* participations per relationship match the
   catalog; the recursive relationship carries role labels; no sheet mixes `1`/`N` with `(min,max)`.
4. **`verify_coverage.py`** — each of the 42 relationships appears on exactly one A3 sheet, and no
   entity or attribute is missing from the set.

`rationalegen.py` additionally refuses to emit `ENTITY_REFERENCE.md` if any entity, relationship or
non-key column has no written explanation.

## Layout

```text
tools/diagram-build/
├── build.py          # Cross-platform Python 3 CLI (all | svg-pdf | png | verify)
├── generators/       # erdgen.py, schemagen.py, normgen.py, beforegen.py, ertormgen.py,
│                     # rationalegen.py, readmegen.py, fixglyphs.py
├── templates/        # Hand-written DOT templates (src_*.dot)
├── checks/           # Automated catalog consistency checks (verify_*.py)
├── build_all.sh      # Thin wrapper -> build.py svg-pdf
├── make_images.sh    # Thin wrapper -> build.py png
└── verify_all.sh     # Thin wrapper -> build.py verify
```

## Running them

Run `build.py` directly from the repository root on **Windows (PowerShell/CMD/Git Bash), macOS, or Linux**. It uses `sys.executable`, creates an isolated temporary staging directory (auto-cleaned on exit), and auto-detects Graphviz (`dot`/`neato`) on `PATH` and standard install locations.

```bash
python tools/diagram-build/build.py all       # rebuild 16 SVGs + PDFs, 6 PNGs, README, ENTITY_REFERENCE.md, and run all 4 checks
python tools/diagram-build/build.py svg-pdf   # rebuild 16 SVGs + PDFs + docs + run all 4 checks
python tools/diagram-build/build.py png       # render the 6 complete 150 dpi PNGs into docs/erd/png/
python tools/diagram-build/build.py verify    # run the 4 consistency checks without re-rendering
```

Requires **Python 3.11+** (standard library only) and **Graphviz** (tested on 16.1.3). On macOS/Linux, use `python3` if `python` is not mapped.

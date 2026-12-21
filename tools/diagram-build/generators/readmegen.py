"""Measure exported PDF pages and write the submission guide."""
from pathlib import Path
import pdfplumber

ROOT = Path("final_diagrams")
GUIDE = """# ERD and schema print guide

For one set, use **12 A3 sheets** (01 to 07 and 10 to 14), **one A2 sheet** (09) and **three A1 sheets** (08, 15 and 16).

Print the [PDFs](pdf/) at **actual size (100%)** on the paper shown below. Keep auto-rotation enabled and disable shrink-to-fit. The pages include 10 mm margins. Use the [SVGs](svg/) for vector viewing and the six [PNG overviews](png/) for zooming.

## Discussion order

- **R#2**. Submit sheets 01–07 on A3. Start with the 19 cross-module relationships on 01, then use the six module sheets for the other 23. Together they show 25 entity boxes, 3 many-to-many relationships mapped to junction tables, and 168 attribute ovals. Sheet 08 is an optional A1 overview.
- **Normalization**. Compare the starting model on 09 (A2) with the corrections and rationales on 10–11. Cases 11–13 retain dependencies in computed columns to avoid inconsistent writes. Sheet 12 walks through a single decomposition.
- **Mapping**. Sheets 13–14 explain the seven mapping steps and reconcile the 28 relations.
- **R#3**. Sheets 15–16 are A1 schema references. Use the [catalog](../design/12_entity_catalog_28.md) for the printable data dictionary.

## Recommended paper by file

Minimum type size is taken from non-space characters in each finished PDF, rounded to 0.1 pt. Inspect any size below the 7 pt target closely on a proof print. Larger sheets can also be viewed digitally or printed as tiles at 100% with overlap.

| Sheet | Paper | Width x height (mm) | Orientation | Minimum type | 7 pt check |
| --- | --- | --- | --- | ---: | --- |
"""

def measure(path):
    with pdfplumber.open(path) as pdf:
        if len(pdf.pages) != 1:
            raise ValueError(f"Expected one page in {path}")
        page = pdf.pages[0]
        width, height = page.width, page.height
        w, h = (round(x * 25.4 / 72) for x in (width, height))
        dims = tuple(sorted((w, h)))
        stock = {(297, 420): "A3", (420, 594): "A2", (594, 841): "A1"}[dims]
        expected = {"08": "A1", "09": "A2", "15": "A1", "16": "A1"}.get(path.name[:2], "A3")
        if stock != expected:
            raise ValueError(f"{path.name} expected {expected}, received {stock}")
        chars = [c for c in page.chars if c["text"].strip()]
        if any("\ufffd" in c["text"] or c["x0"] < 0 or c["top"] < 0
               or c["x1"] > width or c["bottom"] > height for c in chars):
            raise ValueError(f"Missing glyph or text outside page in {path}")
        size = min(c["size"] for c in chars)
        orientation = "Landscape" if width > height else "Portrait"
        check = "Small type" if size < 7 else "Meets target"
        return f"| [{path.stem}](pdf/{path.name}) | {stock} | {w} x {h} | {orientation} | {size:.1f} pt | {check} |"


TAIL = """
## Reading the ERD

Boxes denote entities, diamonds denote relationships and ovals denote attributes. Double borders identify weak entities and their identifying relationships. Keys have a solid underline. Partial keys in the module ERDs use a dashed underline and an asterisk. Bold indicates an alternate key, and a dashed oval indicates a derived value. Double lines indicate total participation. A circle marked d separates disjoint subtypes.

ERDs use relationships to express associations. Foreign key columns appear in the relational schemas. See the [design rationale](../design/DESIGN_RATIONALE.md) for supporting arguments.

Regenerate with the [diagram tools](../../tools/diagram-build/). Their four semantic checks cover the entity set, attributes, participation and cardinality, and module coverage.
"""

paths = sorted(ROOT.glob("*.pdf"))
if len(paths) != 16:
    raise ValueError("Expected 16 PDFs")
rows = [measure(path) for path in paths]
(ROOT / "README.md").write_text(GUIDE + "\n".join(rows) + "\n" + TAIL, encoding="utf-8")

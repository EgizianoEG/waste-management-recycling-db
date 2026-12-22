# CNC314 Discussion Copy

Print `pdf/submission-A4.pdf` (31 pages) at actual size on A4. It contains the eight-page report, Appendix A (11 pages), Appendix B (11 pages), and a final repository QR code page (`repo-qr.pdf`). Every A4 page carries the top-right corner stamp **`CNC314-F26-P06`**. Print `pdf/ERD-A3.pdf` separately at actual size on A3 with automatic orientation (unstamped, since A3 sheets are printed separately). The original diagram files remain in `../erd/pdf/`.

## Folder Layout

- **`pdf/`**: Final print-ready PDFs (`submission-A4.pdf`, `ERD-A3.pdf`, plus individual `report.pdf`, `dictionary.pdf`, `queries.pdf`, `repo-qr.pdf`).
- **`latex/`**: Clean LaTeX sources (`style.tex`, `report.tex`, `dictionary.tex`, `queries.tex`, `repo-qr.tex`), `screens/` PNG assets, and `latex-source.zip`.
- **`scripts/`**: Snapshot and build scripts (`capture.py`, `screens.cjs`, `prepare.py`, `package.py`).
- **`data/`**: Saved JSON inputs (`algebra1.json`, `algebra2.json`, `fields.json`, `outputs.json`).
- **`.tex-tmp/`**: Gitignored XeLaTeX auxiliary/telemetry output (`.aux`, `.log`, safe to delete anytime).

The source snapshot uses `main` at `25ca7b9` and the local `WasteManagementDB` sample database on 22 December 2026. Screenshots show the executed SQL Server results rendered in a local browser grid. They are not captures of SQL Server Management Studio. The statements omit source comments and use shorter line wrapping. The algebra uses grouping, left joins, and window functions as defined on the glossary page.

## Rebuild from Saved Results

From `docs/submission/latex/`, run XeLaTeX into `../.tex-tmp` so telemetry and auxiliary files stay out of `latex/`:

```bash
mkdir -p ../.tex-tmp
xelatex -interaction=nonstopmode "--output-directory=../.tex-tmp" report.tex
xelatex -interaction=nonstopmode "--output-directory=../.tex-tmp" dictionary.tex
xelatex -interaction=nonstopmode "--output-directory=../.tex-tmp" queries.tex
xelatex -interaction=nonstopmode "--output-directory=../.tex-tmp" repo-qr.tex
cp ../.tex-tmp/*.pdf ../pdf/
python ../scripts/package.py
```

Each uses `style.tex`, Calibri, and Consolas; `queries.tex` reads the PNGs in `latex/screens/`. `package.py` requires `pypdf` and assembles `pdf/submission-A4.pdf` (31 pages).

## Refresh the Snapshot

From `docs/submission/scripts/`:

```bash
python capture.py
node screens.cjs
python prepare.py
```

`capture.py` uses `pyodbc`, Windows authentication, and ODBC Driver 17 against the local demonstration database only. Check that the data contains no real personal information before sharing. `screens.cjs` requires Playwright and Edge. These commands overwrite the JSON snapshots, `latex/screens/`, and generated appendix `.tex` sources. Check the narrative, results, page breaks, and continuation rows against the new data before printing.

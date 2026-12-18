#!/usr/bin/env python3
"""Cross-platform CLI to generate, render, and verify all ERD & schema diagrams.

Works natively on Windows (PowerShell/CMD/Git Bash), macOS, and Linux using only
the Python 3 standard library plus Graphviz (dot/neato).

Usage:
    python tools/diagram-build/build.py [all | svg-pdf | png | verify]
"""
from __future__ import annotations

import argparse
import glob
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOL_DIR.parent.parent
DESIGN_DIR = REPO_ROOT / "docs" / "design"
ERD_DIR = REPO_ROOT / "docs" / "erd"

SHEETS = [
    ("01_erd_module_map", "build/out_map.dot", "dot"),
    ("02_erd_M1_geography_and_bins", "build/out_M1.dot", "neato"),
    ("03_erd_M2_fleet_and_workforce", "build/out_M2.dot", "neato"),
    ("04_erd_M3_scheduling_and_collection", "build/out_M3.dot", "neato"),
    ("05_erd_M4_recycling_operations", "build/out_M4.dot", "neato"),
    ("06_erd_M5_citizens_and_requests", "build/out_M5.dot", "neato"),
    ("07_erd_M6_auth_and_audit", "build/out_M6.dot", "neato"),
    ("08_erd_full_poster", "build/out_full.dot", "neato"),
    ("09_erd_before_normalization", "build/out_before.dot", "neato"),
    ("10_normalization_fixes_1to7", "build/out_norm_s1.dot", "dot"),
    ("11_normalization_fixes_8to14", "build/out_norm_s2.dot", "dot"),
    ("12_normalization_method", "src_normalization_method.dot", "dot"),
    ("13_er_to_rm_mapping_steps_1to4", "build/out_ertorm_s1.dot", "dot"),
    ("14_er_to_rm_mapping_steps_5to7", "build/out_ertorm_s2.dot", "dot"),
    ("15_relational_schema", "build/out_schema.dot", "dot"),
    ("16_relational_schema_keys_only", "build/out_schema_compact.dot", "dot"),
]

PNG_SHEETS = [
    ("1_ERD_complete", "build/out_full.dot", "neato"),
    ("2_ERD_before_normalization", "build/out_before_full.dot", "neato"),
    ("3_normalization_all_14_fixes", "build/out_norm.dot", "dot"),
    ("4_normalization_method_UNF_to_3NF", "src_normalization_method.dot", "dot"),
    ("5_relational_schema_complete", "build/out_schema.dot", "dot"),
    ("6_ER_to_relational_mapping_steps", "src_er_to_rm_mapping_steps.dot", "dot"),
]


def find_graphviz_bin(tool: str) -> str:
    """Locate a Graphviz executable ('dot' or 'neato') on PATH or common OS install folders."""
    found = shutil.which(tool)
    if found:
        return found
    candidates = []
    if platform.system() == "Windows":
        candidates.extend([
            Path(r"C:\Program Files\Graphviz\bin") / f"{tool}.exe",
            Path(r"C:\Program Files (x86)\Graphviz\bin") / f"{tool}.exe",
        ])
    elif platform.system() == "Darwin":
        candidates.extend([
            Path("/opt/homebrew/bin") / tool,
            Path("/usr/local/bin") / tool,
        ])
    else:
        candidates.extend([Path("/usr/bin") / tool, Path("/usr/local/bin") / tool])
    for c in candidates:
        if c.is_file():
            return str(c)
    raise SystemExit(
        f"ERROR: Graphviz '{tool}' not found on PATH or standard install locations.\n"
        "Install Graphviz: https://graphviz.org/download/ "
        "(e.g. `winget install Graphviz.Graphviz`, `brew install graphviz`, or `apt install graphviz`)."
    )


def run_py(script: str, args: list[str], cwd: Path, quiet: bool = False, check: bool = True) -> int:
    """Run a child Python script using the active interpreter with UTF-8 stdio enforced."""
    sys.stdout.flush()
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    res = subprocess.run(
        [sys.executable, script, *args],
        cwd=str(cwd),
        env=env,
        stdout=subprocess.DEVNULL if quiet else None,
    )
    if check and res.returncode != 0:
        raise SystemExit(res.returncode)
    return res.returncode


def prepare_stage(stage: Path) -> None:
    """Assemble a flat temporary working directory matching what the legacy scripts expect.

    Copying into a temp directory keeps the repository layout clean and avoids rewriting
    every relative path inside the individual generator and check scripts.
    """
    (stage / "build").mkdir(parents=True, exist_ok=True)
    (stage / "final_diagrams").mkdir(parents=True, exist_ok=True)
    for md in DESIGN_DIR.glob("*.md"):
        shutil.copy2(md, stage / md.name)
    for dot in (TOOL_DIR / "templates").glob("*.dot"):
        shutil.copy2(dot, stage / dot.name)
    for folder in ("generators", "checks"):
        for py in (TOOL_DIR / folder).glob("*.py"):
            shutil.copy2(py, stage / "build" / py.name)


def run_fixglyphs(stage: Path) -> None:
    dots = sorted(glob.glob(str(stage / "src_*.dot")) + glob.glob(str(stage / "build" / "out_*.dot")))
    run_py("build/fixglyphs.py", dots, stage, quiet=True)


def measure_svg(svg_path: Path) -> str:
    """Compute effective printed font size (pt) when fitting an SVG onto A3 paper.

    A3 paper at 72 pt/inch (420 x 297 mm) is 1191 x 842 pt. We pick whichever orientation
    (landscape or portrait) yields the larger scale factor, then multiply by Graphviz's
    internal SVG transform scale and the smallest font-size used in the file.
    Anything below 6 pt is flagged as POSTER (print at A2 or tile across A3 sheets).
    """
    s = svg_path.read_text(encoding="utf-8")
    m = re.search(r'width="([0-9.]+)pt" height="([0-9.]+)pt"', s)
    sc = re.search(r"scale\(([0-9.]+)", s)
    fonts = [float(x) for x in re.findall(r'font-size="([0-9.]+)', s)]
    w, h = float(m.group(1)), float(m.group(2))
    k = float(sc.group(1)) if sc else 1.0
    fit = max(min(1191 / w, 842 / h), min(842 / w, 1191 / h))
    eff = min(fonts) * k * fit
    tag = "OK" if eff >= 6 else "POSTER"
    return f"{int(w)}x{int(h)}pt  A3 {fit * 100:5.1f}%  text {eff:4.1f}pt  {tag}"


def build_svg_pdf(stage: Path) -> None:
    engines = {"dot": find_graphviz_bin("dot"), "neato": find_graphviz_bin("neato")}
    print("== generating .dot sources from catalog ==")
    for script, args in [
        ("build/erdgen.py", ["full"]),
        ("build/erdgen.py", ["map"]),
        ("build/erdgen.py", ["modules"]),
        ("build/schemagen.py", []),
        ("build/schemagen.py", ["compact"]),
        ("build/normgen.py", ["1"]),
        ("build/normgen.py", ["2"]),
        ("build/beforegen.py", []),
        ("build/ertormgen.py", []),
    ]:
        run_py(script, args, stage, quiet=True)
    run_fixglyphs(stage)

    print("== rendering 16 SVG + PDF sheets ==")
    out = stage / "final_diagrams"
    for stem, src, eng in SHEETS:
        svg_out = out / f"{stem}.svg"
        pdf_out = out / f"{stem}.pdf"
        subprocess.run([engines[eng], "-Tsvg", src, "-o", str(svg_out)], cwd=str(stage), stderr=subprocess.DEVNULL, check=True)
        subprocess.run([engines[eng], "-Tpdf", src, "-o", str(pdf_out)], cwd=str(stage), stderr=subprocess.DEVNULL, check=True)
        print(f"  {stem:44} {measure_svg(svg_out)}")

    run_py("build/rationalegen.py", [], stage)
    run_py("build/readmegen.py", [], stage)

    svg_dir, pdf_dir = ERD_DIR / "svg", ERD_DIR / "pdf"
    svg_dir.mkdir(parents=True, exist_ok=True)
    pdf_dir.mkdir(parents=True, exist_ok=True)
    for old in svg_dir.glob("*.svg"):
        old.unlink()
    for old in pdf_dir.glob("*.pdf"):
        old.unlink()
    for f in out.glob("*.svg"):
        shutil.copy2(f, svg_dir / f.name)
    for f in out.glob("*.pdf"):
        shutil.copy2(f, pdf_dir / f.name)
    shutil.copy2(out / "README.md", ERD_DIR / "README.md")
    shutil.copy2(stage / "ENTITY_REFERENCE.md", DESIGN_DIR / "ENTITY_REFERENCE.md")


def build_png(stage: Path, dpi: int = 150) -> None:
    engines = {"dot": find_graphviz_bin("dot"), "neato": find_graphviz_bin("neato")}
    print(f"== rendering 6 complete PNGs at {dpi} dpi ==")
    for script, args in [
        ("build/erdgen.py", ["full"]),
        ("build/beforegen.py", ["full"]),
        ("build/normgen.py", ["all"]),
        ("build/schemagen.py", []),
    ]:
        run_py(script, args, stage, quiet=True)
    run_fixglyphs(stage)

    png_dir = ERD_DIR / "png"
    png_dir.mkdir(parents=True, exist_ok=True)
    for old in png_dir.glob("*.png"):
        old.unlink()
    for stem, src, eng in PNG_SHEETS:
        out_path = png_dir / f"{stem}.png"
        subprocess.run(
            [engines[eng], "-Tpng", f"-Gdpi={dpi}", "-Gbgcolor=white", src, "-o", str(out_path)],
            cwd=str(stage),
            stderr=subprocess.DEVNULL,
            check=True,
        )
        size_mb = out_path.stat().st_size / 1_048_576
        print(f"  {out_path.name:44} {size_mb:5.2f} MB")


def run_verify(stage: Path) -> int:
    print("== running 4 consistency checks ==")
    for args in (["full"], ["map"], ["modules"]):
        run_py("build/erdgen.py", args, stage, quiet=True)
    checks = [
        ("1/4  documents agree on the entity set", "build/verify_docs.py", []),
        ("2/4  ERD attributes & notation vs catalog", "build/verify_erd.py", ["build/out_full.dot"]),
        ("3/4  cardinality & participation on all edges", "build/verify_edges.py", ["build/out_full.dot"]),
        ("4/4  every relationship/attribute on a sheet", "build/verify_coverage.py", []),
    ]
    fail = 0
    for label, script, args in checks:
        print(f"\n=== {label} ===")
        if run_py(script, args, stage, check=False) != 0:
            fail = 1
    print("\nALL CHECKS PASSED" if fail == 0 else "\nSOME CHECKS FAILED")
    return fail


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and verify CNC314 Waste Management diagrams.")
    parser.add_argument("target", nargs="?", default="all", choices=["all", "svg-pdf", "png", "verify"])
    parser.add_argument("--dpi", type=int, default=150, help="DPI for complete PNG renders (default: 150)")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="cnc314_diagrams_") as tmp:
        stage = Path(tmp)
        prepare_stage(stage)
        rc = 0
        if args.target in ("all", "svg-pdf"):
            build_svg_pdf(stage)
        if args.target in ("all", "png"):
            build_png(stage, dpi=args.dpi)
        if args.target in ("all", "svg-pdf", "verify"):
            rc = run_verify(stage)
        return rc


if __name__ == "__main__":
    raise SystemExit(main())

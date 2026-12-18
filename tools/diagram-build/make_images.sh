#!/usr/bin/env bash
# Render the six complete diagrams as high-resolution PNGs into ../diagrams/
set -euo pipefail
export PATH="/c/Program Files/Graphviz/bin:$PATH"
cd "$(dirname "$0")/.."
OUT=../diagrams
DPI=150
mkdir -p "$OUT"

png() {  # $1=target  $2=source dot  $3=engine
  "$3" -Tpng -Gdpi=$DPI -Gbgcolor=white "$2" -o "$OUT/$1.png" 2>/dev/null
  python - "$OUT/$1.png" <<'PY'
import sys, os
from PIL import Image
f = sys.argv[1]
im = Image.open(f)
# flatten onto opaque white: a transparent PNG shows black in some viewers and in Word
if im.mode in ('RGBA', 'LA', 'P'):
    im = im.convert('RGBA')
    bg = Image.new('RGB', im.size, 'white')
    bg.paste(im, mask=im.split()[-1])
    im = bg
    im.save(f, optimize=True)
w, h = im.size
print(f"  {os.path.basename(f):46} {w:5} x {h:5} px  {im.mode:4} {os.path.getsize(f)/1048576:5.1f} MB")
PY
}

python build/fixglyphs.py src_*.dot build/out_*.dot | tail -1

echo "== rendering complete diagrams at ${DPI} dpi =="
png 1_ERD_complete                      build/out_full.dot                 neato
png 2_ERD_before_normalization          build/out_before_full.dot          neato
png 3_normalization_all_14_fixes        build/out_norm.dot                 dot
png 4_normalization_method_UNF_to_3NF   src_normalization_method.dot       dot
png 5_relational_schema_complete        build/out_schema.dot               dot
png 6_ER_to_relational_mapping_steps    src_er_to_rm_mapping_steps.dot     dot
echo "== done =="

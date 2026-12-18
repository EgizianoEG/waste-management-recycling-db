#!/usr/bin/env bash
set -euo pipefail
export PATH="/c/Program Files/Graphviz/bin:$PATH"
cd "$(dirname "$0")/.."
OUT=final_diagrams
mkdir -p "$OUT"

echo "== generating .dot sources from the catalog =="
python build/erdgen.py full    >/dev/null
python build/erdgen.py map     >/dev/null
python build/erdgen.py modules >/dev/null
python build/schemagen.py          >/dev/null
python build/schemagen.py compact  >/dev/null
python build/normgen.py 1 >/dev/null
python build/normgen.py 2 >/dev/null
python build/beforegen.py  >/dev/null
python build/ertormgen.py  >/dev/null

echo "== fixing glyphs Helvetica lacks =="
python build/fixglyphs.py src_*.dot build/out_*.dot

echo "== rendering =="
# name:source:engine
render() {  # $1=target stem  $2=source dot  $3=engine
  "$3" -Tsvg "$2" -o "$OUT/$1.svg"
  "$3" -Tpdf "$2" -o "$OUT/$1.pdf"
  printf '  %-44s %s\n' "$1" "$(python -c "
import re,sys
s=open(r'$OUT/$1.svg',encoding='utf-8').read()
m=re.search(r'width=\"([0-9.]+)pt\" height=\"([0-9.]+)pt\"',s)
sc=re.search(r'scale\(([0-9.]+)',s); fo=sorted({float(x) for x in re.findall(r'font-size=\"([0-9.]+)',s)})
w,h=float(m.group(1)),float(m.group(2)); k=float(sc.group(1)) if sc else 1.0
fit=max(min(1191/w,842/h),min(842/w,1191/h)); eff=min(fo)*k*fit
print(f'{int(w)}x{int(h)}pt  A3 {fit*100:5.1f}%  text {eff:4.1f}pt  ' + ('OK' if eff>=6 else 'POSTER'))")"
}

render 01_erd_module_map                   build/out_map.dot            dot
render 02_erd_M1_geography_and_bins        build/out_M1.dot             neato
render 03_erd_M2_fleet_and_workforce       build/out_M2.dot             neato
render 04_erd_M3_scheduling_and_collection build/out_M3.dot             neato
render 05_erd_M4_recycling_operations      build/out_M4.dot             neato
render 06_erd_M5_citizens_and_requests     build/out_M5.dot             neato
render 07_erd_M6_auth_and_audit            build/out_M6.dot             neato
render 08_erd_full_poster                  build/out_full.dot           neato
render 09_erd_before_normalization         build/out_before.dot         neato
render 10_normalization_fixes_1to7         build/out_norm_s1.dot        dot
render 11_normalization_fixes_8to14        build/out_norm_s2.dot        dot
render 12_normalization_method             src_normalization_method.dot dot
render 13_er_to_rm_mapping_steps_1to4      build/out_ertorm_s1.dot      dot
render 14_er_to_rm_mapping_steps_5to7      build/out_ertorm_s2.dot      dot
render 15_relational_schema                build/out_schema.dot         dot
render 16_relational_schema_keys_only      build/out_schema_compact.dot dot
python build/rationalegen.py
python build/readmegen.py
echo "== done =="

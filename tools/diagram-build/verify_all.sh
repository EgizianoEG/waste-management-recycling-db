#!/usr/bin/env bash
# Runs every consistency check. Non-zero exit = something drifted.
set -uo pipefail
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
fail=0
run() { echo; echo "=== $1 ==="; shift; "$@" || fail=1; }
run "1/4  documents agree on the entity set"        python build/verify_docs.py
run "2/4  ERD attributes & notation vs catalog"     python build/verify_erd.py build/out_full.dot
run "3/4  cardinality & participation on all edges" python build/verify_edges.py build/out_full.dot
run "4/4  every relationship/attribute on a sheet"  python build/verify_coverage.py
echo
if [ $fail -eq 0 ]; then echo "ALL CHECKS PASSED"; else echo "SOME CHECKS FAILED"; fi
exit $fail

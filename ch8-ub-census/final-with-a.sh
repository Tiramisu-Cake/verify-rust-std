#!/usr/bin/env bash
# Final census summary with baseline A, run locally after the last census run completed.
#
# Usage: final-with-a.sh <this run id | none> <out dir>
#
# Downloads the ub-census-* artifacts of <this run id> and of every run in RUN-REQUEST.json
# "reuse" (with their Actions API records), runs `census.py aggregate --baseline-a` exactly as
# the workflow's aggregate job does, then appends "Time against A" (baseline_a.py report).
# "none" aggregates the reused runs only (a check before the last run exists).
# Read-only on GitHub; writes only under <out dir>. Diagnostic, proof_credit=NONE.
set -euo pipefail

run_id=$1
out=$(realpath -m "$2")
here=$(dirname "$(realpath "$0")")
repo=Tiramisu-Cake/verify-rust-std
baseline="$here/baseline-a/a.tsv"
[[ ! -e "$out" ]] || { echo "final-with-a: $out exists" >&2; exit 1; }
mkdir -p "$out/in" "$out/reuse"

if [[ "$run_id" != none ]]; then
  gh api "repos/$repo/actions/runs/$run_id" \
    --jq '{id, head_sha, head_branch, path, event, status, conclusion, run_attempt}' \
    > "$out/this-run.json"
  cat "$out/this-run.json"
  gh run download "$run_id" -R "$repo" -p 'ub-census-*' -D "$out/in"
fi
for id in $(jq -r '.reuse[].run_id' "$here/RUN-REQUEST.json"); do
  mkdir -p "$out/reuse/$id"
  gh api "repos/$repo/actions/runs/$id" \
    --jq '{id, head_sha, head_branch, path, event, status, conclusion, run_attempt}' \
    > "$out/reuse/$id/run.json"
  gh run download "$id" -R "$repo" -p 'ub-census-*' -D "$out/reuse/$id/artifacts"
done

rc=0
python3 -I "$here/census.py" aggregate --input "$out/in" \
  --request "$here/RUN-REQUEST.json" --reuse-root "$out/reuse" \
  --run-id "$([[ "$run_id" == none ]] && echo 0 || echo "$run_id")" \
  --baseline-a "$baseline" --out "$out/summary" || rc=$?
python3 -I "$here/baseline_a.py" report --summary-dir "$out/summary" --baseline "$baseline"
echo "final-with-a: aggregate exit $rc; summary in $out/summary/SUMMARY.md"
exit "$rc"

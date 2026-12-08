#!/usr/bin/env bash
# Summary of the U3 census run, run locally after the run completed.
#
# Usage: final-u3.sh <this run id> <out dir>
#
# 1. Downloads the ub-census-* artifacts of <this run id> with its Actions API record.
# 2. `census.py aggregate` of this run, exactly as the workflow's aggregate job does, plus the A
#    of this head (baseline-a/a.tsv) for verification times: <out>/run/.
# 3. `baseline_a.py report` for U3.
#
# Nothing is carried: U3 runs all 255 harnesses. The row-by-row comparison U -> U2 -> U3 against
# the N8 census summary (final/ub-census.csv of run 47650109015, SHA-256 4a76f941...7c51) is the
# separate summary task after the run.
#
# Read-only on GitHub; writes only under <out dir>, which must not exist. Diagnostic,
# proof_credit=NONE.
set -euo pipefail

run_id=$1
out=$(realpath -m "$2")
here=$(dirname "$(realpath "$0")")
repo=Tiramisu-Cake/verify-rust-std
baseline="$here/baseline-a/a.tsv"
label="run 47588539110, Std ba127f03ae, Kani pin 87c87010ed, no UB flag, Ubuntu partitions"
[[ ! -e "$out" ]] || { echo "final-u3: $out exists" >&2; exit 1; }
mkdir -p "$out/in"

gh api "repos/$repo/actions/runs/$run_id" \
  --jq '{id, head_sha, head_branch, path, event, status, conclusion, run_attempt}' \
  > "$out/this-run.json"
cat "$out/this-run.json"
gh run download "$run_id" -R "$repo" -p 'ub-census-*' -D "$out/in"

rc=0
python3 -I "$here/census.py" aggregate --input "$out/in" --request "$here/RUN-REQUEST.json" \
  --run-id "$run_id" --baseline-a "$baseline" --out "$out/run" || rc=$?
python3 -I "$here/baseline_a.py" report --summary-dir "$out/run" --baseline "$baseline" \
  --configs U3 --focus U3 --label "$label"
echo "final-u3: aggregate exit $rc; summary in $out/run/SUMMARY.md"
exit "$rc"

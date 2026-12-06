#!/usr/bin/env bash
# Final N8 census summary, run locally after the N8 census run completed.
#
# Usage: final-n8.sh <this run id> <previous summary dir> <out dir>
#
# 1. Downloads the ub-census-* artifacts of <this run id> with its Actions API record.
# 2. `census.py aggregate` of this run alone with the A of this head (baseline-a/a.tsv), exactly
#    as the workflow's aggregate job does, plus `baseline_a.py report`: <out>/run/.
# 3. `census.py carry`: this run's rows where it ran (V2b, the subset of U/V0/V1/U2, the
#    controls, the pr752 controls) and the rows of the census of 791b83df97 for every other
#    harness, each with std_source and row_origin; anchors compared: <out>/final/.
#    <previous summary dir> is the summary/ of final-with-a.sh 46949698771 on the census branch
#    of 2026-12-02 (813e810a6f); carry checks its three files against the SHA-256 in
#    configs.json. Anchors are compared by outcome and the full multiset of failed checks, read
#    from the export.json of both runs: its parent dir (in/, reuse/) and <out dir>/in.
# 4. `baseline_a.py report` on the final summary.
#
# Exit status: 3 if an anchor differs (stop and report), else the first non-zero of aggregate
# and carry. Read-only on GitHub; writes only under <out dir>. Diagnostic, proof_credit=NONE.
set -euo pipefail

run_id=$1
previous=$(realpath "$2")
out=$(realpath -m "$3")
here=$(dirname "$(realpath "$0")")
repo=Tiramisu-Cake/verify-rust-std
baseline="$here/baseline-a/a.tsv"
label="run 47588539110, Std ba127f03ae, Kani pin 87c87010ed, no UB flag, Ubuntu partitions"
[[ ! -e "$out" ]] || { echo "final-n8: $out exists" >&2; exit 1; }
[[ -f "$previous/ub-census.csv" ]] || { echo "final-n8: no $previous/ub-census.csv" >&2; exit 1; }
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
  --configs V2b,V1,V0,U,U2 --focus V2b --label "$label"
carry=0
python3 -I "$here/census.py" carry --new "$out/run" --old "$previous" \
  --request "$here/RUN-REQUEST.json" --baseline-a "$baseline" \
  --old-artifacts "$(dirname "$previous")" --new-artifacts "$out" --out "$out/final" || carry=$?
python3 -I "$here/baseline_a.py" report --summary-dir "$out/final" --baseline "$baseline" \
  --configs V2b,V1,V0,U,U2 --focus V2b --label "$label; carried rows were measured on 791b83df97"
echo "final-n8: aggregate exit $rc, carry exit $carry; summary in $out/final/SUMMARY.md"
if [[ $carry -eq 3 ]]; then
  echo "final-n8: an anchor differs from the census of 791b83df97: stop and report" >&2
  exit 3
fi
[[ $rc -ne 0 ]] && exit "$rc"
exit "$carry"

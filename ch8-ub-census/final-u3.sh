#!/usr/bin/env bash
# Summary of the U3 census run, run locally after the run completed.
#
# Usage: final-u3.sh <this run id> <out dir>
#
# 1. Checks the Actions API record of <this run id> (head_sha = trigger T9, head_branch, workflow
#    path, completed with conclusion success) and exits before any download on a mismatch; then
#    downloads the ub-census-* artifacts.
# 2. `census.py aggregate` of this run, exactly as the workflow's aggregate job does, plus the A
#    of this head (baseline-a/a.tsv) for verification times: <out>/run/.
# 3. `baseline_a.py report` for U3.
#
# Nothing is carried: U3 runs all 255 harnesses. The row-by-row comparison U -> U2 -> U3 against
# the N8 census summary (final/ub-census.csv of run 47650109015, SHA-256
# 4a76f94134a73424a014d540ba9dd5c43278a42d60b608d41d091e73ce567c51) is the separate summary task
# after the run.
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
# Identity of the run this summary may describe: trigger T9 on the U3 branch, this workflow.
want_sha=8117142c33842cccd2567cef49d62c8c3dc17d0a
want_branch=ci/ch8-ub-census-20261208
want_path=.github/workflows/ch8-ub-census.yml
[[ ! -e "$out" ]] || { echo "final-u3: $out exists" >&2; exit 1; }
mkdir -p "$out/in"

gh api "repos/$repo/actions/runs/$run_id" \
  --jq '{id, head_sha, head_branch, path, event, status, conclusion, run_attempt}' \
  > "$out/this-run.json"
cat "$out/this-run.json"
if ! jq -e --arg sha "$want_sha" --arg branch "$want_branch" --arg path "$want_path" \
  '.head_sha == $sha and .head_branch == $branch and .path == $path
   and .status == "completed" and .conclusion == "success"' "$out/this-run.json" >/dev/null; then
  echo "final-u3: run $run_id is not a successful $want_path run of $want_sha on $want_branch;" \
    "nothing downloaded" >&2
  exit 1
fi
gh run download "$run_id" -R "$repo" -p 'ub-census-*' -D "$out/in"

rc=0
python3 -I "$here/census.py" aggregate --input "$out/in" --request "$here/RUN-REQUEST.json" \
  --run-id "$run_id" --baseline-a "$baseline" --out "$out/run" || rc=$?
python3 -I "$here/baseline_a.py" report --summary-dir "$out/run" --baseline "$baseline" \
  --configs U3 --focus U3 --label "$label"
echo "final-u3: aggregate exit $rc; summary in $out/run/SUMMARY.md"
exit "$rc"

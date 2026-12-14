#!/usr/bin/env bash
# Offline summary of the MAIN4 census run (A4, V4, U4 on Kani main), from the Actions artifacts.
#
# Usage: final-main4.sh <this run id> <trigger commit> <out dir>
#
# 1. Checks the trigger locally: its only change to its parent is ch8-ub-census/RUN-REQUEST.json,
#    and the census tools of this checkout (ch8-ub-census/, the workflow) are byte for byte the
#    trigger's, so the aggregate below reads the RUN-REQUEST.json and census.py the run used.
# 2. Checks the Actions API record of <this run id> (head_sha = the trigger, head_branch, workflow
#    path, completed) and exits before any download on a mismatch; then downloads the
#    ub-census-* artifacts. Conclusion failure is accepted and printed: a census job whose rows
#    were cut by a step timeout ends red, and the aggregate reports those rows as NOT_RUN.
#    A cancelled run is not summarized.
# 3. `census.py aggregate` of this run, exactly as the workflow's aggregate job does, plus the A
#    of this head (baseline-a/a.tsv) for verification times: <out>/run/.
# 4. `baseline_a.py report` for A4, V4 and U4 (focus U4).
#
# Nothing is carried or reused: every config runs all 255 harnesses. The row-by-row comparison
# A (pin) -> A4 -> V4/U4 against V2b (N8 census summary final/ub-census.csv of run 47650109015,
# SHA-256 4a76f94134a73424a014d540ba9dd5c43278a42d60b608d41d091e73ce567c51) and U3 (run
# 48103199984) is the separate summary task after the run.
#
# Read-only on GitHub; writes only under <out dir>, which must not exist. Diagnostic,
# proof_credit=NONE.
set -euo pipefail

run_id=$1
trigger=$2
out=$(realpath -m "$3")
here=$(dirname "$(realpath "$0")")
top=$(git -C "$here" rev-parse --show-toplevel)
repo=Tiramisu-Cake/verify-rust-std
baseline="$here/baseline-a/a.tsv"
label="run 47588539110, Std ba127f03ae, Kani pin 87c87010ed, no UB flag, Ubuntu partitions"
want_branch=ci/ch8-ub-census-main4-20261214
want_path=.github/workflows/ch8-ub-census.yml
[[ ! -e "$out" ]] || { echo "final-main4: $out exists" >&2; exit 1; }
[[ "$trigger" =~ ^[0-9a-f]{40}$ ]] || { echo "final-main4: trigger must be a full commit id" >&2; exit 1; }

changed=$(git -C "$top" diff --name-only "$trigger^" "$trigger")
if [[ "$changed" != "ch8-ub-census/RUN-REQUEST.json" ]]; then
  echo "final-main4: $trigger changes more than ch8-ub-census/RUN-REQUEST.json: $changed" >&2
  exit 1
fi
if ! git -C "$top" diff --quiet "$trigger" -- ch8-ub-census "$want_path"; then
  echo "final-main4: the census tools of this checkout differ from $trigger" >&2
  exit 1
fi
mkdir -p "$out/in"

gh api "repos/$repo/actions/runs/$run_id" \
  --jq '{id, head_sha, head_branch, path, event, status, conclusion, run_attempt}' \
  > "$out/this-run.json"
cat "$out/this-run.json"
if ! jq -e --arg sha "$trigger" --arg branch "$want_branch" --arg path "$want_path" \
  '.head_sha == $sha and .head_branch == $branch and .path == $path
   and .status == "completed" and (.conclusion == "success" or .conclusion == "failure")' \
  "$out/this-run.json" >/dev/null; then
  echo "final-main4: run $run_id is not a completed (success or failure) $want_path run of" \
    "$trigger on $want_branch; nothing downloaded" >&2
  exit 1
fi
gh run download "$run_id" -R "$repo" -p 'ub-census-*' -D "$out/in"

rc=0
python3 -I "$here/census.py" aggregate --input "$out/in" --request "$here/RUN-REQUEST.json" \
  --run-id "$run_id" --baseline-a "$baseline" --out "$out/run" || rc=$?
python3 -I "$here/baseline_a.py" report --summary-dir "$out/run" --baseline "$baseline" \
  --configs A4,V4,U4 --focus U4 --label "$label"
echo "final-main4: run conclusion $(jq -r .conclusion "$out/this-run.json"); aggregate exit" \
  "$rc; summary in $out/run/SUMMARY.md"
exit "$rc"

#!/bin/bash
# usage: measure.sh <source-repo> <trigger-commit> <outdir>
# Emulates the CI pins step on a depth-2 clone of <trigger-commit>.
# PKG (default n12-n14) names the state directory and the tree variable of the workflow under test.
set -u
PKG=${PKG:-n12-n14}; PKGU=$(echo "$PKG" | tr a-z- A-Z_)
H=$(cd "$(dirname "$0")" && pwd); SRC=$1 TRIG=$2; mkdir -p "$3"; OUT=$(cd "$3" && pwd)
mkdir -p "$OUT"; W=$(mktemp -d "$OUT/ws.XXXX")
git init -q "$W/control" && git -C "$W/control" fetch -q --depth 2 "file://$SRC" "$TRIG" && git -C "$W/control" checkout -q --detach FETCH_HEAD || exit 9
mkdir -p "$W/std" "$W/tool" "$W/tmp"
python3 "$H/extract_step.py" "$W/control/.github/workflows/ch8-q-pilot.yml" > "$OUT/step.sh" 2>"$OUT/step.meta"
if [ "${PROFILE:-0}" = 1 ]; then sed -i 's/timeout --kill-after=5s 150s/timeout --kill-after=5s 900s/; s/discover -v$/discover -v --durations 0/; s/"discover", "-v"\]/"discover", "-v", "--durations", "0"]/' "$OUT/step.sh"; fi
TREE=$(git -C "$W/control" rev-parse HEAD^{tree}); SHA=$(git -C "$W/control" rev-parse HEAD)
printf '{"after":"%s","before":"0000000000000000000000000000000000000000","forced":true,"ref":"refs/heads/uninit-ci/ch8-q-pilot-v1","deleted":false,"repository":{"full_name":"Tiramisu-Cake/kani"}}\n' "$SHA" > "$W/event.json"
STATE="$W/tmp/ch8-rev2-gen-stable-$PKG"
export GITHUB_WORKSPACE="$W" RUNNER_TEMP="$W/tmp" GITHUB_OUTPUT="$W/output" GITHUB_ENV="$W/env" \
  GITHUB_EVENT_PATH="$W/event.json" GITHUB_SHA="$SHA" GITHUB_REPOSITORY=Tiramisu-Cake/kani GITHUB_EVENT_NAME=push \
  GITHUB_REF=refs/heads/uninit-ci/ch8-q-pilot-v1 GITHUB_RUN_ATTEMPT=1 GITHUB_RUN_ID=0 \
  "CH8_REV2_GEN_STABLE_${PKGU}_TRIGGER_TREE=$TREE"
# Job clock step, verbatim semantics.
python3 - "$PKG" <<'PY'
import sys
import time
epoch = time.monotonic()
import os
from pathlib import Path
state = Path(os.environ["RUNNER_TEMP"]) / f"ch8-rev2-gen-stable-{sys.argv[1]}"
state.mkdir()
(state / "epoch").write_text(f"{epoch}\n")
with open(os.environ["GITHUB_ENV"], "a") as output:
    print(f"REV2_STATE={state}", file=output)
PY
export REV2_STATE="$STATE"
{ echo "trigger=$SHA tree=$TREE"; echo "foreign_procs=$(ps -eo pid,pcpu,etime,args --sort=-pcpu | sed -n 2,4p | cut -c1-90 | tr "\n" ";")"; echo "start_loadavg=$(cat /proc/loadavg)"; nproc; grep -m1 'model name' /proc/cpuinfo; free -m | sed -n 2p; } > "$OUT/conditions.txt"
cd "$W/control/ch8-cal1"
exec 7>"$OUT/xtrace.log"
(while :; do echo "$(date +%s) $(cat /proc/loadavg)"; sleep 5; done) > "$OUT/load.log" & LP=$!
t0=$(date +%s.%N)
BASH_ENV="$H/ps4.env" BASH_XTRACEFD=7 bash --noprofile --norc -x -eo pipefail "$OUT/step.sh" >"$OUT/stdout.log" 2>"$OUT/stderr.log"
rc=$?
t1=$(date +%s.%N)
kill $LP
echo "end_loadavg=$(cat /proc/loadavg)" >> "$OUT/conditions.txt"
echo "step_rc=$rc step_seconds=$(python3 -c "print(round($t1-$t0,2))")" | tee -a "$OUT/conditions.txt"
cp "$GITHUB_OUTPUT" "$OUT/github_output" 2>/dev/null
git -C "$W/control" status --porcelain --ignored > "$OUT/git_status_after.txt"
echo "dirty_entries=$(wc -l < "$OUT/git_status_after.txt")" >> "$OUT/conditions.txt"

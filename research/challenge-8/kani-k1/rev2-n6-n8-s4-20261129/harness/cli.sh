#!/bin/bash
# usage: cli.sh WORKSPACE TREE_PIN COMMAND...  (local trigger CLI emulation; no Cargo/Kani/CBMC)
set -u
W=$1; PIN=$2; shift 2
TMP="$W/tmp"
SHA=$(git -C "$W/control" rev-parse HEAD)
STATE="$TMP/ch8-rev2-gen-stable-n6-n8-s4"
mkdir -p "$STATE"
[ -f "$STATE/epoch" ] || python3 -I -c "import time; print(time.monotonic() - 1)" > "$STATE/epoch"
python3 -I -c "import json,sys; json.dump({'after': sys.argv[1], 'ref': 'refs/heads/uninit-ci/ch8-q-pilot-v1', 'repository': {'full_name': 'Tiramisu-Cake/kani'}, 'deleted': False, 'before': '0'*40, 'forced': True}, open(sys.argv[2], 'w'))" "$SHA" "$TMP/push.json"
export GITHUB_WORKSPACE="$W" RUNNER_TEMP="$TMP" REV2_STATE="$STATE" GITHUB_REPOSITORY=Tiramisu-Cake/kani \
  GITHUB_EVENT_NAME=push GITHUB_REF=refs/heads/uninit-ci/ch8-q-pilot-v1 GITHUB_RUN_ATTEMPT=1 GITHUB_RUN_ID=1 \
  GITHUB_EVENT_PATH="$TMP/push.json" GITHUB_OUTPUT="$TMP/outputs" GITHUB_SHA="$SHA" PYTHONDONTWRITEBYTECODE=1 \
  CH8_REV2_GEN_STABLE_N6_N8_S4_TRIGGER_TREE="$PIN" REV2_JOB_STATUS=success
cd "$W"
for c in "$@"; do
  if [ "$c" = sources-nosub ]; then
    # Local stand-in for `run.py sources`: the local std and tool clones have uninitialized submodules (CI
    # initializes both), so only these two identities skip the submodule listing.
    python3 -B - <<'PY'
import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(os.environ["GITHUB_WORKSPACE"]) / "control/ch8-cal1"))
import request as spec, run
original = spec.identity
def identity(path, expected, *, check_submodules=True, deadline=None):
    return original(path, expected, check_submodules=Path(path).name not in ("std", "tool") and check_submodules, deadline=deadline)
spec.identity = identity
sys.argv = ["run.py", "sources"]
run.main()
PY
  else
    python3 -B control/ch8-cal1/run.py "$c"
  fi
  echo "== $c rc=$?"
done

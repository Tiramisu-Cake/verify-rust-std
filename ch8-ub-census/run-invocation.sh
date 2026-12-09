#!/usr/bin/env bash
# Run one census or control invocation through the organizers' scripts/run-kani.sh.
#
# Usage: run-invocation.sh <std checkout> <invocation dir prepared by census.py>
#
# The invocation dir holds request.json, kani-args.txt (one argument per line) and env.sh
# (KANI_TOML_FILE/KANI_REPO_URL for a non-pin Kani). WORKER_INDEX/WORKER_TOTAL stay unset, so
# run-kani.sh takes its single-command path with our explicit --harness list. That path ignores
# KANI_JOBS; the --jobs=N in kani-args.txt (request.json "jobs") limits parallel CBMC processes.
# The script always exits 0 after recording run-kani.sh's exit status; collect decides what the
# data mean.
set -euo pipefail

std=$(realpath "$1")
out=$(realpath "$2")
here=$(dirname "$(realpath "$0")")

unset WORKER_INDEX WORKER_TOTAL KANI_JOBS RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTUP_TOOLCHAIN \
      RUSTC RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER CARGO_BUILD_RUSTFLAGS
# shellcheck source=/dev/null
source "$out/env.sh"
mapfile -t kargs < "$out/kani-args.txt"

# The pr752 controls compile only with their cfg, which reaches rustc through RUSTFLAGS
# (kani-driver appends RUSTFLAGS to every rustc call of verify-std). run-kani.sh would also pass
# it to `cargo build-dev` of Kani, so it is set only when an earlier invocation of this job has
# built the requested Kani already; run-kani.sh then skips the build (check_binary_exists).
rustflags=$(jq -r '.rustflags // ""' "$out/request.json")
if [[ -n "$rustflags" ]]; then
  want=$(jq -r '.kani.commit' "$out/request.json")
  have=$(git -C "$std/kani_build" rev-parse HEAD 2>/dev/null || true)
  if [[ "$have" != "$want" || ! -x "$std/kani_build/target/kani/bin/kani-driver" ]]; then
    echo "census: RUSTFLAGS invocation needs Kani $want built by an earlier invocation" \
         "(kani_build HEAD '${have}')" >&2
    echo "no-prior-kani-build" > "$out/run-kani.exit"
    exit 0
  fi
  export RUSTFLAGS="$rustflags"
fi
export CENSUS_RSS_LOG="$out/cbmc-rss.jsonl"
export CENSUS_PHASE_LOG="$out/cbmc-phase.jsonl"
export TIME_COMPILER=1
CENSUS_RSS_CAP_KIB=$(jq -r '.rss_cap_kib' "$out/request.json")
export CENSUS_RSS_CAP_KIB
[[ $(command -v cbmc) == */shim/cbmc ]] || { echo "census: cbmc shim is not first on PATH" >&2; exit 1; }

# Per-harness Regular output (--output-into-files) lands in <std>/result_output_dir. Point it at
# the invocation dir before the run, so each file is already in place for collect and upload if
# the step is cut by its timeout or the job is cancelled.
rm -rf "$std/result_output_dir" "$out/result_output_dir"
mkdir -p "$out/result_output_dir"
ln -s "$out/result_output_dir" "$std/result_output_dir"

# memavailable.tsv every 5 s, a memory line in the job log every 60 s (the job log usually
# outlives a runner that dies before the upload), orphan cleanup (a SAT solver left behind by a
# killed CBMC), and the floor: below memguard_min_available_kib of free memory the largest live
# CBMC process group (CBMC and its solver) is killed, so the runner keeps enough memory to record
# and upload results.
python3 -I "$here/census.py" memguard --out "$out" \
  --min-available-kib "$(jq -r '.memguard_min_available_kib // 0' "$out/request.json")" &
sampler=$!

{
  echo "argv: $std/scripts/run-kani.sh --path $std --kani-args ${kargs[*]}"
  env | grep -E '^(KANI_|CENSUS_|PATH=|RUSTFLAGS=|TIME_COMPILER=)' | sort
} > "$out/invocation.txt"

set +e
"$std/scripts/run-kani.sh" --path "$std" --kani-args "${kargs[@]}" 2>&1 \
  | python3 -I "$here/census.py" stamp | tee "$out/run-kani.stamped.log"
status=${PIPESTATUS[0]}
set -e
# A memguard that died early left the run without memory protection; record it for collect.
if kill -0 "$sampler" 2>/dev/null; then
  kill "$sampler" 2>/dev/null || true
else
  guard_status=0
  wait "$sampler" || guard_status=$?
  echo "$guard_status" > "$out/memguard.dead"
  echo "census: memguard exited early with status $guard_status" >&2
fi
echo "$status" > "$out/run-kani.exit"

rm -f "$std/result_output_dir"
if [[ -d "$std/kani_build/.git" ]]; then
  jq -n --arg head "$(git -C "$std/kani_build" rev-parse HEAD)" \
        --arg tree "$(git -C "$std/kani_build" rev-parse 'HEAD^{tree}')" \
        --arg dirty "$(git -C "$std/kani_build" status --porcelain --untracked-files=no | wc -l)" \
        --arg toolchain "$(cd "$std/kani_build" && rustup show active-toolchain 2>&1 | head -1)" \
        --arg cbmc "$(cbmc --version 2>&1 | head -1)" \
        '{head: $head, tree: $tree, dirty_tracked_files: ($dirty | tonumber),
          toolchain: $toolchain, cbmc: $cbmc}' > "$out/kani.json"
fi
echo "run-kani.sh exit $status"

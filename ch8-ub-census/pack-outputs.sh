#!/usr/bin/env bash
# Pack every <invocation>/result_output_dir into <invocation>/result_output_dir.tar.gz.
#
# Kani names those files after the full harness path, which contains `::`, and
# actions/upload-artifact rejects any path with `:`. The upload steps exclude
# **/result_output_dir/** and carry this archive instead; collect has already turned the files
# into results.csv. Usage: pack-outputs.sh <root>. Always exits 0.
set -uo pipefail
root=$1
find "$root" -type d -name result_output_dir -prune -print0 |
  while IFS= read -r -d '' dir; do
    parent=$(dirname "$dir")
    if tar -czf "$parent/result_output_dir.tar.gz" -C "$parent" result_output_dir; then
      echo "packed $dir ($(find "$dir" -type f | wc -l) files)"
    else
      echo "census: could not pack $dir" >&2
    fi
  done
exit 0

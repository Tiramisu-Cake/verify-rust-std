export PYTHONDONTWRITEBYTECODE=1
python3 run.py pins
groups=$(mktemp -d "$RUNNER_TEMP/ch8-selftest-groups.XXXXXX")
for scale in native 1 5 60; do
  printf 'Self-test with monotonic scale %s\n' "$scale"
  for group in 1 2; do
    timeout --kill-after=5s 150s python3 selftest_groups.py run "$group" "$scale" "$groups"
  done
  timeout --kill-after=5s 150s python3 selftest_groups.py union "$scale" "$groups"
done

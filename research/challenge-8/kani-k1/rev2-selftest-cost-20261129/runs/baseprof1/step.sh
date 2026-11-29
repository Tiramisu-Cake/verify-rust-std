export PYTHONDONTWRITEBYTECODE=1
python3 run.py pins
timeout --kill-after=5s 900s python3 -m unittest discover -v --durations 0
for start_seconds in 1 5 60; do
  printf 'Self-test with monotonic starting at %s s\n' "$start_seconds"
  timeout --kill-after=5s 900s python3 - "$start_seconds" <<'PY'
import sys
import time
import unittest

initial_seconds = int(sys.argv[1])
native_clock = time.monotonic
started = native_clock()
time.monotonic = lambda: initial_seconds + (native_clock() - started)
unittest.main(module=None, argv=["unittest", "discover", "-v", "--durations", "0"])
PY
done

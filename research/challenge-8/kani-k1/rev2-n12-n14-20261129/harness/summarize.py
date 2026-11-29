"""Per-command wall times of one emulated pins step from its xtrace log (PS4 carries the epoch).

Usage: python3 -I summarize.py OUTDIR   (OUTDIR of measure.sh)"""
import re
import sys
from pathlib import Path

out = Path(sys.argv[1])
events = []
for line in (out / "xtrace.log").read_text().splitlines():
    match = re.match(r"^\++ (\d+\.\d+) (.*)$", line)
    if match and re.match(r"(timeout|python3 run.py)", match[2]):
        events.append((float(match[1]), match[2]))
conditions = (out / "conditions.txt").read_text()
end = float(re.search(r"step_seconds=([\d.]+)", conditions)[1])
start = events[0][0]
rows = []
for (t, command), following in zip(events, [*events[1:], (start + end, "end")]):
    words = command.split()
    if words[0] != "timeout":
        label = "run.py pins"
    elif words[4] == "selftest_groups.py":
        label = " ".join(words[5:8]) if words[5] == "run" else " ".join(words[5:7])
    elif words[4] == "-m":
        label = "run single native"
    else:
        label = f"run single {words[5]}"
    rows.append((label, following[0] - t))
loads = [float(line.split()[1]) for line in (out / "load.log").read_text().splitlines() if line.split()]
loads.sort()
for label, seconds in rows:
    print(f"{label:24s} {seconds:7.2f}")
runs = [seconds for label, seconds in rows if label.startswith("run ")]
print(f"worst_run={max(runs):.2f} margin_to_150={150 - max(runs):.2f} step={end:.2f} margin_to_600={600 - end:.2f} "
      f"load1_median={loads[len(loads) // 2]:.2f} load1_max={loads[-1]:.2f}")

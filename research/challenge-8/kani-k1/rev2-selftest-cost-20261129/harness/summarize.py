"""Summarize measure.sh output dirs: per-run wall/in-process time, verdict, sorted unittest IDs per scale.
usage: summarize.py OUTDIR [IDS_DIR]   (writes IDS_DIR/<label>.<scale>.ids when IDS_DIR is given)"""
import re, sys
from pathlib import Path
out = Path(sys.argv[1]); ids_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else None
cond = (out / "conditions.txt").read_text()
step_seconds = float(re.search(r"step_seconds=([0-9.]+)", cond).group(1))
step_rc = int(re.search(r"step_rc=(\d+)", cond).group(1))
marks = []
for line in (out / "xtrace.log").read_text().splitlines():
    m = re.match(r"\++ (\d+\.\d+) (.*)", line)
    if m and (m.group(2).startswith("python3 run.py pins") or m.group(2).startswith("timeout ")):
        marks.append((float(m.group(1)), m.group(2)))
t0 = marks[0][0] if marks else 0
# The step began a few ms before the first traced command; take its end from step_seconds relative to the trace start.
first = float(re.search(r"(?m)^\++ (\d+\.\d+) ", (out / "xtrace.log").read_text()).group(1))
end = first + step_seconds
err = (out / "stderr.log").read_text()
parts = re.split(r"(?m)^-{70}\nRan (\d+) tests? in ([0-9.]+)s\n\n(OK.*|FAILED.*)\n", err)
runs = []
i = 0
while True:
    body = parts[i]
    if i + 3 < len(parts):
        runs.append({"body": body, "ran": int(parts[i + 1]), "inproc": float(parts[i + 2]), "verdict": parts[i + 3]})
        i += 4
    else:
        if body.strip():
            runs.append({"body": body, "ran": None, "inproc": None, "verdict": "NO_FOOTER (killed)"})
        break
scales = ["normal", "start1", "start5", "start60"]
label = out.name
print(f"== {label}: step_rc={step_rc} step_seconds={step_seconds}")
print("  " + " ".join(l for l in cond.splitlines() if l.startswith(("start_loadavg", "end_loadavg"))))
load = [float(l.split()[1]) for l in (out / "load.log").read_text().splitlines()] if (out / "load.log").exists() else []
if load:
    print(f"  load1 samples min/median/max = {min(load)}/{sorted(load)[len(load)//2]}/{max(load)} (n={len(load)})")
pins = [m for m in marks if m[1].startswith("python3 run.py pins")]
tests = [m for m in marks if m[1].startswith("timeout ")]
if pins:
    print(f"  pins wall = {tests[0][0] - pins[0][0]:.2f}s" if tests else "  pins only")
for k, (t, c) in enumerate(tests):
    nxt = tests[k + 1][0] if k + 1 < len(tests) else end
    r = runs[k] if k < len(runs) else {"ran": None, "inproc": None, "verdict": "NO_OUTPUT", "body": ""}
    ids = sorted(set(re.findall(r"(?m)^\w+ \(([\w.]+)\)", r["body"])))
    statuses = re.findall(r"\.\.\. (ok|FAIL|ERROR|skipped.*|expected failure|unexpected success)$", r["body"], re.M)
    bad = [s for s in statuses if s != "ok"]
    print(f"  {scales[k]:8s} wall={nxt - t:7.2f}s inproc={r['inproc']} ran={r['ran']} ids={len(ids)} non_ok={bad} verdict={r['verdict']}")
    if ids_dir:
        ids_dir.mkdir(parents=True, exist_ok=True)
        (ids_dir / f"{label}.{scales[k]}.ids").write_text("\n".join(ids) + "\n")
for k in range(len(tests), 4):
    print(f"  {scales[k]:8s} NOT_RUN (step stopped earlier)")

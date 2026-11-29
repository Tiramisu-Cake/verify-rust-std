"""Parse --durations 0 blocks from a measure.sh stderr.log; print per-module and top-test averages."""
import re, sys, collections
text = open(sys.argv[1]).read()
blocks = re.findall(r"Slowest test durations\n-+\n(.*?)\n\n", text, re.S)
runs = []
for b in blocks:
    d = {}
    for line in b.splitlines():
        m = re.match(r"([0-9.]+)s\s+(\S+) \((\S+)\)", line)
        if m:
            d[m.group(3)] = d.get(m.group(3), 0) + float(m.group(1))
    runs.append(d)
print("runs", len(runs), [round(sum(r.values()), 1) for r in runs], [len(r) for r in runs])
mod = collections.defaultdict(lambda: [0.0] * len(runs))
for i, r in enumerate(runs):
    for k, v in r.items():
        mod[k.split(".")[0]][i] += v
for k, v in sorted(mod.items(), key=lambda kv: -sum(kv[1])):
    print(f"{k:28s}", [round(x, 1) for x in v])
cls = collections.defaultdict(lambda: [0.0] * len(runs))
for i, r in enumerate(runs):
    for k, v in r.items():
        cls[".".join(k.split(".")[:2])][i] += v
print("--- classes")
for k, v in sorted(cls.items(), key=lambda kv: -sum(kv[1])):
    print(f"{k:50s}", [round(x, 1) for x in v])
n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
allk = set().union(*runs)
avg = {k: sum(r.get(k, 0) for r in runs) / len(runs) for k in allk}
print("--- top tests (avg)")
for k in sorted(avg, key=lambda k: -avg[k])[:n]:
    print(f"{avg[k]:7.2f} {k}")

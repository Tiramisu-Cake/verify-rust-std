import re, sys
def parse(path):
    text = open(path).read()
    runs = []
    for b in re.findall(r"Slowest test durations\n-+\n(.*?)\n\n", text, re.S):
        d = {}
        for line in b.splitlines():
            m = re.match(r"([0-9.]+)s\s+(\S+) \((\S+)\)", line)
            if m: d[m.group(3)] = float(m.group(1))
        runs.append(d)
    return {k: sum(r.get(k, 0) for r in runs) / len(runs) for k in set().union(*runs)}, runs
b, br = parse(sys.argv[1]); c, cr = parse(sys.argv[2])
pat = re.compile(sys.argv[3])
rows = sorted((k for k in b if pat.search(k)), key=lambda k: -(b[k] - c[k]))
for k in rows:
    print(f"| `{k.split('.', 1)[1]}` | {b[k]:.2f} | {c[k]:.2f} | {c[k] - b[k]:+.2f} |")
groups = {"test_run": "test_run.", "test_relay": "test_relay.", "test_results": "test_results.", "test_supervisor": "test_supervisor.", "other": ("test_darwin", "test_telemetry")}
for name, prefix in groups.items():
    bs = sum(v for k, v in b.items() if k.startswith(prefix)); cs = sum(v for k, v in c.items() if k.startswith(prefix))
    print(f"{name}: base {bs:.1f} cand {cs:.1f} delta {cs - bs:+.1f}")
print("ControlTests sum of all 85 (setUp share): base", round(sum(v for k, v in b.items() if '.ControlTests.' in k), 1), "cand", round(sum(v for k, v in c.items() if '.ControlTests.' in k), 1))

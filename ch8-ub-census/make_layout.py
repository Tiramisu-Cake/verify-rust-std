#!/usr/bin/python3 -I
"""Job layout of the MAIN4 census (A4, V4, U4 on Kani main): which harnesses each job runs.

Usage: make_layout.py --u3 <U3 ub-census.csv> --n8 <N8 final/ub-census.csv> --out <layout.tsv>
       make_layout.py ... --check <layout.tsv>   (exit 1 if the file differs from a fresh build)

Each config's 255 harnesses of harnesses.tsv get a predicted time from the nearest earlier
measurement on the #752 head ba127f03ae (the census head C4 has the same SmallSort code):

  A4  the A of this head (baseline-a/a.tsv: Kani pin, no UB flag; all VERIFIED);
  V4  V2b of the N8 census (run 47650109015, 600 s);
  U4  U3 (run 48103199984, 600 s).

A row that hit the old 600 s timeout or a memory limit there (TIMEOUT, OOM) is heavy: it is
predicted at the new harness timeout (3600 s), and heavy rows go HEAVY_PER_JOB to a job, so a
job of heavy rows fits its Run step even if each one runs to the timeout. The other rows are
packed by longest-processing-time first into the fewest jobs whose predicted sum stays within
LIGHT_CAP_S. Jobs are written in the order the matrix should start them: heavy jobs whose
earlier rows timed out (expected to run longest), heavy jobs whose earlier rows ran out of
memory (they ended within minutes before; these jobs free their runner early if that repeats),
then light jobs. So each config's last job is a light one, which hosts its pr752 controls. Ties break on the harness name, so the output is a function of
the inputs. Diagnostic data, proof_credit=NONE.
"""

import argparse
import csv
import hashlib
import io
import math
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
TIMEOUT_S = 3600
HEAVY_PER_JOB = 4
LIGHT_CAP_S = 5400
FIELDS = ["config", "job", "harness", "basis", "basis_outcome", "basis_vt_s", "predicted_s"]
HEAVY_OUTCOMES = ("TIMEOUT", "OOM")


def sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def read_rows(path, delimiter=","):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def basis_rows(args):
    """config -> {harness: (basis label, outcome, VT s)}, each over exactly the 255 harnesses."""
    names = [r["harness"] for r in read_rows(os.path.join(HERE, "harnesses.tsv"), "\t")]
    out = {"A4": {}, "V4": {}, "U4": {}}
    for r in read_rows(os.path.join(HERE, "baseline-a", "a.tsv"), "\t"):
        out["A4"][r["harness"]] = ("A", r["outcome"], float(r["verification_time_s"]))
    for config, label, path in (("V4", "V2b", args.n8), ("U4", "U3", args.u3)):
        for r in read_rows(path):
            if r["config"] == label and r["partition"] != "0":
                if r["harness"] in out[config]:
                    raise SystemExit(f"{label}: {r['harness']} twice in {path}")
                out[config][r["harness"]] = (label, r["outcome"],
                                             float(r["verification_time_s"] or 0))
    for config, rows in out.items():
        if sorted(rows) != sorted(names):
            raise SystemExit(f"{config}: basis rows differ from harnesses.tsv")
    return names, out


def build(names, basis):
    jobs = []  # (config, job id, kind, [harness...])
    for config in ("A4", "V4", "U4"):
        rows = basis[config]
        heavy = {o: [n for n in names if rows[n][1] == o] for o in HEAVY_OUTCOMES}
        light = [n for n in names if rows[n][1] not in HEAVY_OUTCOMES]
        index = 0
        for outcome in HEAVY_OUTCOMES:
            items = heavy[outcome]
            count = math.ceil(len(items) / HEAVY_PER_JOB)
            for k in range(count):
                index += 1
                jobs.append((config, f"{config}-h{index:02d}", outcome,
                             [n for i, n in enumerate(items) if i % count == k]))
        total = sum(rows[n][2] for n in light)
        bins = max(1, math.ceil(total / LIGHT_CAP_S))
        while True:
            load, members = [0.0] * bins, [[] for _ in range(bins)]
            for name in sorted(light, key=lambda n: (-rows[n][2], n)):
                k = min(range(bins), key=lambda b: (load[b], b))
                load[k] += rows[name][2]
                members[k].append(name)
            if max(load) <= LIGHT_CAP_S:
                break
            bins += 1
        for k in range(bins):
            jobs.append((config, f"{config}-l{k + 1}", "light",
                         [n for n in names if n in set(members[k])]))
    rank = {"TIMEOUT": 0, "OOM": 1, "light": 2}
    order = sorted(range(len(jobs)), key=lambda i: (rank[jobs[i][2]], i))
    return [jobs[i] for i in order]


def render(jobs, basis):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    for config, job, _kind, members in jobs:
        for name in members:
            label, outcome, vt = basis[config][name]
            predicted = TIMEOUT_S if outcome in HEAVY_OUTCOMES else vt
            writer.writerow({"config": config, "job": job, "harness": name, "basis": label,
                             "basis_outcome": outcome, "basis_vt_s": f"{vt:.3f}",
                             "predicted_s": f"{predicted:.3f}"})
    return buf.getvalue()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--u3", required=True)
    p.add_argument("--n8", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--out")
    g.add_argument("--check")
    args = p.parse_args(argv)
    names, basis = basis_rows(args)
    jobs = build(names, basis)
    text = render(jobs, basis)
    for config in ("A4", "V4", "U4"):
        mine = [j for j in jobs if j[0] == config]
        print(f"{config}: {len(mine)} jobs: " + ", ".join(
            f"{j[1]}={len(j[3])}/{sum(TIMEOUT_S if basis[config][n][1] in HEAVY_OUTCOMES else basis[config][n][2] for n in j[3]) / 60:.0f}min"
            for j in mine))
    print(f"inputs: u3 {sha256(args.u3)} n8 {sha256(args.n8)} "
          f"a {sha256(os.path.join(HERE, 'baseline-a', 'a.tsv'))}")
    if args.check:
        with open(args.check, encoding="utf-8") as handle:
            same = handle.read() == text
        print("layout matches" if same else "layout differs")
        return 0 if same else 1
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

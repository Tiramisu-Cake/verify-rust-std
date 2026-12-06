#!/usr/bin/python3 -I
"""Baseline A of the SmallSort UB census: the organizers' unflagged run of the census Std
commit, and the comparison of the census configurations against it.

Subcommands, offline:

  build   read the Ubuntu job logs of the A run (Kani terse output, `Thread N: ...` lines with
          the GitHub timestamp prefix) and write a.tsv for `census.py aggregate --baseline-a`:
          one row per harness of harnesses.tsv with its outcome and verification time. A
          harness that no log reports is MISSING; nothing is filled in for it.
  report  append "Time against A" to the SUMMARY.md of an aggregate and write time-vs-a.tsv:
          per config, the VT of harnesses VERIFIED both there and in A, and the V1 rows above
          120 s against A.

Diagnostic data only, proof_credit=NONE.
"""

import argparse
import csv
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
A_FIELDS = ["harness", "kind", "outcome", "verification_time_s", "std_partition", "verdict",
            "log"]
STAMP = re.compile(r"^\d{4}-\d\d-\d\dT[0-9:.]+Z ?")
THREAD = re.compile(r"^Thread (\d+): ?(.*)$")
CHECKING = re.compile(r"^Checking harness (\S+?)\.\.\.$")
VERDICT = re.compile(r"^VERIFICATION:- (SUCCESSFUL|FAILED)(.*)$")
VTIME = re.compile(r"^Verification Time: ([0-9.]+)s$")
COMPLETE = re.compile(r"Complete - (\d+) successfully verified harnesses, (\d+) failures, "
                      r"(\d+) total")


def load_harnesses(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def parse_log(path):
    """harness -> {verdict, time} from one job log, plus the job's own summary line. Results
    are bound to the harness that the same thread last started; a harness started without a
    verdict is INCOMPLETE."""
    current, results, complete = {}, {}, None
    with open(path, encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            line = STAMP.sub("", raw.rstrip("\n").rstrip("\r"))
            match = COMPLETE.search(line)
            if match:
                complete = tuple(int(x) for x in match.groups())
            match = THREAD.match(line)
            thread, text = (match.group(1), match.group(2)) if match else (None, line)
            text = text.strip()
            match = CHECKING.match(text)
            if match:
                name = match.group(1)
                if name in results:
                    raise ValueError(f"{path}: {name} checked twice")
                current[thread] = name
                results[name] = {"verdict": "", "time": ""}
                continue
            name = current.get(thread)
            if name is None:
                continue
            match = VERDICT.match(text)
            if match:
                results[name]["verdict"] = (match.group(1) + match.group(2)).strip()
                continue
            match = VTIME.match(text)
            if match:
                results[name]["time"] = match.group(1)
                current.pop(thread, None)
    return results, complete


def outcome_of(result):
    verdict = result["verdict"]
    if verdict.startswith("SUCCESSFUL"):
        return "VERIFIED"
    if verdict.startswith("FAILED"):
        return "FAILED"
    return "INCOMPLETE"


def cmd_build(args):
    rows = load_harnesses(args.harnesses)
    found, meta = {}, {"schema": "ch8-ub-census-baseline-a-v1", "proof_credit": "NONE",
                       "logs": []}
    for spec in args.log:
        partition, path = spec.split("=", 1)
        results, complete = parse_log(path)
        meta["logs"].append({"std_partition": partition, "log": os.path.basename(path),
                             "harnesses_in_log": len(results),
                             "job_summary": list(complete) if complete else None})
        for name, result in results.items():
            if name in found:
                raise ValueError(f"{name} reported by {found[name]['log']} and {path}")
            found[name] = dict(result, std_partition=partition, log=os.path.basename(path))
    out, counts = [], {}
    for row in rows:
        res = found.get(row["harness"])
        rec = {"harness": row["harness"], "kind": row["kind"], "outcome": "MISSING",
               "verification_time_s": "", "std_partition": "", "verdict": "", "log": ""}
        if res:
            rec.update(outcome=outcome_of(res), verification_time_s=res["time"],
                       std_partition=res["std_partition"], verdict=res["verdict"], log=res["log"])
        counts[rec["outcome"]] = counts.get(rec["outcome"], 0) + 1
        out.append(rec)
    with open(args.out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=A_FIELDS, delimiter="\t",
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    meta.update(source=args.source, harnesses=len(out), counts=counts,
                per_std_partition={p: sum(r["std_partition"] == p for r in out)
                                   for p in sorted({r["std_partition"] for r in out})})
    if args.meta:
        with open(args.meta, "w", encoding="utf-8") as handle:
            json.dump(meta, handle, indent=2, sort_keys=True)
            handle.write("\n")
    print(json.dumps({"harnesses": len(out), "counts": counts,
                      "per_std_partition": meta["per_std_partition"]}, sort_keys=True))
    return 0


def summary_bucket(row):
    if row["outcome"] == "OOM":
        return {"CENSUS_RSS_CAP": "OOM_CAP",
                "CENSUS_MEMGUARD": "OOM_GUARD"}.get(row.get("oom_source"), "OOM_OTHER")
    return row["outcome"]


def counted(row):
    return row["partition"] != "0" and row.get("identity_ok") in ("true", "n/a")


def cmd_report(args):
    with open(args.baseline, encoding="utf-8", newline="") as handle:
        base = {r["harness"]: r for r in csv.DictReader(handle, delimiter="\t")}
    csv_path = os.path.join(args.summary_dir, "ub-census.csv")
    with open(csv_path, encoding="utf-8", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if counted(r)]
    configs = args.configs.split(",")
    a_ok = {h: float(r["verification_time_s"]) for h, r in base.items()
            if r["outcome"] == "VERIFIED" and r["verification_time_s"]}
    a_counts = {}
    for r in base.values():
        a_counts[r["outcome"]] = a_counts.get(r["outcome"], 0) + 1
    lines = ["", "## Time against A", "",
             f"A: {args.label}. Outcomes of the {len(base)} harnesses in A: "
             + ", ".join(f"{k} {v}" for k, v in sorted(a_counts.items())) + ". "
             "Ratios use only harnesses VERIFIED both in the config and in A; A ran with "
             "--jobs 2 in the standard partitions next to non-SmallSort harnesses, the census "
             "on its own runners, so the ratios estimate the cost of the flag, they do not "
             "measure it.", "",
             "| Config | Both VERIFIED | VT config s | VT A s | Sum ratio | Median ratio | "
             "Max ratio | Not VERIFIED in config |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    pairs_out = []
    for config in configs:
        sel = [r for r in rows if r["config"] == config]
        pairs = [(r, float(r["verification_time_s"]), a_ok[r["harness"]]) for r in sel
                 if r["outcome"] == "VERIFIED" and r["harness"] in a_ok
                 and r["verification_time_s"]]
        ratios = [c / a for _, c, a in pairs if a > 0]
        sum_c, sum_a = sum(c for _, c, _ in pairs), sum(a for _, _, a in pairs)
        not_ok = sum(1 for r in sel if r["outcome"] != "VERIFIED")
        lines.append(f"| {config} | {len(pairs)} | {sum_c:.1f} | {sum_a:.1f} | "
                     f"{(sum_c / sum_a if sum_a else 0):.2f} | "
                     f"{(statistics.median(ratios) if ratios else 0):.2f} | "
                     f"{(max(ratios) if ratios else 0):.2f} | {not_ok} |")
        for r, c, a in pairs:
            pairs_out.append({"config": config, "harness": r["harness"],
                              "verification_time_s": f"{c:.3f}", "a_verification_time_s":
                              f"{a:.3f}", "ratio": f"{c / a:.3f}" if a > 0 else ""})
    focus = args.focus
    lines += ["", f"### {focus} above {args.threshold:g} s against A", "",
              f"| Harness | {focus} outcome | {focus} VT s | A outcome | A VT s | Ratio |",
              "| --- | --- | ---: | --- | ---: | ---: |"]
    for r in sorted((r for r in rows if r["config"] == focus
                     and float(r["verification_time_s"] or 0) > args.threshold),
                    key=lambda r: -float(r["verification_time_s"])):
        a = base.get(r["harness"], {})
        c = float(r["verification_time_s"])
        a_vt = float(a["verification_time_s"]) if a.get("verification_time_s") else None
        ratio = f"{c / a_vt:.2f}" if a_vt else ""
        lines.append(f"| `{r['harness'].split('::verify::')[-1]}` | {summary_bucket(r)} | "
                     f"{c:.1f} | {a.get('outcome', 'MISSING')} | "
                     f"{'' if a_vt is None else f'{a_vt:.1f}'} | {ratio} |")
    with open(os.path.join(args.summary_dir, "SUMMARY.md"), "a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    with open(os.path.join(args.summary_dir, "time-vs-a.tsv"), "w", encoding="utf-8",
              newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["config", "harness", "verification_time_s",
                                                    "a_verification_time_s", "ratio"],
                                delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(pairs_out)
    print("\n".join(lines[5:7 + len(configs)]))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("build")
    p.add_argument("--log", action="append", required=True,
                   help="<std partition>=<job log>, once per Ubuntu partition job")
    p.add_argument("--harnesses", default=os.path.join(HERE, "harnesses.tsv"))
    p.add_argument("--source", default="", help="run and job ids, recorded in the meta file")
    p.add_argument("--out", required=True)
    p.add_argument("--meta", default="")
    p.set_defaults(func=cmd_build)
    p = sub.add_parser("report")
    p.add_argument("--summary-dir", required=True)
    p.add_argument("--baseline", required=True)
    p.add_argument("--configs", default="V2b,V1,V0,U,U2")
    p.add_argument("--focus", default="V2b")
    p.add_argument("--threshold", type=float, default=120.0)
    p.add_argument("--label", default="run 47588539110, Std ba127f03ae, Kani pin 87c87010ed, "
                   "no UB flag, Ubuntu partitions")
    p.set_defaults(func=cmd_report)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, OSError) as err:
        print(f"baseline_a: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

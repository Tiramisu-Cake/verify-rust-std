#!/usr/bin/env python3
"""Compare the U3B Actions aggregate with the pinned U3 extract (run 48103199984)."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

import census


HERE = Path(__file__).resolve().parent
GROUPS = {"P::CMP": 11, "FnMut": 39, "VERIFIED_control": 3, "FAILED_control": 2}
METRICS = ("failed_id", "failed_class", "failed_description", "failed_location",
           "n_failed", "n_failed_unsupported", "verification_time_s", "cbmc_wall_s",
           "cbmc_peak_rss_kib", "rss_source")


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def job_checks(directory, job, config):
    """Read the structured checks after validating the job's tool and roster identities."""
    census.require(not (directory / "memguard.dead").exists(), "memguard exited early")
    kani = census.load_json(directory / "kani.json")
    pinned = config["kani"]["u3b"]
    census.require((kani.get("head"), kani.get("tree"), kani.get("dirty_tracked_files")) ==
                   (pinned["commit"], pinned["tree"], 0), "different or dirty Kani build")
    toolchain = kani.get("toolchain")
    census.require(isinstance(toolchain, str) and toolchain.partition(" ")[0] in
                   {"nightly-2026-11-21", "nightly-2026-11-21-x86_64-unknown-linux-gnu"},
                   "unexpected Kani toolchain")
    census.require(str(kani.get("cbmc")).split()[0:1] == ["6.11.0"], "unexpected CBMC version")
    export = census.load_json(directory / "export.json")
    expected = set(job["harnesses"])
    harnesses = export.get("harnesses")
    census.require(export.get("run_state") == "COMPLETE" and isinstance(harnesses, list),
                   "incomplete or malformed export")
    names = [entry["name"] for entry in harnesses]
    census.require(len(names) == len(expected) and set(names) == expected,
                   "export does not match the exact shard roster")
    return {entry["name"]: entry.get("failed_properties") or [] for entry in harnesses}


def compare(summary, artifacts):
    configs = census.load_configs()
    request = census.load_json(HERE / "RUN-REQUEST.json")
    subset = request["run"]["census_subset"]
    baseline = read_csv(HERE / "u3b-baseline.csv")
    frozen = {row["harness"]: row for row in baseline}
    census.require(len(frozen) == len(baseline) and
                   Counter(r["group"] for r in baseline) == GROUPS and
                   {r["harness"] for r in baseline if r["outcome"] == "UNSUPPORTED"} ==
                   set(subset["affected"]) and
                   set(frozen) - set(subset["affected"]) == set(subset["anchors"]),
                   "U3 baseline does not match the requested roster")

    aggregate = census.load_json(summary / "aggregate.json")
    rows = defaultdict(list)
    for row in read_csv(summary / "ub-census.csv"):
        rows[row["harness"]].append(row)
    issues = []
    if aggregate.get("cross_run_ok") is not True:
        issues.append("Census aggregate identity failed. See aggregate.json.")
    if aggregate.get("coverage") != {"U3B": len(frozen)} or set(rows) != set(frozen):
        issues.append("Census aggregate does not cover the exact roster.")

    counts = {group: Counter() for group in GROUPS}
    new_failed, changed_controls, comparison = [], [], []
    for job in census.subset_plan(subset, census.load_harnesses()):
        invocation = job["id"]
        directory = artifacts / ("ub-census-" + invocation) / invocation
        try:
            checks = job_checks(directory, job, configs)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, census.CensusError) as err:
            issues.append(f"{invocation}: {err}")
            checks = {}
        for name in job["harnesses"]:
            old = frozen[name]
            group = old["group"]
            entries = rows[name]
            new = entries[0] if len(entries) == 1 else {}
            properties = checks.get(name)
            if (new.get("identity_ok") != "true" or new.get("config") != "U3B" or
                    new.get("invocation") != invocation or new.get("kind") != old["kind"] or
                    new.get("outcome") not in census.STATUS_ORDER or new["outcome"] == "NOT_RUN" or
                    new.get("result_source") != "EXPORT_JSON" or not isinstance(properties, list) or
                    any(not isinstance(prop, dict) for prop in properties) or
                    str(len(properties)) != new.get("n_failed")):
                issues.append(f"{invocation}: missing or inconsistent result for {name}")
                new, properties = {}, []

            outcome = census.summary_bucket(new) if new else "UNAVAILABLE"
            counts[group][outcome] += 1
            if outcome == "FAILED" and old["outcome"] != "FAILED":
                new_failed.append({"harness": name, "group": group,
                                   "invocation": invocation, "checks": properties})
            if (group.endswith("_control") and
                    (outcome, new.get("failed_class"), new.get("failed_description"),
                     new.get("failed_location", "").split("/library/")[-1], new.get("n_failed")) !=
                    (old["outcome"], old["failed_class"], old["failed_description"],
                     old["failed_location"].split("/library/")[-1], old["n_failed"])):
                changed_controls.append(f"{name} ({old['outcome']} → {outcome})")
            comparison.append({"harness": name, "kind": old["kind"], "group": group,
                               "invocation": invocation, "u3_outcome": old["outcome"],
                               "u3b_outcome": outcome,
                               **{f"u3_{key}": old[key] for key in METRICS},
                               **{f"u3b_{key}": new.get(key, "") for key in METRICS},
                               "u3b_failed_checks": json.dumps(properties, ensure_ascii=False)})

    with (summary / "u3b-coverage.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(comparison[0]))
        writer.writeheader()
        writer.writerows(sorted(comparison, key=lambda row: row["harness"]))
    census.write_json(summary / "u3b-new-failed.json", new_failed)

    lines = ["# U3 → U3B coverage", "", "U3 baseline: run 48103199984. `proof_credit=NONE`.",
             "", "| U3 group | Changed class | U3B outcomes |", "| --- | ---: | --- |"]
    for group, buckets in counts.items():
        baseline_outcome = group.removesuffix("_control") if group.endswith("_control") else "UNSUPPORTED"
        changed = GROUPS[group] - buckets[baseline_outcome] - buckets["UNAVAILABLE"]
        detail = ", ".join(f"{outcome}: {count}" for outcome, count in sorted(buckets.items()))
        lines.append(f"| `{group}` ({GROUPS[group]}) | {changed} | {detail} |")
    lines.extend(["", "## New FAILED", ""])
    for item in new_failed:
        locations = sorted({census.location(p) for p in item["checks"]})
        lines.append(f"- `{item['harness']}` ({item['group']}, {item['invocation']}) at "
                     + ", ".join(f"`{loc}`" for loc in locations))
    if not new_failed:
        lines.append("No new FAILED among the available rows.")
    lines.extend(["", "## Control changes", ""])
    lines.extend([f"- {item}" for item in changed_controls] or ["All five controls matched."])
    if issues:
        lines.extend(["", "## Incomplete comparison", "", *[f"- {issue}" for issue in issues]])
    (summary / "U3B-COVERAGE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return int(bool(issues))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path, help="census aggregate directory")
    parser.add_argument("artifacts", type=Path, help="per-job artifact directory")
    args = parser.parse_args()
    raise SystemExit(compare(args.summary, args.artifacts))

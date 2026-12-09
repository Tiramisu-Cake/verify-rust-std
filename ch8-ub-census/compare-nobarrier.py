#!/usr/bin/env python3
"""Report the same 55 rows against the frozen results of U3B run 48329270466."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path

import census

HERE = Path(__file__).resolve().parent
BASELINE = HERE / "u3b-run-48329270466.csv"
GROUPS = {"P::CMP": (11, "UNSUPPORTED"), "FnMut": (39, "UNSUPPORTED"),
          "VERIFIED_control": (3, "VERIFIED"), "FAILED_control": (2, "FAILED")}
COMPLETED = {"VERIFIED", "FAILED", "UNSUPPORTED", "FAILED_NO_CHECK"}
PHASES = ("compile_s", "compile_scope", "compile_source", "compile_missing_reason",
          "symex_s", "solver_s", "decision_procedure_s")


def indexed_rows(path):
    rows = {}
    for row in census.read_csv(path):
        name = row["harness"]
        census.require(name not in rows, f"{path.name}: duplicate {name}")
        rows[name] = row
    return rows


def optional_json(path, issues):
    try:
        data = census.load_json(path)
        census.require(isinstance(data, dict), "expected a JSON object")
        return data
    except (OSError, ValueError, census.CensusError) as err:
        issues.append(f"{path.parent.name}/{path.name}: {err}")
        return {}


def load_baseline(subset, jobs):
    baseline = indexed_rows(BASELINE)
    affected = set(subset["affected"])
    anchors = set(subset["anchors"])
    expected = {name: job["id"].replace("NOBARRIER-", "U3B-", 1)
                for job in jobs for name in job["harnesses"]}
    census.require(set(baseline) == affected | anchors
                   and {n for n, r in baseline.items() if r["u3b_outcome"] == "UNSUPPORTED"}
                   == affected, "U3B baseline roster differs")
    census.require(Counter((r["group"], r["u3b_outcome"]) for r in baseline.values()) ==
                   {(group, value[1]): value[0] for group, value in GROUPS.items()},
                   "U3B baseline groups or outcomes differ")
    census.require(all(baseline[n]["invocation"] == inv for n, inv in expected.items()),
                   "U3B baseline shard assignment differs")
    return baseline


def tool_matches(tools):
    return (isinstance(tools, dict) and str(tools.get("cbmc")).split()[:1] == ["6.11.0"]
            and str(tools.get("rustc")).startswith("1.102.0-nightly (c7d5ba59d "))


def job_results(directory, job, config, issues):
    pin = config["kani"]["nobarrier"]
    summary = optional_json(directory / "summary.json", issues)
    measurement = optional_json(directory / "measurement.json", issues)
    metrics = measurement.get("rows")
    names = set(job["harnesses"])
    if (measurement.get("schema") != "kani3300-nobarrier-telemetry-v1"
            or measurement.get("invocation") != job["id"]
            or not isinstance(metrics, dict) or set(metrics) != names
            or any(not isinstance(row, dict) or
                   (row.get("cutoff") is not None and not isinstance(row["cutoff"], dict))
                   for row in metrics.values())):
        issues.append(f"{job['id']}: unavailable or inconsistent telemetry")
        metrics, measurement = {}, {}
    if (directory / "memguard.dead").exists():
        issues.append(f"{job['id']}: memguard stopped early")
    export_path = directory / "export.json"
    export = optional_json(export_path, issues) if export_path.exists() else {}
    identity_path = directory / "kani.json"
    identity = optional_json(identity_path, issues) if identity_path.exists() else {}
    runtime_pin = bool(export and export.get("kani_commit") == pin["commit"]
                       and export.get("kani_commit_dirty") is False
                       and tool_matches(export.get("tools")))
    fallback_pin = runtime_pin or (
        not export_path.exists()
        and (identity.get("head"), identity.get("tree"), identity.get("dirty_tracked_files"))
        == (pin["commit"], pin["tree"], 0)
        and str(identity.get("toolchain")).split()[:1]
        in (["nightly-2026-11-21"], ["nightly-2026-11-21-x86_64-unknown-linux-gnu"])
        and str(identity.get("cbmc")).split()[:1] == ["6.11.0"]
    )
    valid = (summary.get("invocation") == job["id"] and summary.get("identity_ok") is True
             and not (directory / "memguard.dead").exists())
    checks = {}
    entries = export.get("harnesses")
    if runtime_pin and isinstance(entries, list) and export.get("run_state") in ("COMPLETE", "PARTIAL"):
        for entry in entries:
            if (not isinstance(entry, dict) or entry.get("name") not in names
                    or entry["name"] in checks):
                issues.append(f"{job['id']}: unexpected or duplicate harness in export")
                checks = {}
                break
            properties = entry.get("failed_properties")
            if isinstance(properties, list) and all(isinstance(p, dict) for p in properties):
                checks[entry["name"]] = properties
            else:
                issues.append(f"{job['id']}: malformed properties for {entry['name']}")
        if export["run_state"] == "COMPLETE" and set(checks) != names:
            issues.append(f"{job['id']}: complete export does not match shard roster")
    return valid, fallback_pin, checks, metrics, measurement


def compare(summary, artifacts):
    config = census.load_configs()
    subset = census.load_json(HERE / "RUN-REQUEST.json")["run"]["census_subset"]
    jobs = census.subset_plan(subset, census.load_harnesses())
    old = load_baseline(subset, jobs)
    issues, changes, properties, comparison = [], [], [], []
    aggregate = optional_json(summary / "aggregate.json", issues)
    try:
        rows = indexed_rows(summary / "ub-census.csv")
    except (OSError, KeyError, csv.Error, census.CensusError) as err:
        issues.append(f"ub-census.csv: {err}")
        rows = {}
    if (aggregate.get("cross_run_ok") is not True or aggregate.get("coverage") != {"NOBARRIER": 55}
            or set(old) != set(rows)):
        issues.append("Aggregate identity or roster is incomplete. See aggregate.json.")
    counts = {group: Counter() for group in GROUPS}
    observations = {}

    for job in jobs:
        inv = job["id"]
        directory = artifacts / f"ub-census-{inv}" / inv
        valid, fallback_pin, checks, metrics, measurement = job_results(
            directory, job, config, issues)
        observations[inv] = measurement or None
        for name in job["harnesses"]:
            baseline = old[name]
            group = baseline["group"]
            candidate = rows.get(name, {})
            timing = metrics.get(name, {})
            cutoff = timing.get("cutoff") or {}
            origin = candidate.get("result_source")
            check_list = checks.get(name)
            consistent = (
                valid and candidate.get("identity_ok") == "true"
                and candidate.get("invocation") == inv and candidate.get("config") == "NOBARRIER"
                and candidate.get("kind") == baseline["kind"]
                and candidate.get("outcome") in census.STATUS_ORDER
                and (
                    (origin == "EXPORT_JSON" and check_list is not None
                     and str(len(check_list)) == candidate.get("n_failed"))
                    or (origin == "OUTPUT_FILE" and fallback_pin)
                )
            )
            if consistent:
                outcome = census.summary_bucket(candidate)
            else:
                candidate, check_list = {}, None
                outcome = "UNAVAILABLE"
                issues.append(f"{inv}: no identity-bound result for {name}")
            counts[group][outcome] += 1
            if outcome in COMPLETED and (any(timing.get(key) is None
                                              for key in ("symex_s", "solver_s"))
                                        or timing.get("peak_rss_kib") is None):
                issues.append(f"{inv}: phase or memory observation missing for {name}")
            if group.endswith("_control") and outcome != baseline["u3b_outcome"]:
                changes.append(f"{name} ({baseline['u3b_outcome']} → {outcome})")
            if outcome in ("FAILED", "UNSUPPORTED"):
                if check_list is None:
                    check_list = [{k: candidate.get(f"failed_{k}", "")
                                   for k in ("id", "class", "description", "location")}]
                properties.append({"harness": name, "group": group, "outcome": outcome,
                                   "source": candidate["result_source"], "checks": check_list})
            comparison.append({
                "harness": name, "kind": baseline["kind"], "group": group, "invocation": inv,
                "u3b_outcome": baseline["u3b_outcome"], "nobarrier_outcome": outcome,
                **{key: baseline[key] for key in ("u3b_failed_id", "u3b_failed_class",
                    "u3b_failed_description", "u3b_failed_location", "u3b_verification_time_s",
                    "u3b_cbmc_wall_s", "u3b_cbmc_peak_rss_kib", "u3b_rss_source")},
                "result_source": candidate.get("result_source", ""),
                **{key: candidate.get(key, "") for key in ("failed_id", "failed_class",
                    "failed_description", "failed_location", "verification_time_s",
                    "cbmc_wall_s", "cbmc_peak_rss_kib", "rss_source")},
                **{key: timing.get(key) for key in PHASES},
                "cold_kani_build_s": measurement.get("cold_kani_build_s"),
                "peak_rss_kib": timing.get("peak_rss_kib"),
                "peak_rss_source": timing.get("rss_source"),
                "phase_source": timing.get("phase_source"),
                "cutoff": cutoff.get("kind", ""),
                "cutoff_evidence": json.dumps(cutoff.get("evidence"), ensure_ascii=False)
                if cutoff else "",
            })

    summary.mkdir(parents=True, exist_ok=True)
    with (summary / "nobarrier-comparison.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(comparison[0]))
        writer.writeheader()
        writer.writerows(sorted(comparison, key=lambda row: row["harness"]))
    census.write_json(summary / "nobarrier-failed-checks.json", properties)
    census.write_json(summary / "nobarrier-telemetry.json", observations)
    lines = ["# U3B → no-barrier diagnostic measurement", "",
             "Baseline: run 48329270466. `proof_credit=NONE`.",
             "`VERIFIED` may reflect missed initialization checks because points-to skips the "
             "effects of unresolved callees.", "",
             "The diagnostic run relays CBMC stdout through an extra pipe and measures CBMC wall "
             "time at child exit, before process-group cleanup. The prerequisite control job "
             "adds separate startup time. These differences affect comparisons with U3B.", "",
             "The shard-shared Std compile estimate includes setup and preparation of the first "
             "harness. Missing timing markers are identified in `compile_missing_reason`.", "",
             "| U3 group | Completed | Changed outcome | Diagnostic outcomes |",
             "| --- | ---: | ---: | --- |"]
    for group, buckets in counts.items():
        size, previous = GROUPS[group]
        completed = sum(buckets[outcome] for outcome in COMPLETED)
        changed = size - buckets[previous] - buckets["UNAVAILABLE"]
        detail = ", ".join(f"{outcome}: {count}" for outcome, count in sorted(buckets.items()))
        lines.append(f"| `{group}` ({size}) | {completed} | {changed} | {detail} |")
    lines.extend(["", "## Five U3B controls", ""])
    lines.extend([f"- {item}" for item in changes] or ["All five control outcomes matched U3B."])
    if issues:
        lines.extend(["", "## Incomplete comparison", "", *[f"- {item}" for item in issues]])
    (summary / "NOBARRIER-MEASUREMENT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return int(bool(issues or changes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("artifacts", type=Path)
    args = parser.parse_args()
    raise SystemExit(compare(args.summary, args.artifacts))

#!/usr/bin/env python3
"""Compare a wide U3B replay with the frozen VERIFIED/FAILED rows from U3."""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
# `python -I script.py` excludes the script directory from sys.path.
sys.path.insert(0, str(HERE))
import census

STATUSES = set(census.STATUS_ORDER) - {"NOT_RUN"}
RESOURCE = {"TIMEOUT", "OOM_CAP", "OOM_GUARD", "OOM_OTHER"}


def readcsv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def normalized_location(prop):
    path = str(prop.get("file") or "?")
    if "/library/" in path:
        path = path.split("/library/", 1)[1]
    elif path.startswith("library/"):
        path = path[len("library/"):]
    return f"{path}:{prop.get('line') or '?'}"


def property_signature(prop):
    return (str(prop.get("id") or ""), str(prop.get("class") or ""),
            str(prop.get("description") or ""), normalized_location(prop))


def core_signature(prop):
    return property_signature(prop)[:3]


def diagnostic_changes(old_props, new_props):
    """Return order-independent full diffs plus paired location and reason changes."""
    old = Counter(property_signature(prop) for prop in old_props)
    new = Counter(property_signature(prop) for prop in new_props)
    removed = old - new
    added = new - old
    changes = {
        "removed": [{"id": s[0], "class": s[1], "description": s[2], "location": s[3]}
                    for s, count in sorted(removed.items()) for _ in range(count)],
        "added": [{"id": s[0], "class": s[1], "description": s[2], "location": s[3]}
                  for s, count in sorted(added.items()) for _ in range(count)],
        "location_changes": [],
        "reason_changes": [],
    }
    old_core = {}
    new_core = {}
    for prop in old_props:
        old_core.setdefault(core_signature(prop), []).append(normalized_location(prop))
    for prop in new_props:
        new_core.setdefault(core_signature(prop), []).append(normalized_location(prop))
    for core in sorted(set(old_core) & set(new_core)):
        left, right = sorted(old_core[core]), sorted(new_core[core])
        for before, after in zip(left, right):
            if before != after:
                changes["location_changes"].append({"id": core[0], "class": core[1],
                    "description": core[2], "u3": before, "u3b": after})
    old_by_id_loc = {}
    new_by_id_loc = {}
    for prop in old_props:
        key = (str(prop.get("id") or ""), str(prop.get("class") or ""),
               normalized_location(prop))
        old_by_id_loc.setdefault(key, []).append(str(prop.get("description") or ""))
    for prop in new_props:
        key = (str(prop.get("id") or ""), str(prop.get("class") or ""),
               normalized_location(prop))
        new_by_id_loc.setdefault(key, []).append(str(prop.get("description") or ""))
    for key in sorted(set(old_by_id_loc) & set(new_by_id_loc)):
        left, right = sorted(old_by_id_loc[key]), sorted(new_by_id_loc[key])
        for before, after in zip(left, right):
            if before != after:
                changes["reason_changes"].append({"id": key[0], "class": key[1],
                    "location": key[2], "u3": before, "u3b": after})
    return changes


def classify_disposition(previous, outcome, old_props, new_props):
    if outcome == "UNAVAILABLE":
        return "UNAVAILABLE"
    if outcome in RESOURCE:
        return "RESOURCE_CUTOFF"
    if outcome == "UNSUPPORTED":
        return "NEW_UNSUPPORTED"
    if previous == "VERIFIED" and outcome == "FAILED":
        return "NEW_FAILED"
    if previous == "FAILED" and outcome == "FAILED":
        old_full = Counter(property_signature(prop) for prop in old_props)
        new_full = Counter(property_signature(prop) for prop in new_props)
        if old_full == new_full:
            return "FAILED_SIGNATURE_SAME"
        old_core = Counter(core_signature(prop) for prop in old_props)
        new_core = Counter(core_signature(prop) for prop in new_props)
        if old_core == new_core:
            return "FAILED_LOCATION_CHANGED"
        old_id_class_loc = Counter((str(p.get("id") or ""), str(p.get("class") or ""),
                                    normalized_location(p)) for p in old_props)
        new_id_class_loc = Counter((str(p.get("id") or ""), str(p.get("class") or ""),
                                    normalized_location(p)) for p in new_props)
        if old_id_class_loc == new_id_class_loc:
            return "FAILED_REASON_CHANGED"
        return "FAILED_PROPERTY_CHANGED"
    return "VERDICT_SAME" if outcome == previous else "VERDICT_CHANGED"


def compare(summary, artifacts):
    configs = census.load_configs()
    request = census.load_json(HERE / "RUN-REQUEST.json")
    subset = request["run"]["census_subset"]
    baseline = readcsv(HERE / "u3b-wide-baseline.csv")
    failure_data = census.load_json(HERE / "u3b-wide-baseline-failures.json")
    old_failures = failure_data["properties_by_harness"]
    frozen = {row["harness"]: row for row in baseline}
    census.require(len(frozen) == 139 and
                   Counter(row["baseline_group"] for row in baseline) ==
                   {"VERIFIED": 131, "FAILED": 8}, "baseline roster/count mismatch")
    census.require(set(frozen) == set(subset["affected"]) | set(subset["anchors"]),
                   "request roster differs from baseline")
    census.require(set(old_failures) ==
                   {name for name, row in frozen.items() if row["baseline_group"] == "FAILED"},
                   "U3 failed-property extract differs from FAILED baseline rows")

    aggregate = census.load_json(summary / "aggregate.json")
    rows = {}
    for row in readcsv(summary / "ub-census.csv"):
        rows.setdefault(row["harness"], []).append(row)
    issues = []
    if aggregate.get("cross_run_ok") is not True:
        issues.append("aggregate cross_run_ok is not true")
    if aggregate.get("coverage") != {"U3B": 139} or set(rows) != set(frozen):
        issues.append("aggregate coverage is not exactly the 139-row roster")

    results = []
    counts = Counter()
    notable = []
    for job in census.subset_plan(subset, census.load_harnesses()):
        invocation = job["id"]
        directory = artifacts / ("ub-census-" + invocation) / invocation
        identity_valid = False
        configuration_valid = True
        export_error = ""
        memguard_warning = (directory / "memguard.dead").exists()
        checks = {}
        try:
            kani = census.load_json(directory / "kani.json")
            pin = configs["kani"]["u3b"]
            census.require((kani.get("head"), kani.get("tree"),
                            kani.get("dirty_tracked_files")) ==
                           (pin["commit"], pin["tree"], 0), "wrong/dirty Kani identity")
            census.require(str(kani.get("cbmc")).split()[0:1] == ["6.11.0"],
                           "wrong CBMC version")
            std = census.load_json(directory / "std.json")
            census.require((std.get("head"), std.get("tree")) ==
                           (configs["std"]["census_commit"], configs["std"]["census_tree"]),
                           "wrong Std identity")
            identity_valid = True
        except (OSError, ValueError, TypeError, KeyError, AttributeError,
                census.CensusError) as error:
            issues.append(f"{invocation}: invalid tool or Std identity: {error}")
        export_path = directory / "export.json"
        if export_path.exists():
            try:
                export = census.load_json(export_path)
                census.require(export.get("run_state") in {"COMPLETE", "PARTIAL", "INCOMPLETE"},
                               "unknown export run_state")
                expected = {"kani": configs["kani"]["u3b"],
                            "flags": configs["configs"]["U3B"]["flags"],
                            "harness_timeout": configs["census"]["harness_timeout"]}
                config_problems = census.export_config_problems(export, expected)
                census.require(not config_problems, "; ".join(config_problems))
                export_harnesses = export.get("harnesses")
                census.require(isinstance(export_harnesses, list),
                               "export harnesses is not a list")
                names = [item["name"] for item in export_harnesses]
                census.require(len(names) == len(set(names)) and
                               set(names) <= set(job["harnesses"]),
                               "export contains duplicate or unrequested harnesses")
                if export.get("run_state") == "COMPLETE":
                    census.require(set(names) == set(job["harnesses"]),
                                   "COMPLETE export roster mismatch")
                checks = {item["name"]: item.get("failed_properties") or []
                          for item in export_harnesses}
            except (OSError, ValueError, TypeError, KeyError, AttributeError,
                    census.CensusError) as error:
                configuration_valid = False
                export_error = str(error)
        else:
            export_error = "export.json missing"

        for name in job["harnesses"]:
            old = frozen[name]
            entries = rows.get(name, [])
            new = entries[0] if len(entries) == 1 else {}
            outcome = census.summary_bucket(new) if new else "UNAVAILABLE"
            properties = checks.get(name)
            result_source = new.get("result_source", "")
            summary_valid = (
                new.get("identity_ok") == "true" and new.get("config") == "U3B" and
                new.get("invocation") == invocation and new.get("kind") == old["kind"] and
                new.get("outcome") in STATUSES and result_source in {"EXPORT_JSON", "OUTPUT_FILE"}
            )
            properties_valid = (
                result_source == "EXPORT_JSON" and name in checks and
                isinstance(properties, list) and all(isinstance(prop, dict) for prop in properties) and
                str(len(properties)) == new.get("n_failed")
            )
            resource_from_output = (
                result_source == "OUTPUT_FILE" and outcome in RESOURCE and
                new.get("n_failed", "") in {"", "0"}
            )
            valid = (summary_valid and identity_valid and configuration_valid and
                     (properties_valid or resource_from_output))
            detail_status = "EXPORT_JSON" if properties_valid else (
                "OUTPUT_FILE_RESOURCE_DIAGNOSTICS_UNAVAILABLE" if resource_from_output else
                "MISSING_OR_INCONSISTENT")
            if export_error and not resource_from_output:
                issues.append(f"{invocation}: {export_error}")
            if memguard_warning:
                issues.append(f"{invocation}: memguard.dead present; resource evidence retained")
            if not valid:
                if not (summary_valid and resource_from_output and identity_valid and configuration_valid):
                    issues.append(f"{invocation}: missing or inconsistent evidence for {name}")
                outcome = "UNAVAILABLE"
                properties = []
                new = {}
                detail_status = "MISSING_OR_INCONSISTENT"
            elif not properties_valid:
                properties = []

            old_props = old_failures.get(name, [])
            changes = diagnostic_changes(old_props, properties)
            disposition = classify_disposition(old["baseline_group"], outcome,
                                               old_props, properties)
            counts[(old["baseline_group"], disposition, outcome)] += 1
            record = {
                "harness": name, "invocation": invocation,
                "u3_outcome": old["baseline_group"], "u3b_outcome": outcome,
                "disposition": disposition, "u3b_diagnostic_source": detail_status,
                "u3_failed_id": old.get("failed_id", ""),
                "u3_failed_class": old.get("failed_class", ""),
                "u3_failed_description": old.get("failed_description", ""),
                "u3_failed_location": old.get("failed_location", ""),
                "u3_n_failed": old.get("n_failed", ""),
                "u3b_failed_id": new.get("failed_id", ""),
                "u3b_failed_class": new.get("failed_class", ""),
                "u3b_failed_description": new.get("failed_description", ""),
                "u3b_failed_location": new.get("failed_location", ""),
                "u3b_n_failed": new.get("n_failed", ""),
                "u3b_verification_time_s": new.get("verification_time_s", ""),
                "u3b_cbmc_wall_s": new.get("cbmc_wall_s", ""),
                "u3b_cbmc_peak_rss_kib": new.get("cbmc_peak_rss_kib", ""),
                "u3b_rss_source": new.get("rss_source", ""),
                "u3_failed_checks": json.dumps(old_props, ensure_ascii=False),
                "u3b_failed_checks": json.dumps(properties, ensure_ascii=False),
                "u3b_diagnostic_changes": json.dumps(changes, ensure_ascii=False),
            }
            results.append(record)
            if disposition in {"NEW_FAILED", "NEW_UNSUPPORTED", "FAILED_LOCATION_CHANGED",
                               "FAILED_REASON_CHANGED", "FAILED_PROPERTY_CHANGED"}:
                notable.append({"harness": name, "invocation": invocation,
                                "disposition": disposition, "checks": properties,
                                "diagnostic_changes": changes})

    results.sort(key=lambda record: record["harness"])
    with (summary / "u3b-wide-coverage.csv").open(
            "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    census.write_json(summary / "u3b-wide-new-or-changed-failures.json", notable)
    lines = ["# U3 → U3B wide replay", "",
             "Baseline: run 48103199984, 131 VERIFIED + 8 FAILED. `proof_credit=NONE`.", "",
             "| U3 baseline | Disposition | U3B outcome | Rows |", "| --- | --- | --- | ---: |"]
    for (previous, disposition, outcome), count in sorted(counts.items()):
        lines.append(f"| {previous} | {disposition} | {outcome} | {count} |")
    lines += ["", "## New or changed failures", ""]
    lines += [f"- `{item['harness']}` ({item['disposition']}, {item['invocation']})"
              for item in notable] or ["None among available rows."]
    if issues:
        lines += ["", "## Incomplete or inconsistent evidence", "",
                  *[f"- {issue}" for issue in sorted(set(issues))]]
    (summary / "U3B-WIDE-COVERAGE.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    return int(bool(issues))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("artifacts", type=Path)
    arguments = parser.parse_args()
    raise SystemExit(compare(arguments.summary, arguments.artifacts))

#!/usr/bin/env python3
"""Extract bounded per-shard Census telemetry without changing Census collection semantics."""
import json
import os
import re
import sys

import census

SCHEMA = "kani3300-nobarrier-telemetry-v1"
TIMEOUT_KIND = "HARNESS_TIMEOUT"


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def read_jsonl(paths):
    records = []
    for path in paths:
        if not path or not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    try:
                        obj = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(obj, dict):
                        records.append(obj)
        except OSError:
            continue
    return records


def stamped(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                stamp, sep, text = line.partition(" ")
                try:
                    when = float(stamp)
                except ValueError:
                    continue
                if sep:
                    yield when, text.rstrip("\n")
    except OSError:
        return


def phase_marks(lines):
    marks = {"first": None, "build_start": None, "build_end": None,
             "verify_start": None, "last": None}
    harness_starts = {}
    active_harness = None
    compile_records = []
    for when, text in lines:
        marks["first"] = marks["first"] or when
        marks["last"] = when
        if "Building Kani from commit" in text and marks["build_start"] is None:
            marks["build_start"] = when
        elif "Kani build completed successfully" in text:
            marks["build_end"] = when
        elif "Running Kani verify-std command" in text and marks["verify_start"] is None:
            marks["verify_start"] = when
        hm = re.search(r"(?:Thread \d+: )?Checking harness (.+?)\.\.\.$", text)
        if hm:
            active_harness = hm.group(1)
            harness_starts.setdefault(active_harness, when)
        cm = re.search(r"BUILT (\S+) IN ([0-9]+)μs", text)
        if cm:
            compile_records.append({"harness": active_harness, "target": cm.group(1),
                                   "compile_s": int(cm.group(2)) / 1_000_000,
                                   "at_epoch_s": when, "source": "TIME_COMPILER"})
    return marks, harness_starts, compile_records


def phase_totals(records, mapping):
    result = {}
    for rec in records:
        if rec.get("event") != "phase" or not rec.get("goto"):
            continue
        key = mapping.get(census.goto_key(rec["goto"]), "UNMAPPED:" + census.goto_key(rec["goto"]))
        row = result.setdefault(key, {"symex_s": [], "solver_s": [], "decision_procedure_s": [],
                                      "source": "CBMC_JSON_UI"})
        for field, target in (("symex_s", "symex_s"), ("solver_s", "solver_s"),
                              ("decision_procedure_s", "decision_procedure_s")):
            value = rec.get(field)
            if isinstance(value, (float, int)) and value >= 0:
                row[target].append(float(value))
    return {k: {**{field: (round(sum(vs), 6) if vs else None)
                       for field, vs in vals.items() if isinstance(vs, list)},
                "source": vals["source"]} for k, vals in result.items()}


def export_rows(out_dir):
    exported = {}
    export = read_json(os.path.join(out_dir, "export.json"), {})
    entries = export.get("harnesses") if isinstance(export, dict) else None
    if isinstance(entries, list):
        for row in entries:
            if isinstance(row, dict) and row.get("name"):
                exported[row["name"]] = row
    return exported


def regular_entry(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return census.parse_regular_output(handle.read())
    except OSError:
        return None


def main(argv):
    if len(argv) != 3:
        raise SystemExit("usage: measure-telemetry.py INVOCATION_DIR METADATA_ROOT STEP_OUTCOME")
    out_dir, metadata_root, step_outcome = os.path.abspath(argv[0]), os.path.abspath(argv[1]), argv[2]
    request = read_json(os.path.join(out_dir, "request.json"), {}) or {}
    mapping = census.metadata_map(metadata_root)
    log_lines = stamped(os.path.join(out_dir, "run-kani.stamped.log"))
    marks, harness_starts, compile_records = phase_marks(log_lines)
    rss = census.rss_by_harness(os.path.join(out_dir, "cbmc-rss.jsonl"), mapping,
                               os.path.join(out_dir, "memguard.jsonl"))
    phases = phase_totals(read_jsonl([os.path.join(out_dir, "cbmc-phase.jsonl")]), mapping)
    exported = export_rows(out_dir)
    run_exit = ""
    try:
        with open(os.path.join(out_dir, "run-kani.exit"), encoding="utf-8") as handle:
            run_exit = handle.read().strip()
    except OSError:
        pass
    guard_cfg = os.path.exists(os.path.join(out_dir, "memguard.dead"))
    min_available = census.min_available_kib(os.path.join(out_dir, "memavailable.tsv"))
    resources = {"jobs": request.get("jobs"), "rss_cap_kib": request.get("rss_cap_kib"),
                 "memguard_min_available_kib": request.get("memguard_min_available_kib"),
                 "group_cap_gib": ((request.get("rss_cap_kib") or 0) / 1048576)}
    shared_compile_records = [c for c in compile_records if c.get("harness") is None]
    shared_compile_s = sum(c["compile_s"] for c in shared_compile_records)
    rows = {}
    for item in request.get("harnesses", []):
        name = item.get("harness")
        if not name:
            continue
        evidence = exported.get(name)
        source = "EXPORT_JSON" if evidence is not None else "NONE"
        if evidence is None:
            file_path = os.path.join(out_dir, "result_output_dir", name)
            evidence = regular_entry(file_path)
            if evidence is not None:
                source = "OUTPUT_FILE"
        result = evidence or {}
        outcome_obj = result.get("outcome")
        outcome_obj = outcome_obj if isinstance(outcome_obj, dict) else {}
        failed = result.get("failed_properties")
        failed = [p for p in failed if isinstance(p, dict)] if isinstance(failed, list) else []
        kind = outcome_obj.get("kind")
        if kind == "COMPLETED":
            if outcome_obj.get("verdict") == "SUCCESS":
                outcome = "VERIFIED"
            else:
                has_failed_check = any(p.get("class") != "unsupported_construct" for p in failed)
                outcome = "FAILED" if has_failed_check else "UNSUPPORTED" if failed else "FAILED_NO_CHECK"
        elif kind == "TIMEOUT":
            outcome = "TIMEOUT"
        elif kind == "OUT_OF_MEMORY":
            outcome = "OOM"
        elif kind:
            outcome = "CRASH"
        else:
            outcome = "NOT_RUN"
        r = rss.get(name, {})
        p = phases.get(name, {})
        cutoff = None
        if outcome == "TIMEOUT":
            cutoff = {"kind": TIMEOUT_KIND, "evidence": "Kani/export or result output outcome kind=TIMEOUT"}
        elif r.get("capped") and r.get("guarded"):
            cutoff = {"kind": "CAP_AND_RESERVE", "evidence": "both cap and reserve kills recorded"}
        elif r.get("capped"):
            cutoff = {"kind": "GROUP_RSS_CAP", "evidence": "cbmc-rss end.capped=true"}
        elif r.get("guarded"):
            cutoff = {"kind": "MEMGUARD_RESERVE", "evidence": "memguard.jsonl memguard_kill mapped to harness"}
        elif outcome == "OOM":
            cutoff = {"kind": "OOM_OTHER", "evidence": "Kani reported OOM without cap or reserve kill"}
        observed = result.get("resources")
        verification = observed.get("verification_time_s") if isinstance(observed, dict) else None
        first_failed = next((p for p in failed if p.get("class") != "unsupported_construct"),
                            failed[0] if failed else {})
        comp = [c for c in compile_records if c.get("harness") == name]
        harness_start = harness_starts.get(name)
        compile_value = shared_compile_s + sum(c["compile_s"] for c in comp)
        compile_known = bool(shared_compile_records or comp)
        rows[name] = {
            "outcome": outcome, "result_source": source,
            "failed_id": first_failed.get("id", ""),
            "failed_class": first_failed.get("class", ""),
            "failed_description": first_failed.get("description", ""),
            "failed_location": (f"{first_failed.get('file') or '?'}:{first_failed.get('line') or '?'}"
                                if first_failed else ""),
            "verification_time_s": verification,
            "compile_s": round(compile_value, 6) if compile_known else None,
            "compile_scope": ("shared_std_repeat" if shared_compile_records else
                              "harness" if comp else "unknown"),
            "compile_records": shared_compile_records + comp,
            "compile_window_start_epoch_s": harness_start,
            "symex_s": p.get("symex_s"), "solver_s": p.get("solver_s"),
            "decision_procedure_s": p.get("decision_procedure_s"),
            "phase_source": p.get("source"),
            "cbmc_wall_s": round(r["wall"], 3) if r.get("ends") else None,
            "peak_rss_kib": r.get("peak") or None,
            "rss_source": ("RU_MAXRSS_AND_GROUP_SAMPLE" if r.get("ends") else
                           "BEAT_LOWER_BOUND" if r.get("beats") else "NONE"),
            "cutoff": cutoff,
        }
    # A missing row is not attributed to a timeout, cap or reserve merely from a step result.
    build_duration = None
    if marks["build_start"] is not None and marks["build_end"] is not None:
        build_duration = round(marks["build_end"] - marks["build_start"], 3)
    if marks["build_start"] is not None and marks["build_end"] is None and marks["verify_start"] is None:
        if run_exit and run_exit != "0":
            build_state = "ERROR"
            build_cutoff = {"kind": "COLD_KANI_BUILD_ERROR",
                            "evidence": f"build start present; run-kani exit={run_exit}; verify start absent"}
        elif (not run_exit and step_outcome in ("failure", "cancelled", "timed_out")):
            build_state = "CUTOFF_OBSERVED"
            build_cutoff = {"kind": "COLD_KANI_BUILD_CUTOFF",
                            "evidence": "build start present; no run-kani exit, build completion, or verify start"}
        else:
            build_state, build_cutoff = "INCOMPLETE_UNATTRIBUTED", None
    elif marks["build_end"] is not None:
        build_state, build_cutoff = "COMPLETE", None
    elif marks["verify_start"] is not None:
        build_state, build_cutoff = "PREEXISTING_OR_UNOBSERVED", None
    else:
        build_state, build_cutoff = "UNKNOWN", None
    for row in rows.values():
        if row["outcome"] != "NOT_RUN" or row["cutoff"] is not None:
            continue
        if build_cutoff is not None:
            row["cutoff"] = dict(build_cutoff)
        elif step_outcome in ("failure", "cancelled", "timed_out"):
            row["cutoff"] = {"kind": "STEP_CUTOFF_UNATTRIBUTED",
                              "evidence": f"workflow step outcome={step_outcome}; no per-harness cause established"}
    observed_build = (round(marks["last"] - marks["build_start"], 3)
                      if build_cutoff and marks["last"] is not None else None)
    measurement = {
        "schema": SCHEMA, "invocation": request.get("invocation"),
        "step_outcome": step_outcome, "run_kani_exit": run_exit,
        "phase_marks": marks, "cold_kani_build_s": build_duration,
        "cold_kani_build_state": build_state, "cold_kani_build_cutoff": build_cutoff,
        "cold_kani_build_observed_s": observed_build,
        "shared_std_compile_s": round(shared_compile_s, 6) if shared_compile_records else None,
        "shared_std_compile_scope": "repeated_per_row_when_present",
        "resource_limits": resources,
        "memavailable_min_kib": min_available,
        "memguard_dead": guard_cfg,
        "rows": rows,
        "compile_records": compile_records,
        "unmapped_cbmc": sorted(x for x in set(rss) | set(phases) if x.startswith("UNMAPPED:")),
        "proof_credit": "NONE",
    }
    path = os.path.join(out_dir, "measurement.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(measurement, f, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps({"measurement": path, "rows": len(rows), "phase_rows": len(phases),
                      "rss_rows": len(rss)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

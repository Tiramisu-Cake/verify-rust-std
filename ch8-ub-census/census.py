#!/usr/bin/python3 -I
"""UB-class census of the SmallSort harnesses (Challenge 8, data for verify-rust-std 733).

Subcommands, all offline apart from reading local files:

  prepare   one census job: partition harnesses, Kani selection, argv for scripts/run-kani.sh
  control   one control job: the same for each OFF/ON invocation of the mutant roots
  stamp     prefix each stdin line with the epoch time (for phase durations)
  collect   turn one invocation's Kani --export-json, CBMC shim log and run log into results.csv
  discover  compare a `kani list --format json` file with harnesses.tsv; standard partitions
  aggregate merge downloaded job outputs into one CSV and a Markdown summary

Diagnostic data only, proof_credit=NONE.
"""

import argparse
import csv
import glob
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
STATUS_ORDER = ["VERIFIED", "FAILED", "UNSUPPORTED", "FAILED_NO_CHECK", "TIMEOUT", "OOM", "CRASH",
                "NOT_RUN"]
UB_FEATURES = ("uninit-checks", "valid-value-checks")
CSV_FIELDS = [
    "config", "invocation", "kani", "kani_commit", "flags", "std_commit", "partition",
    "harness", "kind", "outcome", "failed_id", "failed_class", "failed_description",
    "failed_location", "n_failed", "n_failed_unsupported", "unsupported_failed_ids",
    "n_properties", "covers_total", "covers_satisfied", "verification_time_s", "cbmc_wall_s",
    "cbmc_peak_rss_kib", "rss_source", "oom_source", "harness_timeout", "issue_hint",
    "result_source",
]


class CensusError(Exception):
    pass


def require(cond, message):
    if not cond:
        raise CensusError(message)


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, value):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=True)
        handle.write("\n")


def load_configs(root=HERE):
    configs = load_json(os.path.join(root, "configs.json"))
    require(configs.get("schema") == "ch8-ub-census-v1", "unexpected configs.json schema")
    for name, cfg in configs["configs"].items():
        require(cfg["kani"] in configs["kani"], f"config {name}: unknown Kani {cfg['kani']}")
        require(cfg["flags"] and cfg["flags"][0] == "-Z", f"config {name}: flags must be -Z ...")
    return configs


def load_harnesses(root=HERE):
    with open(os.path.join(root, "harnesses.tsv"), encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    names = [row["harness"] for row in rows]
    require(len(names) == len(set(names)), "duplicate harness in harnesses.tsv")
    require(names == sorted(names), "harnesses.tsv must be sorted")
    return rows


def check_harness_list(configs, rows):
    std = configs["std"]
    require(len(rows) == std["harness_count"], f"harnesses.tsv has {len(rows)} rows")
    for row in rows:
        require(row["harness"].startswith(std["harness_prefix"]), f"bad prefix {row['harness']}")
        require(row["kind"] in ("standard-harnesses", "contract-harnesses"), "bad kind")


def partition_rows(rows, partition, parts):
    require(1 <= partition <= parts, f"partition {partition} outside 1..{parts}")
    return [row for index, row in enumerate(rows) if index % parts + 1 == partition]


def read_std_pin(std_dir):
    """Read the Kani commit exactly as scripts/run-kani.sh does (grep '^commit *=')."""
    path = os.path.join(std_dir, "tool_config", "kani-version.toml")
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            match = re.match(r'^commit *= *"(.*)"', line)
            if match:
                return match.group(1)
    raise CensusError("no commit in tool_config/kani-version.toml")


def kani_selection(configs, kani_key, std_dir, out_dir):
    """Return environment overrides that make run-kani.sh build the requested Kani."""
    kani = configs["kani"][kani_key]
    if kani["use_std_toml"]:
        pin = read_std_pin(std_dir)
        require(pin == kani["commit"], f"std pins Kani {pin}, expected {kani['commit']}")
        return {}
    toml = os.path.join(out_dir, "kani-version.toml")
    with open(toml, "w", encoding="utf-8") as handle:
        handle.write(f'[kani]\ncommit = "{kani["commit"]}"\n')
    return {"KANI_TOML_FILE": toml, "KANI_REPO_URL": kani["repo"]}


def kani_args(harnesses, flags, census, export_path):
    """The --kani-args tail. With WORKER_* unset, run-kani.sh runs
    `kani verify-std -Z unstable-options ./library $unstable_args --no-assert-contracts <tail>
    --cbmc-args --object-bits 12`, which equals the token order of its partition mode
    (harnesses, --exact, jobs, terse, extra args) with the census additions at the end."""
    args = []
    for name in harnesses:
        args += ["--harness", name]
    args += ["--exact", f"--jobs={census['jobs']}", "--output-format=terse"]
    args += list(flags)
    args += ["--harness-timeout", census["harness_timeout"]]
    args += ["-Z", "export-json", "--export-json", export_path, "--output-into-files"]
    return args


def write_invocation(out_dir, request, env):
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "kani-args.txt"), "w", encoding="utf-8") as handle:
        for arg in request["kani_args"]:
            require("\n" not in arg, "newline in argument")
            handle.write(arg + "\n")
    with open(os.path.join(out_dir, "env.sh"), "w", encoding="utf-8") as handle:
        for key, value in sorted(env.items()):
            require(re.fullmatch(r"[A-Za-z0-9_./:@+-]+", value) is not None, f"unsafe {key}")
            handle.write(f"export {key}={value}\n")
    request["env"] = env
    write_json(os.path.join(out_dir, "request.json"), request)


def marker_lines(configs, std_dir):
    controls = configs["controls"]
    path = os.path.join(std_dir, configs["std"]["control_file"])
    found = {}
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            for ub_class, marker in controls["read_markers"].items():
                if line.rstrip().endswith(marker):
                    require(ub_class not in found, f"marker {marker} appears twice")
                    found[ub_class] = number
    require(set(found) == set(controls["read_markers"]), f"markers found: {found}")
    return found


def cmd_prepare(args):
    configs = load_configs()
    rows = load_harnesses()
    check_harness_list(configs, rows)
    census = configs["census"]
    cfg = configs["configs"][args.config]
    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)
    selected = partition_rows(rows, args.partition, census["partitions"])
    names = [row["harness"] for row in selected]
    env = kani_selection(configs, cfg["kani"], args.std, out_dir)
    request = {
        "schema": "ch8-ub-census-request-v1", "proof_credit": "NONE", "kind": "census",
        "config": args.config, "invocation": f"{args.config}-p{args.partition}",
        "partition": args.partition, "partitions": census["partitions"],
        "kani_key": cfg["kani"], "kani": configs["kani"][cfg["kani"]], "flags": cfg["flags"],
        "std_commit": configs["std"]["census_commit"], "std_tree": configs["std"]["census_tree"],
        "harnesses": [{"harness": r["harness"], "kind": r["kind"]} for r in selected],
        "harness_timeout": census["harness_timeout"], "rss_cap_kib": census["rss_cap_kib"],
        "kani_args": kani_args(names, cfg["flags"], census, os.path.join(out_dir, "export.json")),
    }
    write_invocation(out_dir, request, env)
    print(f"{args.config} p{args.partition}: {len(names)} harnesses, Kani {cfg['kani']}")
    return 0


def cmd_control(args):
    configs = load_configs()
    census = configs["census"]
    controls = configs["controls"]
    require(args.kani in controls["jobs"], f"no control job for {args.kani}")
    markers = marker_lines(configs, args.std)
    base = os.path.abspath(args.out)
    ids = []
    for spec in controls["jobs"][args.kani]:
        flags = configs["configs"][spec["config"]]["flags"] if "config" in spec else spec["flags"]
        if "config" in spec:
            require(configs["configs"][spec["config"]]["kani"] == args.kani, "Kani mismatch")
        out_dir = os.path.join(base, spec["id"])
        os.makedirs(out_dir, exist_ok=True)
        roots = [dict(controls["roots"][key], key=key) for key in spec["roots"]]
        env = kani_selection(configs, args.kani, args.std, out_dir)
        request = {
            "schema": "ch8-ub-census-request-v1", "proof_credit": "NONE", "kind": "control",
            "config": spec.get("config", "OFF"), "invocation": spec["id"], "partition": 0,
            "kani_key": args.kani, "kani": configs["kani"][args.kani], "flags": flags,
            "std_commit": configs["std"]["control_commit"],
            "std_tree": configs["std"]["control_tree"],
            "harnesses": [{"harness": r["harness"], "kind": "standard-harnesses",
                           "root": r["key"], "class": r["class"], "mutant": r["mutant"]}
                          for r in roots],
            "control_file": configs["std"]["control_file"], "read_lines": markers,
            "harness_timeout": census["harness_timeout"], "rss_cap_kib": census["rss_cap_kib"],
            "kani_args": kani_args([r["harness"] for r in roots], flags, census,
                                   os.path.join(out_dir, "export.json")),
        }
        write_invocation(out_dir, request, env)
        ids.append(spec["id"])
    with open(os.path.join(base, "invocations.txt"), "w", encoding="utf-8") as handle:
        handle.write("".join(i + "\n" for i in ids))
    print(f"control {args.kani}: {' '.join(ids)}; read lines {markers}")
    return 0


def git(repo, *args):
    import subprocess
    return subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True,
                          text=True).stdout.strip()


def cmd_std_identity(args):
    """Record the Std checkout; for a control job also check its exact delta to the census
    commit. Exit 1 on any mismatch."""
    configs = load_configs()
    std = configs["std"]
    head, tree = git(args.std, "rev-parse", "HEAD"), git(args.std, "rev-parse", "HEAD^{tree}")
    record = {"head": head, "tree": tree, "kind": args.kind,
              "dirty": git(args.std, "status", "--porcelain", "--untracked-files=no") != ""}
    if args.kind == "census":
        expect = (std["census_commit"], std["census_tree"])
    else:
        expect = (std["control_commit"], std["control_tree"])
        record["parents"] = git(args.std, "rev-parse", "HEAD^@").split()
        record["delta"] = git(args.std, "diff", "--raw", "--no-abbrev", "--no-renames",
                              std["census_commit"], "HEAD").splitlines()
    problems = []
    if (head, tree) != expect:
        problems.append(f"checkout {head}/{tree} != {expect[0]}/{expect[1]}")
    if record["dirty"]:
        problems.append("tracked files modified")
    if args.kind == "control":
        if record["parents"] != [std["census_commit"]]:
            problems.append(f"control parents {record['parents']}")
        if record["delta"] != std["control_delta"]:
            problems.append("control delta differs from configs.json")
    record["problems"] = problems
    write_json(os.path.join(args.out, "std.json"), record)
    print(json.dumps(record, sort_keys=True))
    return 1 if problems else 0


def file_sha256(path):
    import hashlib
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


WORKFLOW = "../.github/workflows/ch8-ub-census.yml"


def cmd_gate(args):
    """The trigger file must name this branch, the reviewed inputs and say GO."""
    request = load_json(os.path.join(HERE, "RUN-REQUEST.json"))
    problems = []
    if request.get("schema") != "ch8-ub-census-run-request-v1":
        problems.append("schema")
    if request.get("go") is not True:
        problems.append("go is not true")
    if args.ref != "refs/heads/" + request.get("branch", ""):
        problems.append(f"ref {args.ref} is not refs/heads/{request.get('branch')}")
    for name, digest in sorted(request.get("inputs_sha256", {}).items()):
        if file_sha256(os.path.join(HERE, name)) != digest:
            problems.append(f"{name} digest differs")
    expected_inputs = {"configs.json", "harnesses.tsv", "known-issues.json", "census.py",
                       "cbmc_wrap.py", "run-invocation.sh", "pack-outputs.sh", WORKFLOW}
    if set(request.get("inputs_sha256", {})) != expected_inputs:
        problems.append("inputs_sha256 must list exactly " + ", ".join(sorted(expected_inputs)))
    configs = load_configs()
    rows = load_harnesses()
    check_harness_list(configs, rows)
    print(json.dumps({"go": request.get("go"), "attempt": request.get("attempt"),
                      "problems": problems}, sort_keys=True))
    return 1 if problems else 0


def cmd_stamp(_args):
    out = sys.stdout.buffer
    for line in sys.stdin.buffer:
        out.write(b"%.3f " % time.time() + line)
        out.flush()
    return 0


# ---------------------------------------------------------------- collect

def goto_key(path):
    base = os.path.basename(path or "")
    for suffix in (".symtab.out", ".out"):
        if base.endswith(suffix):
            return base[: -len(suffix)]
    return base


def metadata_map(root):
    """Map goto-file stems to harness names using Kani's *.kani-metadata.json files."""
    mapping = {}
    if not root or not os.path.isdir(root):
        return mapping
    for path in glob.glob(os.path.join(root, "**", "*.kani-metadata.json"), recursive=True):
        try:
            meta = load_json(path)
        except (OSError, ValueError):
            continue
        for harness in meta.get("proof_harnesses", []):
            if harness.get("goto_file") and harness.get("pretty_name"):
                mapping[goto_key(harness["goto_file"])] = harness["pretty_name"]
    return mapping


def rss_by_harness(log_path, mapping):
    """Per harness: peak RSS (KiB), CBMC wall (s), source, and whether the census cap fired."""
    result = {}
    if not os.path.exists(log_path):
        return result
    with open(log_path, encoding="utf-8") as handle:
        for line in handle:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if not rec.get("goto"):
                continue
            name = mapping.get(goto_key(rec["goto"]), "UNMAPPED:" + goto_key(rec["goto"]))
            entry = result.setdefault(name, {"peak": 0, "wall": 0.0, "ends": 0, "beats": 0,
                                             "capped": False})
            if rec.get("event") == "end":
                entry["ends"] += 1
                entry["peak"] = max(entry["peak"], int(rec.get("maxrss_kib", 0)))
                entry["wall"] += float(rec.get("wall_s", 0.0))
                entry["capped"] = entry["capped"] or bool(rec.get("capped"))
            elif rec.get("event") == "beat":
                entry["beats"] += 1
                entry["peak"] = max(entry["peak"], int(rec.get("hwm_kib", 0)))
    return result


def load_hints(root=HERE):
    return [dict(h, rx=re.compile(h["pattern"])) for h in
            load_json(os.path.join(root, "known-issues.json"))["hints"]]


def hint_for(props, hints):
    for prop in props:
        text = f"{prop.get('id', '')} {prop.get('description', '')}"
        for hint in hints:
            if hint["class"] and prop.get("class") != hint["class"]:
                continue
            if hint["rx"].search(text):
                return "HINT:" + hint["issue"]
    return "UNCLASSIFIED" if props else ""


def location(prop):
    if not prop:
        return ""
    return f"{prop.get('file') or '?'}:{prop.get('line') or '?'}"


def classify(entry, rss, hints):
    """Census outcome and first failed check of one exported harness."""
    outcome = entry.get("outcome", {})
    kind = outcome.get("kind")
    failed = entry.get("failed_properties") or []
    unsupported = [p for p in failed if p.get("class") == "unsupported_construct"]
    real = [p for p in failed if p.get("class") != "unsupported_construct"]
    row = {"n_failed": len(failed), "n_failed_unsupported": len(unsupported),
           "unsupported_failed_ids": ";".join(p.get("id", "") for p in unsupported),
           "n_properties": entry.get("n_properties", ""),
           "covers_total": (entry.get("covers") or {}).get("total", ""),
           "covers_satisfied": len((entry.get("covers") or {}).get("satisfied") or []),
           "verification_time_s": round(float(entry.get("resources", {})
                                              .get("verification_time_s", 0.0)), 3),
           "oom_source": ""}
    if kind == "COMPLETED":
        if outcome.get("verdict") == "SUCCESS":
            row["outcome"] = "VERIFIED"
        else:
            row["outcome"] = "FAILED" if real else "UNSUPPORTED" if failed else "FAILED_NO_CHECK"
    elif kind == "TIMEOUT":
        row["outcome"] = "TIMEOUT"
    elif kind == "OUT_OF_MEMORY":
        row["outcome"] = "OOM"
        row["oom_source"] = "CENSUS_RSS_CAP" if rss.get("capped") else "CBMC_OR_KERNEL"
    else:
        row["outcome"] = "CRASH"
    first = (real or unsupported or [None])[0]
    row.update({"failed_id": first.get("id", "") if first else "",
                "failed_class": first.get("class", "") if first else "",
                "failed_description": (first.get("description", "") if first else "")[:400],
                "failed_location": location(first),
                "issue_hint": hint_for(real or unsupported, hints) if row["outcome"] in
                ("FAILED", "UNSUPPORTED") else ""})
    if row["outcome"] == "CRASH":
        row["failed_description"] = str(outcome.get("message") or "")[:400]
    if row["outcome"] == "FAILED_NO_CHECK":
        checks = entry.get("checks") or {}
        row["failed_description"] = (
            f"verdict FAILURE without a failed check; failure_kind={entry.get('failure_kind')}; "
            + "; ".join(f"{k}={len(checks.get(k) or [])}"
                        for k in ("undetermined", "error", "unknown", "other")))[:400]
    return row


CHECK_RX = re.compile(
    r'^Check \d+: (?P<id>[^\n]+)\n\t - Status: (?P<status>\w+)\n'
    r'\t - Description: "(?P<desc>[^\n]*)"\n(?:\t - Location: (?P<loc>[^\n]*)\n)?',
    re.MULTILINE)


def parse_regular_output(text):
    """Fallback: a harness's Regular-format file from --output-into-files, in the shape of an
    export.json harness entry (only the fields classify() reads)."""
    vt = re.search(r"Verification Time: ([0-9.eE+-]+)s", text)
    entry = {"resources": {"verification_time_s": float(vt.group(1)) if vt else 0.0}}
    if "CBMC timed out" in text:
        entry["outcome"] = {"kind": "TIMEOUT"}
        return entry
    if "appears to have run out of memory" in text:
        entry["outcome"] = {"kind": "OUT_OF_MEMORY"}
        return entry
    crash = re.search(r"CBMC failed with status -?[0-9]+|CBMC did not finish reporting its "
                      r"results \(exit status -?[0-9]+\)", text)
    if crash:
        entry["outcome"] = {"kind": "CRASHED", "message": crash.group(0)}
        return entry
    verdict = re.search(r"VERIFICATION:- (SUCCESSFUL|FAILED)", text)
    if not verdict:
        entry["outcome"] = {"kind": "CRASHED", "message": "no verdict in output file"}
        return entry
    failed, total, covers, satisfied = [], 0, 0, []
    for match in CHECK_RX.finditer(text):
        prop_id = match.group("id").strip()
        parts = prop_id.rsplit(".", 2)
        prop_class = parts[-2] if len(parts) == 3 else ""
        loc = (match.group("loc") or "").split(" in function ")[0]
        loc_parts = loc.rsplit(":", 2)
        prop = {"id": prop_id, "class": prop_class, "description": match.group("desc"),
                "file": loc_parts[0] if loc else None,
                "line": loc_parts[1] if len(loc_parts) >= 2 else None}
        total += 1
        if prop_class == "cover":
            covers += 1
            if match.group("status") == "SATISFIED":
                satisfied.append(prop_id)
        elif match.group("status") == "FAILURE":
            failed.append(prop)
    entry.update({"outcome": {"kind": "COMPLETED", "verdict": "SUCCESS" if
                              verdict.group(1) == "SUCCESSFUL" else "FAILURE"},
                  "failed_properties": failed, "n_properties": total,
                  "covers": {"total": covers, "satisfied": satisfied}})
    return entry


def phase_times(stamped_log):
    """Epoch marks from the stamped run-kani.sh log; None when absent."""
    marks = {"first": None, "build_start": None, "build_end": None, "verify_start": None,
             "last": None}
    if not os.path.exists(stamped_log):
        return marks
    with open(stamped_log, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            stamp, _, text = line.partition(" ")
            try:
                when = float(stamp)
            except ValueError:
                continue
            marks["first"] = marks["first"] or when
            marks["last"] = when
            if "Building Kani from commit" in text and marks["build_start"] is None:
                marks["build_start"] = when
            elif "Kani build completed successfully" in text:
                marks["build_end"] = when
            elif "Running Kani verify-std command" in text and marks["verify_start"] is None:
                marks["verify_start"] = when
    return marks


def timeout_seconds(text):
    match = re.fullmatch(r"([0-9]+)([smh]?)", text)
    require(match is not None, f"bad timeout {text}")
    return int(match.group(1)) * {"": 1, "s": 1, "m": 60, "h": 3600}[match.group(2)]


def export_config_problems(export, request):
    """The export must name the expected Kani and show the requested flag set, timeout and OB12."""
    problems = []
    commit = request["kani"]["commit"]
    if export.get("kani_commit") != commit:
        problems.append(f"export kani_commit {export.get('kani_commit')} != {commit}")
    features = set(export.get("enabled_unstable_features") or [])
    wanted = {request["flags"][i + 1] for i, flag in enumerate(request["flags"]) if flag == "-Z"}
    for feature in UB_FEATURES:
        if (feature in features) != (feature in wanted):
            problems.append(f"export unstable feature {feature}: "
                            f"{'on' if feature in features else 'off'}, requested "
                            f"{'on' if feature in wanted else 'off'}")
    if "export-json" not in features:
        problems.append("export lacks the export-json feature")
    want_timeout = timeout_seconds(request["harness_timeout"])
    if export.get("harness_timeout_s") != want_timeout:
        problems.append(f"export harness_timeout_s {export.get('harness_timeout_s')} "
                        f"!= {want_timeout}")
    cbmc_args = (export.get("configuration") or {}).get("cbmc_args") or []
    if not any(cbmc_args[i:i + 2] == ["--object-bits", "12"] for i in range(len(cbmc_args))):
        problems.append(f"export cbmc_args {cbmc_args} lack --object-bits 12")
    return problems


def cmd_collect(args):
    out_dir = os.path.abspath(args.out)
    request = load_json(os.path.join(out_dir, "request.json"))
    hints = load_hints()
    problems, warnings = [], []
    export_path = os.path.join(out_dir, "export.json")
    export = None
    if os.path.exists(export_path):
        try:
            export = load_json(export_path)
        except ValueError as err:
            problems.append(f"export.json unreadable: {err}")
    else:
        problems.append("export.json missing")
    exit_path = os.path.join(out_dir, "run-kani.exit")
    run_exit = ""
    if os.path.exists(exit_path):
        with open(exit_path, encoding="utf-8") as handle:
            run_exit = handle.read().strip()

    identity = {}
    kani_json = os.path.join(out_dir, "kani.json")
    if os.path.exists(kani_json):
        identity = load_json(kani_json)
    elif args.kani_dir and os.path.isdir(os.path.join(args.kani_dir, ".git")):
        # The run step was cut before run-invocation.sh wrote kani.json.
        try:
            identity = {"head": git(args.kani_dir, "rev-parse", "HEAD"),
                        "tree": git(args.kani_dir, "rev-parse", "HEAD^{tree}"),
                        "source": "kani_build read by collect"}
        except Exception as err:  # noqa: BLE001 - recorded, not fatal
            identity = {"error": str(err)}
    expected = request["kani"]
    if identity.get("head") != expected["commit"]:
        problems.append(f"kani_build HEAD {identity.get('head')} != {expected['commit']}")
    if identity.get("tree") != expected["tree"]:
        problems.append(f"kani_build tree {identity.get('tree')} != {expected['tree']}")
    run_state = (export or {}).get("run_state")
    if export is not None:
        problems += export_config_problems(export, request)
        if run_state != "COMPLETE":
            # Kani writes an INCOMPLETE export before verification and replaces it at the end,
            # so INCOMPLETE means the run was cut; PARTIAL means some harness did not finish.
            warnings.append(f"export run_state {run_state}: results for harnesses missing from "
                            "it come from output files or are NOT_RUN")
    if export is not None and export.get("kani_commit_dirty"):
        warnings.append("export reports a dirty Kani build")
    if identity.get("dirty_tracked_files"):
        warnings.append(f"kani_build has {identity['dirty_tracked_files']} modified tracked files")
    std_json = os.path.join(out_dir, "std.json")
    std = load_json(std_json) if os.path.exists(std_json) else {}
    if (std.get("head"), std.get("tree")) != (request["std_commit"], request["std_tree"]):
        problems.append(f"std checkout {std.get('head')}/{std.get('tree')} differs")

    mapping = metadata_map(args.metadata_root)
    rss = rss_by_harness(os.path.join(out_dir, "cbmc-rss.jsonl"), mapping)
    exported = {h["name"]: h for h in (export or {}).get("harnesses", [])}
    requested = [h["harness"] for h in request["harnesses"]]
    extra = sorted(set(exported) - set(requested))
    if extra:
        problems.append(f"export has unrequested harnesses: {extra[:5]}")
    if export is not None:
        selection = export.get("harness_selection") or {}
        if selection.get("unmatched_filters"):
            problems.append(f"unmatched filters: {selection['unmatched_filters'][:5]}")
        if selection.get("matched_count") not in (None, len(requested)):
            problems.append(f"matched {selection.get('matched_count')} of {len(requested)}")

    rows = []
    for item in request["harnesses"]:
        name = item["harness"]
        res = rss.get(name, {})
        base = {"config": request["config"], "invocation": request["invocation"],
                "kani": request["kani_key"], "kani_commit": expected["commit"],
                "flags": " ".join(request["flags"]), "std_commit": request["std_commit"],
                "partition": request["partition"], "harness": name, "kind": item["kind"],
                "harness_timeout": request["harness_timeout"],
                "cbmc_wall_s": round(res["wall"], 3) if res.get("ends") else "",
                "cbmc_peak_rss_kib": res.get("peak", "") if res else "",
                "rss_source": ("RU_MAXRSS" if res.get("ends") else
                               "BEAT_LOWER_BOUND" if res.get("beats") else "NONE")}
        output_file = os.path.join(out_dir, "result_output_dir", name)
        if name in exported:
            base.update(classify(exported[name], res, hints))
            base["result_source"] = "EXPORT_JSON"
        elif os.path.exists(output_file):
            with open(output_file, encoding="utf-8", errors="replace") as handle:
                fallback = parse_regular_output(handle.read())
            exported[name] = fallback
            base.update(classify(fallback, res, hints))
            base["result_source"] = "OUTPUT_FILE"
        else:
            base.update({"outcome": "NOT_RUN", "result_source": "NONE", "failed_description":
                         "absent from export.json" if export is not None else
                         "no export.json (compile or job failure)"})
        rows.append(base)

    with open(os.path.join(out_dir, "results.csv"), "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in CSV_FIELDS})

    counts = {status: sum(r["outcome"] == status for r in rows) for status in STATUS_ORDER}
    marks = phase_times(os.path.join(out_dir, "run-kani.stamped.log"))
    summary = {
        "schema": "ch8-ub-census-summary-v1", "proof_credit": "NONE",
        "invocation": request["invocation"], "config": request["config"],
        "kind": request["kind"], "kani": request["kani_key"], "flags": request["flags"],
        "requested": len(requested), "counts": counts, "run_kani_exit": run_exit,
        "identity_ok": not [p for p in problems if "export.json" not in p],
        "result_sources": {src: sum(r.get("result_source") == src for r in rows)
                           for src in ("EXPORT_JSON", "OUTPUT_FILE", "NONE")},
        "export_present": export is not None, "export_run_state": run_state,
        "problems": problems, "warnings": warnings,
        "export_wall_time_s": (export or {}).get("wall_time_s"),
        "tools": (export or {}).get("tools"), "phase_marks": marks,
        "vt_sum_s": round(sum(float(r.get("verification_time_s") or 0) for r in rows), 3),
        "rss_unmapped": sorted(k for k in rss if k.startswith("UNMAPPED:"))[:20],
    }
    if request["kind"] == "control":
        summary["control"] = control_verdicts(request, rows, exported)
    write_json(os.path.join(out_dir, "summary.json"), summary)
    print(json.dumps({"invocation": request["invocation"], "counts": counts,
                      "problems": problems}, sort_keys=True))
    return 0


def control_verdicts(request, rows, exported):
    """OFF: every root VERIFIED. ON: positive VERIFIED and every failed check of the mutant at
    its marked read line, with no unsupported failure. A root stopped only by unsupported checks
    means the flag does not check this route with this Kani."""
    by_name = {r["harness"]: r for r in rows}
    verdicts = {}
    flag_on = bool(request["flags"])
    for item in request["harnesses"]:
        row = by_name[item["harness"]]
        outcome = row["outcome"]
        if not flag_on:
            verdict = "MATCH" if outcome == "VERIFIED" else "MISMATCH"
        elif outcome in ("TIMEOUT", "OOM", "CRASH", "NOT_RUN"):
            verdict = outcome
        elif outcome == "UNSUPPORTED":
            verdict = "FLAG_NOT_WORKING"
        elif not item["mutant"]:
            verdict = "MATCH" if outcome == "VERIFIED" else "MISMATCH"
        else:
            line = str(request["read_lines"][item["class"]])
            failed = (exported.get(item["harness"]) or {}).get("failed_properties") or []
            at_read = [p for p in failed if str(p.get("line")) == line and
                       str(p.get("file") or "").endswith(request["control_file"]
                                                         .split("library/", 1)[-1])]
            if outcome == "FAILED" and failed and len(at_read) == len(failed):
                verdict = "MATCH"
            else:
                verdict = "MISMATCH"
        verdicts[item["root"]] = {"harness": item["harness"], "outcome": outcome,
                                  "verdict": verdict, "n_failed": row.get("n_failed", ""),
                                  "exactly_one_failed_check": row.get("n_failed") == 1,
                                  "failed_id": row.get("failed_id", ""),
                                  "failed_location": row.get("failed_location", "")}
    return verdicts


# ---------------------------------------------------------------- discover

def list_order(kani_list):
    """ALL_HARNESSES as scripts/run-kani.sh builds it from kani-list.json (jq order)."""
    order = []
    for section in ("standard-harnesses", "contract-harnesses"):
        for names in kani_list.get(section, {}).values():
            order += [(name, section) for name in names]
    return order


def cmd_discover(args):
    configs = load_configs()
    rows = load_harnesses()
    check_harness_list(configs, rows)
    kani_list = load_json(args.list)
    order = list_order(kani_list)
    workers = args.workers
    chunk = (len(order) + workers - 1) // workers
    prefix = configs["std"]["harness_prefix"]
    found = {name: (index, section) for index, (name, section) in enumerate(order)
             if name.startswith(prefix)}
    expected = {row["harness"]: row["kind"] for row in rows}
    missing = sorted(set(expected) - set(found))
    unexpected = sorted(set(found) - set(expected))
    kind_mismatch = sorted(n for n in set(found) & set(expected) if found[n][1] != expected[n])
    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "std-partitions.tsv"), "w", encoding="utf-8") as handle:
        handle.write("harness\tkind\tlist_index\tstd_partition\n")
        for name in sorted(found):
            index, section = found[name]
            handle.write(f"{name}\t{section}\t{index}\t{index // chunk + 1}\n")
    status = "PASS" if not (missing or unexpected or kind_mismatch) else "MISMATCH"
    result = {"schema": "ch8-ub-census-discovery-v1", "status": status,
              "file_version": kani_list.get("file-version"), "all_harnesses": len(order),
              "workers": workers, "chunk": chunk, "smallsort": len(found),
              "missing": missing, "unexpected": unexpected, "kind_mismatch": kind_mismatch,
              "per_std_partition": {str(p): sum(1 for i, _ in found.values()
                                                if i // chunk + 1 == p)
                                    for p in range(1, workers + 1)}}
    write_json(os.path.join(out_dir, "discovery.json"), result)
    print(json.dumps({k: result[k] for k in ("status", "all_harnesses", "smallsort",
                                             "per_std_partition")}, sort_keys=True))
    return 0 if status == "PASS" else 1


# ---------------------------------------------------------------- aggregate

def read_csv(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def complete_census_rows(rows, summaries, configs, harness_rows):
    """Mark identity per row and add a NOT_RUN row for every expected (config, harness) pair that
    no downloaded census artifact reports. Control rows (partition 0) pass through unchanged."""
    identity = {s["invocation"]: bool(s.get("identity_ok")) for s in summaries}
    parts = configs["census"]["partitions"]
    out, seen, problems = [], set(), []
    for row in rows:
        row["identity_ok"] = "true" if identity.get(row["invocation"], False) else "false"
        if row["partition"] != "0":
            key = (row["config"], row["harness"])
            if key in seen:
                problems.append(f"duplicate census row {key}")
                continue
            seen.add(key)
        out.append(row)
    for config, cfg in configs["configs"].items():
        for index, item in enumerate(harness_rows):
            if (config, item["harness"]) in seen:
                continue
            partition = index % parts + 1
            out.append({**{k: "" for k in CSV_FIELDS}, "config": config,
                        "invocation": f"{config}-p{partition}", "kani": cfg["kani"],
                        "kani_commit": configs["kani"][cfg["kani"]]["commit"],
                        "flags": " ".join(cfg["flags"]), "partition": str(partition),
                        "harness": item["harness"], "kind": item["kind"], "outcome": "NOT_RUN",
                        "failed_description": "no result in the downloaded artifacts",
                        "result_source": "MISSING_ARTIFACT", "identity_ok": "n/a"})
    return out, problems


def census_counted(rows):
    """Census rows that enter the counts: identity confirmed, or no result at all (NOT_RUN from
    a missing artifact). Rows of an invocation that failed its identity checks and controls are
    left out."""
    return [r for r in rows if r["partition"] != "0" and r.get("identity_ok") in ("true", "n/a")]


def cmd_aggregate(args):
    rows, summaries, orphans = [], [], []
    for path in sorted(glob.glob(os.path.join(args.input, "**", "results.csv"), recursive=True)):
        rows += read_csv(path)
        summary_path = os.path.join(os.path.dirname(path), "summary.json")
        if os.path.exists(summary_path):
            summaries.append(load_json(summary_path))
        else:
            orphans.append(f"{os.path.relpath(path, args.input)} has no summary.json; its rows "
                           "count as failed identity")
    for path in sorted(glob.glob(os.path.join(args.input, "**", "summary.json"), recursive=True)):
        if not os.path.exists(os.path.join(os.path.dirname(path), "results.csv")):
            summary = load_json(path)
            summaries.append(summary)
            orphans.append(f"{summary.get('invocation', os.path.relpath(path, args.input))}: "
                           "summary.json without results.csv")
    configs = load_configs()
    rows, problems = complete_census_rows(rows, summaries, configs, load_harnesses())
    problems = orphans + problems
    std_part = {}
    for path in glob.glob(os.path.join(args.input, "**", "std-partitions.tsv"), recursive=True):
        with open(path, encoding="utf-8", newline="") as handle:
            for rec in csv.DictReader(handle, delimiter="\t"):
                std_part[rec["harness"]] = rec["std_partition"]
    baseline = {}
    if args.baseline_a:
        with open(args.baseline_a, encoding="utf-8", newline="") as handle:
            for rec in csv.DictReader(handle, delimiter="\t"):
                baseline[rec["harness"]] = rec
    os.makedirs(args.out, exist_ok=True)
    fields = CSV_FIELDS + ["identity_ok", "std_partition", "a_outcome", "a_verification_time_s"]
    with open(os.path.join(args.out, "ub-census.csv"), "w", encoding="utf-8",
              newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in sorted(rows, key=lambda r: (r["config"], r["invocation"], r["harness"])):
            row["std_partition"] = std_part.get(row["harness"], "")
            base = baseline.get(row["harness"], {})
            row["a_outcome"] = base.get("outcome", "")
            row["a_verification_time_s"] = base.get("verification_time_s", "")
            writer.writerow({k: row.get(k, "") for k in fields})
    write_json(os.path.join(args.out, "summaries.json"), summaries)
    with open(os.path.join(args.out, "SUMMARY.md"), "w", encoding="utf-8") as handle:
        handle.write(render_summary(rows, summaries, baseline, std_part, problems))
    n_census = sum(r["partition"] != "0" for r in rows)
    print(f"aggregated {n_census} census rows ({len(census_counted(rows))} counted) and "
          f"{len(rows) - n_census} control rows from {len(summaries)} invocations")
    return 0


SUMMARY_COLUMNS = ["VERIFIED", "FAILED", "UNSUPPORTED", "FAILED_NO_CHECK", "TIMEOUT", "OOM_CAP",
                   "OOM_OTHER", "CRASH", "NOT_RUN"]


def summary_bucket(row):
    if row["outcome"] == "OOM":
        return "OOM_CAP" if row.get("oom_source") == "CENSUS_RSS_CAP" else "OOM_OTHER"
    return row["outcome"]


def render_summary(rows, summaries, baseline, std_part, problems=()):
    census = census_counted(rows)
    excluded = [r for r in rows if r["partition"] != "0" and r.get("identity_ok") == "false"]
    configs = sorted({r["config"] for r in rows if r["partition"] != "0"})
    lines = ["# SmallSort UB census", "", "Diagnostic, proof_credit=NONE. Counts use only rows "
             "whose invocation passed the identity checks; controls are listed separately. "
             "OOM_CAP is the census per-process CBMC cap, which the organizer CI does not have. "
             "OOM_OTHER can also come from two CBMC processes together exhausting the runner "
             "at --jobs=2; check memavailable.tsv of that invocation.",
             "", "| Config | Kani | " + " | ".join(SUMMARY_COLUMNS) + " | Excluded | VT sum s |",
             "| --- | --- | " + " | ".join("---:" for _ in SUMMARY_COLUMNS) + " | ---: | ---: |"]
    for config in configs:
        sel = [r for r in census if r["config"] == config]
        kani = next((r["kani"] for r in rows if r["config"] == config), "")
        vt = sum(float(r["verification_time_s"] or 0) for r in sel)
        lines.append(f"| {config} | {kani} | " +
                     " | ".join(str(sum(summary_bucket(r) == c for r in sel))
                                for c in SUMMARY_COLUMNS) +
                     f" | {sum(r['config'] == config for r in excluded)} | {vt:.1f} |")
    lines += ["", "## VT by standard CI partition (Ubuntu, s)", "",
              "| Config | " + " | ".join(f"p{p}" for p in range(1, 5)) + " |",
              "| --- | " + " | ".join("---:" for _ in range(4)) + " |"]
    if baseline:
        vals = []
        for p in range(1, 5):
            vals.append(sum(float(b.get("verification_time_s") or 0)
                            for name, b in baseline.items() if std_part.get(name) == str(p)))
        lines.append("| A (baseline) | " + " | ".join(f"{v:.1f}" for v in vals) + " |")
    for config in configs:
        sel = [r for r in census if r["config"] == config]
        vals = [sum(float(r["verification_time_s"] or 0) for r in sel
                    if r.get("std_partition") == str(p)) for p in range(1, 5)]
        lines.append(f"| {config} | " + " | ".join(f"{v:.1f}" for v in vals) + " |")
    lines += ["", "## Not VERIFIED", "", "| Config | Harness | Outcome | First failed check | "
              "Location | Hint | VT s |", "| --- | --- | --- | --- | --- | --- | ---: |"]
    for r in sorted(census, key=lambda r: (r["config"], r["harness"])):
        if r["outcome"] != "VERIFIED":
            desc = (r["failed_id"] + " " + r["failed_description"]).strip().replace("|", "\\|")
            lines.append(f"| {r['config']} | `{r['harness'].split('::verify::')[-1]}` | "
                         f"{r['outcome']} | {desc[:160]} | {r['failed_location']} | "
                         f"{r['issue_hint']} | {r['verification_time_s']} |")
    lines += ["", "## Above 120 s VT", ""]
    for r in sorted(census, key=lambda r: -float(r["verification_time_s"] or 0)):
        if float(r["verification_time_s"] or 0) > 120:
            lines.append(f"- {r['config']} `{r['harness']}` {r['outcome']} "
                         f"{r['verification_time_s']} s, RSS {r['cbmc_peak_rss_kib']} KiB")
    lines += ["", "## Controls", "", "| Invocation | Identity | Root | Outcome | Verdict | Failed "
              "| Exactly one | Location |", "| --- | --- | --- | --- | --- | ---: | --- | --- |"]
    for summary in sorted(summaries, key=lambda s: s["invocation"]):
        for root, v in sorted((summary.get("control") or {}).items()):
            lines.append(f"| {summary['invocation']} | "
                         f"{'ok' if summary.get('identity_ok') else 'FAILED'} | {root} | "
                         f"{v['outcome']} | {v['verdict']} | {v['n_failed']} | "
                         f"{v.get('exactly_one_failed_check', '')} | {v['failed_location']} |")
    lines += ["", "## Invocation problems", ""]
    for problem in problems:
        lines.append(f"- aggregate: {problem}")
    for summary in sorted(summaries, key=lambda s: s["invocation"]):
        if summary["problems"]:
            lines.append(f"- {summary['invocation']}: " + "; ".join(summary["problems"]))
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--config", required=True)
    p.add_argument("--partition", type=int, required=True)
    p.add_argument("--std", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_prepare)
    p = sub.add_parser("control")
    p.add_argument("--kani", required=True)
    p.add_argument("--std", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_control)
    p = sub.add_parser("std-identity")
    p.add_argument("--std", required=True)
    p.add_argument("--kind", choices=("census", "control"), required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_std_identity)
    p = sub.add_parser("gate")
    p.add_argument("--ref", required=True)
    p.set_defaults(func=cmd_gate)
    p = sub.add_parser("stamp")
    p.set_defaults(func=cmd_stamp)
    p = sub.add_parser("collect")
    p.add_argument("--out", required=True)
    p.add_argument("--metadata-root", default="")
    p.add_argument("--kani-dir", default="")
    p.set_defaults(func=cmd_collect)
    p = sub.add_parser("discover")
    p.add_argument("--list", required=True)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_discover)
    p = sub.add_parser("aggregate")
    p.add_argument("--input", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--baseline-a", default="")
    p.set_defaults(func=cmd_aggregate)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except CensusError as err:
        print(f"census: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

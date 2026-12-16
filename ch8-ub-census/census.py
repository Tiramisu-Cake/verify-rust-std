#!/usr/bin/python3 -I
"""UB-class census of the SmallSort harnesses (Challenge 8, data for verify-rust-std 733).

Subcommands, all offline apart from reading local files:

  prepare   one census job: partition harnesses, Kani selection, argv for scripts/run-kani.sh;
            or one job of the census layout file (--layout-job), or one shard of an explicit
            harness subset (--subset-shard), or the pr752 negative controls compiled under
            their cfg (--pr-controls), or the crash diagnosis of one census row
            (--crash-diag: the row and an anchor, Kani's regular output format)
  kani-env  Kani selection (env.sh, kani-version.toml) of the discovery for scripts/run-kani.sh
  control   one control job: the same for each OFF/ON invocation of the mutant roots
  stamp     prefix each stdin line with the epoch time (for phase durations)
  memguard  sample MemAvailable during a run; below the floor, kill the largest live CBMC
  collect   turn one invocation's Kani --export-json, CBMC shim log and run log into results.csv
  discover  compare a `kani list --format json` file with harnesses.tsv; standard partitions
  aggregate merge job outputs of this run and of reused earlier runs into one CSV and summary
  carry     complete an aggregate of the N8 head with the rows of the previous census for
            harnesses it did not rerun, each marked with its Std commit; compare the anchors
  replay-argv  after a crash-diagnosis invocation (prepare --crash-diag): the CBMC argv the
            shim recorded for its target, to rerun that CBMC on the same goto binary

Diagnostic data only, proof_credit=NONE.
"""

import argparse
import csv
import glob
import json
import os
import re
import signal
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
    "result_source", "shard", "jobs", "rss_cap_kib", "role",
]
WORKFLOW_PATH = ".github/workflows/ch8-ub-census.yml"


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
        # Empty flags: the organizer flags only (a reference config such as A4).
        require(not cfg["flags"] or cfg["flags"][0] == "-Z",
                f"config {name}: flags must be empty or -Z ...")
    census = configs["census"]
    require(census["jobs"] * census["rss_cap_kib"] <= cap_budget(census, census["jobs"]),
            "jobs x rss_cap_kib exceeds the runner cap budget for that --jobs")
    require(census["shards"] >= 1, "shards must be at least 1")
    return configs


def cap_budget(census, jobs):
    """Ceiling on jobs x rss_cap_kib for one invocation: runner_cap_budget_single_kib for one CBMC
    at a time, runner_cap_budget_kib (smaller) when several run side by side and kani-driver and
    goto-instrument also need room."""
    return census["runner_cap_budget_single_kib"] if jobs == 1 else census["runner_cap_budget_kib"]


def resources(census):
    """What one census or control invocation runs with; recorded in request.json. KANI_JOBS is
    not among them: run-kani.sh reads it only in its WORKER_* mode, which the census does not
    use, so the explicit --jobs in kani-args.txt is what limits parallel CBMC processes."""
    return {"jobs": census["jobs"], "rss_cap_kib": census["rss_cap_kib"],
            "memguard_min_available_kib": census["memguard_min_available_kib"]}


def invocation_id(config, partition, shard, shards):
    return f"{config}-p{partition}" if shards == 1 else f"{config}-p{partition}s{shard}"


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


def shard_rows(rows, shard, shards):
    require(1 <= shard <= shards, f"shard {shard} outside 1..{shards}")
    return [row for index, row in enumerate(rows) if index % shards + 1 == shard]


LAYOUT_FIELDS = ["config", "job", "harness", "basis", "basis_outcome", "basis_vt_s",
                 "predicted_s"]


def layout_path(configs, root=HERE):
    spec = configs["census"].get("layout")
    return os.path.join(root, spec["file"]) if spec else None


def layout_jobs(configs, rows, root=HERE):
    """The census layout (configs.json census.layout.file, a TSV written by make_layout.py):
    the explicit harness list of every census job, in the order the matrix starts them. Each
    config must list every harness of harnesses.tsv exactly once. Returns [{config, id, shard,
    shards, harnesses}] in file order, or None when configs.json names no layout (then the
    census runs partitions x shards)."""
    path = layout_path(configs, root)
    if path is None:
        return None
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        recs = list(reader)
        require(reader.fieldnames == LAYOUT_FIELDS, f"layout header {reader.fieldnames}")
    jobs, by_id = [], {}
    for rec in recs:
        config, job = rec["config"], rec["job"]
        require(config in configs["configs"], f"layout: unknown config {config}")
        require(re.fullmatch(re.escape(config) + r"-[a-z][0-9]{1,3}", job or "") is not None,
                f"layout: bad job id {job!r}")
        if job not in by_id:
            by_id[job] = {"config": config, "id": job, "harnesses": []}
            jobs.append(by_id[job])
        by_id[job]["harnesses"].append(rec["harness"])
    names = sorted(r["harness"] for r in rows)
    for config in configs["configs"]:
        listed = [h for j in jobs if j["config"] == config for h in j["harnesses"]]
        require(sorted(listed) == names,
                f"layout: {config} must list every harness of harnesses.tsv exactly once")
    for config in configs["configs"]:
        mine = [j for j in jobs if j["config"] == config]
        for shard, job in enumerate(mine, start=1):
            job.update(shard=shard, shards=len(mine))
    return jobs


def layout_meta(configs, root=HERE):
    path = layout_path(configs, root)
    return {"file": configs["census"]["layout"]["file"], "sha256": file_sha256(path)}


def census_plan(configs, rows, config_names):
    """Every census job with its harness names: the jobs of the layout file (mode layout) when
    configs.json names one, otherwise every (config, partition, shard)."""
    census = configs["census"]
    layout = layout_jobs(configs, rows)
    if layout is not None:
        return [dict(job, partition=0, mode="layout") for job in layout
                if job["config"] in config_names]
    plan = []
    for config in config_names:
        for partition in range(1, census["partitions"] + 1):
            part = partition_rows(rows, partition, census["partitions"])
            for shard in range(1, census["shards"] + 1):
                plan.append({"config": config, "partition": partition, "shard": shard,
                             "id": invocation_id(config, partition, shard, census["shards"]),
                             "harnesses": [r["harness"] for r in
                                           shard_rows(part, shard, census["shards"])]})
    return plan


RETRY_OUTCOMES = ("OOM_CAP", "OOM_GUARD", "OOM_OTHER", "TIMEOUT")


def retry_plan(retry):
    """Census retry jobs of a run request (`run.census_retry`): each config's explicit harness
    list, round-robin over ceil(len / shard_size) shards, ids <config>-r<k>."""
    plan = []
    for config, names in retry["harnesses"].items():
        shards = max(1, -(-len(names) // int(retry["shard_size"])))
        for shard in range(1, shards + 1):
            plan.append({"config": config, "partition": 0, "shard": shard, "shards": shards,
                         "id": f"{config}-r{shard}", "mode": "retry",
                         "harnesses": [n for i, n in enumerate(names) if i % shards + 1 == shard]})
    return plan


def subset_names(subset, rows):
    """The harnesses of `run.census_subset` (affected and anchors) in harnesses.tsv order."""
    wanted = set(subset.get("affected") or []) | set(subset.get("anchors") or [])
    return [r["harness"] for r in rows if r["harness"] in wanted]


def subset_roles(subset):
    roles = {name: "affected" for name in subset.get("affected") or []}
    roles.update({name: "anchor" for name in subset.get("anchors") or []})
    return roles


def subset_plan(subset, rows):
    """Subset jobs: for each config of `run.census_subset`, the subset list round-robin over
    ceil(len / shard_size) shards, ids <config>-s<k>. The same list for every config."""
    names = subset_names(subset, rows)
    shards = max(1, -(-len(names) // int(subset["shard_size"])))
    plan = []
    for config in subset["configs"]:
        for shard in range(1, shards + 1):
            plan.append({"config": config, "partition": 0, "shard": shard, "shards": shards,
                         "id": f"{config}-s{shard}", "mode": "subset",
                         "harnesses": [n for i, n in enumerate(names) if i % shards + 1 == shard]})
    return plan


def load_previous(configs, root=HERE):
    """The harness list of the previous census head, checked against its recorded SHA-256."""
    prev = configs["std"]["previous"]
    path = os.path.join(root, prev["harnesses_file"])
    require(file_sha256(path) == prev["harnesses_sha256"],
            f"{prev['harnesses_file']} differs from its recorded SHA-256")
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    require(len(rows) == prev["harness_count"], f"{prev['harnesses_file']} has {len(rows)} rows")
    return rows


def census_positions(rows, parts):
    """harness -> (standard census partition, position in it)."""
    positions = {}
    for partition in range(1, parts + 1):
        for position, item in enumerate(partition_rows(rows, partition, parts)):
            positions[item["harness"]] = (partition, position)
    return positions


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


def kani_args(harnesses, flags, census, export_path, jobs=None, output_format="terse"):
    """The --kani-args tail. With WORKER_* unset, run-kani.sh runs
    `kani verify-std -Z unstable-options ./library $unstable_args --no-assert-contracts <tail>
    --cbmc-args --object-bits 12`, which equals the token order of its partition mode
    (harnesses, --exact, jobs, terse, extra args) with the census additions at the end. Only
    the crash diagnosis asks for the regular format, in which kani-driver prints every CBMC
    message (terse prints none of them)."""
    require(output_format in ("terse", "regular"), f"output format {output_format}")
    args = []
    for name in harnesses:
        args += ["--harness", name]
    jobs = census["jobs"] if jobs is None else jobs
    args += ["--exact", f"--jobs={int(jobs)}", f"--output-format={output_format}"]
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
            # Keys are marker names: a UB class (the default marker of its roots) or the
            # "marker" a root names.
            for key, marker in controls["read_markers"].items():
                if line.rstrip().endswith(marker):
                    require(key not in found, f"marker {marker} appears twice")
                    found[key] = number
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
    require(sum(x is not None and x is not False for x in
                (args.retry_shard, args.subset_shard, args.pr_controls or None,
                 args.layout_job, args.crash_diag or None)) <= 1,
            "--retry-shard, --subset-shard, --pr-controls, --layout-job and --crash-diag "
            "exclude each other")
    if args.crash_diag:
        return prepare_crash_diag(args, configs, rows, cfg, out_dir)
    if args.layout_job is not None:
        return prepare_layout(args, configs, rows, cfg, out_dir)
    if args.retry_shard is not None:
        return prepare_retry(args, configs, rows, cfg, out_dir)
    if args.subset_shard is not None:
        return prepare_subset(args, configs, rows, cfg, out_dir)
    if args.pr_controls:
        return prepare_pr_controls(args, configs, cfg, out_dir)
    require(layout_path(configs) is None,
            "configs.json names a census layout: prepare its census jobs with --layout-job")
    selected = shard_rows(partition_rows(rows, args.partition, census["partitions"]),
                          args.shard, census["shards"])
    names = [row["harness"] for row in selected]
    env = kani_selection(configs, cfg["kani"], args.std, out_dir)
    invocation = invocation_id(args.config, args.partition, args.shard, census["shards"])
    request = {
        "schema": "ch8-ub-census-request-v2", "proof_credit": "NONE", "kind": "census",
        "config": args.config, "invocation": invocation,
        "partition": args.partition, "partitions": census["partitions"],
        "shard": args.shard, "shards": census["shards"],
        "kani_key": cfg["kani"], "kani": configs["kani"][cfg["kani"]], "flags": cfg["flags"],
        "std_commit": configs["std"]["census_commit"], "std_tree": configs["std"]["census_tree"],
        "harnesses": [{"harness": r["harness"], "kind": r["kind"]} for r in selected],
        "harness_timeout": census["harness_timeout"], **resources(census),
        "kani_args": kani_args(names, cfg["flags"], census, os.path.join(out_dir, "export.json")),
    }
    write_invocation(out_dir, request, env)
    print(f"{invocation}: {len(names)} harnesses, Kani {cfg['kani']}, jobs {census['jobs']}, "
          f"RSS cap {census['rss_cap_kib']} KiB")
    return 0


def prepare_layout(args, configs, rows, cfg, out_dir):
    """One job of the census layout: its explicit harness list, with the census resources. Each
    harness keeps its standard census partition in the CSV."""
    jobs = [j for j in layout_jobs(configs, rows) or [] if j["id"] == args.layout_job]
    require(len(jobs) == 1, f"no layout job {args.layout_job}")
    job, census = jobs[0], configs["census"]
    require(job["config"] == args.config, f"layout job {job['id']} is a {job['config']} job")
    by_name = {r["harness"]: r for r in rows}
    positions = census_positions(rows, census["partitions"])
    harnesses = [{"harness": n, "kind": by_name[n]["kind"], "partition": positions[n][0]}
                 for n in job["harnesses"]]
    env = kani_selection(configs, cfg["kani"], args.std, out_dir)
    request = {
        "schema": "ch8-ub-census-request-v2", "proof_credit": "NONE", "kind": "census",
        "config": args.config, "invocation": job["id"],
        "partition": None, "partitions": census["partitions"],
        "shard": job["shard"], "shards": job["shards"], "layout": layout_meta(configs),
        "kani_key": cfg["kani"], "kani": configs["kani"][cfg["kani"]], "flags": cfg["flags"],
        "std_commit": configs["std"]["census_commit"], "std_tree": configs["std"]["census_tree"],
        "harnesses": harnesses, "harness_timeout": census["harness_timeout"],
        **resources(census),
        "kani_args": kani_args(job["harnesses"], cfg["flags"], census,
                               os.path.join(out_dir, "export.json")),
    }
    write_invocation(out_dir, request, env)
    print(f"{job['id']}: layout job {job['shard']}/{job['shards']} of {args.config}, "
          f"{len(harnesses)} harnesses, Kani {cfg['kani']}, jobs {census['jobs']}, "
          f"RSS cap {census['rss_cap_kib']} KiB, timeout {census['harness_timeout']}")
    return 0


def prepare_retry(args, configs, rows, cfg, out_dir):
    """One retry job: shard k of the config's explicit harness list in the run request, with the
    retry's own --jobs, RSS cap and memguard floor. Each harness keeps its standard census
    partition in the CSV."""
    require(args.request, "--retry-shard needs --request")
    request_file = load_json(args.request)
    retry = (request_file.get("run") or {}).get("census_retry")
    require(isinstance(retry, dict), "the run request has no run.census_retry")
    problems = check_retry(retry, request_file, configs, {r["harness"] for r in rows})
    require(not problems, "census_retry: " + "; ".join(problems))
    jobs = [j for j in retry_plan(retry)
            if j["config"] == args.config and j["shard"] == args.retry_shard]
    require(len(jobs) == 1, f"no retry shard {args.retry_shard} for {args.config}")
    job, census, res = jobs[0], configs["census"], retry["resources"]
    by_name = {r["harness"]: r for r in rows}
    positions = census_positions(rows, census["partitions"])
    harnesses = [{"harness": n, "kind": by_name[n]["kind"], "partition": positions[n][0]}
                 for n in job["harnesses"]]
    env = kani_selection(configs, cfg["kani"], args.std, out_dir)
    request = {
        "schema": "ch8-ub-census-request-v2", "proof_credit": "NONE", "kind": "census",
        "config": args.config, "invocation": job["id"],
        "partition": None, "partitions": census["partitions"],
        "shard": job["shard"], "shards": job["shards"],
        "retry": {"base_run_id": retry["base_run_id"], "outcomes": retry["outcomes"],
                  "shard_size": retry["shard_size"]},
        "kani_key": cfg["kani"], "kani": configs["kani"][cfg["kani"]], "flags": cfg["flags"],
        "std_commit": configs["std"]["census_commit"], "std_tree": configs["std"]["census_tree"],
        "harnesses": harnesses, "harness_timeout": census["harness_timeout"],
        "jobs": res["jobs"], "rss_cap_kib": res["rss_cap_kib"],
        "memguard_min_available_kib": res["memguard_min_available_kib"],
        "kani_args": kani_args(job["harnesses"], cfg["flags"], census,
                               os.path.join(out_dir, "export.json"), jobs=res["jobs"]),
    }
    write_invocation(out_dir, request, env)
    print(f"{job['id']}: retry of {len(harnesses)} harnesses from run {retry['base_run_id']}, "
          f"Kani {cfg['kani']}, jobs {res['jobs']}, RSS cap {res['rss_cap_kib']} KiB")
    return 0


def request_part(args, key):
    require(args.request, f"this mode needs --request with run.{key}")
    request_file = load_json(args.request)
    part = (request_file.get("run") or {}).get(key)
    require(isinstance(part, dict), f"the run request has no run.{key}")
    return request_file, part


def prepare_subset(args, configs, rows, cfg, out_dir):
    """One subset job: shard k of the subset list of run.census_subset for one config, with the
    census resources. Each harness keeps its standard census partition and its role (affected,
    anchor) in the CSV."""
    request_file, subset = request_part(args, "census_subset")
    problems = check_subset(subset, request_file, configs, rows)
    require(not problems, "census_subset: " + "; ".join(problems))
    jobs = [j for j in subset_plan(subset, rows)
            if j["config"] == args.config and j["shard"] == args.subset_shard]
    require(len(jobs) == 1, f"no subset shard {args.subset_shard} for {args.config}")
    job, census = jobs[0], configs["census"]
    by_name = {r["harness"]: r for r in rows}
    positions = census_positions(rows, census["partitions"])
    roles = subset_roles(subset)
    harnesses = [{"harness": n, "kind": by_name[n]["kind"], "partition": positions[n][0],
                  "role": roles[n]} for n in job["harnesses"]]
    env = kani_selection(configs, cfg["kani"], args.std, out_dir)
    request = {
        "schema": "ch8-ub-census-request-v2", "proof_credit": "NONE", "kind": "census",
        "config": args.config, "invocation": job["id"],
        "partition": None, "partitions": census["partitions"],
        "shard": job["shard"], "shards": job["shards"],
        "subset": {"shard_size": subset["shard_size"], "size": len(subset_names(subset, rows))},
        "kani_key": cfg["kani"], "kani": configs["kani"][cfg["kani"]], "flags": cfg["flags"],
        "std_commit": configs["std"]["census_commit"], "std_tree": configs["std"]["census_tree"],
        "harnesses": harnesses, "harness_timeout": census["harness_timeout"],
        **resources(census),
        "kani_args": kani_args(job["harnesses"], cfg["flags"], census,
                               os.path.join(out_dir, "export.json")),
    }
    write_invocation(out_dir, request, env)
    print(f"{job['id']}: {len(harnesses)} subset harnesses, Kani {cfg['kani']}, "
          f"jobs {census['jobs']}, RSS cap {census['rss_cap_kib']} KiB")
    return 0


def prepare_crash_diag(args, configs, rows, cfg, out_dir):
    """The crash diagnosis of run.crash_diag: one invocation <config>-d1 with the target row
    and its anchor (a row of the same family that the base run verified), the census
    resources and flags, and Kani's regular output format, so the job log and the stamped log
    keep every CBMC message. Each harness keeps its standard census partition; the CSV role is
    target or anchor."""
    request_file, diag = request_part(args, "crash_diag")
    problems = check_crash_diag(diag, request_file, configs, {r["harness"] for r in rows})
    require(not problems, "; ".join(problems))
    require(diag["config"] == args.config, f"crash_diag is for {diag['config']}, "
            f"not {args.config}")
    census = configs["census"]
    by_name = {r["harness"]: r for r in rows}
    positions = census_positions(rows, census["partitions"])
    names = [diag["target"], diag["anchor"]]
    harnesses = [{"harness": n, "kind": by_name[n]["kind"], "partition": positions[n][0],
                  "role": role} for n, role in zip(names, ("target", "anchor"))]
    env = kani_selection(configs, cfg["kani"], args.std, out_dir)
    invocation = crash_diag_id(diag)
    request = {
        "schema": "ch8-ub-census-request-v2", "proof_credit": "NONE", "kind": "census",
        "config": args.config, "invocation": invocation,
        "partition": None, "partitions": census["partitions"], "shard": 1, "shards": 1,
        "crash_diag": {k: diag[k] for k in CRASH_DIAG_KEYS},
        "kani_key": cfg["kani"], "kani": configs["kani"][cfg["kani"]], "flags": cfg["flags"],
        "std_commit": configs["std"]["census_commit"], "std_tree": configs["std"]["census_tree"],
        "harnesses": harnesses, "harness_timeout": census["harness_timeout"],
        **resources(census),
        "kani_args": kani_args(names, cfg["flags"], census, os.path.join(out_dir, "export.json"),
                               output_format=diag["output_format"]),
    }
    write_invocation(out_dir, request, env)
    print(f"{invocation}: crash diagnosis of {diag['target']} (base run {diag['base_run_id']} "
          f"{diag['base_invocation']}) with anchor {diag['anchor']}, Kani {cfg['kani']}, "
          f"--output-format={diag['output_format']}, jobs {census['jobs']}, "
          f"RSS cap {census['rss_cap_kib']} KiB")
    return 0


def prepare_pr_controls(args, configs, cfg, out_dir):
    """The pr752 negative controls of configs.json `pr_controls` for one config: the exact
    census commit compiled with their cfg (RUSTFLAGS, set by run-invocation.sh only after an
    earlier invocation of the job built this Kani), the config's Kani and flags, census
    resources. Rows have partition 0 and never enter the census counts."""
    request_file, prc = request_part(args, "pr_controls")
    require(args.config in (prc.get("configs") or []), f"{args.config} has no pr_controls")
    spec, census = configs["pr_controls"], configs["census"]
    env = kani_selection(configs, cfg["kani"], args.std, out_dir)
    names = [h["harness"] for h in spec["harnesses"]]
    request = {
        "schema": "ch8-ub-census-request-v2", "proof_credit": "NONE", "kind": "prcontrol",
        "config": args.config, "invocation": f"{args.config}-prc", "partition": 0,
        "kani_key": cfg["kani"], "kani": configs["kani"][cfg["kani"]], "flags": cfg["flags"],
        "std_commit": configs["std"]["census_commit"], "std_tree": configs["std"]["census_tree"],
        "rustflags": spec["rustflags"],
        "harnesses": [{"harness": h["harness"], "kind": h["kind"], "role": "pr-control",
                       "expected": h["expected"]} for h in spec["harnesses"]],
        "harness_timeout": census["harness_timeout"], **resources(census),
        "kani_args": kani_args(names, cfg["flags"], census, os.path.join(out_dir, "export.json")),
    }
    write_invocation(out_dir, request, env)
    print(f"{args.config}-prc: {len(names)} pr752 controls with RUSTFLAGS='{spec['rustflags']}', "
          f"Kani {cfg['kani']}")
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
            "schema": "ch8-ub-census-request-v2", "proof_credit": "NONE", "kind": "control",
            "config": spec.get("config", "OFF"), "invocation": spec["id"], "partition": 0,
            "kani_key": args.kani, "kani": configs["kani"][args.kani], "flags": flags,
            "std_commit": configs["std"]["control_commit"],
            "std_tree": configs["std"]["control_tree"],
            "harnesses": [{"harness": r["harness"], "kind": "standard-harnesses",
                           "root": r["key"], "class": r["class"], "mutant": r["mutant"],
                           "marker": r.get("marker", r["class"])}
                          for r in roots],
            "control_file": configs["std"]["control_file"], "read_lines": markers,
            "expected_checks": controls["expected_checks"],
            "harness_timeout": census["harness_timeout"], **resources(census),
            "kani_args": kani_args([r["harness"] for r in roots], flags, census,
                                   os.path.join(out_dir, "export.json")),
        }
        write_invocation(out_dir, request, env)
        ids.append(spec["id"])
    with open(os.path.join(base, "invocations.txt"), "w", encoding="utf-8") as handle:
        handle.write("".join(i + "\n" for i in ids))
    print(f"control {args.kani}: {' '.join(ids)}; read lines {markers}")
    return 0


def cmd_kani_env(args):
    """The Kani of the discovery job (configs.json discovery.kani; the Std pin without it):
    env.sh and kani-version.toml for scripts/run-kani.sh, and kani-selection.json."""
    configs = load_configs()
    key = (configs.get("discovery") or {}).get("kani")
    out_dir = os.path.abspath(args.out)
    os.makedirs(out_dir, exist_ok=True)
    if key is None:
        env, kani = {}, {"commit": read_std_pin(args.std), "source": "Std pin"}
    else:
        require(key in configs["kani"], f"discovery: unknown Kani {key}")
        env, kani = kani_selection(configs, key, args.std, out_dir), configs["kani"][key]
    with open(os.path.join(out_dir, "env.sh"), "w", encoding="utf-8") as handle:
        for name, value in sorted(env.items()):
            require(re.fullmatch(r"[A-Za-z0-9_./:@+-]+", value) is not None, f"unsafe {name}")
            handle.write(f"export {name}={value}\n")
    write_json(os.path.join(out_dir, "kani-selection.json"),
               {"kani_key": key, "kani": kani, "env": env})
    print(f"discovery Kani {key or 'pin'}: {kani['commit']}")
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
PREVIOUS_LIST = "previous/harnesses-791b83df97.tsv"


REQUEST_SCHEMA = "ch8-ub-census-run-request-v2"


def check_retry(retry, request, configs, names):
    """`run.census_retry`: rerun an explicit list of (config, harness) rows of one reused run,
    each of which the aggregate then replaces, with resources of its own."""
    problems = []
    for key in ("base_run_id", "outcomes", "resources", "shard_size", "harnesses"):
        if key not in retry:
            problems.append(f"census_retry: {key} missing")
    if problems:
        return problems
    base = [e for e in request.get("reuse") or [] if e.get("run_id") == retry["base_run_id"]]
    if len(base) != 1:
        problems.append(f"census_retry: base_run_id {retry['base_run_id']!r} is not a reused run")
    outcomes = retry["outcomes"]
    if not isinstance(outcomes, list) or not outcomes or \
            any(o not in RETRY_OUTCOMES for o in outcomes):
        problems.append(f"census_retry: outcomes must be a non-empty subset of {RETRY_OUTCOMES}")
    res = retry["resources"] if isinstance(retry["resources"], dict) else {}
    ints = {k: res.get(k) for k in ("jobs", "rss_cap_kib", "memguard_min_available_kib")}
    if any(not isinstance(v, int) or isinstance(v, bool) or v < 0 for v in ints.values()) or \
            ints["jobs"] < 1 or ints["rss_cap_kib"] < 1:
        problems.append("census_retry: resources need integer jobs >= 1, rss_cap_kib >= 1 and "
                        "memguard_min_available_kib >= 0")
    elif ints["jobs"] * ints["rss_cap_kib"] > cap_budget(configs["census"], ints["jobs"]):
        problems.append(f"census_retry: jobs x rss_cap_kib exceeds the runner cap budget for "
                        f"--jobs={ints['jobs']} ({cap_budget(configs['census'], ints['jobs'])} "
                        "KiB)")
    size = retry["shard_size"]
    if not isinstance(size, int) or isinstance(size, bool) or size < 1:
        problems.append("census_retry: shard_size must be an integer >= 1")
    lists = retry["harnesses"]
    if not isinstance(lists, dict) or not lists:
        return problems + ["census_retry: harnesses must map configs to harness lists"]
    for config, items in lists.items():
        if config not in configs["configs"]:
            problems.append(f"census_retry: unknown config {config}")
            continue
        if base and config not in base[0].get("census_configs", []):
            problems.append(f"census_retry: {config} is not a census config of the base run")
        if not isinstance(items, list) or not items:
            problems.append(f"census_retry: {config} needs a non-empty harness list")
            continue
        if len(set(items)) != len(items):
            problems.append(f"census_retry: {config} lists a harness twice")
        unknown = [h for h in items if h not in names]
        if unknown:
            problems.append(f"census_retry: {config} harnesses outside harnesses.tsv: "
                            f"{unknown[:3]}")
    return problems


SUBSET_KEYS = ("configs", "affected", "anchors", "shard_size")


def check_subset(subset, request, configs, rows):
    """`run.census_subset`: the configs that run only an explicit list (harnesses whose checked
    code changed, plus anchors whose code did not). Every harness new on this head must be in
    the affected list (no earlier row exists for it), and every anchor must have one on the
    previous head."""
    problems = [f"census_subset: {key} missing" for key in SUBSET_KEYS if key not in subset]
    if problems:
        return problems
    names = {r["harness"] for r in rows}
    for key in ("configs", "affected", "anchors"):
        items = subset[key]
        if not isinstance(items, list) or not items:
            problems.append(f"census_subset: {key} must be a non-empty list")
        elif len(set(items)) != len(items):
            problems.append(f"census_subset: {key} lists an entry twice")
    if problems:
        return problems
    unknown = [c for c in subset["configs"] if c not in configs["configs"]]
    if unknown:
        problems.append(f"census_subset: unknown configs {unknown}")
    both = sorted(set(subset["affected"]) & set(subset["anchors"]))
    if both:
        problems.append(f"census_subset: affected and anchor at once: {both[:3]}")
    outside = [h for h in subset["affected"] + subset["anchors"] if h not in names]
    if outside:
        problems.append(f"census_subset: harnesses outside harnesses.tsv: {outside[:3]}")
    size = subset["shard_size"]
    if not isinstance(size, int) or isinstance(size, bool) or size < 1:
        problems.append("census_subset: shard_size must be an integer >= 1")
    if "previous" in configs["std"]:
        previous = {r["harness"] for r in load_previous(configs, HERE)}
        new = sorted(names - previous)
        unlisted = [h for h in new if h not in subset["affected"]]
        if unlisted:
            problems.append(f"census_subset: harnesses new on this head must be affected: "
                            f"{unlisted[:3]}")
        fresh_anchor = [h for h in subset["anchors"] if h not in previous]
        if fresh_anchor:
            problems.append(f"census_subset: anchors without a previous row: {fresh_anchor[:3]}")
    return problems


def check_pr_controls(prc, run, configs):
    """`run.pr_controls`: configs whose last census or subset job also runs the pr752 negative
    controls of configs.json under their cfg."""
    if "pr_controls" not in configs:
        return ["pr_controls: configs.json has no pr_controls"]
    items = prc.get("configs")
    if not isinstance(items, list) or not items or len(set(items)) != len(items):
        return ["pr_controls: configs must be a non-empty list without repeats"]
    ran = set(run.get("census_configs") or []) | set((run.get("census_subset") or {})
                                                     .get("configs") or [])
    stray = [c for c in items if c not in ran]
    if stray:
        return [f"pr_controls: {stray} run no census or subset job in this run"]
    return []


CRASH_DIAG_KEYS = ("config", "base_run_id", "base_invocation", "base_outcome", "target",
                   "anchor", "output_format", "replay")


def crash_diag_id(diag):
    return f"{diag['config']}-d1"


def check_crash_diag(diag, request, configs, names):
    """`run.crash_diag`: rerun one census row of a reused run that ended without results (CBMC
    exit status other than a cap or timeout), together with one anchor row, so that Kani's
    regular output keeps CBMC's messages; optionally replay the target's CBMC on its goto
    binary. A diagnosis run runs nothing else: no census, control, discovery, subset, retry or
    pr752 job, and no aggregate; every census config, control and the discovery stay with the
    reused runs."""
    if not isinstance(diag, dict):
        return ["crash_diag must be an object"]
    problems = [f"crash_diag: {key} missing" for key in CRASH_DIAG_KEYS if key not in diag]
    extra = sorted(set(diag) - set(CRASH_DIAG_KEYS))
    if extra:
        problems.append(f"crash_diag: unknown keys {extra}")
    if problems:
        return problems
    if diag["config"] not in configs["configs"]:
        problems.append(f"crash_diag: unknown config {diag['config']}")
    base = [e for e in request.get("reuse") or [] if e.get("run_id") == diag["base_run_id"]]
    if len(base) != 1:
        problems.append(f"crash_diag: base_run_id {diag['base_run_id']!r} is not a reused run")
    elif diag["config"] not in base[0].get("census_configs", []):
        problems.append(f"crash_diag: {diag['config']} is not a census config of the base run")
    if not re.fullmatch(re.escape(str(diag["config"])) + r"-[a-z][0-9]+",
                        str(diag["base_invocation"])):
        problems.append(f"crash_diag: base_invocation {diag['base_invocation']!r} is not a "
                        f"{diag['config']} job id")
    if diag["base_outcome"] != "CRASH":
        problems.append("crash_diag: base_outcome must be CRASH")
    for key in ("target", "anchor"):
        if diag[key] not in names:
            problems.append(f"crash_diag: {key} {diag[key]!r} is not in harnesses.tsv")
    if diag["target"] == diag["anchor"]:
        problems.append("crash_diag: target and anchor must differ")
    if diag["output_format"] != "regular":
        problems.append("crash_diag: output_format must be regular (terse drops CBMC's "
                        "messages)")
    if not isinstance(diag["replay"], bool):
        problems.append("crash_diag: replay must be true or false")
    run = request.get("run") or {}
    if run.get("census_configs") or run.get("controls") or run.get("discover") is not False:
        problems.append("crash_diag: a diagnosis run must not run census configs, controls or "
                        "the discovery (census_configs [], controls [], discover false)")
    for key in ("census_subset", "census_retry", "pr_controls"):
        if run.get(key) is not None:
            problems.append(f"crash_diag: a diagnosis run has no {key}")
    return problems


def check_selection(request, configs, names=None):
    """`run` names what this run executes and `reuse` the earlier runs whose artifacts the
    aggregate takes. Both are required and explicit (a missing field runs nothing); together
    they must name every census config, every control job and the discovery exactly once."""
    problems = []
    run, reuse = request.get("run"), request.get("reuse")
    if not isinstance(run, dict):
        return ["run: missing; name census_configs, controls and discover explicitly"]
    if not isinstance(reuse, list):
        return ["reuse: missing; use [] when nothing is reused"]
    all_configs, all_controls = list(configs["configs"]), list(configs["controls"]["jobs"])
    owner_cfg, owner_ctl, discover = {}, {}, []
    for label, spec in [("run", run)] + [(f"reuse {r.get('run_id')}", r) for r in reuse]:
        for key in ("census_configs", "controls", "discover"):
            if key not in spec:
                problems.append(f"{label}: {key} missing")
        for key, universe, owner in (("census_configs", all_configs, owner_cfg),
                                     ("controls", all_controls, owner_ctl)):
            values = spec.get(key, [])
            if not isinstance(values, list):
                problems.append(f"{label}: {key} must be a list")
                continue
            for value in values:
                if value not in universe:
                    problems.append(f"{label}: unknown {key} entry {value}")
                elif value in owner:
                    problems.append(f"{label}: {value} already taken by {owner[value]}")
                else:
                    owner[value] = label
        if spec.get("discover") is True:
            discover.append(label)
        elif spec.get("discover") is not False and "discover" in spec:
            problems.append(f"{label}: discover must be true or false")
    subset = run.get("census_subset")
    if subset is not None:
        if not isinstance(subset, dict):
            problems.append("run: census_subset must be an object")
        else:
            for value in subset.get("configs") or []:
                if value in all_configs and value in owner_cfg:
                    problems.append(f"run (subset): {value} already taken by {owner_cfg[value]}")
                elif value in all_configs:
                    owner_cfg[value] = "run (subset)"
            problems += check_subset(subset, request, configs, load_harnesses(HERE))
    if run.get("pr_controls") is not None:
        if not isinstance(run["pr_controls"], dict):
            problems.append("run: pr_controls must be an object")
        else:
            problems += check_pr_controls(run["pr_controls"], run, configs)
    for entry in reuse:
        if not isinstance(entry.get("run_id"), int) or isinstance(entry.get("run_id"), bool):
            problems.append(f"reuse: run_id {entry.get('run_id')!r} is not an integer")
        if not re.fullmatch(r"[0-9a-f]{40}", str(entry.get("head_sha", ""))):
            problems.append(f"reuse {entry.get('run_id')}: head_sha must be a full commit id")
        if entry.get("conclusion") not in ("success", "failure", "cancelled"):
            problems.append(f"reuse {entry.get('run_id')}: conclusion must name the run's "
                            "expected conclusion (success, failure or cancelled)")
        attempt = entry.get("run_attempt")
        if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
            problems.append(f"reuse {entry.get('run_id')}: run_attempt must be an integer >= 1")
    if len({e.get("run_id") for e in reuse}) != len(reuse):
        problems.append("reuse: a run is listed twice")
    for key, universe, owner in (("census config", all_configs, owner_cfg),
                                 ("control job", all_controls, owner_ctl)):
        missing = [v for v in universe if v not in owner]
        if missing:
            problems.append(f"{key} neither run nor reused: {', '.join(missing)}")
    if len(discover) != 1:
        problems.append(f"discovery must come from exactly one source, got {discover or 'none'}")
    if run.get("census_retry") is not None:
        if not isinstance(run["census_retry"], dict):
            problems.append("run: census_retry must be an object")
        else:
            if names is None:
                names = {r["harness"] for r in load_harnesses()}
            problems += check_retry(run["census_retry"], request, configs, names)
    if run.get("crash_diag") is not None:
        if names is None:
            names = {r["harness"] for r in load_harnesses()}
        problems += check_crash_diag(run["crash_diag"], request, configs, names)
    return problems


def gate_outputs(request, configs, rows):
    run = request["run"]
    plan = [dict({"mode": "census"}, **job) for job in census_plan(configs, rows,
                                                                    run["census_configs"])]
    if run.get("census_subset"):
        plan += subset_plan(run["census_subset"], rows)
    if run.get("census_retry"):
        plan += retry_plan(run["census_retry"])
    # The pr752 controls of a config run after the main invocation of that config's last job,
    # whose run-kani.sh call has built the Kani by then.
    hosts = {}
    for job in plan:
        if job["config"] in ((run.get("pr_controls") or {}).get("configs") or []):
            hosts[job["config"]] = job["id"]
    include = [dict({k: job[k] for k in ("config", "partition", "shard", "id", "mode")},
                    prc="yes" if hosts.get(job["config"]) == job["id"] else "no")
               for job in plan]
    controls = [k for k in configs["controls"]["jobs"] if k in run["controls"]]
    return {"census_matrix": json.dumps({"include": include}, separators=(",", ":")),
            "census_count": str(len(include)),
            "pr_control_hosts": json.dumps(hosts, sort_keys=True, separators=(",", ":")),
            "controls": json.dumps(controls, separators=(",", ":")),
            "controls_count": str(len(controls)),
            "discover": "true" if run["discover"] else "false",
            "crash_diag": "true" if run.get("crash_diag") else "false",
            "crash_diag_config": (run.get("crash_diag") or {}).get("config", ""),
            "reuse_runs": json.dumps([e["run_id"] for e in request["reuse"]])}


def cmd_gate(args):
    """The trigger file must name this branch, the reviewed inputs, an explicit selection and
    say GO. With --github-output, write the job selection for the workflow."""
    request = load_json(os.path.join(HERE, "RUN-REQUEST.json"))
    problems = []
    if request.get("schema") != REQUEST_SCHEMA:
        problems.append("schema")
    if request.get("go") is not True:
        problems.append("go is not true")
    if args.ref != "refs/heads/" + request.get("branch", ""):
        problems.append(f"ref {args.ref} is not refs/heads/{request.get('branch')}")
    for name, digest in sorted(request.get("inputs_sha256", {}).items()):
        if file_sha256(os.path.join(HERE, name)) != digest:
            problems.append(f"{name} digest differs")
    configs = load_configs()
    expected_inputs = {"configs.json", "harnesses.tsv", "known-issues.json", "census.py",
                       "cbmc_wrap.py", "run-invocation.sh", "pack-outputs.sh", WORKFLOW,
                       PREVIOUS_LIST}
    if configs["census"].get("layout"):
        expected_inputs.add(configs["census"]["layout"]["file"])
    if set(request.get("inputs_sha256", {})) != expected_inputs:
        problems.append("inputs_sha256 must list exactly " + ", ".join(sorted(expected_inputs)))
    rows = load_harnesses()
    check_harness_list(configs, rows)
    problems += check_selection(request, configs, {r["harness"] for r in rows})
    outputs = {} if problems else gate_outputs(request, configs, rows)
    print(json.dumps({"go": request.get("go"), "attempt": request.get("attempt"),
                      "problems": problems, "census_jobs": outputs.get("census_count"),
                      "controls": outputs.get("controls"), "discover": outputs.get("discover"),
                      "pr_control_hosts": outputs.get("pr_control_hosts"),
                      "crash_diag": outputs.get("crash_diag"),
                      "reuse_runs": outputs.get("reuse_runs")}, sort_keys=True))
    if problems:
        return 1
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as handle:
            for key, value in outputs.items():
                require("\n" not in value, f"newline in output {key}")
                handle.write(f"{key}={value}\n")
    return 0


def cmd_stamp(_args):
    out = sys.stdout.buffer
    for line in sys.stdin.buffer:
        out.write(b"%.3f " % time.time() + line)
        out.flush()
    return 0


# ---------------------------------------------------------------- memguard

def mem_available_kib(path="/proc/meminfo"):
    with open(path, encoding="ascii") as handle:
        for line in handle:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1])
    return 0


def append_jsonl(path, record):
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")


def proc_table(proc_root="/proc"):
    """pid -> (comm, state, pgrp, VmRSS KiB) for each readable process under proc_root."""
    table = {}
    try:
        entries = os.listdir(proc_root)
    except OSError:
        return table
    for entry in entries:
        if not entry.isdigit():
            continue
        base = os.path.join(proc_root, entry)
        try:
            with open(os.path.join(base, "stat"), "rb") as handle:
                head, rest = handle.read().rsplit(b")", 1)
            fields = rest.split()
            comm = head.split(b"(", 1)[1].decode(errors="replace")
            state, pgrp = fields[0].decode(), int(fields[2])
        except (OSError, ValueError, IndexError):
            continue
        rss = 0
        try:
            with open(os.path.join(base, "status"), encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith("VmRSS:"):
                        rss = int(line.split()[1])
        except (OSError, ValueError, IndexError):
            pass
        table[int(entry)] = (comm, state, pgrp, rss)
    return table


class LiveCbmc:
    """Process groups the shim started, one per CBMC with the CBMC pid as group id (read
    incrementally from cbmc-rss.jsonl). A group is CBMC plus its children, such as an external
    SAT solver. A group whose CBMC is gone but which still has live members is an orphan: its
    CBMC was killed (harness timeout, cap) and left the solver behind."""

    def __init__(self, log_path, proc_root="/proc"):
        self.log_path, self.proc_root, self.offset, self.live = log_path, proc_root, 0, {}

    def refresh(self):
        try:
            with open(self.log_path, "rb") as handle:
                handle.seek(self.offset)
                data = handle.read()
        except OSError:
            return
        end = data.rfind(b"\n") + 1
        self.offset += end
        for line in data[:end].splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if rec.get("event") == "start" and rec.get("pid"):
                self.live[rec["pid"]] = rec.get("goto")
            elif rec.get("event") == "end":
                self.live.pop(rec.get("pid"), None)

    def scan(self):
        """(groups, orphans), each a list of (group RSS KiB, pgid, goto, live members), largest
        first. Zombies are not members. A group with neither its CBMC nor members is dropped."""
        self.refresh()
        table = proc_table(self.proc_root)
        members = {}
        for pid, (_comm, state, pgrp, rss) in table.items():
            if pgrp in self.live and state != "Z":
                members.setdefault(pgrp, []).append(rss)
        groups, orphans = [], []
        for pgid, goto in list(self.live.items()):
            leader = table.get(pgid)
            leads = leader is not None and leader[2] == pgid
            sizes = members.get(pgid, [])
            entry = (sum(sizes), pgid, goto, len(sizes))
            if leads and leader[0] == "cbmc":
                groups.append(entry)
            elif leads or not sizes:
                # Either the pid now leads an unrelated new group (pid reuse), which is never
                # touched, or nothing of the group is left.
                self.live.pop(pgid, None)
            else:
                orphans.append(entry)
        return sorted(groups, reverse=True), sorted(orphans, reverse=True)

    def sizes(self):
        return self.scan()[0]


def guard_step(live, available_kib, floor_kib, guard_log, kill=os.killpg):
    """Kill every orphan group (its CBMC is gone), then, below the floor, the largest live CBMC
    group. Killing a group kills CBMC and its solver together; the shim then exits 137 and
    kani-driver reports OUT_OF_MEMORY, which collect marks CENSUS_MEMGUARD. Returns the records
    written to memguard.jsonl."""
    groups, orphans = live.scan()
    records = []
    victims = [("orphan_kill", o) for o in orphans]
    if floor_kib and available_kib < floor_kib and groups:
        victims.append(("memguard_kill", groups[0]))
    for event, (rss, pgid, goto, procs) in victims:
        try:
            kill(pgid, signal.SIGKILL)
        except ProcessLookupError:
            continue
        if event == "memguard_kill":
            live.live.pop(pgid, None)
        record = {"event": event, "pid": pgid, "pgid": pgid, "goto": goto, "rss_kib": rss,
                  "procs": procs, "available_kib": available_kib, "floor_kib": floor_kib,
                  "t": round(time.time(), 3)}
        append_jsonl(guard_log, record)
        records.append(record)
    return records


def cmd_memguard(args):
    """Runs beside run-kani.sh until killed. Writes memavailable.tsv (epoch, MemAvailable KiB,
    load) every --tsv-every s, prints a memory line to the job log every --print-every s (the
    job log usually outlives a runner that dies before the upload), and every --interval s
    removes orphan solver processes and enforces the floor."""
    out_dir = os.path.abspath(args.out)
    live = LiveCbmc(os.path.join(out_dir, "cbmc-rss.jsonl"))
    tsv = os.path.join(out_dir, "memavailable.tsv")
    guard_log = os.path.join(out_dir, "memguard.jsonl")
    last_tsv = last_print = 0.0
    while True:
        now = time.time()
        avail = mem_available_kib()
        if now - last_print >= args.print_every:
            last_print = now
            rss = ", ".join(f"{r // 1024}/{n}" for r, _, _, n in live.sizes()) or "none"
            print(f"census-mem: {time.strftime('%H:%M:%SZ', time.gmtime(now))} MemAvailable "
                  f"{avail // 1024} MiB; live CBMC groups MiB/procs: {rss}", flush=True)
        if now - last_tsv >= args.tsv_every:
            last_tsv = now
            try:
                with open("/proc/loadavg", encoding="ascii") as handle:
                    load = handle.read().split()[0]
            except OSError:
                load = ""
            with open(tsv, "a", encoding="utf-8") as handle:
                handle.write(f"{int(now)} {avail} {load}\n")
        for record in guard_step(live, avail, args.min_available_kib, guard_log):
            what = ("orphaned group of a finished CBMC" if record["event"] == "orphan_kill" else
                    f"CBMC group, MemAvailable {avail} KiB below {args.min_available_kib} KiB")
            print(f"census-memguard: killed {what}: pgid {record['pgid']} ({record['goto']}), "
                  f"{record['procs']} processes, RSS {record['rss_kib']} KiB", flush=True)
        if args.once:
            return 0
        time.sleep(args.interval)


def count_events(path, event):
    count = 0
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                try:
                    count += json.loads(line).get("event") == event
                except ValueError:
                    continue
    return count


def min_available_kib(tsv_path):
    values = []
    if os.path.exists(tsv_path):
        with open(tsv_path, encoding="utf-8") as handle:
            for line in handle:
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    values.append(int(parts[1]))
    return min(values) if values else None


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


def rss_by_harness(log_path, mapping, guard_path=None):
    """Per harness: peak RSS (KiB), CBMC wall (s), source, and whether the census cap or the
    memguard killed its CBMC."""
    result = {}
    lines = []
    for path in (log_path, guard_path):
        if path and os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                lines += handle.readlines()
    for line in lines:
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if not rec.get("goto"):
            continue
        name = mapping.get(goto_key(rec["goto"]), "UNMAPPED:" + goto_key(rec["goto"]))
        entry = result.setdefault(name, {"peak": 0, "wall": 0.0, "ends": 0, "beats": 0,
                                         "capped": False, "guarded": False})
        if rec.get("event") == "memguard_kill":
            entry["guarded"] = True
        elif rec.get("event") == "end":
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
        row["oom_source"] = ("CENSUS_RSS_CAP" if rss.get("capped") else
                             "CENSUS_MEMGUARD" if rss.get("guarded") else "CBMC_OR_KERNEL")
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


def request_resources(request):
    """Shard, --jobs and RSS cap of an invocation; requests written before FIX3 have no shard
    or jobs field, so jobs then comes from its kani-args."""
    jobs = request.get("jobs")
    if jobs is None:
        for arg in request.get("kani_args", []):
            match = re.fullmatch(r"--jobs=([0-9]+)", arg)
            if match:
                jobs = int(match.group(1))
    return {"shard": f"{request.get('shard', 1)}/{request.get('shards', 1)}",
            "jobs": "" if jobs is None else jobs, "rss_cap_kib": request.get("rss_cap_kib", "")}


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
    dead_guard = os.path.join(out_dir, "memguard.dead")
    if os.path.exists(dead_guard):
        with open(dead_guard, encoding="utf-8") as handle:
            warnings.append(f"memguard exited early (status {handle.read().strip()}): no memory "
                            "floor and no orphan cleanup for the rest of the run")
    std_json = os.path.join(out_dir, "std.json")
    std = load_json(std_json) if os.path.exists(std_json) else {}
    if (std.get("head"), std.get("tree")) != (request["std_commit"], request["std_tree"]):
        problems.append(f"std checkout {std.get('head')}/{std.get('tree')} differs")

    mapping = metadata_map(args.metadata_root)
    rss = rss_by_harness(os.path.join(out_dir, "cbmc-rss.jsonl"), mapping,
                         os.path.join(out_dir, "memguard.jsonl"))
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
                "partition": item.get("partition", request["partition"]), "harness": name,
                "kind": item["kind"], "role": item.get("role", ""),
                "harness_timeout": request["harness_timeout"], **request_resources(request),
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
        "resources": dict(request_resources(request), memguard_min_available_kib=request.get(
            "memguard_min_available_kib")),
        "memguard_kills": sum(1 for v in rss.values() if v.get("guarded")),
        "memguard_orphan_kills": count_events(os.path.join(out_dir, "memguard.jsonl"),
                                              "orphan_kill"),
        "min_mem_available_kib": min_available_kib(os.path.join(out_dir, "memavailable.tsv")),
    }
    if request["kind"] == "control":
        summary["control"] = control_verdicts(request, rows, exported)
    if request["kind"] == "prcontrol":
        summary["pr_control"] = pr_control_verdicts(request, rows, exported)
        summary["rustflags"] = request.get("rustflags")
    write_json(os.path.join(out_dir, "summary.json"), summary)
    print(json.dumps({"invocation": request["invocation"], "counts": counts,
                      "problems": problems}, sort_keys=True))
    return 0


def expected_check(prop, request, expected):
    """A failed check of the expected UB class at the mutant's marked read line (the line of its
    own marker; by default the marker of its class)."""
    suffix = request["control_file"].split("library/", 1)[-1]
    marker = expected.get("marker", expected["ub_class"])
    return (str(prop.get("line")) == str(request["read_lines"][marker])
            and str(prop.get("file") or "").endswith(suffix)
            and prop.get("class") == expected["class"]
            and re.search(expected["description"], prop.get("description") or "") is not None)


def control_verdicts(request, rows, exported, expected_checks=None):
    """OFF: every root VERIFIED. ON: positive VERIFIED; the mutant FAILED, and every failed check
    is of the expected UB class (class and description) at its marked read line. One invalid read
    can raise more than one such check (Kani instruments the place and the value it reads), so
    the count is reported but not required to be one. A root stopped only by unsupported checks
    means the flag does not check this route with this Kani."""
    if expected_checks is None:
        expected_checks = request.get("expected_checks") or \
            load_configs()["controls"]["expected_checks"]
    by_name = {r["harness"]: r for r in rows}
    verdicts = {}
    flag_on = bool(request["flags"])
    for item in request["harnesses"]:
        row = by_name[item["harness"]]
        outcome = row["outcome"]
        failed = (exported.get(item["harness"]) or {}).get("failed_properties") or []
        all_expected = ""
        if not flag_on:
            verdict = "MATCH" if outcome == "VERIFIED" else "MISMATCH"
        elif outcome in ("TIMEOUT", "OOM", "CRASH", "NOT_RUN"):
            verdict = outcome
        elif outcome == "UNSUPPORTED":
            verdict = "FLAG_NOT_WORKING"
        elif not item["mutant"]:
            verdict = "MATCH" if outcome == "VERIFIED" else "MISMATCH"
        else:
            expected = dict(expected_checks[item["class"]], ub_class=item["class"],
                            marker=item.get("marker", item["class"]))
            all_expected = bool(failed) and all(expected_check(p, request, expected)
                                                for p in failed)
            verdict = "MATCH" if outcome == "FAILED" and all_expected else "MISMATCH"
        verdicts[item["root"]] = {"harness": item["harness"], "outcome": outcome,
                                  "verdict": verdict, "n_failed": len(failed),
                                  "all_failed_expected": all_expected,
                                  "failed_ids": [p.get("id", "") for p in failed],
                                  "failed_id": row.get("failed_id", ""),
                                  "failed_location": row.get("failed_location", "")}
    return verdicts


def pr_expected_check(prop, expected):
    """A failed check with the control's expected description, in its file, on a line of its
    range."""
    line = str(prop.get("line") or "")
    low, high = expected["lines"]
    return (str(prop.get("file") or "").endswith(expected["file"]) and line.isdigit()
            and low <= int(line) <= high
            and re.search(expected["description"], prop.get("description") or "") is not None)


def pr_control_verdicts(request, rows, exported):
    """MATCH: FAILED, at least one failed check, and every failed check that is not an
    unsupported construct is the expected one; unsupported failures are counted beside it.
    FLAG_NOT_WORKING: only unsupported checks failed, so the expected check was cut. MISMATCH:
    VERIFIED, or a failed check other than the expected one. A run without a result keeps its
    outcome as the verdict."""
    by_name = {r["harness"]: r for r in rows}
    verdicts = {}
    for item in request["harnesses"]:
        row = by_name[item["harness"]]
        outcome = row["outcome"]
        failed = (exported.get(item["harness"]) or {}).get("failed_properties") or []
        real = [p for p in failed if p.get("class") != "unsupported_construct"]
        expected = [p for p in real if pr_expected_check(p, item["expected"])]
        if outcome in ("TIMEOUT", "OOM", "CRASH", "NOT_RUN"):
            verdict = outcome
        elif outcome == "UNSUPPORTED":
            verdict = "FLAG_NOT_WORKING"
        elif outcome == "FAILED" and expected and len(expected) == len(real):
            verdict = "MATCH"
        else:
            verdict = "MISMATCH"
        verdicts[item["harness"].split("::")[-1]] = {
            "harness": item["harness"], "outcome": outcome, "verdict": verdict,
            "n_failed": len(failed), "n_expected": len(expected),
            "n_unsupported": len(failed) - len(real),
            "failed_ids": [p.get("id", "") for p in failed],
            "unexpected": [f"{p.get('id', '')} {(p.get('description') or '')[:120]} @ "
                           f"{location(p)}" for p in real if p not in expected][:5],
            "failed_id": row.get("failed_id", ""), "failed_location": row.get("failed_location", "")}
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


def complete_census_rows(rows, summaries, configs, harness_rows, shards_by_config=None,
                         source_by_config=None, expected=None):
    """Mark identity per row and add a NOT_RUN row for every expected (config, harness) pair that
    no selected artifact reports. Control rows (partition 0) pass through unchanged. `expected`
    maps a subset config to {harness: (partition, invocation, shard)}: only those are expected
    for it."""
    expected = expected or {}
    identity = {(s.get("source", ""), s["invocation"]): bool(s.get("identity_ok"))
                for s in summaries}
    census = configs["census"]
    parts = census["partitions"]
    shards_by_config = shards_by_config or {}
    source_by_config = source_by_config or {}
    out, seen, problems = [], set(), []
    for row in rows:
        key = (row.get("source", ""), row["invocation"])
        row["identity_ok"] = "true" if identity.get(key, False) else "false"
        if row.get("_retry_rejected"):
            # A rejected retry row: shown as Excluded next to the base row it did not replace.
            row["identity_ok"] = "false"
            out.append(row)
            continue
        if row["partition"] != "0":
            key = (row["config"], row["harness"])
            if key in seen:
                problems.append(f"duplicate census row {key}")
                continue
            seen.add(key)
        out.append(row)
    positions = {}
    for partition in range(1, parts + 1):
        for position, item in enumerate(partition_rows(harness_rows, partition, parts)):
            positions[item["harness"]] = (partition, position)
    for config, cfg in configs["configs"].items():
        shards = shards_by_config.get(config, census["shards"])
        for item in harness_rows:
            if (config, item["harness"]) in seen:
                continue
            if config in expected:
                if item["harness"] not in expected[config]:
                    continue
                partition, invocation, shard_text = expected[config][item["harness"]]
            else:
                partition, position = positions[item["harness"]]
                shard = position % shards + 1
                invocation = invocation_id(config, partition, shard, shards)
                shard_text = f"{shard}/{shards}"
            out.append({**{k: "" for k in CSV_FIELDS}, "config": config,
                        "invocation": invocation,
                        "kani": cfg["kani"], "kani_commit": configs["kani"][cfg["kani"]]["commit"],
                        "flags": " ".join(cfg["flags"]), "partition": str(partition),
                        "shard": shard_text, "harness": item["harness"],
                        "kind": item["kind"], "outcome": "NOT_RUN",
                        "failed_description": "no result in the selected artifacts",
                        "result_source": "MISSING_ARTIFACT", "identity_ok": "n/a",
                        "source": source_by_config.get(config, "")})
    return out, problems


def census_counted(rows):
    """Census rows that enter the counts: identity confirmed, or no result at all (NOT_RUN from
    a missing artifact). Rows of an invocation that failed its identity checks and controls are
    left out."""
    return [r for r in rows if r["partition"] != "0" and r.get("identity_ok") in ("true", "n/a")]


def invocation_dirs(root):
    """Directories holding one invocation's summary.json and/or results.csv. The summary
    artifact of an earlier aggregate is skipped."""
    dirs = set()
    for name in ("summary.json", "results.csv"):
        for path in glob.glob(os.path.join(root, "**", name), recursive=True):
            directory = os.path.dirname(path)
            if "ub-census-summary" in os.path.relpath(directory, root).split(os.sep):
                continue
            dirs.add(directory)
    return sorted(dirs)


def read_invocation(directory, root):
    def maybe(name, loader):
        path = os.path.join(directory, name)
        return loader(path) if os.path.exists(path) else None
    inv = {"dir": directory, "rel": os.path.relpath(directory, root),
           "summary": maybe("summary.json", load_json), "request": maybe("request.json", load_json),
           "rows": maybe("results.csv", read_csv)}
    first = (inv["rows"] or [{}])[0]
    sources = [inv["request"] or {}, inv["summary"] or {}]

    def pick(*keys):
        for src in sources:
            for key in keys:
                if src.get(key) not in (None, ""):
                    return src[key]
        return None
    kind = pick("kind") or ("control" if first.get("partition") == "0" else "census")
    inv.update(kind=kind, config=pick("config") or first.get("config", ""),
               kani=pick("kani_key", "kani") or first.get("kani", ""),
               name=pick("invocation") or first.get("invocation") or
               os.path.basename(directory))
    if isinstance(inv["kani"], dict):
        inv["kani"] = first.get("kani", "")
    inv["retry"] = (inv["request"] or {}).get("retry") if kind == "census" else None
    inv["subset"] = (inv["request"] or {}).get("subset") if kind == "census" else None
    inv["layout"] = (inv["request"] or {}).get("layout") if kind == "census" else None
    return inv


def aggregate_sources(args, configs):
    """Without --request: everything under --input (one source). With it: this run's artifacts
    for request['run'] and each reused run's artifacts (downloaded to
    <reuse-root>/<run_id>/artifacts with its API record in run.json) for its own selection."""
    if not args.request:
        spec = {"census_configs": list(configs["configs"]),
                "controls": list(configs["controls"]["jobs"]), "discover": True, "all": True}
        return [{"label": "input", "root": args.input, "spec": spec}], None
    request = load_json(args.request)
    sources = [{"label": f"run {args.run_id}" if args.run_id else "this run",
                "root": args.input, "spec": request.get("run") or {}}]
    for entry in request.get("reuse") or []:
        base = os.path.join(args.reuse_root, str(entry.get("run_id")))
        sources.append({"label": f"run {entry.get('run_id')}", "root": os.path.join(base,
                        "artifacts"), "spec": entry, "meta": os.path.join(base, "run.json")})
    return sources, request


def reused_run_problems(source, request):
    """The reused run must be this workflow on this branch at the named commit, completed,
    with the conclusion and attempt the request names."""
    if "meta" not in source:
        return []
    label, spec = source["label"], source["spec"]
    if not os.path.exists(source["meta"]):
        return [f"{label}: no run.json from the Actions API"]
    meta = load_json(source["meta"])
    problems = []
    for key, want in (("id", spec.get("run_id")), ("head_sha", spec.get("head_sha")),
                      ("head_branch", request.get("branch")), ("path", WORKFLOW_PATH),
                      ("status", "completed"), ("conclusion", spec.get("conclusion")),
                      ("run_attempt", spec.get("run_attempt"))):
        if meta.get(key) != want:
            problems.append(f"{label}: run {key} {meta.get(key)!r} != {want!r}")
    return problems


def invocation_identity(inv, configs, names):
    """Std, Kani and flags of one selected invocation against configs.json, its harnesses
    against harnesses.tsv, and its own identity verdict."""
    label = f"{inv['source']}: {inv['name']}"
    req = inv["request"]
    if req is None:
        return [f"{label}: no request.json"]
    std, problems = configs["std"], []
    if inv["kind"] in ("census", "prcontrol"):
        cfg = configs["configs"].get(req.get("config"))
        if cfg is None:
            return [f"{label}: unknown config {req.get('config')}"]
        want_std = (std["census_commit"], std["census_tree"])
        if req.get("kani_key") != cfg["kani"] or req.get("flags") != cfg["flags"]:
            problems.append(f"{label}: Kani {req.get('kani_key')} flags {req.get('flags')} "
                            f"!= {cfg['kani']} {cfg['flags']}")
        if inv["kind"] == "census":
            extra = [h["harness"] for h in req.get("harnesses", []) if h["harness"] not in names]
            if extra:
                problems.append(f"{label}: harnesses outside harnesses.tsv: {extra[:3]}")
        else:
            spec = configs.get("pr_controls") or {}
            want = [(h["harness"], json.dumps(h["expected"], sort_keys=True))
                    for h in spec.get("harnesses", [])]
            got = [(h.get("harness"), json.dumps(h.get("expected"), sort_keys=True))
                   for h in req.get("harnesses", [])]
            if got != want or req.get("rustflags") != spec.get("rustflags"):
                problems.append(f"{label}: pr752 controls or their RUSTFLAGS differ from "
                                "configs.json")
    else:
        want_std = (std["control_commit"], std["control_tree"])
    if (req.get("std_commit"), req.get("std_tree")) != want_std:
        problems.append(f"{label}: Std {req.get('std_commit')} != {want_std[0]}")
    kani = configs["kani"].get(req.get("kani_key"), {})
    got = req.get("kani") or {}
    if (got.get("commit"), got.get("tree")) != (kani.get("commit"), kani.get("tree")):
        problems.append(f"{label}: Kani commit {got.get('commit')} != {kani.get('commit')}")
    summary = inv["summary"]
    if summary is not None and not summary.get("identity_ok"):
        problems.append(f"{label}: failed its own identity checks: "
                        + "; ".join(summary.get("problems") or [])[:300])
    return problems


def layout_identity(inv, configs, rows):
    """A census invocation of a config with a layout must be exactly one job of the layout file:
    the same file digest, harness list in order, job number, census resources and timeout.
    Retry and subset invocations are checked by their own rules."""
    label = f"{inv['source']}: {inv['name']}"
    req = inv["request"] or {}
    jobs = {j["id"]: j for j in layout_jobs(configs, rows) or []}
    job = jobs.get(req.get("invocation"))
    if job is None or job["config"] != req.get("config"):
        return [f"{label}: not a job of the census layout"]
    problems = []
    if req.get("layout") != layout_meta(configs):
        problems.append(f"{label}: layout {req.get('layout')} != {layout_meta(configs)}")
    if [h.get("harness") for h in req.get("harnesses", [])] != job["harnesses"]:
        problems.append(f"{label}: harnesses differ from layout job {job['id']}")
    if (req.get("shard"), req.get("shards")) != (job["shard"], job["shards"]):
        problems.append(f"{label}: job {req.get('shard')}/{req.get('shards')} != "
                        f"{job['shard']}/{job['shards']}")
    want = dict(resources(configs["census"]), harness_timeout=configs["census"]["harness_timeout"])
    for key, value in want.items():
        if req.get(key) != value:
            problems.append(f"{label}: {key} {req.get(key)!r} != {value!r}")
    return problems


def layout_expected(configs, rows):
    """config -> {harness: (standard census partition, layout job, shard)}; {} without a
    layout."""
    positions = census_positions(rows, configs["census"]["partitions"])
    out = {}
    for job in layout_jobs(configs, rows) or []:
        for name in job["harnesses"]:
            out.setdefault(job["config"], {})[name] = (positions[name][0], job["id"],
                                                       f"{job['shard']}/{job['shards']}")
    return out


def retry_identity(inv, retry):
    """A retry invocation must belong to the request's census_retry: same base run, outcomes and
    resources, and only harnesses listed for its config."""
    label = f"{inv['source']}: {inv['name']}"
    req = inv["request"] or {}
    if not retry:
        return [f"{label}: retry invocation, but the run request has no census_retry"]
    problems = []
    own = req.get("retry") or {}
    if own.get("base_run_id") != retry["base_run_id"] or own.get("outcomes") != retry["outcomes"]:
        problems.append(f"{label}: retry of run {own.get('base_run_id')} {own.get('outcomes')} "
                        f"!= {retry['base_run_id']} {retry['outcomes']}")
    for key, want in retry["resources"].items():
        if req.get(key) != want:
            problems.append(f"{label}: {key} {req.get(key)!r} != {want!r}")
    listed = set(retry["harnesses"].get(req.get("config"), []))
    extra = [h["harness"] for h in req.get("harnesses", []) if h["harness"] not in listed]
    if extra:
        problems.append(f"{label}: harnesses not listed for retry: {extra[:3]}")
    return problems


def subset_identity(inv, subset, configs, rows):
    """A subset invocation must belong to the request's census_subset: one of its configs, only
    listed harnesses with their roles, and the census resources."""
    label = f"{inv['source']}: {inv['name']}"
    req = inv["request"] or {}
    if not subset:
        return [f"{label}: subset invocation, but the run request has no census_subset"]
    problems = []
    if req.get("config") not in subset.get("configs", []):
        problems.append(f"{label}: config {req.get('config')} is not a subset config")
    roles = subset_roles(subset)
    wrong = [h["harness"] for h in req.get("harnesses", [])
             if roles.get(h["harness"]) != h.get("role")]
    if wrong:
        problems.append(f"{label}: harnesses not listed in census_subset with that role: "
                        f"{wrong[:3]}")
    for key, want in resources(configs["census"]).items():
        if req.get(key) != want:
            problems.append(f"{label}: {key} {req.get(key)!r} != {want!r}")
    return problems


def subset_expected(subset, rows, configs):
    """config -> {harness: (standard census partition, subset invocation, shard)}."""
    positions = census_positions(rows, configs["census"]["partitions"])
    out = {}
    for job in subset_plan(subset, rows):
        for name in job["harnesses"]:
            out.setdefault(job["config"], {})[name] = (positions[name][0], job["id"],
                                                       f"{job['shard']}/{job['shards']}")
    return out


PREV_FIELDS = ["prev_outcome", "prev_source", "prev_invocation", "prev_verification_time_s",
               "prev_cbmc_peak_rss_kib", "prev_jobs", "prev_rss_cap_kib", "retry_status"]


def retry_has_result(row):
    """A retry row measured something: not NOT_RUN, and its result came from the export or an
    output file (collect writes NOT_RUN with result_source NONE for a harness of a retry job that
    did not compile, was cut by the step timeout or is missing from an incomplete export)."""
    return row.get("outcome") != "NOT_RUN" and row.get("result_source") != "NONE"


def apply_retry(rows, retry, base_label, retry_ok):
    """Replace each base-run row of (config, harness) listed in census_retry by the retry row,
    if the retry row has a result, the base outcome is one the retry names and the retry
    invocation passed its identity checks. The replaced row's outcome and resources stay on the
    new row as prev_*, retry_status=replaced.

    A retry row without a result (NOT_RUN) is dropped with a note and its base row stays. A
    retry row that fails a check (its invocation's identity, listed, base present, base outcome,
    reported twice) stays in the CSV with retry_status=excluded: <reason>; complete_census_rows
    marks it identity_ok=false, so it is shown as Excluded and its base row stays counted.
    Returns the rows, identity problems and notes."""
    listed = {(c, h) for c, names in retry["harnesses"].items() for h in names}
    base = {(r["config"], r["harness"]): r for r in rows
            if not r.get("_retry") and r["partition"] != "0" and r.get("source") == base_label}
    fresh, identity, notes, drop, no_result = {}, [], [], set(), set()

    def reject(row, reason):
        row["_retry_rejected"] = True
        row["retry_status"] = f"excluded: {reason}"

    for row in rows:
        if not row.get("_retry"):
            continue
        key = (row["config"], row["harness"])
        if not retry_ok.get((row["source"], row["invocation"]), False):
            reject(row, f"invocation {row['invocation']} failed its identity checks")
            continue
        if key in fresh:
            identity.append(f"retry: {key[0]} {key[1]} reported twice")
            reject(row, "reported twice")
            continue
        if not retry_has_result(row):
            drop.add(id(row))
            no_result.add(key)
            notes.append(f"retry: {key[0]} {key[1]} has no result in {row['invocation']} "
                         f"({row.get('outcome')}: "
                         f"{row.get('failed_description') or row.get('result_source')}); its "
                         f"{base_label} row stays")
            continue
        fresh[key] = row
    for key in sorted(listed - set(fresh) - no_result):
        notes.append(f"retry: no counted result for {key[0]} {key[1]}; its {base_label} row "
                     "stays")
    for key, row in sorted(fresh.items()):
        old = base.get(key)
        problem = None
        if key not in listed:
            problem = f"retry: {key[0]} {key[1]} is not listed for retry"
        elif old is None:
            problem = f"retry: {base_label} has no row for {key[0]} {key[1]}"
        elif summary_bucket(old) not in retry["outcomes"]:
            problem = (f"retry: {key[0]} {key[1]} was {summary_bucket(old)} in {base_label}, "
                       f"not one of {', '.join(retry['outcomes'])}")
        if problem:
            identity.append(problem)
            reject(row, problem)
            continue
        row.update(prev_outcome=summary_bucket(old), prev_source=old.get("source", ""),
                   prev_invocation=old["invocation"],
                   prev_verification_time_s=old.get("verification_time_s", ""),
                   prev_cbmc_peak_rss_kib=old.get("cbmc_peak_rss_kib", ""),
                   prev_jobs=old.get("jobs", ""), prev_rss_cap_kib=old.get("rss_cap_kib", ""),
                   retry_status="replaced")
        drop.add(id(old))
    return [r for r in rows if id(r) not in drop], identity, notes


def recompute_control(inv, configs):
    """Control verdicts with the current criterion, from the invocation's own export.json; None
    when a root is missing from the export (then the stored verdict stays)."""
    path = os.path.join(inv["dir"], "export.json")
    if inv["request"] is None or inv["rows"] is None or not os.path.exists(path):
        return None
    try:
        exported = {h["name"]: h for h in load_json(path).get("harnesses", [])}
    except (ValueError, KeyError):
        return None
    names = [h["harness"] for h in inv["request"]["harnesses"]]
    rows = {r["harness"]: r for r in inv["rows"]}
    if any(n not in exported or n not in rows for n in names):
        return None
    return control_verdicts(inv["request"], list(rows.values()), exported,
                            configs["controls"]["expected_checks"])


def cmd_aggregate(args):
    configs = load_configs()
    harness_rows = load_harnesses()
    names = {r["harness"] for r in harness_rows}
    sources, request = aggregate_sources(args, configs)
    checked = request is not None
    identity = check_selection(request, configs) if checked else []
    included, ignored, orphans, std_part = [], [], [], {}
    # (source, invocation) -> cross-run identity problems; their rows leave the counts.
    failed, source_problems = {}, {}
    for src in sources:
        spec = src["spec"]
        if checked:
            source_problems[src["label"]] = reused_run_problems(src, request)
            identity += source_problems[src["label"]]
        if not os.path.isdir(src["root"]):
            orphans.append(f"{src['label']}: no artifacts at {src['root']}")
            continue
        for directory in invocation_dirs(src["root"]):
            inv = read_invocation(directory, src["root"])
            wanted = spec.get("census_configs", []) if inv["kind"] == "census" else \
                spec.get("controls", [])
            if inv["retry"]:
                wanted = list((spec.get("census_retry") or {}).get("harnesses", {}))
            if inv["subset"]:
                wanted = (spec.get("census_subset") or {}).get("configs", [])
            if inv["kind"] == "prcontrol":
                wanted = (spec.get("pr_controls") or {}).get("configs", [])
            key = inv["config"] if inv["kind"] in ("census", "prcontrol") else inv["kani"]
            if not spec.get("all") and key not in wanted:
                ignored.append(f"{src['label']}: {inv['rel']}")
                continue
            inv["source"] = src["label"]
            included.append(inv)
        if spec.get("discover"):
            found = glob.glob(os.path.join(src["root"], "**", "std-partitions.tsv"),
                              recursive=True)
            if not found:
                orphans.append(f"{src['label']}: no std-partitions.tsv from the discovery")
            for path in found:
                with open(path, encoding="utf-8", newline="") as handle:
                    for rec in csv.DictReader(handle, delimiter="\t"):
                        std_part[rec["harness"]] = rec["std_partition"]

    rows, summaries = [], []
    shards_by_config, source_by_config, resources_by = {}, {}, {}
    requested, retried = {}, {}
    retry = ((request or {}).get("run") or {}).get("census_retry") if checked else None
    subset = ((request or {}).get("run") or {}).get("census_subset") if checked else None
    for inv in included:
        req, summary = inv["request"], inv["summary"]
        if inv["rows"] is not None and summary is None:
            orphans.append(f"{inv['rel']}/results.csv has no summary.json; its rows count as "
                           "failed identity")
        if summary is not None and inv["rows"] is None:
            orphans.append(f"{summary.get('invocation', inv['rel'])}: summary.json without "
                           "results.csv")
        if summary is not None:
            summary = dict(summary, source=inv["source"])
            if inv["kind"] == "control":
                fresh = recompute_control(inv, configs)
                if fresh is not None:
                    summary["control"], summary["control_recomputed"] = fresh, True
            summaries.append(summary)
        res = request_resources(req) if req else {}
        for row in inv["rows"] or []:
            for key, value in res.items():
                if row.get(key) in (None, ""):
                    row[key] = value
            row["source"] = inv["source"]
            if inv["retry"]:
                row["_retry"] = True
            rows.append(row)
        key = (inv["source"], inv["name"])
        if checked:
            own = invocation_identity(inv, configs, names)
            if inv["retry"]:
                own += retry_identity(inv, retry)
            if inv["subset"]:
                own += subset_identity(inv, subset, configs, harness_rows)
            if inv["kind"] == "census" and not inv["retry"] and not inv["subset"] and \
                    (inv["layout"] or configs["census"].get("layout")):
                own += layout_identity(inv, configs, harness_rows)
            identity += own
            if own or source_problems.get(inv["source"]):
                failed.setdefault(key, []).extend(own + source_problems[inv["source"]])
        if inv["kind"] == "census" and inv["retry"]:
            config = inv["config"]
            for item in (req or {}).get("harnesses", []):
                retried.setdefault((config, item["harness"]), []).append(key)
            entry = resources_by.setdefault(f"{config} retry", {
                "source": set(), "invocations": 0, "jobs": set(), "rss_cap_kib": set(),
                "shards": set(), "memguard": set()})
            entry["source"].add(inv["source"])
            entry["invocations"] += 1
            if req:
                entry["jobs"].add(str(res["jobs"]))
                entry["rss_cap_kib"].add(str(res["rss_cap_kib"]))
                entry["shards"].add(f"{req.get('shards', 1)} (retry)")
                entry["memguard"].add(str(req.get("memguard_min_available_kib") or "none"))
        elif inv["kind"] == "census":
            config = inv["config"]
            source_by_config.setdefault(config, inv["source"])
            if req:
                if not inv["subset"] and not inv["layout"]:
                    shards_by_config[config] = int(req.get("shards", 1))
                for item in req.get("harnesses", []):
                    requested.setdefault((config, item["harness"]), []).append(key)
            entry = resources_by.setdefault(config, {"source": set(), "invocations": 0,
                                                     "jobs": set(), "rss_cap_kib": set(),
                                                     "shards": set(), "memguard": set()})
            entry["source"].add(inv["source"])
            entry["invocations"] += 1
            if req:
                entry["jobs"].add(str(res["jobs"]))
                entry["rss_cap_kib"].add(str(res["rss_cap_kib"]))
                entry["shards"].add(f"{req.get('shards', 1)} (subset)" if inv["subset"]
                                    else f"{req.get('shards', 1)} (layout)" if inv["layout"]
                                    else str(req.get("shards", 1)))
                entry["memguard"].add(str(req.get("memguard_min_available_kib") or "none"))
    coverage = {}
    for config in configs["configs"]:
        got = {h for (c, h) in requested if c == config}
        coverage[config] = len(got)
    for (config, harness), keys in sorted(retried.items()):
        if len(keys) > 1:
            problem = f"{config}: {harness} retried by {', '.join(k[1] for k in keys)}"
            identity.append(problem)
            for key in keys:
                failed.setdefault(key, []).append(problem)
    for (config, harness), keys in sorted(requested.items()):
        if len(keys) > 1:
            problem = f"{config}: {harness} requested by {', '.join(k[1] for k in keys)}"
            identity.append(problem)
            for key in keys:
                failed.setdefault(key, []).append(problem)
    if checked:
        tools = {}
        for summary in summaries:
            if summary.get("tools"):
                tools.setdefault(summary.get("kani"), set()).add(
                    json.dumps(summary["tools"], sort_keys=True))
        for kani, seen in sorted(tools.items()):
            if len(seen) > 1:
                problem = (f"Kani {kani}: tool versions differ across invocations: "
                           + " vs ".join(sorted(seen)))
                identity.append(problem)
                # Which invocation is off cannot be told, so none of this Kani is counted.
                for summary in summaries:
                    if summary.get("kani") == kani:
                        failed.setdefault((summary["source"], summary["invocation"]),
                                          []).append(problem)
    for summary in summaries:
        problems_here = failed.get((summary["source"], summary["invocation"]))
        if problems_here:
            summary["identity_ok"] = False
            summary["cross_run_problems"] = sorted(set(problems_here))

    retry_notes, retry_rows = [], []
    if retry:
        base_label = f"run {retry['base_run_id']}"
        retry_ok = {(s["source"], s["invocation"]): bool(s.get("identity_ok")) for s in summaries}
        rows, retry_identity_problems, retry_notes = apply_retry(rows, retry, base_label,
                                                                 retry_ok)
        identity += retry_identity_problems
        retry_rows = [r for r in rows if r.get("retry_status") == "replaced"]
    else:
        # Retry rows without a census_retry in the request (an identity problem already):
        # kept as Excluded, never counted.
        for row in rows:
            if row.get("_retry"):
                row["_retry_rejected"] = True
                row["retry_status"] = "excluded: the run request has no census_retry"
    expected = subset_expected(subset, harness_rows, configs) if subset else {}
    for config, items in layout_expected(configs, harness_rows).items():
        expected.setdefault(config, items)
    rows, problems = complete_census_rows(rows, summaries, configs, harness_rows,
                                          shards_by_config, source_by_config, expected)
    problems = orphans + retry_notes + problems
    baseline = {}
    if args.baseline_a:
        with open(args.baseline_a, encoding="utf-8", newline="") as handle:
            for rec in csv.DictReader(handle, delimiter="\t"):
                baseline[rec["harness"]] = rec
    os.makedirs(args.out, exist_ok=True)
    fields = CSV_FIELDS + ["source", "identity_ok", "std_partition", "a_outcome",
                           "a_verification_time_s"] + PREV_FIELDS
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
    meta = {"schema": "ch8-ub-census-aggregate-v1", "proof_credit": "NONE",
            "identity_checked": checked, "cross_run_ok": checked and not identity,
            "identity_problems": identity, "ignored": ignored, "coverage": coverage,
            "sources": [{"label": s["label"], "root": os.path.relpath(s["root"], args.out),
                         "census_configs": s["spec"].get("census_configs"),
                         "controls": s["spec"].get("controls"),
                         "discover": s["spec"].get("discover"),
                         "retry": {c: len(n) for c, n in ((s["spec"].get("census_retry") or {})
                                                          .get("harnesses") or {}).items()},
                         "subset": (s["spec"].get("census_subset") or {}).get("configs"),
                         "pr_controls": (s["spec"].get("pr_controls") or {}).get("configs"),
                         "head_sha": s["spec"].get("head_sha")} for s in sources],
            "resources": {c: {k: (sorted(v) if isinstance(v, set) else v) for k, v in e.items()}
                          for c, e in resources_by.items()},
            "retry": None if not retry else {
                "base_run_id": retry["base_run_id"], "outcomes": retry["outcomes"],
                "listed": {c: len(n) for c, n in retry["harnesses"].items()},
                "replaced": {c: sum(r["config"] == c for r in retry_rows)
                             for c in retry["harnesses"]}},
            "harness_count": configs["std"]["harness_count"],
            "subset": None if not subset else {
                "configs": subset["configs"], "affected": len(subset["affected"]),
                "anchors": len(subset["anchors"]), "size": len(subset_names(subset,
                                                                             harness_rows))},
            "pr_controls": ((request or {}).get("run") or {}).get("pr_controls"),
            "layout": None if not configs["census"].get("layout") else dict(
                layout_meta(configs), jobs={c: len({j for (_, j, _) in items.values()})
                                            for c, items in layout_expected(
                                                configs, harness_rows).items()})}
    write_json(os.path.join(args.out, "aggregate.json"), meta)
    with open(os.path.join(args.out, "SUMMARY.md"), "w", encoding="utf-8") as handle:
        handle.write(render_summary(rows, summaries, baseline, std_part, problems, meta))
    n_census = sum(r["partition"] != "0" for r in rows)
    print(f"aggregated {n_census} census rows ({len(census_counted(rows))} counted) and "
          f"{len(rows) - n_census} control rows from {len(summaries)} invocations; "
          f"{len(ignored)} ignored; cross-run identity "
          f"{'not checked' if not checked else 'OK' if not identity else 'FAILED'}")
    for problem in identity:
        print(f"identity: {problem}", file=sys.stderr)
    return 1 if checked and identity else 0


SUMMARY_COLUMNS = ["VERIFIED", "FAILED", "UNSUPPORTED", "FAILED_NO_CHECK", "TIMEOUT", "OOM_CAP",
                   "OOM_GUARD", "OOM_OTHER", "CRASH", "NOT_RUN"]


def summary_bucket(row):
    if row["outcome"] == "OOM":
        return {"CENSUS_RSS_CAP": "OOM_CAP",
                "CENSUS_MEMGUARD": "OOM_GUARD"}.get(row.get("oom_source"), "OOM_OTHER")
    return row["outcome"]


def gib(kib_values):
    out = []
    for value in sorted(kib_values):
        out.append(f"{int(value) / 1048576:.1f}" if str(value).isdigit() else str(value))
    return ", ".join(out)


def render_summary(rows, summaries, baseline, std_part, problems=(), meta=None):
    meta = meta or {}
    census = census_counted(rows)
    excluded = [r for r in rows if r["partition"] != "0" and r.get("identity_ok") == "false"]
    configs = sorted({r["config"] for r in rows if r["partition"] != "0"})
    lines = ["# SmallSort UB census", "", "Diagnostic, proof_credit=NONE. Counts use only rows "
             "whose invocation passed the identity checks; controls are listed separately. "
             "OOM_CAP is the census per-process CBMC RSS cap of that config (see Sources), which "
             "the organizer CI does not have. OOM_GUARD is a CBMC killed by the census memguard "
             "when MemAvailable fell below its floor. OOM_OTHER is any other out-of-memory exit; "
             "it can also come from two CBMC processes together exhausting the runner at "
             "--jobs=2; check memavailable.tsv of that invocation.",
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
    if meta.get("sources"):
        lines += ["", "## Sources and resources", "",
                  "| Config | Source | Invocations | --jobs | RSS cap GiB | Shards per partition "
                  "| Memguard floor KiB |", "| --- | --- | ---: | --- | --- | --- | --- |"]
        for config, e in sorted(meta.get("resources", {}).items()):
            lines.append(f"| {config} | {', '.join(e['source'])} | {e['invocations']} | "
                         f"{', '.join(e['jobs'])} | {gib(e['rss_cap_kib'])} | "
                         f"{', '.join(e['shards'])} | {', '.join(e['memguard'])} |")
        lines.append("")
        for src in meta["sources"]:
            lines.append(f"- {src['label']}"
                         + (f" (head {src['head_sha']})" if src.get("head_sha") else "")
                         + f": census {', '.join(src['census_configs'] or []) or 'none'}; "
                         f"controls {', '.join(src['controls'] or []) or 'none'}; discovery "
                         f"{'yes' if src['discover'] else 'no'}"
                         + ("; retry " + ", ".join(f"{c} {n}" for c, n in src["retry"].items())
                            if src.get("retry") else "")
                         + ("; subset " + ", ".join(src["subset"]) if src.get("subset") else "")
                         + ("; pr752 controls " + ", ".join(src["pr_controls"])
                            if src.get("pr_controls") else ""))
        lines += ["", "## Cross-run identity", ""]
        if not meta.get("identity_checked"):
            lines.append("Not checked (no run request given).")
        elif not meta.get("identity_problems"):
            lines.append("OK: every selected invocation names the census Std commit (controls: "
                         "the control commit) and the Kani commit and flags of configs.json, "
                         "passed its own identity checks, no harness is requested twice for a "
                         "config, every requested harness is in harnesses.tsv, and each Kani "
                         "reports one tool set.")
        else:
            lines.append("FAILED:")
            lines += [f"- {p}" for p in meta["identity_problems"]]
        lines.append("")
        lines.append(f"Harnesses requested per config (of {meta.get('harness_count', '?')}): "
                     + ", ".join(f"{c} {n}" for c, n in sorted(meta.get("coverage", {}).items())))
        if meta.get("subset"):
            sub = meta["subset"]
            lines.append(f"Subset configs {', '.join(sub['configs'])}: {sub['size']} harnesses "
                         f"each ({sub['affected']} affected, {sub['anchors']} anchors); the "
                         "rest of their rows comes from the previous census through "
                         "`census.py carry`, not from this aggregate.")
        if meta.get("ignored"):
            lines += ["", f"Ignored artifacts (not selected for their source): "
                      f"{len(meta['ignored'])}"]
            lines += [f"- {i}" for i in meta["ignored"][:40]]
    if meta.get("retry"):
        retry = meta["retry"]
        lines += ["", "## Retried rows", "",
                  f"Rows of run {retry['base_run_id']} with outcome "
                  f"{', '.join(retry['outcomes'])}, rerun with the retry resources (Sources: "
                  "`<config> retry`). The counts above use the retry result; the earlier one is "
                  "kept in the prev_* columns of ub-census.csv. Listed: " + ", ".join(
                      f"{c} {n}" for c, n in sorted(retry["listed"].items())) + "; replaced: "
                  + ", ".join(f"{c} {n}" for c, n in sorted(retry["replaced"].items())) + ".",
                  "", "| Config | Harness | Before | Before --jobs / cap GiB | Before peak GiB | "
                  "Before VT s | After | After peak GiB | After VT s |",
                  "| --- | --- | --- | --- | ---: | ---: | --- | ---: | ---: |"]
        for r in sorted((r for r in rows if r.get("prev_outcome")),
                        key=lambda r: (r["config"], r["harness"])):
            lines.append(f"| {r['config']} | `{r['harness'].split('::verify::')[-1]}` | "
                         f"{r['prev_outcome']} | {r['prev_jobs']} / {gib([r['prev_rss_cap_kib']])} "
                         f"| {gib([r['prev_cbmc_peak_rss_kib']])} | "
                         f"{r['prev_verification_time_s']} | {summary_bucket(r)} | "
                         f"{gib([r['cbmc_peak_rss_kib']])} | {r['verification_time_s']} |")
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
            outcome = summary_bucket(r) if r["outcome"] == "OOM" else r["outcome"]
            lines.append(f"| {r['config']} | `{r['harness'].split('::verify::')[-1]}` | "
                         f"{outcome} | {desc[:160]} | {r['failed_location']} | "
                         f"{r['issue_hint']} | {r['verification_time_s']} |")
    lines += ["", "## Above 120 s VT", ""]
    for r in sorted(census, key=lambda r: -float(r["verification_time_s"] or 0)):
        if float(r["verification_time_s"] or 0) > 120:
            lines.append(f"- {r['config']} `{r['harness']}` {r['outcome']} "
                         f"{r['verification_time_s']} s, RSS {r['cbmc_peak_rss_kib']} KiB")
    lines += ["", "## Controls", "", "A mutant matches when it FAILED and every failed check is "
              "of the expected UB class at its marked read line; one read can raise several "
              "such checks.", "",
              "| Invocation | Source | Identity | Root | Outcome | Verdict | Failed | "
              "All failed expected | Failed checks | Location |",
              "| --- | --- | --- | --- | --- | --- | ---: | --- | --- | --- |"]
    for summary in sorted(summaries, key=lambda s: (s["invocation"], s.get("source", ""))):
        for root, v in sorted((summary.get("control") or {}).items()):
            ids = ", ".join(i.split("::")[-1] for i in v.get("failed_ids") or [])
            lines.append(f"| {summary['invocation']} | {summary.get('source', '')} | "
                         f"{'ok' if summary.get('identity_ok') else 'FAILED'} | {root} | "
                         f"{v['outcome']} | {v['verdict']} | {v['n_failed']} | "
                         f"{v.get('all_failed_expected', '')} | {ids} | "
                         f"{v['failed_location']} |")
    pr_rows = [s for s in summaries if s.get("pr_control")]
    if pr_rows:
        lines += ["", "## pr752 controls under kani_smallsort_controls", "",
                  "Not census rows. MATCH: FAILED, and every failed check that is not an "
                  "unsupported construct is the control's expected one.", "",
                  "| Invocation | Identity | Control | Outcome | Verdict | Expected failed | "
                  "Unsupported | Unexpected |", "| --- | --- | --- | --- | --- | ---: | ---: | --- |"]
        for summary in sorted(pr_rows, key=lambda s: s["invocation"]):
            for name, v in sorted(summary["pr_control"].items()):
                unexpected = "; ".join(v.get("unexpected") or []).replace("|", "\\|")
                lines.append(f"| {summary['invocation']} | "
                             f"{'ok' if summary.get('identity_ok') else 'FAILED'} | {name} | "
                             f"{v['outcome']} | {v['verdict']} | {v['n_expected']} | "
                             f"{v['n_unsupported']} | {unexpected[:300]} |")
    lines += ["", "## Invocation problems", ""]
    for problem in problems:
        lines.append(f"- aggregate: {problem}")
    for summary in sorted(summaries, key=lambda s: (s["invocation"], s.get("source", ""))):
        if summary.get("problems"):
            lines.append(f"- {summary['invocation']}: " + "; ".join(summary["problems"]))
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- carry

PREVIOUS_SUMMARY_FILES = (("ub-census.csv", "summary_csv_sha256"),
                          ("aggregate.json", "summary_aggregate_sha256"),
                          ("summaries.json", "summary_summaries_sha256"))
CARRY_FIELDS = ["std_source", "row_origin", "carried_from", "n8_prev_config",
                "n8_prev_outcome", "n8_prev_failed_id", "n8_prev_failed_location",
                "n8_prev_verification_time_s", "n8_prev_kani_commit", "anchor_verdict"]
ANCHOR_NO_RESULT = ("NOT_RUN", "TIMEOUT", "OOM_CAP", "OOM_GUARD", "OOM_OTHER", "CRASH")


def relative_location(loc):
    """`<checkout>/library/...:<line>` -> `library/...:<line>`."""
    if not loc:
        return ""
    path, _, line = loc.rpartition(":")
    if "library/" in path:
        path = "library/" + path.split("library/", 1)[1]
    return f"{path}:{line}"


def map_location(loc, line_map):
    """An old `file:line` at the new head: shifted by the hunks of line_map before it, or
    `file:CHANGED(<old line>)` inside a changed hunk; other files keep their line."""
    rel = relative_location(loc)
    if not rel:
        return rel
    path, _, line = rel.rpartition(":")
    hunks = line_map.get(path)
    if hunks is None or not line.isdigit():
        return rel
    number, offset = int(line), 0
    for old_start, old_count, new_start, new_count in sorted(hunks):
        if old_count == 0:
            if number <= old_start:
                break
            offset = new_start + new_count - (old_start + 1)
        else:
            if number < old_start:
                break
            if number < old_start + old_count:
                return f"{path}:CHANGED({number})"
            offset = new_start + new_count - (old_start + old_count)
    return f"{path}:{number + offset}"


def artifact_root(root, label):
    """Artifacts of one source run under a final-n8.sh / final-with-a.sh output dir:
    reuse/<id>/artifacts for a reused run, in/ for the run named by this-run.json."""
    run_id = label.split()[-1] if label.startswith("run ") else ""
    reused = os.path.join(root, "reuse", run_id, "artifacts")
    if run_id and os.path.isdir(reused):
        return reused
    this = os.path.join(root, "this-run.json")
    if run_id and os.path.exists(this) and str(load_json(this).get("id")) == run_id:
        return os.path.join(root, "in")
    return None


def exported_failed(root, row, line_map=None):
    """The full multiset of failed checks of a census row from its invocation's export.json, as
    sorted [id, class, description, file:line] (old locations moved by line_map), and the
    export's SHA-256. The export must agree with the row: its first failed check is in the set
    and the number of failed checks equals the row's n_failed."""
    base = artifact_root(root, row.get("source", ""))
    if base is None:
        return None, None, f"no artifacts of {row.get('source')!r} under {root}"
    paths = glob.glob(os.path.join(base, "**", row["invocation"], "export.json"), recursive=True)
    if len(paths) != 1:
        return None, None, f"{len(paths)} export.json for {row['invocation']} under {base}"
    try:
        entries = {h["name"]: h for h in load_json(paths[0]).get("harnesses", [])}
    except (ValueError, KeyError) as err:
        return None, None, f"{paths[0]}: {err}"
    entry = entries.get(row["harness"])
    if entry is None:
        return None, None, f"{row['harness']} absent from {paths[0]}"
    items = []
    for prop in entry.get("failed_properties") or []:
        loc = location(prop)
        loc = map_location(loc, line_map) if line_map is not None else relative_location(loc)
        items.append([prop.get("id", ""), prop.get("class", ""), prop.get("description", ""),
                      loc])
    ids = {i[0] for i in items}
    if row.get("failed_id") and row["failed_id"] not in ids:
        return None, None, f"{paths[0]}: first failed {row['failed_id']!r} of the row not in it"
    if str(row.get("n_failed", "")) not in ("", str(len(items))):
        return None, None, f"{paths[0]}: {len(items)} failed checks, the row says {row['n_failed']}"
    return sorted(items), file_sha256(paths[0]), None


def anchor_compare(base, row, old_root, new_root, line_map):
    """MATCH: the same outcome and the same multiset of failed checks (id, class, description,
    file:line after the line map). The first failed check is shown, not compared: Kani does not
    fix the order of failed_properties."""
    was, was_sha, err_old = exported_failed(old_root, base, line_map)
    now, now_sha, err_new = exported_failed(new_root, row)
    info = {"export_sha256": {"previous": was_sha, "this run": now_sha}}
    if err_old or err_new:
        return "NO_SET", [e for e in (err_old, err_new) if e], info
    diff = []
    if summary_bucket(base) != summary_bucket(row):
        diff.append(f"outcome: {summary_bucket(base)!r} -> {summary_bucket(row)!r}")
    rest = list(now)
    for item in was:
        if item in rest:
            rest.remove(item)
        else:
            diff.append(f"missing on this head: {item}")
    diff += [f"extra on this head: {item}" for item in rest]
    info["n_failed"] = len(now)
    if not diff:
        return "MATCH", [], info
    return ("NO_RESULT" if summary_bucket(row) in ANCHOR_NO_RESULT else "MISMATCH"), diff, info


def cmd_carry(args):
    """The N8 summary: this run's rows where it ran (full configs, subset harnesses, controls of
    its Kani, pr752 controls) and the previous census rows everywhere else, each row with
    std_source and row_origin. Anchors are compared by outcome and the full multiset of failed
    checks from both export.json (anchor_compare). Exit 3 when an anchor is not MATCH, 1 on any
    identity problem, else 0."""
    configs = load_configs(HERE)
    rows = load_harnesses(HERE)
    check_harness_list(configs, rows)
    std, prev = configs["std"], configs["std"]["previous"]
    problems, notes = [], []
    prev_names = {r["harness"] for r in load_previous(configs, HERE)}
    names = [r["harness"] for r in rows]
    if not prev_names <= set(names):
        problems.append(f"harnesses of {prev['commit'][:10]} missing on this head: "
                        f"{sorted(prev_names - set(names))[:3]}")
    request = load_json(args.request)
    run = request.get("run") or {}
    subset = run.get("census_subset") or {}
    full = list(run.get("census_configs") or [])
    sub_configs = list(subset.get("configs") or [])
    listed = set(subset_names(subset, rows)) if subset else set()
    anchors = [n for n in names if n in set(subset.get("anchors") or [])]
    if subset:
        problems += check_subset(subset, request, configs, rows)
    # Every file read from the previous summary is pinned in configs.json std.previous: the rows
    # (ub-census.csv), its identity verdict (aggregate.json) and the control verdicts carried
    # from it (summaries.json).
    old_csv = os.path.join(args.old, "ub-census.csv")
    for name, key in PREVIOUS_SUMMARY_FILES:
        path = os.path.join(args.old, name)
        if not os.path.exists(path):
            problems.append(f"{path}: missing")
        elif file_sha256(path) != prev[key]:
            problems.append(f"{path}: SHA-256 differs from configs.json std.previous {key}")
    previous_json = lambda name, empty: (  # noqa: E731 - a missing file is a problem above
        load_json(os.path.join(args.old, name)) if os.path.exists(os.path.join(args.old, name))
        else empty)
    old_meta = previous_json("aggregate.json", {})
    if not old_meta.get("cross_run_ok"):
        problems.append("previous aggregate: cross_run_ok is not true")
    new_meta = load_json(os.path.join(args.new, "aggregate.json"))
    if not new_meta.get("cross_run_ok"):
        problems.append("this aggregate: cross_run_ok is not true: "
                        + "; ".join(new_meta.get("identity_problems") or [])[:400])
    old_rows, new_rows = read_csv(old_csv), read_csv(os.path.join(args.new, "ub-census.csv"))

    def index(items, label):
        out = {}
        for r in items:
            if r["partition"] == "0":
                continue
            key = (r["config"], r["harness"])
            if key in out:
                problems.append(f"{label}: two census rows for {key}")
            out[key] = r
        return out
    old_census, new_census = index(old_rows, "previous"), index(new_rows, "this run")

    line_map = prev["line_map"]
    out, anchors_out, changed = [], [], []
    for config, cfg in configs["configs"].items():
        kani_commit, flags = configs["kani"][cfg["kani"]]["commit"], " ".join(cfg["flags"])
        if config not in full and config not in sub_configs:
            problems.append(f"{config}: neither a full nor a subset config of the run request")
            continue
        for name in names:
            old = old_census.get((config, name))
            if config in full or name in listed:
                row = new_census.get((config, name))
                if row is None:
                    problems.append(f"{config} {name}: no row in this aggregate")
                    continue
                if row.get("identity_ok") not in ("true", "n/a"):
                    problems.append(f"{config} {name}: this run's row failed identity")
                row = dict(row, std_source=std["census_commit"], row_origin="this run",
                           carried_from="")
                prev_cfg = config if old is not None else ""
                if old is None and cfg.get("replaces"):
                    # A config with a new Kani (V2b) has no earlier row of its own; the
                    # comparison columns show the row of the config it replaces.
                    old, prev_cfg = old_census.get((cfg["replaces"], name)), cfg["replaces"]
                if old is not None:
                    row.update(n8_prev_config=prev_cfg, n8_prev_outcome=summary_bucket(old),
                               n8_prev_failed_id=old.get("failed_id", ""),
                               n8_prev_failed_location=map_location(old.get("failed_location",
                                                                            ""), line_map),
                               n8_prev_verification_time_s=old.get("verification_time_s", ""),
                               n8_prev_kani_commit=old.get("kani_commit", ""))
                    if summary_bucket(old) != summary_bucket(row):
                        changed.append(row)
                if config in sub_configs and name in anchors:
                    base = old_census.get((config, name))
                    info = {}
                    if base is None:
                        verdict, diff = "NO_PREVIOUS_ROW", ["no previous row"]
                    elif not (args.old_artifacts and args.new_artifacts):
                        verdict, diff = "NO_SET", ["--old-artifacts and --new-artifacts needed"]
                    else:
                        verdict, diff, info = anchor_compare(base, row, args.old_artifacts,
                                                             args.new_artifacts, line_map)
                    row["anchor_verdict"] = verdict
                    anchors_out.append({"config": config, "harness": name, "verdict": verdict,
                                        "diff": diff, "row": row, "base": base, **info})
                out.append(row)
                continue
            # Carried: the harness is unchanged on this head and the config ran a subset only.
            if name not in prev_names:
                problems.append(f"{config} {name}: new on this head and not rerun")
                continue
            if old is None:
                problems.append(f"{config} {name}: no previous row to carry")
                continue
            bad = [f"{k} {old.get(k)!r}" for k, want in (
                ("std_commit", prev["commit"]), ("kani_commit", kani_commit), ("flags", flags),
                ("identity_ok", "true")) if old.get(k) != want]
            if bad:
                problems.append(f"{config} {name}: previous row has " + ", ".join(bad))
                continue
            out.append(dict(old, std_source=prev["commit"], row_origin="carried",
                            carried_from=f"{old.get('source', '')}, census of "
                            f"{prev['commit'][:10]}"))
    # Controls: this run's (the control jobs of configs.json and the pr752 controls), and the
    # previous control rows of every other Kani that this census still uses, unchanged.
    for r in new_rows:
        if r["partition"] == "0":
            out.append(dict(r, std_source=r.get("std_commit", ""), row_origin="this run",
                            carried_from=""))
    controls_kani = set(configs["controls"]["jobs"])
    for r in old_rows:
        if r["partition"] != "0" or r["kani"] not in configs["kani"] or r["kani"] in controls_kani:
            continue
        if (r.get("std_commit"), r.get("kani_commit")) != (
                prev["control_commit"], configs["kani"][r["kani"]]["commit"]):
            problems.append(f"previous control {r['invocation']} {r['harness']}: Std "
                            f"{r.get('std_commit')} Kani {r.get('kani_commit')}")
            continue
        out.append(dict(r, std_source=r.get("std_commit", ""), row_origin="carried",
                        carried_from=f"{r.get('source', '')}, overlay of {prev['commit'][:10]}"))
    if args.baseline_a:
        with open(args.baseline_a, encoding="utf-8", newline="") as handle:
            base_a = {rec["harness"]: rec for rec in csv.DictReader(handle, delimiter="\t")}
        for r in out:
            a = base_a.get(r["harness"], {})
            r["a_outcome"], r["a_verification_time_s"] = (a.get("outcome", ""),
                                                          a.get("verification_time_s", ""))
    std_part = {r["harness"]: r.get("std_partition", "") for r in new_rows
                if r["partition"] != "0" and r.get("std_partition")}
    for r in out:
        if r["partition"] != "0" and std_part.get(r["harness"]):
            r["std_partition"] = std_part[r["harness"]]

    old_summaries = previous_json("summaries.json", [])
    new_summaries = load_json(os.path.join(args.new, "summaries.json"))
    summaries = [dict(s, carried=False) for s in new_summaries] + [
        dict(s, carried=True) for s in old_summaries
        if s.get("control") and s.get("kani") not in controls_kani
        and s.get("kani") in configs["kani"]]
    mismatched = [a for a in anchors_out if a["verdict"] != "MATCH"]
    os.makedirs(args.out, exist_ok=True)
    fields = list(dict.fromkeys(list(new_rows[0].keys() if new_rows else []) + CSV_FIELDS +
                                ["source", "identity_ok", "std_partition", "a_outcome",
                                 "a_verification_time_s"] + PREV_FIELDS + CARRY_FIELDS))
    with open(os.path.join(args.out, "ub-census.csv"), "w", encoding="utf-8",
              newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in sorted(out, key=lambda r: (r["partition"] == "0", r["config"], r["harness"],
                                              r.get("invocation", ""))):
            writer.writerow({k: row.get(k, "") for k in fields})
    meta = {"schema": "ch8-ub-census-carry-v1", "proof_credit": "NONE",
            "std": std["census_commit"], "previous_std": prev["commit"],
            "previous_summary_csv_sha256": prev["summary_csv_sha256"],
            "previous_summary_aggregate_sha256": prev["summary_aggregate_sha256"],
            "previous_summary_summaries_sha256": prev["summary_summaries_sha256"],
            "previous_harnesses_sha256": prev["harnesses_sha256"],
            "harnesses_sha256": file_sha256(os.path.join(HERE, "harnesses.tsv")),
            "full_configs": full, "subset_configs": sub_configs, "subset": sorted(listed),
            "rows": {c: {"this run": sum(r["config"] == c and r["row_origin"] == "this run"
                                         and r["partition"] != "0" for r in out),
                         "carried": sum(r["config"] == c and r["row_origin"] == "carried"
                                        and r["partition"] != "0" for r in out)}
                     for c in configs["configs"]},
            "anchor_criterion": "same outcome and the same multiset of failed checks (id, class, "
                                "description, file:line after the line map) from both "
                                "export.json; the first failed check is shown, not compared",
            "anchors": [{k: a.get(k) for k in ("config", "harness", "verdict", "diff",
                                               "export_sha256", "n_failed")}
                        for a in anchors_out],
            "anchors_ok": not mismatched, "problems": problems, "notes": notes,
            "ok": not problems and not mismatched}
    write_json(os.path.join(args.out, "carry.json"), meta)
    write_json(os.path.join(args.out, "summaries.json"), summaries)
    with open(os.path.join(args.out, "SUMMARY.md"), "w", encoding="utf-8") as handle:
        handle.write(render_carry(out, summaries, meta, anchors_out, changed, configs))
    print(json.dumps({"rows": meta["rows"], "anchors_ok": meta["anchors_ok"],
                      "problems": len(problems)}, sort_keys=True))
    for problem in problems:
        print(f"carry: {problem}", file=sys.stderr)
    for a in mismatched:
        print(f"carry: anchor {a['config']} {a['harness']} {a['verdict']}: {a['diff']}",
              file=sys.stderr)
    return 3 if mismatched else 1 if problems else 0


def render_carry(rows, summaries, meta, anchors, changed, configs):
    census = [r for r in rows if r["partition"] != "0"]
    short = lambda name: name.split("::verify::")[-1]  # noqa: E731
    lines = [f"# SmallSort UB census on the N8 head {meta['std'][:10]}", "",
             "Diagnostic, proof_credit=NONE. Each config has one row per harness of "
             f"harnesses.tsv ({configs['std']['harness_count']}). `this run`: measured on "
             f"{meta['std'][:10]}. `carried`: the row of the census of {meta['previous_std'][:10]}"
             " for a harness whose checked code did not change; its std_source column names "
             "that commit. OOM_CAP is the census RSS cap of that row (rss_cap_kib).", "",
             "| Config | Kani | Rows this run | Rows carried | " + " | ".join(SUMMARY_COLUMNS)
             + " | VT sum s |",
             "| --- | --- | ---: | ---: | " + " | ".join("---:" for _ in SUMMARY_COLUMNS)
             + " | ---: |"]
    for config in configs["configs"]:
        sel = [r for r in census if r["config"] == config]
        lines.append(f"| {config} | {configs['configs'][config]['kani']} | "
                     f"{meta['rows'][config]['this run']} | {meta['rows'][config]['carried']} | "
                     + " | ".join(str(sum(summary_bucket(r) == c for r in sel))
                                  for c in SUMMARY_COLUMNS)
                     + f" | {sum(float(r['verification_time_s'] or 0) for r in sel):.1f} |")
    lines += ["", "## Carry checks", ""]
    if meta["problems"]:
        lines += ["FAILED:"] + [f"- {p}" for p in meta["problems"]]
    else:
        lines.append(f"OK: the previous summary has SHA-256 {meta['previous_summary_csv_sha256']}"
                     f" (aggregate.json {meta['previous_summary_aggregate_sha256']}, "
                     f"summaries.json {meta['previous_summary_summaries_sha256']}) and passed "
                     "its cross-run identity; the previous harness list has SHA-256 "
                     f"{meta['previous_harnesses_sha256']} and is contained in this one "
                     f"({meta['harnesses_sha256']}); every carried row names Std "
                     f"{meta['previous_std'][:10]}, the Kani commit and flags of its config and "
                     "passed identity; every harness new on this head was rerun.")
    lines += ["", "## Anchors", "", "Unchanged harnesses rerun on this head. MATCH: the same "
              "outcome and the same multiset of failed checks (id, class, description, file:line "
              "after the line map of configs.json), read from the export.json of both runs. The "
              "first failed check is shown, not compared. Anything else stops the comparison.",
              "", "| Config | Harness | Verdict | Before | After | Failed checks | First failed "
              "check (this head) | Location | VT before s | VT after s | Properties before / "
              "after |", "| --- | --- | --- | --- | --- | ---: | --- | --- | ---: | ---: | --- |"]
    for a in anchors:
        r, b = a["row"], a["base"] or {}
        lines.append(f"| {a['config']} | `{short(a['harness'])}` | {a['verdict']} | "
                     f"{summary_bucket(b) if b else ''} | {summary_bucket(r)} | "
                     f"{a.get('n_failed', '')} | "
                     f"{r.get('failed_id', '')[:90]} | {relative_location(r.get('failed_location'))}"
                     f" | {b.get('verification_time_s', '')} | {r.get('verification_time_s', '')}"
                     f" | {b.get('n_properties', '')} / {r.get('n_properties', '')} |")
        for d in a["diff"]:
            lines.append(f"|  | | | | | | {d[:200].replace('|', '/')} | | | | |")
    lines += ["", "## Rows measured on this head", "",
              "| Config | Harness | Role | Before | After | First failed check | Location | VT s |"
              " Peak GiB |", "| --- | --- | --- | --- | --- | --- | --- | ---: | ---: |"]
    for r in sorted((r for r in census if r["row_origin"] == "this run" and r.get("role")),
                    key=lambda r: (r["config"], r["role"], r["harness"])):
        lines.append(f"| {r['config']} | `{short(r['harness'])}` | {r['role']} | "
                     f"{r.get('n8_prev_outcome', '')} | {summary_bucket(r)} | "
                     f"{(r.get('failed_id', '') + ' ' + r.get('failed_description', ''))[:120]}"
                     .replace("|", "/") + f" | {relative_location(r.get('failed_location'))} | "
                     f"{r.get('verification_time_s', '')} | {gib([r.get('cbmc_peak_rss_kib')])} |")
    lines += ["", "## Outcome changes against the previous census", "",
              "Rows of this run whose outcome differs from the row of the same harness in the "
              "previous census (for a full config with a new Kani: the config it replaces).", "",
              "| Config | Was config | Harness | Before | After | VT before s | VT after s |",
              "| --- | --- | --- | --- | --- | ---: | ---: |"]
    for r in sorted(changed, key=lambda r: (r["config"], r["harness"])):
        lines.append(f"| {r['config']} | {r['n8_prev_config']} | `{short(r['harness'])}` | "
                     f"{r['n8_prev_outcome']} | {summary_bucket(r)} | "
                     f"{r['n8_prev_verification_time_s']} | {r['verification_time_s']} |")
    lines += ["", "## Controls", "", "| Invocation | Origin | Root | Outcome | Verdict | "
              "Failed checks | Location |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for s in sorted(summaries, key=lambda s: (s["invocation"], s.get("source", ""))):
        for root, v in sorted((s.get("control") or {}).items()):
            ids = ", ".join(i.split("::")[-1] for i in v.get("failed_ids") or [])
            lines.append(f"| {s['invocation']} | {'carried' if s.get('carried') else 'this run'}"
                         f" | {root} | {v['outcome']} | {v['verdict']} | {ids} | "
                         f"{relative_location(v.get('failed_location'))} |")
    for s in sorted(summaries, key=lambda s: s["invocation"]):
        for name, v in sorted((s.get("pr_control") or {}).items()):
            lines.append(f"| {s['invocation']} | this run | {name} | {v['outcome']} | "
                         f"{v['verdict']} | {v['n_expected']} expected, {v['n_unsupported']} "
                         f"unsupported | {relative_location(v.get('failed_location'))} |")
    lines += ["", "## Not VERIFIED", "", "| Config | Origin | Harness | Outcome | First failed "
              "check | Location | VT s |", "| --- | --- | --- | --- | --- | --- | ---: |"]
    for r in sorted(census, key=lambda r: (r["config"], r["harness"])):
        if r["outcome"] != "VERIFIED":
            desc = (r["failed_id"] + " " + r["failed_description"]).strip().replace("|", "\\|")
            lines.append(f"| {r['config']} | {r['row_origin']} | `{short(r['harness'])}` | "
                         f"{summary_bucket(r)} | {desc[:160]} | "
                         f"{relative_location(r['failed_location'])} | "
                         f"{r['verification_time_s']} |")
    return "\n".join(lines) + "\n"


def cmd_replay_argv(args):
    """The CBMC call of the crash-diagnosis target, as the shim recorded it in cbmc-rss.jsonl:
    its goto binary and argv, and how that CBMC ended under Kani. The replay drops only
    --json-ui (CBMC then prints plain text) and is worth running only when the CBMC under Kani
    ended on its own: not killed by the census cap, the memguard or the harness timeout (no end
    record). Writes --json-out; exits 0 also when no replay is due."""
    out_dir = os.path.abspath(args.out)
    request = load_json(os.path.join(out_dir, "request.json"))
    diag = request.get("crash_diag")
    require(isinstance(diag, dict), "request.json is not a crash diagnosis")
    target = diag["target"]
    mapping = metadata_map(args.metadata_root)
    starts, ends, guarded = [], [], False
    for path in (os.path.join(out_dir, "cbmc-rss.jsonl"), os.path.join(out_dir,
                                                                       "memguard.jsonl")):
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                if not rec.get("goto") or mapping.get(goto_key(rec["goto"])) != target:
                    continue
                if rec.get("event") == "start":
                    starts.append(rec)
                elif rec.get("event") == "end":
                    ends.append(rec)
                elif rec.get("event") == "memguard_kill":
                    guarded = True
    result = {"target": target, "goto": None, "argv": None, "kani_cbmc": None,
              "replay": False, "reason": ""}
    if len(starts) != 1:
        result["reason"] = f"{len(starts)} CBMC start records for the target"
    elif "argv" not in starts[0]:
        result["reason"] = "the shim recorded no argv"
    else:
        argv = list(starts[0]["argv"])
        result["goto"] = starts[0]["goto"]
        end = ends[0] if len(ends) == 1 else None
        result["kani_cbmc"] = None if end is None else {
            k: end.get(k) for k in ("exit", "signal", "capped", "wall_s", "maxrss_kib",
                                    "vmpeak_kib")}
        if argv.count("--json-ui") != 1 or argv[-1] != "--json-ui":
            result["reason"] = "argv does not end with one --json-ui"
        elif argv.count(starts[0]["goto"]) != 1:
            result["reason"] = "the goto binary is not exactly once in argv"
        else:
            result["argv"] = argv[:-1]
            if not diag.get("replay"):
                result["reason"] = "run.crash_diag.replay is false"
            elif end is None:
                result["reason"] = "no end record: the harness timeout killed CBMC"
            elif guarded:
                result["reason"] = "the memguard killed CBMC"
            elif end.get("capped"):
                result["reason"] = "the census RSS cap killed CBMC"
            else:
                result["replay"] = True
                result["reason"] = (f"CBMC under Kani ended on its own with exit "
                                    f"{end.get('exit')}")
    write_json(args.json_out, result)
    print(json.dumps({k: result[k] for k in ("target", "goto", "replay", "reason")},
                     sort_keys=True))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--config", required=True)
    p.add_argument("--partition", type=int, default=0)
    p.add_argument("--shard", type=int, default=1)
    p.add_argument("--retry-shard", type=int, default=None,
                   help="prepare retry job <config>-r<k> from --request's run.census_retry")
    p.add_argument("--subset-shard", type=int, default=None,
                   help="prepare subset job <config>-s<k> from --request's run.census_subset")
    p.add_argument("--pr-controls", action="store_true",
                   help="prepare <config>-prc, the pr752 controls of configs.json under their cfg")
    p.add_argument("--layout-job", default=None,
                   help="prepare census job <id> of the census layout file of configs.json")
    p.add_argument("--crash-diag", action="store_true",
                   help="prepare <config>-d1, the crash diagnosis of --request's run.crash_diag")
    p.add_argument("--request", default="", help="RUN-REQUEST.json, for --retry-shard, "
                   "--subset-shard, --pr-controls and --crash-diag")
    p.add_argument("--std", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_prepare)
    p = sub.add_parser("kani-env")
    p.add_argument("--std", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_kani_env)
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
    p.add_argument("--github-output", default="")
    p.set_defaults(func=cmd_gate)
    p = sub.add_parser("stamp")
    p.set_defaults(func=cmd_stamp)
    p = sub.add_parser("memguard")
    p.add_argument("--out", required=True)
    p.add_argument("--min-available-kib", type=int, default=0)
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--tsv-every", type=float, default=5.0)
    p.add_argument("--print-every", type=float, default=60.0)
    p.add_argument("--once", action="store_true")
    p.set_defaults(func=cmd_memguard)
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
    p.add_argument("--request", default="", help="RUN-REQUEST.json: select by run/reuse and "
                   "check cross-run identity")
    p.add_argument("--reuse-root", default="", help="<run_id>/artifacts and <run_id>/run.json "
                   "of each reused run")
    p.add_argument("--run-id", default="", help="this run's id, for the source labels")
    p.set_defaults(func=cmd_aggregate)
    p = sub.add_parser("carry")
    p.add_argument("--new", required=True, help="aggregate output of this run")
    p.add_argument("--old", required=True, help="final summary dir of the previous census")
    p.add_argument("--request", required=True, help="RUN-REQUEST.json of this run")
    p.add_argument("--baseline-a", default="", help="a.tsv of this head, for every row")
    p.add_argument("--old-artifacts", default="", help="output dir of final-with-a.sh for the "
                   "previous census (in/, reuse/<id>/artifacts, this-run.json): anchor exports")
    p.add_argument("--new-artifacts", default="", help="output dir of final-n8.sh (in/, "
                   "this-run.json): anchor exports of this run")
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_carry)
    p = sub.add_parser("replay-argv")
    p.add_argument("--out", required=True, help="the crash-diagnosis invocation dir")
    p.add_argument("--metadata-root", default="")
    p.add_argument("--json-out", required=True)
    p.set_defaults(func=cmd_replay_argv)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except CensusError as err:
        print(f"census: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

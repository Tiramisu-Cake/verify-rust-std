#!/usr/bin/python3 -I
"""Synthetic tests for the UB census tooling. No cargo, rustc, Kani or CBMC is run."""

import csv
import glob
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import census  # noqa: E402

PIN = "87c87010eda7797d7fa14033ca68bcbe17184a63"

# The committed configs.json names the MAIN4 census (A4, V4 and U4 on Kani main, each on all
# 255 in the jobs of layout-main4.tsv); the committed RUN-REQUEST.json is the CRASH6 diagnosis
# run on top of it (Crash6Tests), and the reviewed MAIN4 request of 9a9c9fd344 is kept byte for
# byte in previous/main4/RUN-REQUEST.json for Main4Tests. The mechanism tests below (subset,
# retry, reuse, carry, pr752 controls for several configs, validity controls) were written
# against the N8 configs, which exercise every code path of census.py without a layout; they
# run against byte copies of the N8 files of W8d c17e9209c9 in previous/n8/. Main4Tests checks
# the committed MAIN4 files and the layout, discovery-Kani and per-root marker paths added for
# them.
N8_DIR = os.path.join(HERE, "previous", "n8")
_N8_ACTIVE = [False]
_LOAD_CONFIGS = census.load_configs


def cfg_src(name):
    """configs.json and RUN-REQUEST.json of the active fixture; every other file from HERE."""
    if _N8_ACTIVE[0] and name in ("configs.json", "RUN-REQUEST.json"):
        return os.path.join(N8_DIR, name)
    return os.path.join(HERE, name)


def _n8_load_configs(root=None):
    return _LOAD_CONFIGS(N8_DIR if root is None or root == HERE else root)


def _n8_enter():
    _N8_ACTIVE[0] = True
    census.load_configs = _n8_load_configs


def _n8_exit():
    _N8_ACTIVE[0] = False
    census.load_configs = _LOAD_CONFIGS


def n8_fixture(cls):
    """Run a TestCase class with census.load_configs reading previous/n8/configs.json (unless a
    test passes its own directory) and cfg_src naming the N8 files."""
    own_setup = cls.__dict__.get("setUpClass")
    own_teardown = cls.__dict__.get("tearDownClass")

    def setup(klass):
        _n8_enter()
        try:
            if own_setup is not None:
                own_setup.__func__(klass)
        except BaseException:
            _n8_exit()
            raise

    def teardown(klass):
        try:
            if own_teardown is not None:
                own_teardown.__func__(klass)
        finally:
            _n8_exit()

    cls.setUpClass = classmethod(setup)
    cls.tearDownClass = classmethod(teardown)
    return cls


def write(path, text, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    os.chmod(path, mode)


def fake_std(root, pin=PIN, control=True):
    write(os.path.join(root, "tool_config", "kani-version.toml"),
          f'# comment\n\n[kani]\ncommit = "{pin}"\n')
    if control:
        src = os.path.join(os.path.dirname(HERE), "library", "core", "src", "slice", "sort",
                           "shared", "smallsort", "ub_census.rs")
        dst = os.path.join(root, census.load_configs()["std"]["control_file"])
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy(src, dst)
    return root


def export_entry(name, kind="COMPLETED", verdict="SUCCESS", failed=(), vt=1.5, covers=2):
    entry = {"name": name, "outcome": {"kind": kind}, "resources": {"verification_time_s": vt},
             "failed_properties": list(failed), "n_properties": 10,
             "covers": {"total": covers, "satisfied": ["c"] * covers}}
    if kind == "COMPLETED":
        entry["outcome"]["verdict"] = verdict
    return entry


def export_doc(req, entries, **over):
    """A well-formed export.json for this request (fields collect checks)."""
    features = ["export-json", "unstable-options", "function-contracts"] + [
        req["flags"][i + 1] for i, f in enumerate(req["flags"]) if f == "-Z"]
    doc = {"kani_commit": req["kani"]["commit"], "kani_commit_dirty": False,
           "enabled_unstable_features": sorted(features), "harness_timeout_s": 600.0,
           "configuration": {"cbmc_args": ["--object-bits", "12"]},
           "harness_selection": {"matched_count": len(entries), "unmatched_filters": []},
           "wall_time_s": 99.0, "harnesses": entries}
    doc.update(over)
    return doc


def prop(pid, cls, desc, file="library/core/src/x.rs", line="1"):
    return {"id": pid, "class": cls, "description": desc, "file": file, "line": line,
            "status": "FAILURE"}


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.std = fake_std(os.path.join(self.tmp, "std"))
        self.configs = census.load_configs()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def prepare(self, config, partition, shard=1):
        out = os.path.join(self.tmp, f"{config}-p{partition}s{shard}")
        rc = census.main(["prepare", "--config", config, "--partition", str(partition),
                          "--shard", str(shard), "--std", self.std, "--out", out])
        self.assertEqual(rc, 0)
        return out, census.load_json(os.path.join(out, "request.json"))

    def test_harness_list(self):
        rows = census.load_harnesses()
        census.check_harness_list(self.configs, rows)
        kinds = [r["kind"] for r in rows]
        self.assertEqual((kinds.count("standard-harnesses"), kinds.count("contract-harnesses")),
                         (187, 68))
        names = {r["harness"] for r in rows}
        for n7 in ("u8", "u64"):
            self.assertIn("slice::sort::shared::smallsort::verify::merge::"
                          f"fallback_sorted_permutation_{n7}_n7", names)
        # The N8 head adds exactly the seven leaves and the composition to the previous 247.
        previous = census.load_previous(self.configs)
        old = {r["harness"]: r["kind"] for r in previous}
        new = {r["harness"]: r["kind"] for r in rows if r["harness"] not in old}
        prefix = "slice::sort::shared::smallsort::verify::fallback_n8::"
        self.assertEqual(new, dict({prefix + f"n8_leaf_r{r}_check": "contract-harnesses"
                                    for r in range(1, 8)},
                                   **{prefix + "n8_fallback_original": "standard-harnesses"}))
        self.assertTrue(all(old[r["harness"]] == r["kind"] for r in rows if r["harness"] in old))
        self.assertEqual(census.PREVIOUS_LIST,
                         self.configs["std"]["previous"]["harnesses_file"])

    def test_partitions_and_shards_cover_all_once_for_every_config(self):
        rows = census.load_harnesses()
        total = len(rows)
        shards = self.configs["census"]["shards"]
        self.assertEqual(shards, 3)
        for config in self.configs["configs"]:
            seen = []
            for part in range(1, self.configs["census"]["partitions"] + 1):
                for shard in range(1, shards + 1):
                    _, req = self.prepare(config, part, shard)
                    self.assertEqual(req["invocation"], f"{config}-p{part}s{shard}")
                    self.assertEqual((req["partition"], req["shard"], req["shards"]),
                                     (part, shard, shards))
                    seen += [h["harness"] for h in req["harnesses"]]
                    # Shards split the standard partition; they never move a harness across.
                    part_names = [r["harness"] for r in census.partition_rows(rows, part, 4)]
                    self.assertTrue(set(h["harness"] for h in req["harnesses"]) <=
                                    set(part_names))
            self.assertEqual(len(seen), total)
            self.assertEqual(len(set(seen)), total)
        sizes = [len(self.prepare("V2b", p, s)[1]["harnesses"]) for p in range(1, 5)
                 for s in (1, 2, 3)]
        self.assertEqual(sizes, [22, 21, 21, 22, 21, 21, 22, 21, 21, 21, 21, 21])
        plan = census.census_plan(self.configs, rows, ["V2b"])
        self.assertEqual(len(plan), 12)
        self.assertEqual(max(len(j["harnesses"]) for j in plan), 22)

    def test_resources_in_request(self):
        out, req = self.prepare("V2b", 3, 2)
        census_cfg = self.configs["census"]
        self.assertEqual((req["jobs"], req["rss_cap_kib"], req["memguard_min_available_kib"]),
                         (1, 13 * 1024 * 1024, 1024 * 1024))
        self.assertIn("--jobs=1", req["kani_args"])
        self.assertLessEqual(req["jobs"] * req["rss_cap_kib"],
                             census_cfg["runner_cap_budget_single_kib"])
        # The worst V2b shard (22 harnesses, all at the 600 s timeout, one at a time) fits the
        # 260-minute run step with room for setup; the pr752 controls have their own 50 minutes.
        worst = 22 * census.timeout_seconds(req["harness_timeout"]) / 60
        self.assertEqual(worst, 220)
        self.assertLess(worst + 15, 260)
        bad = json.loads(json.dumps(self.configs))
        bad["census"]["rss_cap_kib"] = 13 * 1024 * 1024 + 1
        tmp = os.path.join(self.tmp, "cfg")
        os.makedirs(tmp)
        census.write_json(os.path.join(tmp, "configs.json"), bad)
        with self.assertRaises(census.CensusError):
            census.load_configs(tmp)

    def test_argv_shape(self):
        out, req = self.prepare("V1", 2)
        args = open(os.path.join(out, "kani-args.txt"), encoding="utf-8").read().splitlines()
        self.assertEqual(args, req["kani_args"])
        n = len(req["harnesses"])
        self.assertEqual(args[0:2 * n:2], ["--harness"] * n)
        self.assertEqual(args[1:2 * n:2], [h["harness"] for h in req["harnesses"]])
        self.assertEqual(args[2 * n:], ["--exact", "--jobs=1", "--output-format=terse",
                                        "-Z", "valid-value-checks", "--harness-timeout", "600s",
                                        "-Z", "export-json", "--export-json",
                                        os.path.join(out, "export.json"), "--output-into-files"])
        env = open(os.path.join(out, "env.sh"), encoding="utf-8").read()
        self.assertIn("KANI_REPO_URL=https://github.com/Tiramisu-Cake/kani.git", env)
        toml = open(os.path.join(out, "kani-version.toml"), encoding="utf-8").read()
        self.assertIn('commit = "4caf097d845ae8b859a18c4327b3694efd6f743a"', toml)
        # run-kani.sh reads the commit with this exact grep/sed pair.
        sed = subprocess.run(["bash", "-c", "grep '^commit *=' \"$1\" | "
                              "sed 's/^commit *= *\"\\(.*\\)\"/\\1/'", "_",
                              os.path.join(out, "kani-version.toml")],
                             capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(sed, "4caf097d845ae8b859a18c4327b3694efd6f743a")

    def test_pin_configs_use_std_toml_and_check_it(self):
        out, req = self.prepare("U", 1)
        self.assertEqual(open(os.path.join(out, "env.sh")).read(), "")
        self.assertIn("-Z", req["kani_args"])
        self.assertIn("uninit-checks", req["kani_args"])
        bad = fake_std(os.path.join(self.tmp, "bad"), pin="0" * 40, control=False)
        rc = census.main(["prepare", "--config", "V0", "--partition", "1", "--std", bad,
                          "--out", os.path.join(self.tmp, "bad-out")])
        self.assertEqual(rc, 2)

    def test_control_invocations_and_markers(self):
        out = os.path.join(self.tmp, "ctl")
        for kani, ids in (("v2b", ["v2b-off", "v2b-V2b"]),):
            self.assertEqual(census.main(["control", "--kani", kani, "--std", self.std,
                                          "--out", out + kani]), 0)
            got = open(os.path.join(out + kani, "invocations.txt")).read().split()
            self.assertEqual(got, ids)
            for inv in ids:
                req = census.load_json(os.path.join(out + kani, inv, "request.json"))
                on = not inv.endswith("-off")
                self.assertEqual(bool(req["flags"]), on)
                classes = {h["class"] for h in req["harnesses"]}
                if on:
                    want = census.load_configs()["configs"][req["config"]]["ub_class"]
                    self.assertEqual(classes, {want})
        req = census.load_json(os.path.join(out + "v2b", "v2b-V2b", "request.json"))
        self.assertEqual((req["std_commit"], req["std_tree"]),
                         (self.configs["std"]["control_commit"],
                          self.configs["std"]["control_tree"]))
        for kani in ("pin", "v1", "u2"):
            self.assertNotEqual(census.main(["control", "--kani", kani, "--std", self.std,
                                             "--out", out + kani]), 0)
        text = open(os.path.join(self.std, req["control_file"])).read().splitlines()
        for ub_class, line in req["read_lines"].items():
            self.assertIn("ub-census-read: " + ("valid" if ub_class == "validity" else "uninit"),
                          text[line - 1])
            self.assertIn("unsafe { *", text[line - 1])


class ClassifyTests(unittest.TestCase):
    hints = census.load_hints()

    def test_outcomes(self):
        c = census.classify
        self.assertEqual(c(export_entry("h"), {}, self.hints)["outcome"], "VERIFIED")
        real = prop("f.assertion.1", "assertion", "boom")
        uns = prop("g.unsupported_construct.1", "unsupported_construct",
                   "Kani currently doesn't support checking validity of `copy_nonoverlapping` "
                   "for `*const char`")
        row = c(export_entry("h", verdict="FAILURE", failed=[uns, real]), {}, self.hints)
        self.assertEqual((row["outcome"], row["failed_id"], row["n_failed_unsupported"]),
                         ("FAILED", "f.assertion.1", 1))
        row = c(export_entry("h", verdict="FAILURE", failed=[uns]), {}, self.hints)
        self.assertEqual((row["outcome"], row["issue_hint"]), ("UNSUPPORTED", "HINT:kani#3762"))
        self.assertEqual(c(export_entry("h", kind="TIMEOUT"), {}, self.hints)["outcome"],
                         "TIMEOUT")
        row = c(export_entry("h", kind="OUT_OF_MEMORY"), {"capped": True}, self.hints)
        self.assertEqual((row["outcome"], row["oom_source"]), ("OOM", "CENSUS_RSS_CAP"))
        row = c(export_entry("h", kind="OUT_OF_MEMORY"), {}, self.hints)
        self.assertEqual(row["oom_source"], "CBMC_OR_KERNEL")
        crash = export_entry("h", kind="CRASHED")
        crash["outcome"]["message"] = "CBMC failed with status 6"
        row = c(crash, {}, self.hints)
        self.assertEqual((row["outcome"], row["failed_description"]),
                         ("CRASH", "CBMC failed with status 6"))

    def test_hints(self):
        def hint(pid, cls, desc):
            return census.hint_for([prop(pid, cls, desc)], self.hints)
        self.assertEqual(hint("x.unsupported_construct.1", "unsupported_construct",
                              "Kani currently doesn't support checking memory initialization "
                              "for pointers to `std::mem::MaybeUninit<u8>. reason"),
                         "HINT:kani#5151")
        self.assertEqual(hint("std::ptr::read::<usize>.safety_check.1", "safety_check",
                              "Undefined Behavior: Reading from an uninitialized pointer"),
                         "HINT:kani5196-ITER (comment draft, related kani#5229)")
        self.assertEqual(hint("x.unsupported_construct.2", "unsupported_construct",
                              "Kani currently doesn't support checking validity of `cast` for "
                              "`*mut [char; 4]`"), "HINT:kani#5233")
        self.assertEqual(hint("y.assertion.3", "assertion", "something new"), "UNCLASSIFIED")

    def test_regular_output_fallback(self):
        text = textwrap.dedent("""\
            RESULTS:
            Check 1: f.assertion.1
            \t - Status: SUCCESS
            \t - Description: "ok"
            \t - Location: library/core/src/a.rs:3:5 in function f

            Check 2: g.safety_check.4
            \t - Status: FAILURE
            \t - Description: "Undefined Behavior: invalid value of type `char`"
            \t - Location: library/core/src/slice/sort/shared/smallsort/ub_census.rs:71:26 in function h

            Check 3: h.cover.1
            \t - Status: SATISFIED
            \t - Description: "cover reached"

            SUMMARY:
             ** 1 of 2 failed

            VERIFICATION:- FAILED
            Verification Time: 21.39s
            """).replace("\\t", "\t")
        entry = census.parse_regular_output(text)
        row = census.classify(entry, {}, self.hints)
        self.assertEqual((row["outcome"], row["failed_id"], row["verification_time_s"]),
                         ("FAILED", "g.safety_check.4", 21.39))
        self.assertEqual(entry["failed_properties"][0]["line"], "71")
        self.assertEqual(row["covers_satisfied"], 1)
        self.assertEqual(census.parse_regular_output("CBMC timed out. x")["outcome"]["kind"],
                         "TIMEOUT")
        for text in ("\nCBMC failed with status 139\nVERIFICATION:- FAILED\n",
                     "\nCBMC did not finish reporting its results (exit status 10)\n"
                     "VERIFICATION:- FAILED\nCBMC's output ended before ...\n"):
            row = census.classify(census.parse_regular_output(text), {}, self.hints)
            self.assertEqual(row["outcome"], "CRASH", text)
            self.assertTrue(row["failed_description"].startswith("CBMC "))
        empty = census.parse_regular_output("VERIFICATION:- FAILED\nVerification Time: 1s\n")
        self.assertEqual(census.classify(empty, {}, self.hints)["outcome"], "FAILED_NO_CHECK")
        ok = census.parse_regular_output("VERIFICATION:- SUCCESSFUL\nVerification Time: 2s\n")
        self.assertEqual(census.classify(ok, {}, self.hints)["outcome"], "VERIFIED")


class CollectTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.std = fake_std(os.path.join(self.tmp, "std"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def make(self, config="V1", partition=1, harness_entries=None, export=True, kani_ok=True,
             export_over=None):
        out = os.path.join(self.tmp, "out")
        census.main(["prepare", "--config", config, "--partition", str(partition),
                     "--std", self.std, "--out", out])
        req = census.load_json(os.path.join(out, "request.json"))
        names = [h["harness"] for h in req["harnesses"]]
        entries = harness_entries(names) if harness_entries else [export_entry(n) for n in names]
        if export:
            census.write_json(os.path.join(out, "export.json"),
                              export_doc(req, entries, **(export_over or {})))
        census.write_json(os.path.join(out, "kani.json"), {
            "head": req["kani"]["commit"] if kani_ok else "f" * 40, "tree": req["kani"]["tree"]})
        census.write_json(os.path.join(out, "std.json"),
                          {"head": req["std_commit"], "tree": req["std_tree"]})
        meta_dir = os.path.join(self.tmp, "target", "kani_verify_std", "x")
        os.makedirs(meta_dir, exist_ok=True)
        census.write_json(os.path.join(meta_dir, "core.kani-metadata.json"), {"proof_harnesses": [
            {"pretty_name": n, "goto_file": f"/w/core-1_{i}.symtab.out"}
            for i, n in enumerate(names)]})
        with open(os.path.join(out, "cbmc-rss.jsonl"), "w") as log:
            log.write(json.dumps({"event": "start", "goto": None}) + "\n")
            log.write(json.dumps({"event": "end", "goto": "/w/core-1_0.out", "maxrss_kib": 1234,
                                  "wall_s": 2.5, "capped": False}) + "\n")
            log.write(json.dumps({"event": "beat", "goto": "/w/core-1_1.out",
                                  "hwm_kib": 777}) + "\n")
        return out, names

    def collect(self, out):
        self.assertEqual(census.main(["collect", "--out", out, "--metadata-root",
                                      os.path.join(self.tmp, "target")]), 0)
        rows = list(csv.DictReader(open(os.path.join(out, "results.csv"))))
        return rows, census.load_json(os.path.join(out, "summary.json"))

    def test_complete_run(self):
        out, names = self.make()
        rows, summary = self.collect(out)
        self.assertEqual(len(rows), len(names))
        self.assertTrue(summary["identity_ok"])
        self.assertEqual(summary["counts"]["VERIFIED"], len(names))
        self.assertEqual((rows[0]["cbmc_peak_rss_kib"], rows[0]["rss_source"],
                          rows[0]["cbmc_wall_s"]), ("1234", "RU_MAXRSS", "2.5"))
        self.assertEqual((rows[1]["cbmc_peak_rss_kib"], rows[1]["rss_source"]),
                         ("777", "BEAT_LOWER_BOUND"))
        self.assertEqual(rows[2]["rss_source"], "NONE")
        self.assertEqual(list(rows[0].keys()), census.CSV_FIELDS)

    def test_missing_harness_and_identity(self):
        out, names = self.make(harness_entries=lambda n: [export_entry(x) for x in n[1:]],
                               kani_ok=False)
        rows, summary = self.collect(out)
        self.assertEqual(rows[0]["outcome"], "NOT_RUN")
        self.assertFalse(summary["identity_ok"])
        self.assertTrue(any("matched" in p for p in summary["problems"]))

    def test_export_configuration_is_checked(self):
        for over, needle in (({"kani_commit": None}, "kani_commit None"),
                             ({"enabled_unstable_features": ["export-json"]},
                              "valid-value-checks: off, requested on"),
                             ({"enabled_unstable_features": ["export-json", "uninit-checks",
                                                             "valid-value-checks"]},
                              "uninit-checks: on, requested off"),
                             ({"harness_timeout_s": None}, "harness_timeout_s None"),
                             ({"configuration": {"cbmc_args": ["--object-bits", "11"]}},
                              "lack --object-bits 12")):
            out, _ = self.make(export_over=over)
            rows, summary = self.collect(out)
            self.assertFalse(summary["identity_ok"], over)
            self.assertTrue(any(needle in p for p in summary["problems"]), summary["problems"])
            shutil.rmtree(out)

    def test_failure_without_failed_check(self):
        def entries(names):
            out = [export_entry(n) for n in names]
            out[0] = export_entry(names[0], verdict="FAILURE")
            out[0]["failure_kind"] = "ERROR"
            out[0]["checks"] = {"error": ["a.b.1"], "undetermined": []}
            return out
        out, _ = self.make(harness_entries=entries)
        rows, summary = self.collect(out)
        self.assertEqual(rows[0]["outcome"], "FAILED_NO_CHECK")
        self.assertIn("failure_kind=ERROR; undetermined=0; error=1", rows[0]["failed_description"])
        self.assertEqual(summary["counts"]["FAILED_NO_CHECK"], 1)

    def test_cut_run_reads_kani_build_and_output_files(self):
        out, names = self.make(export=False)
        os.remove(os.path.join(out, "kani.json"))
        kani_dir = os.path.join(self.tmp, "kani_build")
        os.makedirs(kani_dir)
        subprocess.run(["git", "init", "-q", kani_dir], check=True)
        subprocess.run(["git", "-C", kani_dir, "-c", "user.name=t", "-c", "user.email=t@t",
                        "commit", "-q", "--allow-empty", "-m", "x"], check=True)
        write(os.path.join(out, "result_output_dir", names[0]),
              "VERIFICATION:- SUCCESSFUL\nVerification Time: 3.5s\n")
        self.assertEqual(census.main(["collect", "--out", out, "--kani-dir", kani_dir]), 0)
        summary = census.load_json(os.path.join(out, "summary.json"))
        rows = list(csv.DictReader(open(os.path.join(out, "results.csv"))))
        self.assertEqual(rows[0]["result_source"], "OUTPUT_FILE")
        # The fake kani_build is not the requested commit: identity must fail, not be skipped.
        self.assertTrue(any("kani_build HEAD" in p and "None" not in p
                            for p in summary["problems"]), summary["problems"])

    def test_no_export_uses_output_files(self):
        out, names = self.make(export=False)
        write(os.path.join(out, "result_output_dir", names[0]),
              "VERIFICATION:- SUCCESSFUL\nVerification Time: 3.5s\n")
        rows, summary = self.collect(out)
        self.assertEqual((rows[0]["outcome"], rows[0]["result_source"]),
                         ("VERIFIED", "OUTPUT_FILE"))
        self.assertEqual(rows[1]["outcome"], "NOT_RUN")
        self.assertFalse(summary["export_present"])
        self.assertTrue(summary["identity_ok"])


class ControlVerdictTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.std = fake_std(os.path.join(self.tmp, "std"))
        self.base = os.path.join(self.tmp, "ctl")
        census.main(["control", "--kani", "v2b", "--std", self.std, "--out", self.base])

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_inv(self, inv, entries):
        out = os.path.join(self.base, inv)
        req = census.load_json(os.path.join(out, "request.json"))
        census.write_json(os.path.join(out, "export.json"), export_doc(req, entries(req)))
        census.write_json(os.path.join(out, "kani.json"),
                          {"head": req["kani"]["commit"], "tree": req["kani"]["tree"]})
        census.write_json(os.path.join(out, "std.json"),
                          {"head": req["std_commit"], "tree": req["std_tree"]})
        self.assertEqual(census.main(["collect", "--out", out]), 0)
        return census.load_json(os.path.join(out, "summary.json"))["control"], req

    def test_on_match_and_mismatch(self):
        def entries(req, line_shift=0, unsupported=False, second=None):
            line = str(req["read_lines"]["validity"] + line_shift)
            file = "/w/head/library/" + req["control_file"].split("library/", 1)[1]
            out = []
            for h in req["harnesses"]:
                if h["mutant"]:
                    # What attempt 1 saw with V1/V2: two checks for the one read at line 70.
                    failed = [prop(f"body::<true>.safety_check.{n}", "safety_check",
                                   "Undefined Behavior: Invalid value of type `char`",
                                   file=file, line=line) for n in (21, 24)]
                    if second:
                        failed[1] = dict(failed[1], **second)
                    out.append(export_entry(h["harness"], verdict="FAILURE", failed=failed))
                elif unsupported:
                    out.append(export_entry(h["harness"], verdict="FAILURE", failed=[
                        prop("u.unsupported_construct.1", "unsupported_construct", "x")]))
                else:
                    out.append(export_entry(h["harness"]))
            return out
        verdict, _ = self.run_inv("v2b-V2b", entries)
        self.assertEqual({k: v["verdict"] for k, v in verdict.items()},
                         {"valid_pos": "MATCH", "valid_mut": "MATCH"})
        self.assertEqual((verdict["valid_mut"]["n_failed"],
                          verdict["valid_mut"]["all_failed_expected"]), (2, True))
        verdict, _ = self.run_inv("v2b-V2b", lambda r: entries(r, line_shift=1))
        self.assertEqual(verdict["valid_mut"]["verdict"], "MISMATCH")
        for second in ({"class": "assertion"},
                       {"description": "Undefined Behavior: Reading from an uninitialized "
                                       "pointer of type `u8`"},
                       {"line": "71"}):
            verdict, _ = self.run_inv("v2b-V2b", lambda r: entries(r, second=second))
            self.assertEqual((verdict["valid_mut"]["verdict"],
                              verdict["valid_mut"]["all_failed_expected"]),
                             ("MISMATCH", False), second)
        verdict, _ = self.run_inv("v2b-V2b", lambda r: entries(r, unsupported=True))
        self.assertEqual(verdict["valid_pos"]["verdict"], "FLAG_NOT_WORKING")

    def test_off_requires_verified(self):
        verdict, _ = self.run_inv("v2b-off", lambda r: [export_entry(h["harness"])
                                                       for h in r["harnesses"]])
        self.assertEqual({v["verdict"] for v in verdict.values()}, {"MATCH"})
        verdict, _ = self.run_inv("v2b-off", lambda r: [
            export_entry(h["harness"], verdict="FAILURE",
                         failed=[prop("a.assertion.1", "assertion", "x")])
            for h in r["harnesses"]])
        self.assertEqual({v["verdict"] for v in verdict.values()}, {"MISMATCH"})


class DiscoverAndAggregateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def kani_list(self, drop=None, extra=None):
        rows = census.load_harnesses()
        std = {"other.rs": [f"alloc::x::h{i}" for i in range(500)], "ss.rs": []}
        con = {"c.rs": [f"zz::c{i}" for i in range(100)], "ssc.rs": []}
        for r in rows:
            if r["harness"] == drop:
                continue
            (std["ss.rs"] if r["kind"] == "standard-harnesses" else con["ssc.rs"]).append(
                r["harness"])
        if extra:
            std["ss.rs"].append(extra)
        path = os.path.join(self.tmp, "kani-list.json")
        census.write_json(path, {"file-version": "0.1", "standard-harnesses": std,
                                 "contract-harnesses": con})
        return path

    def test_discover(self):
        out = os.path.join(self.tmp, "d")
        self.assertEqual(census.main(["discover", "--list", self.kani_list(), "--out", out]), 0)
        res = census.load_json(os.path.join(out, "discovery.json"))
        self.assertEqual((res["status"], res["smallsort"], res["all_harnesses"]),
                         ("PASS", 255, 855))
        self.assertEqual(sum(res["per_std_partition"].values()), 255)
        name = census.load_harnesses()[0]["harness"]
        self.assertEqual(census.main(["discover", "--list", self.kani_list(drop=name),
                                      "--out", out]), 1)
        self.assertEqual(census.main(["discover", "--list", self.kani_list(
            extra="slice::sort::shared::smallsort::verify::new_one"), "--out", out]), 1)

    def write_results(self, inv, rows, identity_ok=True):
        out = os.path.join(self.tmp, "in", "ub-census-" + inv, inv)
        os.makedirs(out)
        fields = census.CSV_FIELDS
        with open(os.path.join(out, "results.csv"), "w", newline="") as handle:
            w = csv.DictWriter(handle, fieldnames=fields)
            w.writeheader()
            for row in rows:
                w.writerow({**{k: "" for k in fields}, **row})
        census.write_json(os.path.join(out, "summary.json"),
                          {"invocation": inv, "identity_ok": identity_ok, "problems": [] if
                           identity_ok else ["kani_build HEAD differs"]})

    def test_aggregate(self):
        names = [r["harness"] for r in census.load_harnesses()]
        h1, h2, h3 = names[0], names[4], names[1]  # h1, h2 in V1 p1; h3 in V1 p2
        self.write_results("V1-p1", [
            {"config": "V1", "invocation": "V1-p1", "kani": "v1", "partition": "1",
             "harness": h1, "outcome": "TIMEOUT", "verification_time_s": "600"},
            {"config": "V1", "invocation": "V1-p1", "kani": "v1", "partition": "1",
             "harness": h2, "outcome": "OOM", "oom_source": "CENSUS_RSS_CAP",
             "verification_time_s": "10"}])
        self.write_results("U-p1", [
            {"config": "U", "invocation": "U-p1", "kani": "pin", "partition": "1",
             "harness": h1, "outcome": "VERIFIED", "verification_time_s": "5"}],
            identity_ok=False)
        self.write_results("controls-v1", [
            {"config": "V1", "invocation": "v1-V1", "kani": "v1", "partition": "0",
             "harness": "x::ub_census::valid_char_stable_n09", "outcome": "VERIFIED"}])
        write(os.path.join(self.tmp, "in", "ub-census-discover", "std-partitions.tsv"),
              f"harness\tkind\tlist_index\tstd_partition\n{h1}\tstandard-harnesses\t3\t2\n")
        base = os.path.join(self.tmp, "a.tsv")
        write(base, f"harness\toutcome\tverification_time_s\n{h1}\tVERIFIED\t50\n")
        dst = os.path.join(self.tmp, "sum")
        self.assertEqual(census.main(["aggregate", "--input", os.path.join(self.tmp, "in"),
                                      "--out", dst, "--baseline-a", base]), 0)
        md = open(os.path.join(dst, "SUMMARY.md")).read()
        rows = list(csv.DictReader(open(os.path.join(dst, "ub-census.csv"))))
        census_rows = [r for r in rows if r["partition"] != "0"]
        # Every config has all 255 names; missing ones are NOT_RUN from MISSING_ARTIFACT.
        for config in ("U", "V0", "V1", "V2b", "U2"):
            got = [r["harness"] for r in census_rows if r["config"] == config]
            self.assertEqual(sorted(got), sorted(names), config)
        v1 = {r["harness"]: r for r in census_rows if r["config"] == "V1"}
        self.assertEqual((v1[h3]["outcome"], v1[h3]["result_source"], v1[h3]["partition"],
                          v1[h3]["shard"], v1[h3]["invocation"]),
                         ("NOT_RUN", "MISSING_ARTIFACT", "2", "1/3", "V1-p2s1"))
        self.assertEqual(len(rows) - len(census_rows), 1)
        # Columns: VERIFIED FAILED UNSUPPORTED FAILED_NO_CHECK TIMEOUT OOM_CAP OOM_OTHER CRASH
        # NOT_RUN Excluded. V1: 1 timeout, 1 cap OOM, 253 not run. U: h1 excluded by identity.
        # (OOM_GUARD sits between OOM_CAP and OOM_OTHER.)
        self.assertIn("| V1 | v1 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 253 | 0 | 610.0 |", md)
        self.assertIn("| U | pin | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 254 | 1 | 0.0 |", md)
        self.assertIn("| V2b | v2b | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 255 | 0 | 0.0 |", md)
        self.assertIn("| A (baseline) | 0.0 | 50.0 | 0.0 | 0.0 |", md)
        self.assertIn("| V1 | 0.0 | 600.0 | 0.0 | 0.0 |", md)
        self.assertIn(f"V1 `{h1}` TIMEOUT 600 s", md)
        self.assertEqual((v1[h1]["std_partition"], v1[h1]["a_verification_time_s"],
                          v1[h1]["identity_ok"]), ("2", "50", "true"))

class CrossRunAggregateTests(unittest.TestCase):
    """Reuse across runs (as attempt 2 on 791b83df97, now with the N8 configs): U and U2 from
    this run with the attempt-2 resources, V0/V1/V2b, the controls and the discovery from run 1."""
    RUN1, HEAD1 = 46909974898, "906c3338a436c290a76f393fc174476a06310174"
    TOOLS = {k: {"kani": "0.68.0", "rustc": f"1.102.0-nightly ({k})", "cbmc": "6.11.0"}
             for k in ("pin", "v1", "v2b", "u2", "u3")}

    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.mkdtemp()
        cls.std = fake_std(os.path.join(cls.base, "std"))
        cls.build(os.path.join(cls.base, "tree"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base)

    @classmethod
    def write_inv(cls, out, req, old=False, verified=True):
        os.makedirs(out, exist_ok=True)
        census.write_json(os.path.join(out, "request.json"), req)
        fields = [f for f in census.CSV_FIELDS
                  if not (old and f in ("shard", "jobs", "rss_cap_kib"))]
        with open(os.path.join(out, "results.csv"), "w", newline="") as handle:
            w = csv.DictWriter(handle, fieldnames=fields)
            w.writeheader()
            for h in req["harnesses"]:
                w.writerow({**{k: "" for k in fields}, "config": req["config"],
                            "invocation": req["invocation"], "kani": req["kani_key"],
                            "kani_commit": req["kani"]["commit"], "partition":
                            str(req["partition"]), "harness": h["harness"], "kind": h["kind"],
                            "outcome": "VERIFIED", "verification_time_s": "1.0"})
        census.write_json(os.path.join(out, "summary.json"), {
            "invocation": req["invocation"], "config": req["config"], "kind": req["kind"],
            "kani": req["kani_key"], "identity_ok": True, "problems": [],
            "tools": cls.TOOLS[req["kani_key"]]})

    @classmethod
    def build(cls, tree):
        configs = census.load_configs()
        rows = census.load_harnesses()
        this, reuse = os.path.join(tree, "in"), os.path.join(tree, "reuse", str(cls.RUN1))
        prep = os.path.join(tree, "prep")
        for job in census.census_plan(configs, rows, ["U", "U2"]):
            out = os.path.join(prep, job["id"])
            census.main(["prepare", "--config", job["config"], "--partition",
                         str(job["partition"]), "--shard", str(job["shard"]), "--std", cls.std,
                         "--out", out])
            req = census.load_json(os.path.join(out, "request.json"))
            # Attempt-2 resources: two CBMC at a time under a 6 GiB cap each.
            req.update(jobs=2, rss_cap_kib=6291456, kani_args=[
                "--jobs=2" if a == "--jobs=1" else a for a in req["kani_args"]])
            census.write_json(os.path.join(out, "request.json"), req)
            cls.write_inv(os.path.join(this, "ub-census-" + job["id"], job["id"]), req)
        for config in ("V0", "V1", "V2b"):
            for part in range(1, 5):
                out = os.path.join(prep, f"{config}-{part}")
                census.main(["prepare", "--config", config, "--partition", str(part),
                             "--std", cls.std, "--out", out])
                req = census.load_json(os.path.join(out, "request.json"))
                # Attempt-1 request: unsharded, 13 GiB cap, no shard/jobs/memguard fields.
                for key in ("shard", "shards", "jobs", "memguard_min_available_kib"):
                    req.pop(key)
                inv = f"{config}-p{part}"
                req.update(schema="ch8-ub-census-request-v1", invocation=inv,
                           rss_cap_kib=13631488, kani_args=[
                               "--jobs=2" if a == "--jobs=1" else a for a in req["kani_args"]],
                           harnesses=[
                               {"harness": r["harness"], "kind": r["kind"]}
                               for r in census.partition_rows(rows, part, 4)])
                cls.write_inv(os.path.join(reuse, "artifacts", "ub-census-" + inv, inv), req,
                              old=True)
        # A stray attempt-1 U invocation in the reused run must be ignored.
        stray = census.load_json(os.path.join(prep, "U-p1s1", "request.json"))
        cls.write_inv(os.path.join(reuse, "artifacts", "ub-census-U-p1", "U-p1"),
                      dict(stray, invocation="U-p1"), old=True)
        # Controls of run 1, with the stored attempt-1 verdict ("exactly one" False).
        ctl = os.path.join(reuse, "artifacts", "ub-census-controls-v2b", "controls-v2b")
        census.main(["control", "--kani", "v2b", "--std", cls.std, "--out", ctl])
        for inv in ("v2b-off", "v2b-V2b"):
            out = os.path.join(ctl, inv)
            req = census.load_json(os.path.join(out, "request.json"))
            cls.write_inv(out, req, old=True)
            entries = [export_entry(h["harness"]) for h in req["harnesses"]]
            if inv == "v2b-V2b":
                file = "/w/head/library/" + req["control_file"].split("library/", 1)[1]
                line = str(req["read_lines"]["validity"])
                failed = [prop(f"x::valid_char_stable_n09_body::<true>.safety_check.{n}",
                               "safety_check", "Undefined Behavior: Invalid value of type `char`",
                               file=file, line=line) for n in (21, 24)]
                mut = [h["harness"] for h in req["harnesses"] if h["mutant"]][0]
                entries = [export_entry(h["harness"]) if h["harness"] != mut else
                           export_entry(mut, verdict="FAILURE", failed=failed)
                           for h in req["harnesses"]]
                rows_ = list(csv.DictReader(open(os.path.join(out, "results.csv"))))
                for r in rows_:
                    if r["harness"] == mut:
                        r.update(outcome="FAILED", n_failed="2")
                with open(os.path.join(out, "results.csv"), "w", newline="") as handle:
                    w = csv.DictWriter(handle, fieldnames=list(rows_[0]))
                    w.writeheader()
                    w.writerows(rows_)
                summary = census.load_json(os.path.join(out, "summary.json"))
                summary["control"] = {"valid_mut": {"verdict": "MATCH", "n_failed": 2,
                                                    "exactly_one_failed_check": False,
                                                    "outcome": "FAILED", "failed_location": ""}}
                census.write_json(os.path.join(out, "summary.json"), summary)
            census.write_json(os.path.join(out, "export.json"), export_doc(req, entries))
        write(os.path.join(reuse, "artifacts", "ub-census-discover", "std-partitions.tsv"),
              "harness\tkind\tlist_index\tstd_partition\n" + "".join(
                  f"{r['harness']}\t{r['kind']}\t{i}\t"
                  f"{2 if r['kind'] == 'standard-harnesses' else 4}\n"
                  for i, r in enumerate(rows)))
        write(os.path.join(reuse, "artifacts", "ub-census-summary", "ub-census.csv"), "x\n")
        census.write_json(os.path.join(reuse, "run.json"), {
            "id": cls.RUN1, "head_sha": cls.HEAD1, "head_branch": "ci/ch8-ub-census-20261206",
            "path": ".github/workflows/ch8-ub-census.yml", "conclusion": "failure",
            "status": "completed", "run_attempt": 1})
        # The attempt-2 request: U and U2 in this run, the rest from run 1.
        request = census.load_json(cfg_src("RUN-REQUEST.json"))
        request["run"] = {"census_configs": ["U", "U2"], "controls": [], "discover": False}
        request["reuse"] = [{"run_id": cls.RUN1, "head_sha": cls.HEAD1, "conclusion": "failure",
                             "run_attempt": 1, "census_configs": ["V0", "V1", "V2b"],
                             "controls": ["v2b"], "discover": True}]
        census.write_json(os.path.join(tree, "request.json"), request)

    def aggregate(self, mutate=None):
        tree = os.path.join(self.base, f"t{time.monotonic_ns()}")
        shutil.copytree(os.path.join(self.base, "tree"), tree)
        if mutate:
            mutate(tree)
        dst = os.path.join(tree, "sum")
        rc = census.main(["aggregate", "--input", os.path.join(tree, "in"), "--request",
                          os.path.join(tree, "request.json"), "--reuse-root",
                          os.path.join(tree, "reuse"), "--run-id", "99", "--out", dst])
        meta = census.load_json(os.path.join(dst, "aggregate.json"))
        rows = list(csv.DictReader(open(os.path.join(dst, "ub-census.csv"))))
        return rc, meta, rows, open(os.path.join(dst, "SUMMARY.md")).read()

    def test_two_runs_merge_with_identity(self):
        rc, meta, rows, md = self.aggregate()
        self.assertEqual(rc, 0, meta["identity_problems"])
        self.assertTrue(meta["cross_run_ok"])
        names = sorted(r["harness"] for r in census.load_harnesses())
        census_rows = [r for r in rows if r["partition"] != "0"]
        for config, source, cap, shard in (("U", "run 99", "6291456", "/3"),
                                           ("U2", "run 99", "6291456", "/3"),
                                           ("V0", "run 46909974898", "13631488", "1/1"),
                                           ("V1", "run 46909974898", "13631488", "1/1"),
                                           ("V2b", "run 46909974898", "13631488", "1/1")):
            sel = [r for r in census_rows if r["config"] == config]
            self.assertEqual(sorted(r["harness"] for r in sel), names, config)
            self.assertEqual({r["outcome"] for r in sel}, {"VERIFIED"}, config)
            self.assertEqual({(r["source"], r["rss_cap_kib"], r["jobs"]) for r in sel},
                             {(source, cap, "2")}, config)
            self.assertTrue(all(r["shard"].endswith(shard) for r in sel), config)
            self.assertEqual({r["std_partition"] for r in sel}, {"2", "4"}, config)
        self.assertEqual(meta["coverage"], {c: 255 for c in ("U", "V0", "V1", "V2b", "U2")})
        self.assertEqual(meta["ignored"], ["run 46909974898: ub-census-U-p1/U-p1"])
        self.assertIn("| U | run 99 | 12 | 2 | 6.0 | 3 | 1048576 |", md)
        self.assertIn("| V1 | run 46909974898 | 4 | 2 | 13.0 | 1 | none |", md)
        self.assertIn("| U | pin | 255 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 255.0 |", md)
        self.assertIn("## Cross-run identity\n\nOK:", md)
        self.assertIn(f"run 46909974898 (head {self.HEAD1})", md)
        # The control verdict is recomputed from run 1's export with the FIX3 criterion.
        self.assertIn("| v2b-V2b | run 46909974898 | ok | valid_mut | FAILED | MATCH | 2 | True | "
                      "<true>.safety_check.21, <true>.safety_check.24 |", md)

    def test_identity_failures(self):
        reuse = os.path.join("reuse", str(self.RUN1))

        def edit_json(path, **over):
            def mutate(tree):
                doc = census.load_json(os.path.join(tree, path))
                doc.update(over)
                census.write_json(os.path.join(tree, path), doc)
            return mutate

        def edit_request(path, fn):
            def mutate(tree):
                doc = census.load_json(os.path.join(tree, path))
                fn(doc)
                census.write_json(os.path.join(tree, path), doc)
            return mutate
        v1p2 = os.path.join(reuse, "artifacts", "ub-census-V1-p2", "V1-p2")
        u1 = os.path.join("in", "ub-census-U-p1s1", "U-p1s1")
        u2 = os.path.join("in", "ub-census-U-p1s2", "U-p1s2", "request.json")
        cases = [
            (edit_json(os.path.join(reuse, "run.json"), head_sha="f" * 40), "run head_sha"),
            (edit_json(os.path.join(reuse, "run.json"), head_branch="main"), "run head_branch"),
            (edit_json(os.path.join(reuse, "run.json"), conclusion="success"), "run conclusion"),
            (edit_json(os.path.join(reuse, "run.json"), run_attempt=2), "run run_attempt"),
            (edit_json(os.path.join(reuse, "run.json"), status="in_progress"), "run status"),
            (edit_request(os.path.join(v1p2, "request.json"),
                          lambda d: d["kani"].update(commit="0" * 40)), "Kani commit 0000"),
            (edit_request(os.path.join(v1p2, "request.json"),
                          lambda d: d.update(std_commit="1" * 40)), "Std 1111"),
            (edit_request(u2, lambda d: d["harnesses"].append(
                census.load_json(os.path.join(self.base, "tree", u1, "request.json"))
                ["harnesses"][0])), "requested by U-p1s1, U-p1s2"),
            (edit_request(u2, lambda d: d["harnesses"].append(
                {"harness": "slice::sort::shared::smallsort::verify::new", "kind": "x"})),
             "outside harnesses.tsv"),
            (edit_json(os.path.join(u1, "summary.json"), tools={"rustc": "other"}),
             "Kani pin: tool versions differ"),
            (edit_json(os.path.join(v1p2, "summary.json"), identity_ok=False,
                       problems=["kani_build HEAD x"]), "failed its own identity checks"),
            (edit_request("request.json", lambda d: d["reuse"][0]["census_configs"].remove(
                "V2b")), "neither run nor reused: V2b"),
        ]
        for mutate, needle in cases:
            rc, meta, _, md = self.aggregate(mutate)
            self.assertEqual(rc, 1, needle)
            self.assertFalse(meta["cross_run_ok"])
            self.assertTrue(any(needle in p for p in meta["identity_problems"]),
                            (needle, meta["identity_problems"]))
            self.assertIn("## Cross-run identity\n\nFAILED:", md)

    def test_failed_invocations_leave_the_counts(self):
        reuse = os.path.join("reuse", str(self.RUN1))
        v1p2 = os.path.join(reuse, "artifacts", "ub-census-V1-p2", "V1-p2", "request.json")

        def foreign_kani(tree):
            doc = census.load_json(os.path.join(tree, v1p2))
            doc["kani"]["commit"] = "0" * 40
            census.write_json(os.path.join(tree, v1p2), doc)
        rc, meta, rows, md = self.aggregate(foreign_kani)
        self.assertEqual(rc, 1)
        # Only V1-p2 (64 harnesses) is excluded; the other V1 partitions still count.
        self.assertIn("| V1 | v1 | 191 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 64 | 191.0 |", md)
        self.assertEqual({r["identity_ok"] for r in rows if r["invocation"] == "V1-p2"},
                         {"false"})

        def foreign_run(tree):
            doc = census.load_json(os.path.join(tree, reuse, "run.json"))
            doc["head_sha"] = "f" * 40
            census.write_json(os.path.join(tree, reuse, "run.json"), doc)
        rc, meta, rows, md = self.aggregate(foreign_run)
        self.assertEqual(rc, 1)
        # Everything taken from that run leaves the counts; this run's U and U2 stay.
        self.assertIn("| V0 | pin | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 255 | 0.0 |", md)
        self.assertIn("| U | pin | 255 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 255.0 |", md)
        self.assertIn("| v2b-V2b | run 46909974898 | FAILED |", md)


class GateTests(unittest.TestCase):
    def test_gate(self):
        root = tempfile.mkdtemp()
        tmp = os.path.join(root, "ch8-ub-census")
        os.makedirs(tmp)
        try:
            for name in ("configs.json", "harnesses.tsv", "known-issues.json", "census.py",
                         "cbmc_wrap.py", "run-invocation.sh", "pack-outputs.sh"):
                shutil.copy(cfg_src(name), tmp)
            os.makedirs(os.path.join(tmp, "previous"))
            shutil.copy(os.path.join(HERE, census.PREVIOUS_LIST), os.path.join(tmp, "previous"))
            write(os.path.join(root, ".github", "workflows", "ch8-ub-census.yml"), "name: x\n")
            names = [n for n in os.listdir(tmp) if n != "previous"] + [census.WORKFLOW,
                                                                        census.PREVIOUS_LIST]
            digests = {n: hashlib.sha256(open(os.path.join(tmp, n), "rb").read()).hexdigest()
                       for n in names}
            req = {"schema": "ch8-ub-census-run-request-v2", "branch": "ci/x", "go": True,
                   "attempt": 1, "inputs_sha256": digests,
                   "run": {"census_configs": ["U", "U2"], "controls": [], "discover": False},
                   "reuse": [{"run_id": 7, "head_sha": "a" * 40, "conclusion": "failure",
                              "run_attempt": 1, "census_configs": ["V0", "V1", "V2b"],
                              "controls": ["v2b"], "discover": True}]}
            census.write_json(os.path.join(tmp, "RUN-REQUEST.json"), req)
            old = census.HERE
            census.HERE = tmp
            try:
                gh_out = os.path.join(root, "gh-output")
                self.assertEqual(census.main(["gate", "--ref", "refs/heads/ci/x",
                                              "--github-output", gh_out]), 0)
                outputs = dict(line.split("=", 1) for line in
                               open(gh_out).read().splitlines())
                matrix = json.loads(outputs["census_matrix"])["include"]
                self.assertEqual(outputs["census_count"], "24")
                self.assertEqual({m["config"] for m in matrix}, {"U", "U2"})
                self.assertEqual(sorted(m["id"] for m in matrix if m["config"] == "U"),
                                 [f"U-p{p}s{s}" for p in range(1, 5) for s in (1, 2, 3)])
                self.assertEqual({m["prc"] for m in matrix}, {"no"})
                self.assertEqual((outputs["controls"], outputs["controls_count"],
                                  outputs["discover"], outputs["reuse_runs"]),
                                 ("[]", "0", "false", "[7]"))
                self.assertEqual(census.main(["gate", "--ref", "refs/heads/main"]), 1)
                req["go"] = False
                census.write_json(os.path.join(tmp, "RUN-REQUEST.json"), req)
                self.assertEqual(census.main(["gate", "--ref", "refs/heads/ci/x"]), 1)
                req["go"] = True
                census.write_json(os.path.join(tmp, "RUN-REQUEST.json"), req)
                write(os.path.join(root, ".github", "workflows", "ch8-ub-census.yml"), "y\n")
                self.assertEqual(census.main(["gate", "--ref", "refs/heads/ci/x"]), 1)
                del req["inputs_sha256"][census.WORKFLOW]
                census.write_json(os.path.join(tmp, "RUN-REQUEST.json"), req)
                self.assertEqual(census.main(["gate", "--ref", "refs/heads/ci/x"]), 1)
            finally:
                census.HERE = old
        finally:
            shutil.rmtree(root)

    def test_selection_must_be_explicit_and_complete(self):
        configs = census.load_configs()
        good = {"run": {"census_configs": ["U", "U2"], "controls": [], "discover": False},
                "reuse": [{"run_id": 7, "head_sha": "a" * 40, "conclusion": "failure",
                           "run_attempt": 1, "census_configs": ["V0", "V1", "V2b"],
                           "controls": ["v2b"], "discover": True}]}
        self.assertEqual(census.check_selection(good, configs), [])
        full = {"run": {"census_configs": list(configs["configs"]),
                        "controls": ["v2b"], "discover": True}, "reuse": []}
        self.assertEqual(census.check_selection(full, configs), [])

        def broken(mutate):
            req = json.loads(json.dumps(good))
            mutate(req)
            return census.check_selection(req, configs)
        cases = [
            (lambda r: r.pop("run"), "run: missing"),
            (lambda r: r.pop("reuse"), "reuse: missing"),
            (lambda r: r["run"].pop("controls"), "run: controls missing"),
            (lambda r: r["run"]["census_configs"].append("V1"), "V1 already taken"),
            (lambda r: r["reuse"][0]["census_configs"].remove("V2b"),
             "census config neither run nor reused: V2b"),
            (lambda r: r["reuse"][0]["controls"].remove("v2b"),
             "control job neither run nor reused: v2b"),
            (lambda r: r["run"].update(discover=True), "exactly one source"),
            (lambda r: r["reuse"][0].update(head_sha="906c3338a4"), "full commit id"),
            (lambda r: r["reuse"][0].update(run_id="7"), "not an integer"),
            (lambda r: r["reuse"][0].pop("conclusion"), "conclusion must name"),
            (lambda r: r["reuse"][0].update(run_attempt=0), "run_attempt must be"),
            (lambda r: r["run"]["census_configs"].append("W"), "unknown census_configs entry W"),
        ]
        for mutate, needle in cases:
            problems = broken(mutate)
            self.assertTrue(any(needle in p for p in problems), (needle, problems))


class RetryTests(unittest.TestCase):
    """Retry (as attempt 3 on 791b83df97, now with the N8 configs): rerun listed rows of run 2
    (U, U2) with their own resources, aggregate them over run 2 and the V0/V1/V2b, controls and
    discovery of run 1. The N8 request has no retry; this test writes its own."""
    RUN2, HEAD2 = 46932516397, "fc52e085d644053ccf6fc5f2df2949bd7fa93efc"
    RUN1, HEAD1, TOOLS = (CrossRunAggregateTests.RUN1, CrossRunAggregateTests.HEAD1,
                          CrossRunAggregateTests.TOOLS)
    write_inv = classmethod(CrossRunAggregateTests.write_inv.__func__)
    build = classmethod(CrossRunAggregateTests.build.__func__)

    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.mkdtemp()
        cls.std = fake_std(os.path.join(cls.base, "std"))
        cls.names = [r["harness"] for r in census.load_harnesses()]
        tree = os.path.join(cls.base, "tree")
        cls.build(tree)
        # Run 2 = attempt 2's U/U2 (the "in" of the attempt-2 tree).
        run2 = os.path.join(tree, "reuse", str(cls.RUN2))
        os.makedirs(run2)
        shutil.move(os.path.join(tree, "in"), os.path.join(run2, "artifacts"))
        census.write_json(os.path.join(run2, "run.json"), {
            "id": cls.RUN2, "head_sha": cls.HEAD2, "head_branch": "ci/ch8-ub-census-20261206",
            "path": ".github/workflows/ch8-ub-census.yml", "conclusion": "success",
            "status": "completed", "run_attempt": 1})
        cls.lists = {"U": cls.names[:3], "U2": [cls.names[5], cls.names[100]]}
        # Mark the listed rows of run 2 as OOM at the 6 GiB cap.
        for path in glob.glob(os.path.join(run2, "artifacts", "*", "*", "results.csv")):
            rows = list(csv.DictReader(open(path)))
            for r in rows:
                if r["harness"] in cls.lists.get(r["config"], []):
                    r.update(outcome="OOM", oom_source="CENSUS_RSS_CAP",
                             cbmc_peak_rss_kib="6300000", verification_time_s="61.0")
            with open(path, "w", newline="") as handle:
                w = csv.DictWriter(handle, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
        request = census.load_json(os.path.join(tree, "request.json"))
        request["run"] = {"census_configs": [], "controls": [], "discover": False,
                          "census_retry": {"base_run_id": cls.RUN2,
                                           "outcomes": ["OOM_CAP", "OOM_GUARD", "TIMEOUT"],
                                           "resources": {"jobs": 1, "rss_cap_kib": 13631488,
                                                         "memguard_min_available_kib": 1048576},
                                           "shard_size": 2, "harnesses": cls.lists}}
        request["reuse"].append({"run_id": cls.RUN2, "head_sha": cls.HEAD2,
                                 "conclusion": "success", "run_attempt": 1,
                                 "census_configs": ["U", "U2"], "controls": [],
                                 "discover": False})
        census.write_json(os.path.join(tree, "request.json"), request)
        cls.request = request
        cls.request_path = os.path.join(cls.base, "request.json")
        census.write_json(cls.request_path, request)
        prep = os.path.join(tree, "prep-retry")
        for job in census.retry_plan(request["run"]["census_retry"]):
            out = os.path.join(prep, job["id"])
            rc = census.main(["prepare", "--config", job["config"], "--retry-shard",
                              str(job["shard"]), "--request", os.path.join(tree, "request.json"),
                              "--std", cls.std, "--out", out])
            assert rc == 0
            req = census.load_json(os.path.join(out, "request.json"))
            inv = os.path.join(tree, "in", "ub-census-" + job["id"], job["id"])
            cls.write_inv(inv, req)
            # Like collect: each row carries its harness's standard partition.
            rows = list(csv.DictReader(open(os.path.join(inv, "results.csv"))))
            part = {h["harness"]: str(h["partition"]) for h in req["harnesses"]}
            for r in rows:
                r.update(partition=part[r["harness"]], jobs="1", rss_cap_kib="13631488",
                         shard=f"{req['shard']}/{req['shards']}", cbmc_peak_rss_kib="9000000")
            with open(os.path.join(inv, "results.csv"), "w", newline="") as handle:
                w = csv.DictWriter(handle, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base)

    aggregate = CrossRunAggregateTests.aggregate

    def test_retry_plan_and_gate(self):
        retry = self.request["run"]["census_retry"]
        plan = census.retry_plan(retry)
        self.assertEqual([j["id"] for j in plan], ["U-r1", "U-r2", "U2-r1"])
        self.assertLessEqual(max(len(j["harnesses"]) for j in plan), 2)
        for config, names in retry["harnesses"].items():
            got = [h for j in plan if j["config"] == config for h in j["harnesses"]]
            self.assertEqual(sorted(got), sorted(names))
        outputs = census.gate_outputs(dict(self.request, go=True), census.load_configs(),
                                      census.load_harnesses())
        matrix = json.loads(outputs["census_matrix"])["include"]
        self.assertEqual((outputs["census_count"], outputs["controls"], outputs["discover"],
                          outputs["reuse_runs"]),
                         ("3", "[]", "false", "[46909974898, 46932516397]"))
        self.assertEqual({(m["mode"], m["partition"]) for m in matrix}, {("retry", 0)})

    def test_prepare_retry(self):
        out = os.path.join(self.base, "prep-one")
        rc = census.main(["prepare", "--config", "U", "--retry-shard", "2", "--request",
                          self.request_path, "--std", self.std, "--out", out])
        self.assertEqual(rc, 0)
        req = census.load_json(os.path.join(out, "request.json"))
        job = [j for j in census.retry_plan(self.request["run"]["census_retry"])
               if j["id"] == "U-r2"][0]
        self.assertEqual((req["invocation"], req["shard"], req["shards"], req["jobs"],
                          req["rss_cap_kib"], req["memguard_min_available_kib"]),
                         ("U-r2", 2, 2, 1, 13631488, 1048576))
        self.assertEqual(req["retry"], {"base_run_id": self.RUN2,
                                        "outcomes": ["OOM_CAP", "OOM_GUARD", "TIMEOUT"],
                                        "shard_size": 2})
        self.assertEqual([h["harness"] for h in req["harnesses"]], job["harnesses"])
        positions = census.census_positions(census.load_harnesses(), 4)
        self.assertEqual([h["partition"] for h in req["harnesses"]],
                         [positions[h][0] for h in job["harnesses"]])
        args = req["kani_args"]
        self.assertIn("--jobs=1", args)
        self.assertEqual([args[i + 1] for i, a in enumerate(args) if a == "--harness"],
                         job["harnesses"])
        self.assertEqual(args[args.index("--harness-timeout") + 1], "600s")
        self.assertFalse(os.path.exists(os.path.join(out, "kani-version.toml")))  # U: the pin
        out2 = os.path.join(self.base, "prep-two")
        self.assertEqual(census.main(["prepare", "--config", "U2", "--retry-shard", "1",
                                      "--request", self.request_path, "--std", self.std,
                                      "--out", out2]), 0)
        self.assertEqual(open(os.path.join(out2, "kani-version.toml")).read(),
                         '[kani]\ncommit = "b66a0ebef349d092f381c4f5a1048c6e3641e242"\n')
        self.assertEqual(census.main(["prepare", "--config", "U2", "--retry-shard", "2",
                                      "--request", self.request_path,
                                      "--std", self.std, "--out", out]), 2)
        self.assertEqual(census.main(["prepare", "--config", "V1", "--retry-shard", "1",
                                      "--request", self.request_path,
                                      "--std", self.std, "--out", out]), 2)

    def test_retry_request_checks(self):
        configs = census.load_configs()
        good = self.request
        self.assertEqual(census.check_selection(good, configs), [])

        def broken(mutate):
            req = json.loads(json.dumps(good))
            mutate(req["run"]["census_retry"], req)
            return census.check_selection(req, configs)
        cases = [
            (lambda r, q: r.update(base_run_id=46909974898), "U is not a census config"),
            (lambda r, q: r.update(base_run_id=5), "is not a reused run"),
            (lambda r, q: r.update(outcomes=["VERIFIED"]), "outcomes must be"),
            (lambda r, q: r.update(outcomes=[]), "outcomes must be"),
            (lambda r, q: r["resources"].update(jobs=2), "exceeds the runner cap budget"),
            # 2 x 6.5 GiB = 13 GiB: allowed only for --jobs=1.
            (lambda r, q: r["resources"].update(jobs=2, rss_cap_kib=6815744),
             "budget for --jobs=2 (12582912 KiB)"),
            (lambda r, q: r["resources"].update(rss_cap_kib=13631489),
             "budget for --jobs=1 (13631488 KiB)"),
            (lambda r, q: r["resources"].update(jobs=0), "integer jobs >= 1"),
            (lambda r, q: r["resources"].pop("memguard_min_available_kib"), "integer jobs"),
            (lambda r, q: r.update(shard_size=0), "shard_size must be"),
            (lambda r, q: r["harnesses"]["U"].append(r["harnesses"]["U"][0]),
             "U lists a harness twice"),
            (lambda r, q: r["harnesses"]["U2"].append("x::y"), "outside harnesses.tsv"),
            (lambda r, q: r["harnesses"].update(W=["x"]), "unknown config W"),
            (lambda r, q: r["harnesses"].update(U=[]), "non-empty harness list"),
            (lambda r, q: r.pop("outcomes"), "outcomes missing"),
            (lambda r, q: q["run"]["census_configs"].append("U"), "U already taken"),
        ]
        for mutate, needle in cases:
            problems = broken(mutate)
            self.assertTrue(any(needle in p for p in problems), (needle, problems))

    def test_aggregate_replaces_listed_rows(self):
        rc, meta, rows, md = self.aggregate()
        self.assertEqual(rc, 0, meta["identity_problems"])
        self.assertTrue(meta["cross_run_ok"])
        self.assertEqual(meta["retry"]["replaced"], {"U": 3, "U2": 2})
        self.assertEqual(meta["coverage"], {c: 255 for c in ("U", "V0", "V1", "V2b", "U2")})
        census_rows = [r for r in rows if r["partition"] != "0"]
        for config in ("U", "U2", "V0", "V1", "V2b"):
            sel = [r for r in census_rows if r["config"] == config]
            self.assertEqual(sorted(r["harness"] for r in sel), self.names, config)
            self.assertEqual({r["identity_ok"] for r in sel}, {"true"}, config)
        positions = census.census_positions(census.load_harnesses(), 4)
        for config, names in self.lists.items():
            for name in names:
                (r,) = [r for r in census_rows if (r["config"], r["harness"]) == (config, name)]
                self.assertEqual((r["outcome"], r["source"], r["jobs"], r["rss_cap_kib"],
                                  r["partition"], r["prev_outcome"], r["prev_source"],
                                  r["prev_rss_cap_kib"], r["prev_jobs"],
                                  r["prev_cbmc_peak_rss_kib"]),
                                 ("VERIFIED", "run 99", "1", "13631488",
                                  str(positions[name][0]), "OOM_CAP", f"run {self.RUN2}",
                                  "6291456", "2", "6300000"))
                self.assertTrue(r["invocation"].startswith(f"{config}-r"))
        others = [r for r in census_rows if r["config"] in ("U", "U2")
                  and r["harness"] not in self.lists[r["config"]]]
        self.assertEqual({(r["source"], r["prev_outcome"]) for r in others},
                         {(f"run {self.RUN2}", "")})
        self.assertIn("| U | pin | 255 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |", md)
        self.assertIn("| U retry | run 99 | 2 | 1 | 13.0 | 2 (retry) | 1048576 |", md)
        self.assertIn("## Retried rows", md)
        self.assertIn("| OOM_CAP | 2 / 6.0 | 6.0 | 61.0 | VERIFIED | 8.6 | 1.0 |", md)

    def test_retry_problems(self):
        run2 = os.path.join("reuse", str(self.RUN2), "artifacts")
        listed = self.lists["U"][0]

        def base_verified(tree):
            for path in glob.glob(os.path.join(tree, run2, "*", "*", "results.csv")):
                rows = list(csv.DictReader(open(path)))
                for r in rows:
                    if (r["config"], r["harness"]) == ("U", listed):
                        r.update(outcome="VERIFIED", oom_source="")
                with open(path, "w", newline="") as handle:
                    w = csv.DictWriter(handle, fieldnames=list(rows[0]))
                    w.writeheader()
                    w.writerows(rows)
        rc, meta, rows, md = self.aggregate(base_verified)
        self.assertEqual(rc, 1)
        self.assertTrue(any("was VERIFIED" in p for p in meta["identity_problems"]))
        # The base row stays counted; the rejected retry row stays in the CSV as Excluded.
        both = {r["source"]: r for r in rows if (r["config"], r["harness"]) == ("U", listed)}
        self.assertEqual(set(both), {f"run {self.RUN2}", "run 99"})
        self.assertEqual((both[f"run {self.RUN2}"]["outcome"],
                          both[f"run {self.RUN2}"]["identity_ok"]), ("VERIFIED", "true"))
        self.assertEqual(both["run 99"]["identity_ok"], "false")
        self.assertTrue(both["run 99"]["retry_status"].startswith("excluded: retry: U "))
        # 252 VERIFIED + lists[0] made VERIFIED in the base + lists[1], lists[2] replaced.
        self.assertIn("| U | pin | 255 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |", md)

        def wrong_cap(tree):
            path = os.path.join(tree, "in", "ub-census-U-r1", "U-r1", "request.json")
            doc = census.load_json(path)
            doc["rss_cap_kib"] = 6291456
            census.write_json(path, doc)
        rc, meta, rows, md = self.aggregate(wrong_cap)
        self.assertEqual(rc, 1)
        self.assertTrue(any("rss_cap_kib 6291456 != 13631488" in p
                            for p in meta["identity_problems"]))
        # The failed retry invocation does not replace anything: its base rows stay counted,
        # its own rows stay in the CSV as Excluded (U-r1 holds lists[0] and lists[2]).
        for name in self.lists["U"][::2]:
            both = {r["source"]: r for r in rows if (r["config"], r["harness"]) == ("U", name)}
            self.assertEqual((both[f"run {self.RUN2}"]["outcome"],
                              both[f"run {self.RUN2}"]["identity_ok"]), ("OOM", "true"))
            self.assertEqual((both["run 99"]["identity_ok"], both["run 99"]["retry_status"]),
                             ("false", "excluded: invocation U-r1 failed its identity checks"))
        self.assertIn("retry: no counted result for U", md)
        self.assertIn("| U | pin | 253 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 2 |", md)

        def not_run(tree):
            # A retry job that measured nothing for one harness (compile failure, cut step,
            # incomplete export): collect writes NOT_RUN with result_source NONE and the
            # invocation keeps identity_ok (export problems do not count against identity).
            path = os.path.join(tree, "in", "ub-census-U-r1", "U-r1", "results.csv")
            rows_ = list(csv.DictReader(open(path)))
            for r in rows_:
                if r["harness"] == listed:
                    r.update(outcome="NOT_RUN", result_source="NONE", verification_time_s="",
                             cbmc_peak_rss_kib="",
                             failed_description="no export.json (compile or job failure)")
            with open(path, "w", newline="") as handle:
                w = csv.DictWriter(handle, fieldnames=list(rows_[0]))
                w.writeheader()
                w.writerows(rows_)
        rc, meta, rows, md = self.aggregate(not_run)
        self.assertEqual(rc, 0, meta["identity_problems"])
        self.assertEqual(meta["retry"]["replaced"], {"U": 2, "U2": 2})
        (r,) = [r for r in rows if (r["config"], r["harness"]) == ("U", listed)]
        self.assertEqual((r["source"], r["outcome"], r["oom_source"], r["prev_outcome"],
                          r["retry_status"], r["identity_ok"]),
                         (f"run {self.RUN2}", "OOM", "CENSUS_RSS_CAP", "", "", "true"))
        self.assertIn(f"retry: U {listed} has no result in U-r1 (NOT_RUN: no export.json "
                      f"(compile or job failure)); its run {self.RUN2} row stays", md)
        self.assertIn("| U | pin | 254 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |", md)
        # result_source NONE alone also means no result.
        self.assertFalse(census.retry_has_result({"outcome": "TIMEOUT", "result_source": "NONE"}))
        self.assertTrue(census.retry_has_result({"outcome": "OOM", "result_source": "EXPORT_JSON"}))

        def missing(tree):
            shutil.rmtree(os.path.join(tree, "in", "ub-census-U2-r1"))
        rc, meta, rows, md = self.aggregate(missing)
        self.assertEqual(rc, 0, meta["identity_problems"])
        # U2-r1 holds both U2 rows (shard size 2): they keep their run 2 rows.
        self.assertEqual(meta["retry"]["replaced"], {"U": 3, "U2": 0})
        for name in self.lists["U2"]:
            self.assertIn(f"retry: no counted result for U2 {name}; its run {self.RUN2} row "
                          "stays", md)
            (r,) = [r for r in rows if (r["config"], r["harness"]) == ("U2", name)]
            self.assertEqual((r["source"], r["outcome"], r["prev_outcome"]),
                             (f"run {self.RUN2}", "OOM", ""))


FAKE_CBMC = """#!/usr/bin/python3 -I
import os, sys, signal, time
mode = os.environ.get("FAKE_MODE", "ok")
open(os.environ["FAKE_PID_FILE"], "w").write(str(os.getpid()))
if mode == "ok":
    block = bytearray(64 * 1024 * 1024)
    sys.stdout.write('[{"program": "CBMC 6.11.0"}]\\n' + " ".join(sys.argv[1:]) + "\\n")
    sys.exit(10)
if mode == "hog":
    blocks = []
    while True:
        blocks.append(bytearray(16 * 1024 * 1024))
        time.sleep(0.05)
if mode == "segv":
    os.kill(os.getpid(), signal.SIGSEGV)
if mode == "sleep":
    time.sleep(60)
if mode.startswith("tree_"):
    # Like CBMC with --external-sat-solver: the solver is a child process in CBMC's group.
    import subprocess
    body = {"tree_hog": "b=[]\\nwhile True:\\n b.append(bytearray(16*1024*1024)); time.sleep(0.05)",
            "tree_exit": "time.sleep(60)", "tree_sleep": "time.sleep(60)"}[mode]
    child = subprocess.Popen([sys.executable, "-I", "-c", "import time\\n" + body])
    open(os.environ["FAKE_CHILD_PID_FILE"], "w").write(str(child.pid))
    if mode == "tree_exit":
        sys.exit(0)
    time.sleep(60)
"""


class WrapperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.real = os.path.join(self.tmp, "real")
        self.shim = os.path.join(self.tmp, "shim")
        write(os.path.join(self.real, "cbmc"), FAKE_CBMC, 0o755)
        os.makedirs(self.shim)
        shutil.copy(os.path.join(HERE, "cbmc_wrap.py"), os.path.join(self.shim, "cbmc"))
        os.chmod(os.path.join(self.shim, "cbmc"), 0o755)
        self.log = os.path.join(self.tmp, "rss.jsonl")
        self.pidfile = os.path.join(self.tmp, "child.pid")
        self.env = dict(os.environ, PATH=f"{self.shim}:{self.real}:/usr/bin:/bin",
                        CENSUS_RSS_LOG=self.log, FAKE_PID_FILE=self.pidfile,
                        CENSUS_SAMPLE_S="0.05", CENSUS_BEAT_S="0.2")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def records(self):
        with open(self.log) as handle:
            return [json.loads(line) for line in handle]

    def child_pid(self, path):
        for _ in range(200):
            if os.path.exists(path) and open(path).read():
                break
            time.sleep(0.05)
        with open(path) as handle:
            return int(handle.read())

    @staticmethod
    def alive(pid):
        try:
            with open(f"/proc/{pid}/stat") as handle:
                return handle.read().rsplit(")", 1)[1].split()[0] != "Z"
        except OSError:
            return False

    def wait_dead(self, pid):
        for _ in range(100):
            if not self.alive(pid):
                return True
            time.sleep(0.05)
        return False

    def test_cap_counts_the_solver_child(self):
        child_file = os.path.join(self.tmp, "solver.pid")
        proc = subprocess.run(["cbmc", "/w/x.out"], capture_output=True, timeout=60,
                              env=dict(self.env, FAKE_MODE="tree_hog",
                                       FAKE_CHILD_PID_FILE=child_file,
                                       CENSUS_RSS_CAP_KIB=str(200 * 1024)))
        self.assertEqual(proc.returncode, 137)
        end = [r for r in self.records() if r["event"] == "end"][0]
        self.assertTrue(end["capped"])
        self.assertGreater(end["group_peak_kib"], 200 * 1024)
        self.assertGreaterEqual(end["max_procs"], 2)
        # CBMC itself stayed small: only the group sum could reach the cap.
        self.assertLess(end["ru_maxrss_kib"], 200 * 1024)
        self.assertTrue(self.wait_dead(self.child_pid(child_file)), "solver outlived the cap")

    def test_solver_does_not_outlive_cbmc(self):
        child_file = os.path.join(self.tmp, "solver.pid")
        proc = subprocess.run(["cbmc", "/w/x.out"], capture_output=True, timeout=60,
                              env=dict(self.env, FAKE_MODE="tree_exit",
                                       FAKE_CHILD_PID_FILE=child_file))
        self.assertEqual(proc.returncode, 0)
        self.assertTrue(self.wait_dead(self.child_pid(child_file)))
        end = [r for r in self.records() if r["event"] == "end"][0]
        self.assertEqual(end["leftovers_killed"], 1)

    def test_memguard_reaps_orphans_and_kills_whole_groups(self):
        out = os.path.join(self.tmp, "inv")
        os.makedirs(out)
        log = os.path.join(out, "cbmc-rss.jsonl")
        env = dict(self.env, FAKE_MODE="tree_sleep", CENSUS_RSS_LOG=log)
        # 1. A harness timeout: kani-driver SIGKILLs the shim, CBMC follows (PDEATHSIG), and
        #    the solver is left behind until the memguard removes it.
        orphan_file = os.path.join(self.tmp, "orphan.pid")
        shim = subprocess.Popen(["cbmc", "/w/core-1_a.out"], stdout=subprocess.DEVNULL,
                                env=dict(env, FAKE_CHILD_PID_FILE=orphan_file))
        orphan = self.child_pid(orphan_file)
        shim.kill()
        shim.wait()
        time.sleep(0.5)
        self.assertTrue(self.alive(orphan), "test setup: the solver should be orphaned")
        census.main(["memguard", "--out", out, "--min-available-kib", "0", "--once",
                     "--print-every", "1000"])
        self.assertTrue(self.wait_dead(orphan), "memguard left the orphaned solver")
        # 2. Below the floor the whole group dies: CBMC and its solver.
        solver_file = os.path.join(self.tmp, "solver.pid")
        shim = subprocess.Popen(["cbmc", "/w/core-1_b.out"], stdout=subprocess.DEVNULL,
                                env=dict(env, FAKE_CHILD_PID_FILE=solver_file))
        solver = self.child_pid(solver_file)
        census.main(["memguard", "--out", out, "--min-available-kib", str(10 ** 12), "--once",
                     "--print-every", "1000"])
        self.assertEqual(shim.wait(timeout=30), 137)
        self.assertTrue(self.wait_dead(solver))
        with open(os.path.join(out, "memguard.jsonl")) as handle:
            events = [json.loads(line) for line in handle]
        self.assertEqual([(e["event"], e["goto"], e["procs"]) for e in events],
                         [("orphan_kill", "/w/core-1_a.out", 1),
                          ("memguard_kill", "/w/core-1_b.out", 2)])
        rss = census.rss_by_harness(log, {"core-1_a": "a", "core-1_b": "b"},
                                    os.path.join(out, "memguard.jsonl"))
        self.assertEqual((rss["a"]["guarded"], rss["b"]["guarded"]), (False, True))

    def test_passthrough_and_rss(self):
        proc = subprocess.run(["cbmc", "--flag", "/w/core-1_h.out", "--json-ui"],
                              env=dict(self.env, FAKE_MODE="ok"), capture_output=True,
                              text=True)
        self.assertEqual(proc.returncode, 10)
        self.assertEqual(proc.stdout, '[{"program": "CBMC 6.11.0"}]\n'
                                      '--flag /w/core-1_h.out --json-ui\n')
        end = [r for r in self.records() if r["event"] == "end"][0]
        self.assertEqual((end["goto"], end["exit"], end["capped"]),
                         ("/w/core-1_h.out", 10, False))
        self.assertGreater(end["maxrss_kib"], 64 * 1024)

    def test_cap_kills_and_reports_137(self):
        start = time.monotonic()
        proc = subprocess.run(["cbmc", "/w/x.out"], capture_output=True,
                              env=dict(self.env, FAKE_MODE="hog",
                                       CENSUS_RSS_CAP_KIB=str(200 * 1024)), timeout=60)
        self.assertEqual(proc.returncode, 137)
        self.assertLess(time.monotonic() - start, 30)
        end = [r for r in self.records() if r["event"] == "end"][0]
        self.assertTrue(end["capped"])
        self.assertEqual(end["signal"], signal.SIGKILL)
        self.assertGreater(end["maxrss_kib"], 200 * 1024)

    def test_signal_is_mirrored(self):
        proc = subprocess.run(["cbmc", "/w/x.out"], env=dict(self.env, FAKE_MODE="segv"),
                              capture_output=True)
        self.assertEqual(proc.returncode, 128 + signal.SIGSEGV)

    def test_child_dies_with_killed_shim(self):
        proc = subprocess.Popen(["cbmc", "/w/x.out"], env=dict(self.env, FAKE_MODE="sleep"),
                                stdout=subprocess.DEVNULL)
        for _ in range(100):
            if os.path.exists(self.pidfile) and open(self.pidfile).read():
                break
            time.sleep(0.05)
        time.sleep(0.5)
        child = self.child_pid(self.pidfile)
        proc.kill()
        proc.wait()
        self.assertTrue(self.wait_dead(child), "real cbmc outlived the killed shim")
        self.assertTrue(any(r["event"] == "beat" for r in self.records()))

    def test_memguard_kills_the_largest_live_cbmc(self):
        out = os.path.join(self.tmp, "inv")
        os.makedirs(out)
        log = os.path.join(out, "cbmc-rss.jsonl")
        proc = subprocess.Popen(["cbmc", "/w/core-1_g.out"], stdout=subprocess.DEVNULL,
                                env=dict(self.env, FAKE_MODE="sleep", CENSUS_RSS_LOG=log))
        for _ in range(100):
            if os.path.exists(log) and "start" in open(log).read():
                break
            time.sleep(0.05)
        # A floor above any real MemAvailable: one guard step must kill the live CBMC.
        rc = census.main(["memguard", "--out", out, "--min-available-kib", str(10 ** 12),
                          "--once", "--print-every", "0"])
        self.assertEqual(rc, 0)
        self.assertEqual(proc.wait(timeout=30), 137)
        kill = [json.loads(line) for line in open(os.path.join(out, "memguard.jsonl"))]
        self.assertEqual([(k["event"], k["goto"]) for k in kill],
                         [("memguard_kill", "/w/core-1_g.out")])
        self.assertTrue(open(os.path.join(out, "memavailable.tsv")).read().strip())
        rss = census.rss_by_harness(log, {"core-1_g": "h"}, os.path.join(out, "memguard.jsonl"))
        self.assertTrue(rss["h"]["guarded"])
        self.assertFalse(rss["h"]["capped"])
        row = census.classify(export_entry("h", kind="OUT_OF_MEMORY"), rss["h"],
                              census.load_hints())
        self.assertEqual(row["oom_source"], "CENSUS_MEMGUARD")
        self.assertEqual(census.summary_bucket(dict(row, outcome="OOM")), "OOM_GUARD")

    def test_guard_step_choice(self):
        proc = os.path.join(self.tmp, "proc")

        def fake(pid, comm, pgrp, rss, state="S"):
            write(os.path.join(proc, str(pid), "stat"), f"{pid} ({comm}) {state} 1 {pgrp} 0\n")
            write(os.path.join(proc, str(pid), "status"), f"Name: x\nVmRSS:\t{rss} kB\n")
        fake(101, "cbmc", 101, 5000)
        fake(201, "kissat", 101, 4000)          # group 101: CBMC + solver = 9000
        fake(102, "cbmc", 102, 8000)            # group 102: 8000
        fake(103, "bash", 103, 99999)           # pid 103 reused as leader of a new group
        fake(205, "kissat", 105, 7000)          # group 105: CBMC gone, solver left
        fake(206, "kissat", 106, 0, state="Z")  # group 106: only a zombie left
        fake(107, "sleep", 1, 10)               # pid 107 reused, not a group leader
        fake(207, "kissat", 107, 6000)          # group 107: CBMC gone, solver left
        log = os.path.join(self.tmp, "rss.jsonl")
        with open(log, "w") as handle:
            for pid in (101, 102, 103, 104, 105, 106, 107):
                handle.write(json.dumps({"event": "start", "pid": pid, "goto": f"/g{pid}.out"})
                             + "\n")
            handle.write(json.dumps({"event": "end", "pid": 104, "goto": "/g104.out"}) + "\n")
        live = census.LiveCbmc(log, proc)
        killed = []
        guard = os.path.join(self.tmp, "guard.jsonl")

        def kill(pgid, sig):
            killed.append((pgid, sig))
            for pid in os.listdir(proc):  # the fake kernel: the group's processes vanish
                with open(os.path.join(proc, pid, "stat")) as handle:
                    if int(handle.read().split()[4]) == pgid:
                        shutil.rmtree(os.path.join(proc, pid))
        recs = census.guard_step(live, 2000, 1000, guard, kill)
        self.assertEqual([(r["event"], r["pgid"], r["rss_kib"]) for r in recs],
                         [("orphan_kill", 105, 7000), ("orphan_kill", 107, 6000)])
        self.assertEqual(census.guard_step(live, 2000, 1000, guard, kill), [])
        recs = census.guard_step(live, 500, 1000, guard, kill)
        self.assertEqual([(r["event"], r["pgid"], r["rss_kib"], r["procs"]) for r in recs],
                         [("memguard_kill", 101, 9000, 2)])
        self.assertEqual(census.guard_step(live, 500, 0, guard, kill), [])
        self.assertEqual([r["pgid"] for r in census.guard_step(live, 500, 1000, guard, kill)],
                         [102])
        self.assertEqual(census.guard_step(live, 500, 1000, guard, kill), [])
        # The reused leader 103, the zombie and pid 107 itself were never signalled.
        self.assertEqual([k[0] for k in killed], [105, 107, 101, 102])
        self.assertTrue(os.path.isdir(os.path.join(proc, "103")))

    def test_no_real_cbmc(self):
        os.remove(os.path.join(self.real, "cbmc"))
        proc = subprocess.run(["cbmc", "--version"], env=self.env, capture_output=True)
        self.assertEqual(proc.returncode, 127)
        self.assertEqual(proc.stdout, b"")


class RunInvocationTests(unittest.TestCase):
    """run-invocation.sh against a fake run-kani.sh that records its argv and environment."""

    def test_argv_reaches_run_kani(self):
        tmp = tempfile.mkdtemp()
        try:
            std = fake_std(os.path.join(tmp, "std"))
            write(os.path.join(std, "scripts", "run-kani.sh"), textwrap.dedent("""\
                #!/usr/bin/env bash
                printf '%s\\n' "$@" > "$FAKE_ARGV"
                readlink "$2/result_output_dir" > "$FAKE_LINK"
                env | grep -E '^(KANI_|WORKER_|RUSTFLAGS)' | sort > "$FAKE_ENV"
                # Give the memguard time for its first sample, as any real run does.
                for _ in $(seq 100); do [[ -s "$FAKE_TSV" ]] && break; sleep 0.1; done
                mkdir -p "$2/result_output_dir" "$2/kani_build"
                echo "Building Kani from commit: x"; echo "Kani build completed successfully!"
                echo "Running Kani verify-std command..."
                exit 3
                """), 0o755)
            shim = os.path.join(tmp, "shim")
            write(os.path.join(shim, "cbmc"), "#!/bin/sh\nexit 0\n", 0o755)
            out = os.path.join(tmp, "inv")
            census.main(["prepare", "--config", "U2", "--partition", "4", "--std", std,
                         "--out", out])
            env = dict(os.environ, PATH=f"{shim}:/usr/bin:/bin",
                       FAKE_ARGV=os.path.join(tmp, "argv"), FAKE_ENV=os.path.join(tmp, "env"),
                       FAKE_LINK=os.path.join(tmp, "link"),
                       FAKE_TSV=os.path.join(out, "memavailable.tsv"),
                       WORKER_INDEX="1", WORKER_TOTAL="4", RUSTFLAGS="--cfg x")
            proc = subprocess.run(["bash", os.path.join(HERE, "run-invocation.sh"), std, out],
                                  env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(open(os.path.join(out, "run-kani.exit")).read().strip(), "3")
            argv = open(os.path.join(tmp, "argv")).read().splitlines()
            req = census.load_json(os.path.join(out, "request.json"))
            self.assertEqual(argv, ["--path", os.path.realpath(std), "--kani-args"] +
                             req["kani_args"])
            env_seen = open(os.path.join(tmp, "env")).read()
            self.assertNotIn("WORKER_", env_seen)
            self.assertNotIn("RUSTFLAGS", env_seen)
            self.assertIn("KANI_REPO_URL=https://github.com/Tiramisu-Cake/kani.git", env_seen)
            self.assertIn("KANI_TOML_FILE=", env_seen)
            marks = census.phase_times(os.path.join(out, "run-kani.stamped.log"))
            self.assertTrue(marks["build_start"] and marks["build_end"] and marks["verify_start"])
            self.assertTrue(os.path.isdir(os.path.join(out, "result_output_dir")))
            self.assertFalse(os.path.lexists(os.path.join(std, "result_output_dir")))
            # The memguard sampled memory and wrote its first line to the job log.
            self.assertTrue(open(os.path.join(out, "memavailable.tsv")).read().strip())
            self.assertIn("census-mem:", proc.stdout)
            self.assertEqual(req["memguard_min_available_kib"], 1024 * 1024)
            # During the run, <std>/result_output_dir was a symlink to the invocation dir.
            self.assertEqual(open(os.path.join(tmp, "link")).read().strip(),
                             os.path.join(os.path.realpath(out), "result_output_dir"))
        finally:
            shutil.rmtree(tmp)

    def test_dead_memguard_is_reported(self):
        tmp = tempfile.mkdtemp()
        try:
            std = fake_std(os.path.join(tmp, "std"))
            write(os.path.join(std, "scripts", "run-kani.sh"),
                  "#!/usr/bin/env bash\nsleep 2\nexit 0\n", 0o755)
            shim = os.path.join(tmp, "shim")
            write(os.path.join(shim, "cbmc"), "#!/bin/sh\nexit 0\n", 0o755)
            out = os.path.join(tmp, "inv")
            census.main(["prepare", "--config", "U", "--partition", "1", "--std", std,
                         "--out", out])
            req = census.load_json(os.path.join(out, "request.json"))
            req["memguard_min_available_kib"] = "not-a-number"  # the memguard exits at once
            census.write_json(os.path.join(out, "request.json"), req)
            proc = subprocess.run(["bash", os.path.join(HERE, "run-invocation.sh"), std, out],
                                  env=dict(os.environ, PATH=f"{shim}:/usr/bin:/bin"),
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("memguard exited early with status 2", proc.stderr)
            census.main(["collect", "--out", out])
            summary = census.load_json(os.path.join(out, "summary.json"))
            self.assertTrue(any("memguard exited early (status 2)" in w
                                for w in summary["warnings"]), summary["warnings"])
        finally:
            shutil.rmtree(tmp)

    def test_output_files_survive_a_cut_step(self):
        tmp = tempfile.mkdtemp()
        try:
            std = fake_std(os.path.join(tmp, "std"))
            write(os.path.join(std, "scripts", "run-kani.sh"), textwrap.dedent("""\
                #!/usr/bin/env bash
                mkdir -p "$2/result_output_dir"
                printf 'VERIFICATION:- SUCCESSFUL\\nVerification Time: 1s\\n' \\
                  > "$2/result_output_dir/$FAKE_NAME"
                sleep 60
                """), 0o755)
            shim = os.path.join(tmp, "shim")
            write(os.path.join(shim, "cbmc"), "#!/bin/sh\nexit 0\n", 0o755)
            out = os.path.join(tmp, "inv")
            census.main(["prepare", "--config", "V1", "--partition", "1", "--std", std,
                         "--out", out])
            name = census.load_json(os.path.join(out, "request.json"))["harnesses"][0]["harness"]
            env = dict(os.environ, PATH=f"{shim}:/usr/bin:/bin", FAKE_NAME=name)
            proc = subprocess.Popen(["bash", os.path.join(HERE, "run-invocation.sh"), std, out],
                                    env=env, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, start_new_session=True)
            target = os.path.join(out, "result_output_dir", name)
            for _ in range(200):
                if os.path.exists(target):
                    break
                time.sleep(0.05)
            os.killpg(proc.pid, signal.SIGKILL)  # what a step timeout does to the tree
            proc.wait()
            self.assertTrue(os.path.isfile(target), "per-harness output lost with the step")
            self.assertFalse(os.path.exists(os.path.join(out, "run-kani.exit")))
            census.write_json(os.path.join(out, "std.json"), {})
            self.assertEqual(census.main(["collect", "--out", out]), 0)
            row = list(csv.DictReader(open(os.path.join(out, "results.csv"))))[0]
            self.assertEqual((row["outcome"], row["result_source"]), ("VERIFIED", "OUTPUT_FILE"))
        finally:
            shutil.rmtree(tmp)



def glob_regex(pattern):
    """actions/upload-artifact style glob (`**`, `*`) as a regex over absolute paths."""
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(out + "(?:/.*)?$")


def upload_steps():
    import yaml
    with open(os.path.join(os.path.dirname(HERE), ".github", "workflows",
                           "ch8-ub-census.yml")) as handle:
        wf = yaml.safe_load(handle)
    found = {}
    for job_name in ("census", "controls"):
        steps = wf["jobs"][job_name]["steps"]
        names = [st.get("name") for st in steps]
        up = steps[names.index("Upload results")]
        pack = steps[names.index("Pack per-harness output files")]
        found[job_name] = (up, pack, names.index("Pack per-harness output files") <
                           names.index("Upload results"))
    return found


class UploadPathTests(unittest.TestCase):
    """No uploaded path may contain a character upload-artifact rejects."""
    FORBIDDEN = set(':"<>|*?')

    def test_workflow_excludes_raw_output_and_packs_it(self):
        for job, (up, pack, ordered) in upload_steps().items():
            self.assertTrue(ordered, job)
            self.assertEqual((up.get("if"), pack.get("if")), ("always()", "always()"), job)
            lines = up["with"]["path"].splitlines()
            self.assertEqual(lines, ["${{ runner.temp }}/census",
                                     "!${{ runner.temp }}/census/**/result_output_dir/**"], job)
            self.assertIn("pack-outputs.sh", pack["run"])

    def test_uploaded_paths_have_no_forbidden_characters(self):
        tmp = tempfile.mkdtemp()
        try:
            root = os.path.join(tmp, "census")
            std = fake_std(os.path.join(tmp, "std"))
            names = []
            for config, part in (("U", 1), ("V1", 3)):
                out = os.path.join(root, f"{config}-p{part}")
                census.main(["prepare", "--config", config, "--partition", str(part),
                             "--std", std, "--out", out])
                req = census.load_json(os.path.join(out, "request.json"))
                for item in req["harnesses"][:3]:
                    write(os.path.join(out, "result_output_dir", item["harness"]),
                          "VERIFICATION:- SUCCESSFUL\nVerification Time: 1s\n")
                    names.append(item["harness"])
                census.main(["collect", "--out", out])
            self.assertTrue(all("::" in n for n in names))
            subprocess.run(["bash", os.path.join(HERE, "pack-outputs.sh"), root], check=True,
                           capture_output=True)
            up, _, _ = upload_steps()["census"]
            patterns = [p.replace("${{ runner.temp }}", tmp) for p in up["with"]["path"].splitlines()]
            include = [p for p in patterns if not p.startswith("!")]
            exclude = [glob_regex(p[1:]) for p in patterns if p.startswith("!")]
            uploaded = []
            for base in include:
                for dirpath, _, files in os.walk(base):
                    for name in files:
                        path = os.path.join(dirpath, name)
                        if not any(rx.match(path) for rx in exclude):
                            uploaded.append(path)
            self.assertTrue(uploaded)
            for path in uploaded:
                rel = os.path.relpath(path, tmp)
                self.assertFalse(set(rel) & self.FORBIDDEN, rel)
            tars = [p for p in uploaded if p.endswith("result_output_dir.tar.gz")]
            self.assertEqual(len(tars), 2)
            import tarfile
            members = set()
            for tar in tars:
                with tarfile.open(tar) as handle:
                    members |= {os.path.basename(m.name) for m in handle.getmembers()
                                if m.isfile()}
            self.assertEqual(members, set(names))
            self.assertTrue(any(p.endswith("results.csv") for p in uploaded))
        finally:
            shutil.rmtree(tmp)


class WorkflowSelectionTests(unittest.TestCase):
    """Jobs start only as the gate selects them; the aggregate reads the reused runs."""

    def test_jobs_follow_the_gate(self):
        import yaml
        with open(os.path.join(os.path.dirname(HERE), ".github", "workflows",
                               "ch8-ub-census.yml")) as handle:
            wf = yaml.safe_load(handle)
        jobs = wf["jobs"]
        self.assertEqual(set(jobs["gate"]["outputs"]), {"census_matrix", "census_count",
                                                       "controls", "controls_count",
                                                       "discover", "crash_diag",
                                                       "crash_diag_config"})
        self.assertIn("--github-output", jobs["gate"]["steps"][-1]["run"])
        self.assertEqual(jobs["discover"]["if"], "needs.gate.outputs.discover == 'true'")
        # Census and control jobs wait for the discover job (build of the census Kani and the
        # list of 255) and are skipped when it fails; with the discovery reused, they do not.
        after_discover = ("(needs.discover.result == 'success' || "
                          "needs.gate.outputs.discover != 'true')")
        for job, count in (("census", "census_count"), ("controls", "controls_count")):
            self.assertEqual(jobs[job]["needs"], ["gate", "discover"])
            self.assertEqual(jobs[job]["if"],
                             f"!cancelled() && needs.gate.result == 'success' && "
                             f"needs.gate.outputs.{count} != '0' && {after_discover}")
        self.assertEqual(jobs["census"]["strategy"]["matrix"],
                         "${{ fromJSON(needs.gate.outputs.census_matrix) }}")
        self.assertEqual(jobs["controls"]["strategy"]["matrix"]["kani"],
                         "${{ fromJSON(needs.gate.outputs.controls) }}")
        census_steps = {st["name"]: st for st in jobs["census"]["steps"]}
        self.assertIn('--shard "${{ matrix.shard }}"',
                      census_steps["Prepare the invocation"]["run"])
        self.assertIn('--layout-job "${{ matrix.id }}"',
                      census_steps["Prepare the invocation"]["run"])
        self.assertEqual(census_steps["Upload results"]["with"]["name"],
                         "ub-census-${{ matrix.id }}")
        agg = jobs["aggregate"]
        self.assertEqual(agg["if"], "always() && needs.gate.result == 'success' && "
                                    "needs.gate.outputs.crash_diag != 'true'")
        self.assertEqual(agg["permissions"], {"contents": "read", "actions": "read"})
        steps = {st["name"]: st for st in agg["steps"]}
        self.assertIn("gh run download", steps["Download results of the reused runs"]["run"])
        run = steps["Aggregate this run and the reused runs"]["run"]
        for flag in ("--request ctl/ch8-ub-census/RUN-REQUEST.json", "--reuse-root",
                     '--run-id "$GITHUB_RUN_ID"'):
            self.assertIn(flag, run)
        self.assertEqual(steps["Upload summary"]["if"], "always()")


class Fix2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.std = fake_std(os.path.join(self.tmp, "std"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_incomplete_export_is_reported(self):
        out = os.path.join(self.tmp, "V1-p1")
        census.main(["prepare", "--config", "V1", "--partition", "1", "--std", self.std,
                     "--out", out])
        req = census.load_json(os.path.join(out, "request.json"))
        # Kani's early export already carries the full selection, but no harness results.
        doc = export_doc(req, [], run_state="INCOMPLETE", harness_selection={
            "matched_count": len(req["harnesses"]), "unmatched_filters": []})
        census.write_json(os.path.join(out, "export.json"), doc)
        census.write_json(os.path.join(out, "kani.json"),
                          {"head": req["kani"]["commit"], "tree": req["kani"]["tree"]})
        census.write_json(os.path.join(out, "std.json"),
                          {"head": req["std_commit"], "tree": req["std_tree"]})
        name = req["harnesses"][0]["harness"]
        write(os.path.join(out, "result_output_dir", name),
              "VERIFICATION:- SUCCESSFUL\nVerification Time: 1s\n")
        census.main(["collect", "--out", out])
        summary = census.load_json(os.path.join(out, "summary.json"))
        self.assertEqual(summary["export_run_state"], "INCOMPLETE")
        self.assertTrue(any("run_state INCOMPLETE" in w for w in summary["warnings"]))
        self.assertTrue(summary["identity_ok"])
        self.assertEqual(summary["counts"]["VERIFIED"], 1)
        self.assertEqual(summary["counts"]["NOT_RUN"], len(req["harnesses"]) - 1)

    def test_aggregate_reports_orphans(self):
        inp = os.path.join(self.tmp, "in")
        os.makedirs(os.path.join(inp, "ub-census-U-p2", "U-p2"))
        census.write_json(os.path.join(inp, "ub-census-U-p2", "U-p2", "summary.json"),
                          {"invocation": "U-p2", "identity_ok": True, "problems": []})
        write(os.path.join(inp, "ub-census-U-p3", "U-p3", "results.csv"),
              ",".join(census.CSV_FIELDS) + "\n")
        dst = os.path.join(self.tmp, "sum")
        self.assertEqual(census.main(["aggregate", "--input", inp, "--out", dst]), 0)
        md = open(os.path.join(dst, "SUMMARY.md")).read()
        self.assertIn("- aggregate: U-p2: summary.json without results.csv", md)
        self.assertIn("U-p3/results.csv has no summary.json", md)
        self.assertIn("two CBMC processes together", md)


P_N8 = "slice::sort::shared::smallsort::verify::"


def committed_request():
    return census.load_json(cfg_src("RUN-REQUEST.json"))


class SubsetTests(unittest.TestCase):
    """N8 head: U, V0, V1 and U2 run only the changed harnesses and the anchors."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.std = fake_std(os.path.join(self.tmp, "std"))
        self.configs, self.rows = census.load_configs(), census.load_harnesses()
        self.request = committed_request()
        self.request_path = os.path.join(self.tmp, "request.json")
        census.write_json(self.request_path, self.request)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_committed_subset(self):
        sub = self.request["run"]["census_subset"]
        self.assertEqual(sub["configs"], ["U", "V0", "V1", "U2"])
        self.assertEqual((len(sub["affected"]), len(sub["anchors"]), sub["shard_size"]),
                         (11, 5, 8))
        previous = {r["harness"] for r in census.load_previous(self.configs)}
        new = {r["harness"] for r in self.rows} - previous
        self.assertEqual(len(new), 8)
        self.assertTrue(new <= set(sub["affected"]))
        # The other three affected harnesses are the earlier insert_tail Checks.
        self.assertEqual(sorted(set(sub["affected"]) - new), [
            P_N8 + "helper_contracts::insert_tail_safety_u64_tail1_to4_backing5",
            P_N8 + "insert_tail_contracts::insert_tail_safety_u64_backing17_tail1_to7",
            P_N8 + "insert_tail_contracts::insert_tail_safety_u64_backing17_tail8_to15"])
        self.assertTrue(set(sub["anchors"]) <= previous)
        plan = census.subset_plan(sub, self.rows)
        self.assertEqual([j["id"] for j in plan],
                         [f"{c}-s{k}" for c in ("U", "V0", "V1", "U2") for k in (1, 2)])
        self.assertEqual({len(j["harnesses"]) for j in plan}, {8})
        for config in sub["configs"]:
            got = [h for j in plan if j["config"] == config for h in j["harnesses"]]
            self.assertEqual(sorted(got), sorted(sub["affected"] + sub["anchors"]))
        self.assertEqual(self.request["run"]["pr_controls"],
                         {"configs": ["U", "V0", "V1", "V2b", "U2"]})
        self.assertEqual(self.request["go"], False)

    def test_prepare_subset(self):
        out = os.path.join(self.tmp, "U2-s2")
        self.assertEqual(census.main(["prepare", "--config", "U2", "--subset-shard", "2",
                                      "--request", self.request_path, "--std", self.std,
                                      "--out", out]), 0)
        req = census.load_json(os.path.join(out, "request.json"))
        job = [j for j in census.subset_plan(self.request["run"]["census_subset"], self.rows)
               if j["id"] == "U2-s2"][0]
        self.assertEqual([h["harness"] for h in req["harnesses"]], job["harnesses"])
        positions = census.census_positions(self.rows, 4)
        roles = census.subset_roles(self.request["run"]["census_subset"])
        for h in req["harnesses"]:
            self.assertEqual((h["partition"], h["role"]), (positions[h["harness"]][0],
                                                           roles[h["harness"]]))
        self.assertEqual((req["partition"], req["shard"], req["shards"], req["jobs"],
                          req["rss_cap_kib"], req["memguard_min_available_kib"]),
                         (None, 2, 2, 1, 13631488, 1048576))
        self.assertEqual(open(os.path.join(out, "kani-version.toml")).read(),
                         '[kani]\ncommit = "b66a0ebef349d092f381c4f5a1048c6e3641e242"\n')
        for bad in (["--config", "U2", "--subset-shard", "3"],
                    ["--config", "V2b", "--subset-shard", "1"]):
            self.assertEqual(census.main(["prepare", *bad, "--request", self.request_path,
                                          "--std", self.std, "--out", out]), 2)

    def test_prepare_pr_controls(self):
        out = os.path.join(self.tmp, "U-prc")
        self.assertEqual(census.main(["prepare", "--config", "U", "--pr-controls", "--request",
                                      self.request_path, "--std", self.std, "--out", out]), 0)
        req = census.load_json(os.path.join(out, "request.json"))
        self.assertEqual((req["kind"], req["invocation"], req["partition"], req["rustflags"],
                          req["flags"]),
                         ("prcontrol", "U-prc", 0, "--cfg kani_smallsort_controls",
                          ["-Z", "uninit-checks"]))
        self.assertEqual([h["harness"].split("::")[-1] for h in req["harnesses"]],
                         ["rejects_insert_tail_equal_begin_u64", "n8_fallback_corrupt_low_bit"])
        self.assertEqual(open(os.path.join(out, "env.sh")).read(), "")
        no = dict(self.request, run=dict(self.request["run"], pr_controls={"configs": ["V1"]}))
        census.write_json(self.request_path, no)
        self.assertEqual(census.main(["prepare", "--config", "U", "--pr-controls", "--request",
                                      self.request_path, "--std", self.std, "--out", out]), 2)

    def test_pr_control_expectations_match_the_source(self):
        """The expected lines name the replaced requires of insert_tail and the multiplicity
        assertion of the corruption control at ba127f03ae."""
        repo = os.path.dirname(HERE)
        std = self.configs["std"]["census_commit"]
        try:
            show = lambda path: subprocess.run(  # noqa: E731
                ["git", "-C", repo, "show", f"{std}:library/{path}"], check=True,
                capture_output=True, text=True).stdout.splitlines()
            smallsort = show("core/src/slice/sort/shared/smallsort.rs")
            n8 = show("core/src/slice/sort/shared/smallsort/verify/fallback_n8.rs")
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("census commit not available")
        rejects, corrupt = self.configs["pr_controls"]["harnesses"]
        low, high = rejects["expected"]["lines"]
        self.assertEqual(smallsort[low - 1], "#[safety::requires(")
        self.assertEqual(smallsort[low].strip(), "begin < tail")
        self.assertTrue(smallsort[high - 1].startswith("unsafe fn insert_tail<"))
        line = corrupt["expected"]["lines"][0]
        self.assertIn('"N8_FALLBACK_FULL_MULTIPLICITY"', n8[line - 1])
        self.assertIn("#[cfg(kani_smallsort_controls)]", n8[n8.index(
            "fn n8_fallback_corrupt_low_bit() {") - 4])

    def test_subset_checks(self):
        good = self.request
        self.assertEqual(census.check_selection(good, self.configs), [])

        def broken(mutate):
            req = json.loads(json.dumps(good))
            mutate(req["run"]["census_subset"], req)
            return census.check_selection(req, self.configs)
        new_leaf = P_N8 + "fallback_n8::n8_leaf_r3_check"
        cases = [
            (lambda s, q: s["affected"].remove(new_leaf), "new on this head must be affected"),
            (lambda s, q: s["anchors"].append(new_leaf), "affected and anchor at once"),
            (lambda s, q: s["anchors"].append(P_N8 + "x::y"), "outside harnesses.tsv"),
            (lambda s, q: s["configs"].append("W"), "unknown configs"),
            (lambda s, q: s.update(shard_size=0), "shard_size must be"),
            (lambda s, q: s.pop("anchors"), "anchors missing"),
            (lambda s, q: s.update(anchors=[]), "anchors must be a non-empty list"),
            (lambda s, q: s["affected"].append(s["affected"][0]), "affected lists an entry"),
            (lambda s, q: q["run"]["census_configs"].append("U"), "U already taken"),
            (lambda s, q: s["configs"].remove("V0"), "neither run nor reused: V0"),
            (lambda s, q: q["run"]["pr_controls"]["configs"].append("W"),
             "run no census or subset job"),
            (lambda s, q: q["run"]["pr_controls"].update(configs=[]), "non-empty list"),
        ]
        for mutate, needle in cases:
            problems = broken(mutate)
            self.assertTrue(any(needle in p for p in problems), (needle, problems))
        # An anchor must have a row on the previous head.
        req = json.loads(json.dumps(good))
        req["run"]["census_subset"]["affected"].remove(new_leaf)
        req["run"]["census_subset"]["anchors"].append(new_leaf)
        problems = census.check_selection(req, self.configs)
        self.assertTrue(any("anchors without a previous row" in p for p in problems), problems)


class PrControlTests(unittest.TestCase):
    """Verdicts of the pr752 controls from their export."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        std = fake_std(os.path.join(self.tmp, "std"))
        path = os.path.join(self.tmp, "request.json")
        census.write_json(path, committed_request())
        self.out = os.path.join(self.tmp, "V2b-prc")
        census.main(["prepare", "--config", "V2b", "--pr-controls", "--request", path,
                     "--std", std, "--out", self.out])
        self.req = census.load_json(os.path.join(self.out, "request.json"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_entries(self, rejects, corrupt):
        req = self.req
        names = [h["harness"] for h in req["harnesses"]]
        entries = [export_entry(names[0], **rejects), export_entry(names[1], **corrupt)]
        census.write_json(os.path.join(self.out, "export.json"), export_doc(req, entries))
        census.write_json(os.path.join(self.out, "kani.json"),
                          {"head": req["kani"]["commit"], "tree": req["kani"]["tree"]})
        census.write_json(os.path.join(self.out, "std.json"),
                          {"head": req["std_commit"], "tree": req["std_tree"]})
        self.assertEqual(census.main(["collect", "--out", self.out]), 0)
        summary = census.load_json(os.path.join(self.out, "summary.json"))
        rows = list(csv.DictReader(open(os.path.join(self.out, "results.csv"))))
        self.assertEqual({r["partition"] for r in rows}, {"0"})
        self.assertEqual({r["role"] for r in rows}, {"pr-control"})
        return {k: v["verdict"] for k, v in summary["pr_control"].items()}, summary

    def test_verdicts(self):
        ss = "/w/head/library/core/src/slice/sort/shared/smallsort.rs"
        n8 = "/w/head/library/core/src/slice/sort/shared/smallsort/verify/fallback_n8.rs"
        req_fail = prop("insert_tail::{closure#2}.precondition.1", "precondition",
                        "begin < tail && insert_tail_contract_len(begin, tail) > 1 && x",
                        file=ss, line="668")
        mult = prop("n8_fallback_corrupt_low_bit.assertion.9", "assertion",
                    "N8_FALLBACK_FULL_MULTIPLICITY", file=n8, line="397")
        uns = prop("u.unsupported_construct.1", "unsupported_construct", "x")
        ub = prop("ptr::read::<u64>.safety_check.1", "safety_check",
                  "Undefined Behavior: Reading from an uninitialized pointer of type `u64`",
                  file="/w/head/library/core/src/ptr/mod.rs", line="1801")
        fail = lambda *f: {"verdict": "FAILURE", "failed": list(f)}  # noqa: E731
        verdicts, summary = self.run_entries(fail(req_fail), fail(mult))
        self.assertEqual(verdicts, {"rejects_insert_tail_equal_begin_u64": "MATCH",
                                    "n8_fallback_corrupt_low_bit": "MATCH"})
        self.assertEqual(summary["rustflags"], "--cfg kani_smallsort_controls")
        verdicts, summary = self.run_entries(fail(req_fail, uns), fail(mult, ub))
        self.assertEqual(verdicts, {"rejects_insert_tail_equal_begin_u64": "MATCH",
                                    "n8_fallback_corrupt_low_bit": "MISMATCH"})
        v = summary["pr_control"]["n8_fallback_corrupt_low_bit"]
        self.assertEqual((v["n_expected"], v["n_unsupported"], len(v["unexpected"])), (1, 0, 1))
        self.assertEqual(summary["pr_control"]["rejects_insert_tail_equal_begin_u64"]
                         ["n_unsupported"], 1)
        verdicts, _ = self.run_entries(fail(uns), {})
        self.assertEqual(verdicts, {"rejects_insert_tail_equal_begin_u64": "FLAG_NOT_WORKING",
                                    "n8_fallback_corrupt_low_bit": "MISMATCH"})
        verdicts, _ = self.run_entries(fail(dict(req_fail, line="620")),
                                       fail(dict(mult, description="N8_FALLBACK_X")))
        self.assertEqual(set(verdicts.values()), {"MISMATCH"})
        verdicts, _ = self.run_entries({"kind": "TIMEOUT"}, fail(mult))
        self.assertEqual(verdicts["rejects_insert_tail_equal_begin_u64"], "TIMEOUT")


class RustflagsGuardTests(unittest.TestCase):
    """run-invocation.sh sets RUSTFLAGS only for an invocation that asks for it, and only after
    an earlier invocation of the job built the same Kani."""

    def run_prc(self, built_commit):
        tmp = tempfile.mkdtemp()
        try:
            std = fake_std(os.path.join(tmp, "std"))
            write(os.path.join(std, "scripts", "run-kani.sh"), textwrap.dedent("""\
                #!/usr/bin/env bash
                env | grep -E '^RUSTFLAGS' > "$FAKE_ENV"
                for _ in $(seq 100); do [[ -s "$FAKE_TSV" ]] && break; sleep 0.1; done
                exit 0
                """), 0o755)
            if built_commit:
                kb = os.path.join(std, "kani_build")
                subprocess.run(["git", "init", "-q", kb], check=True)
                subprocess.run(["git", "-C", kb, "-c", "user.name=t", "-c", "user.email=t@t",
                                "commit", "-q", "--allow-empty", "-m", "x"], check=True)
                write(os.path.join(kb, "target", "kani", "bin", "kani-driver"), "#!/bin/sh\n",
                      0o755)
            shim = os.path.join(tmp, "shim")
            write(os.path.join(shim, "cbmc"), "#!/bin/sh\nexit 0\n", 0o755)
            path = os.path.join(tmp, "request.json")
            census.write_json(path, committed_request())
            out = os.path.join(tmp, "U-prc")
            census.main(["prepare", "--config", "U", "--pr-controls", "--request", path,
                         "--std", std, "--out", out])
            if built_commit:
                req = census.load_json(os.path.join(out, "request.json"))
                head = subprocess.run(["git", "-C", os.path.join(std, "kani_build"), "rev-parse",
                                       "HEAD"], capture_output=True, text=True).stdout.strip()
                req["kani"]["commit"] = head if built_commit == "same" else "0" * 40
                census.write_json(os.path.join(out, "request.json"), req)
            env = dict(os.environ, PATH=f"{shim}:/usr/bin:/bin", RUSTFLAGS="--cfg stray",
                       FAKE_ENV=os.path.join(tmp, "env"),
                       FAKE_TSV=os.path.join(out, "memavailable.tsv"))
            proc = subprocess.run(["bash", os.path.join(HERE, "run-invocation.sh"), std, out],
                                  env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            seen = open(os.path.join(tmp, "env")).read() if os.path.exists(
                os.path.join(tmp, "env")) else None
            return open(os.path.join(out, "run-kani.exit")).read().strip(), seen, proc.stderr
        finally:
            shutil.rmtree(tmp)

    def test_guard(self):
        status, seen, err = self.run_prc(None)
        self.assertEqual((status, seen), ("no-prior-kani-build", None))
        self.assertIn("needs Kani", err)
        status, seen, _ = self.run_prc("other")
        self.assertEqual((status, seen), ("no-prior-kani-build", None))
        status, seen, _ = self.run_prc("same")
        self.assertEqual((status, seen.strip()), ("0", "RUSTFLAGS=--cfg kani_smallsort_controls"))


class SubsetAggregateTests(unittest.TestCase):
    """The aggregate of an N8 run: V2b on all harnesses, the subset configs on their list, and
    the pr752 controls beside the census rows."""

    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.mkdtemp()
        cls.std = fake_std(os.path.join(cls.base, "std"))
        cls.request = committed_request()
        cls.request_path = os.path.join(cls.base, "request.json")
        census.write_json(cls.request_path, cls.request)
        configs, rows = census.load_configs(), census.load_harnesses()
        tree = os.path.join(cls.base, "tree")
        this = os.path.join(tree, "in")
        prep = os.path.join(tree, "prep")
        matrix = json.loads(census.gate_outputs(cls.request, configs, rows)
                            ["census_matrix"])["include"]
        for m in matrix:
            out = os.path.join(prep, m["id"])
            args = ["prepare", "--config", m["config"], "--std", cls.std, "--out", out]
            args += (["--subset-shard", str(m["shard"]), "--request", cls.request_path]
                     if m["mode"] == "subset" else ["--partition", str(m["partition"]),
                                                    "--shard", str(m["shard"])])
            assert census.main(args) == 0
            req = census.load_json(os.path.join(out, "request.json"))
            CrossRunAggregateTests.write_inv(os.path.join(this, "ub-census-" + m["id"], m["id"]),
                                             req)
            # collect writes each harness's partition and role.
            path = os.path.join(this, "ub-census-" + m["id"], m["id"], "results.csv")
            items = {h["harness"]: h for h in req["harnesses"]}
            rows_ = list(csv.DictReader(open(path)))
            for r in rows_:
                r.update(partition=str(items[r["harness"]].get("partition", req["partition"])),
                         role=items[r["harness"]].get("role", ""))
            with open(path, "w", newline="") as handle:
                w = csv.DictWriter(handle, fieldnames=list(rows_[0]))
                w.writeheader()
                w.writerows(rows_)
            if m["prc"] == "yes":
                pout = os.path.join(prep, m["config"] + "-prc")
                assert census.main(["prepare", "--config", m["config"], "--pr-controls",
                                    "--request", cls.request_path, "--std", cls.std,
                                    "--out", pout]) == 0
                preq = census.load_json(os.path.join(pout, "request.json"))
                dst = os.path.join(this, "ub-census-" + m["id"], m["config"] + "-prc")
                CrossRunAggregateTests.write_inv(dst, preq)
                summary = census.load_json(os.path.join(dst, "summary.json"))
                summary["pr_control"] = {h["harness"].split("::")[-1]: {
                    "harness": h["harness"], "outcome": "FAILED", "verdict": "MATCH",
                    "n_failed": 1, "n_expected": 1, "n_unsupported": 0, "failed_ids": ["x"],
                    "unexpected": [], "failed_id": "x", "failed_location": ""}
                    for h in preq["harnesses"]}
                census.write_json(os.path.join(dst, "summary.json"), summary)
        ctl = os.path.join(this, "ub-census-controls-v2b", "controls-v2b")
        census.main(["control", "--kani", "v2b", "--std", cls.std, "--out", ctl])
        for inv in ("v2b-off", "v2b-V2b"):
            req = census.load_json(os.path.join(ctl, inv, "request.json"))
            CrossRunAggregateTests.write_inv(os.path.join(ctl, inv), req)
        write(os.path.join(this, "ub-census-discover", "std-partitions.tsv"),
              "harness\tkind\tlist_index\tstd_partition\n" + "".join(
                  f"{r['harness']}\t{r['kind']}\t{i}\t"
                  f"{2 if r['kind'] == 'standard-harnesses' else 4}\n"
                  for i, r in enumerate(rows)))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.base)

    def aggregate(self, mutate=None):
        tree = os.path.join(self.base, f"t{time.monotonic_ns()}")
        shutil.copytree(os.path.join(self.base, "tree"), tree)
        if mutate:
            mutate(tree)
        dst = os.path.join(tree, "sum")
        rc = census.main(["aggregate", "--input", os.path.join(tree, "in"), "--request",
                          self.request_path, "--run-id", "99", "--out", dst])
        meta = census.load_json(os.path.join(dst, "aggregate.json"))
        rows = list(csv.DictReader(open(os.path.join(dst, "ub-census.csv"))))
        return rc, meta, rows, open(os.path.join(dst, "SUMMARY.md")).read(), dst

    def test_subset_run(self):
        rc, meta, rows, md, _ = self.aggregate()
        self.assertEqual(rc, 0, meta["identity_problems"])
        self.assertEqual(meta["coverage"], {"U": 16, "V0": 16, "V1": 16, "V2b": 255, "U2": 16})
        census_rows = [r for r in rows if r["partition"] != "0"]
        self.assertEqual({c: sum(r["config"] == c for r in census_rows)
                          for c in ("U", "V0", "V1", "V2b", "U2")},
                         {"U": 16, "V0": 16, "V1": 16, "V2b": 255, "U2": 16})
        self.assertEqual({r["outcome"] for r in census_rows}, {"VERIFIED"})
        self.assertEqual({r["role"] for r in census_rows if r["config"] == "U"},
                         {"affected", "anchor"})
        self.assertEqual({r["role"] for r in census_rows if r["config"] == "V2b"}, {""})
        prc = [r for r in rows if r["invocation"].endswith("-prc")]
        self.assertEqual(len(prc), 10)
        self.assertIn("| U | pin | 16 | 0 |", md)
        self.assertIn("| U | run 99 | 2 | 1 | 13.0 | 2 (subset) | 1048576 |", md)
        self.assertIn("Harnesses requested per config (of 255): U 16, U2 16, V0 16, V1 16, "
                      "V2b 255", md)
        self.assertIn("## pr752 controls under kani_smallsort_controls", md)
        self.assertIn("| V2b-prc | ok | rejects_insert_tail_equal_begin_u64 | FAILED | MATCH |", md)
        self.assertIn("subset U, V0, V1, U2; pr752 controls U, V0, V1, V2b, U2", md)

    def test_subset_problems(self):
        u2s1 = os.path.join("in", "ub-census-U2-s1", "U2-s1")

        def missing(tree):
            shutil.rmtree(os.path.join(tree, "in", "ub-census-U2-s1"))
        rc, meta, rows, md, _ = self.aggregate(missing)
        self.assertEqual(rc, 0)
        # Only the eight harnesses of U2-s1 are NOT_RUN; unlisted harnesses are not expected.
        u2 = [r for r in rows if r["config"] == "U2" and r["partition"] != "0"]
        self.assertEqual(len(u2), 16)
        lost = [r for r in u2 if r["outcome"] == "NOT_RUN"]
        self.assertEqual(({r["invocation"] for r in lost}, {r["shard"] for r in lost},
                          {r["result_source"] for r in lost}, len(lost)),
                         ({"U2-s1"}, {"1/2"}, {"MISSING_ARTIFACT"}, 8))

        def edit(fn):
            def mutate(tree):
                path = os.path.join(tree, u2s1, "request.json")
                doc = census.load_json(path)
                fn(doc)
                census.write_json(path, doc)
            return mutate
        cases = [
            (edit(lambda d: d["harnesses"][0].update(role="anchor"
                                                      if d["harnesses"][0]["role"] == "affected"
                                                      else "affected")),
             "not listed in census_subset with that role"),
            (edit(lambda d: d.update(jobs=2)), "jobs 2 != 1"),
            (edit(lambda d: d.update(rss_cap_kib=6291456)), "rss_cap_kib 6291456 != 13631488"),
            (edit(lambda d: d["harnesses"].append({"harness": P_N8 + "smoke::x", "kind": "x",
                                                   "role": "anchor"})),
             "not listed in census_subset with that role"),
        ]
        for mutate, needle in cases:
            rc, meta, _, _, _ = self.aggregate(mutate)
            self.assertEqual(rc, 1, needle)
            self.assertTrue(any(needle in p for p in meta["identity_problems"]),
                            (needle, meta["identity_problems"]))

        def prc_drift(tree):
            path = os.path.join(tree, "in", "ub-census-U-s2", "U-prc", "request.json")
            doc = census.load_json(path)
            doc["rustflags"] = "--cfg other"
            census.write_json(path, doc)
        rc, meta, _, _, _ = self.aggregate(prc_drift)
        self.assertEqual(rc, 1)
        self.assertTrue(any("pr752 controls or their RUSTFLAGS differ" in p
                            for p in meta["identity_problems"]))


class LineMapTests(unittest.TestCase):
    def test_known_shifts(self):
        line_map = census.load_configs()["std"]["previous"]["line_map"]
        ss = "/w/head/library/core/src/slice/sort/shared/smallsort.rs"
        vr = "/w/head/library/core/src/slice/sort/shared/smallsort/verify.rs"
        cases = {f"{ss}:383": "383", f"{ss}:620": "620", f"{ss}:621": "CHANGED(621)",
                 f"{ss}:636": "636", f"{ss}:637": "663", f"{ss}:657": "683",
                 f"{ss}:658": "CHANGED(658)", f"{ss}:659": "702", f"{ss}:782": "825",
                 f"{ss}:790": "833", f"{ss}:914": "957", f"{vr}:28": "28", f"{vr}:29": "32",
                 f"{vr}:44": "52", f"{vr}:80": "89"}
        for loc, want in cases.items():
            self.assertEqual(census.map_location(loc, line_map).rpartition(":")[2], want, loc)
        self.assertEqual(census.map_location("/w/head/library/core/src/mem/mod.rs:1293",
                                             line_map), "library/core/src/mem/mod.rs:1293")
        self.assertEqual(census.map_location("", line_map), "")

    def test_map_equals_git_diff(self):
        repo = os.path.dirname(HERE)
        prev = census.load_configs()["std"]["previous"]
        new = census.load_configs()["std"]["census_commit"]
        for path, hunks in prev["line_map"].items():
            try:
                diff = subprocess.run(["git", "-C", repo, "diff", "-U0", prev["commit"], new,
                                       "--", path], check=True, capture_output=True,
                                      text=True).stdout
            except (OSError, subprocess.CalledProcessError):
                self.skipTest("commits not available")
            got = []
            for m in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", diff, re.M):
                os_, oc, ns, nc = m.groups()
                got.append([int(os_), 1 if oc is None else int(oc), int(ns),
                            1 if nc is None else int(nc)])
            self.assertEqual(got, hunks, path)
        changed = subprocess.run(["git", "-C", repo, "diff", "--name-only", prev["commit"], new,
                                  "--", "library"], capture_output=True, text=True).stdout.split()
        self.assertEqual(sorted(changed), sorted(list(prev["line_map"]) + [
            "library/core/src/slice/sort/shared/smallsort/verify/fallback_n8.rs"]))


class CarryTests(unittest.TestCase):
    """census.py carry over a synthetic previous census of 247 x (U, V0, V1, V2, U2) and a
    synthetic N8 aggregate (V2b on 255, the subset configs on 16)."""

    PREV_TOOLS = ("configs.json", "harnesses.tsv", "known-issues.json", "census.py",
                  "cbmc_wrap.py", "run-invocation.sh", "pack-outputs.sh")

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, "ctl")
        os.makedirs(os.path.join(self.root, "previous"))
        for name in self.PREV_TOOLS:
            shutil.copy(cfg_src(name), self.root)
        shutil.copy(os.path.join(HERE, census.PREVIOUS_LIST),
                    os.path.join(self.root, "previous"))
        self.configs = census.load_configs()
        self.rows = census.load_harnesses()
        self.prev_names = [r["harness"] for r in census.load_previous(self.configs)]
        self.request = committed_request()
        self.request_path = os.path.join(self.tmp, "request.json")
        census.write_json(self.request_path, self.request)
        sub = self.request["run"]["census_subset"]
        self.anchors = sub["anchors"]
        self.listed = set(sub["affected"] + sub["anchors"])
        self.old_dir, self.new_dir = os.path.join(self.tmp, "old"), os.path.join(self.tmp, "new")
        self.old_kani = {"U": "pin", "V0": "pin", "V1": "v1", "V2": "v2", "U2": "u2"}
        self.old_art, self.new_art = os.path.join(self.tmp, "oldart"), os.path.join(self.tmp,
                                                                                    "newart")
        # Full failed_properties of an anchor export, (side, config, harness) -> props; by
        # default one check made from the row's first failed check, none for a VERIFIED row.
        self.props = {}
        self.write_old()
        self.write_new()
        self.old_here = census.HERE
        census.HERE = self.root

    def tearDown(self):
        census.HERE = self.old_here
        shutil.rmtree(self.tmp)

    def kani_commit(self, key):
        return "59ef3a579c279b60b43831ad1095fd29b80087f6" if key == "v2" else \
            self.configs["kani"][key]["commit"]

    def old_row(self, config, name, **over):
        flags = {"U": "-Z uninit-checks", "U2": "-Z uninit-checks"}.get(config,
                                                                         "-Z valid-value-checks")
        row = {**{k: "" for k in census.CSV_FIELDS}, "config": config,
               "invocation": f"{config}-p1", "kani": self.old_kani.get(config, ""),
               "kani_commit": self.kani_commit(self.old_kani[config]) if config in
               self.old_kani else "", "flags": flags,
               "std_commit": self.configs["std"]["previous"]["commit"], "partition": "1",
               "harness": name, "kind": "standard-harnesses", "outcome": "VERIFIED",
               "verification_time_s": "2.0", "source": "run 46909974898", "identity_ok": "true"}
        row.update(over)
        return row

    def write_exports(self, side, rows):
        """export.json of the anchor rows as final-with-a.sh / final-n8.sh lay them out; the
        row's n_failed follows the export."""
        root = (os.path.join(self.old_art, "reuse", "46909974898", "artifacts") if side == "old"
                else os.path.join(self.new_art, "in"))
        shutil.rmtree(root, ignore_errors=True)
        if side == "new":
            os.makedirs(self.new_art, exist_ok=True)
            census.write_json(os.path.join(self.new_art, "this-run.json"), {"id": 99})
        by_inv = {}
        for r in rows:
            if r["partition"] == "0" or r["config"] not in ("U", "V0", "V1", "U2") or \
                    r["harness"] not in self.anchors:
                continue
            props = self.props.get((side, r["config"], r["harness"]))
            if props is None:
                props = []
                if r.get("failed_id"):
                    path, _, line = r["failed_location"].rpartition(":")
                    props = [prop(r["failed_id"], r["failed_class"], r["failed_description"],
                                  file=path, line=line)]
            r["n_failed"] = str(len(props))
            by_inv.setdefault(r["invocation"], []).append(
                {"name": r["harness"], "failed_properties": props})
        for inv, entries in by_inv.items():
            os.makedirs(os.path.join(root, f"ub-census-{inv}", inv), exist_ok=True)
            census.write_json(os.path.join(root, f"ub-census-{inv}", inv, "export.json"),
                              {"harnesses": entries})

    def write_old(self, mutate=None):
        os.makedirs(self.old_dir, exist_ok=True)
        rows = [self.old_row(c, n) for c in self.old_kani for n in self.prev_names]
        a0 = self.anchors[0]
        for r in rows:
            if (r["config"], r["harness"]) == ("U2", a0):
                r.update(outcome="FAILED", failed_id="mem::transmute_neo::<x>.safety_check.1",
                         failed_class="safety_check", failed_description="UB",
                         failed_location="/w/head/library/core/src/slice/sort/shared/"
                                         "smallsort.rs:782")
            if (r["config"], r["harness"]) == ("V2", self.prev_names[3]):
                r.update(outcome="TIMEOUT")
        for kani, inv in (("pin", "pin-U"), ("v1", "v1-V1"), ("v2", "v2-V2"), ("u2", "u2-U2")):
            rows.append(self.old_row("V1", "x::ub_census::valid_char_stable_n09", kani=kani,
                                     kani_commit=self.kani_commit(kani), invocation=inv,
                                     partition="0", std_commit="0c101b2d3974ae57b4a3005d22c51a"
                                                               "06b6ca09e8"))
        if mutate:
            mutate(rows)
        self.write_exports("old", rows)
        fields = list(rows[0])
        with open(os.path.join(self.old_dir, "ub-census.csv"), "w", newline="") as handle:
            w = csv.DictWriter(handle, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        census.write_json(os.path.join(self.old_dir, "aggregate.json"), {"cross_run_ok": True})
        census.write_json(os.path.join(self.old_dir, "summaries.json"), [
            {"invocation": inv, "kani": kani, "source": "run 46909974898", "identity_ok": True,
             "control": {"valid_pos": {"outcome": "VERIFIED", "verdict": "MATCH",
                                       "failed_ids": [], "failed_location": ""}}}
            for kani, inv in (("pin", "pin-U"), ("v1", "v1-V1"), ("v2", "v2-V2"),
                              ("u2", "u2-U2"))])
        cfg_path = os.path.join(self.root, "configs.json")
        doc = census.load_json(cfg_path)
        for name, key in census.PREVIOUS_SUMMARY_FILES:
            doc["std"]["previous"][key] = census.file_sha256(os.path.join(self.old_dir, name))
        census.write_json(cfg_path, doc)

    def write_new(self, mutate=None):
        os.makedirs(self.new_dir, exist_ok=True)
        std = self.configs["std"]["census_commit"]
        rows = []
        for config, cfg in self.configs["configs"].items():
            for name in (r["harness"] for r in self.rows):
                if config != "V2b" and name not in self.listed:
                    continue
                rows.append(self.old_row(config, name, kani=cfg["kani"],
                                         kani_commit=self.kani_commit(cfg["kani"]),
                                         std_commit=std, source="run 99",
                                         invocation=f"{config}-s1", std_partition="2",
                                         role="" if config == "V2b" else "anchor"
                                         if name in self.anchors else "affected"))
        a0 = self.anchors[0]
        for r in rows:
            if (r["config"], r["harness"]) == ("U2", a0):
                r.update(outcome="FAILED", failed_id="mem::transmute_neo::<x>.safety_check.1",
                         failed_class="safety_check", failed_description="UB",
                         failed_location="/w/head/library/core/src/slice/sort/shared/"
                                         "smallsort.rs:825")
        rows.append(self.old_row("V2b", "x::ub_census::valid_char_stable_n09", kani="v2b",
                                 kani_commit=self.kani_commit("v2b"), invocation="v2b-V2b",
                                 partition="0", std_commit=self.configs["std"]["control_commit"],
                                 source="run 99"))
        if mutate:
            mutate(rows)
        self.write_exports("new", rows)
        fields = list(dict.fromkeys(list(rows[0]) + ["role", "std_partition"]))
        with open(os.path.join(self.new_dir, "ub-census.csv"), "w", newline="") as handle:
            w = csv.DictWriter(handle, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        census.write_json(os.path.join(self.new_dir, "aggregate.json"), {"cross_run_ok": True})
        census.write_json(os.path.join(self.new_dir, "summaries.json"), [
            {"invocation": "v2b-V2b", "kani": "v2b", "source": "run 99", "identity_ok": True,
             "control": {"valid_pos": {"outcome": "VERIFIED", "verdict": "MATCH",
                                       "failed_ids": [], "failed_location": ""}}}])

    def carry(self):
        out = os.path.join(self.tmp, f"out{time.monotonic_ns()}")
        rc = census.main(["carry", "--new", self.new_dir, "--old", self.old_dir, "--request",
                          self.request_path, "--old-artifacts", self.old_art,
                          "--new-artifacts", self.new_art, "--out", out])
        meta = census.load_json(os.path.join(out, "carry.json"))
        rows = list(csv.DictReader(open(os.path.join(out, "ub-census.csv"))))
        return rc, meta, rows, open(os.path.join(out, "SUMMARY.md")).read()

    def test_carry(self):
        rc, meta, rows, md = self.carry()
        self.assertEqual(rc, 0, meta["problems"])
        self.assertEqual(meta["rows"], {"U": {"this run": 16, "carried": 239},
                                        "V0": {"this run": 16, "carried": 239},
                                        "V1": {"this run": 16, "carried": 239},
                                        "V2b": {"this run": 255, "carried": 0},
                                        "U2": {"this run": 16, "carried": 239}})
        census_rows = [r for r in rows if r["partition"] != "0"]
        prev, std = self.configs["std"]["previous"]["commit"], self.configs["std"]["census_commit"]
        for r in census_rows:
            origin = "this run" if r["config"] == "V2b" or r["harness"] in self.listed else \
                "carried"
            self.assertEqual((r["row_origin"], r["std_source"]),
                             (origin, std if origin == "this run" else prev), r["harness"])
        self.assertEqual({a["verdict"] for a in meta["anchors"]}, {"MATCH"})
        self.assertEqual(len(meta["anchors"]), 20)
        # The anchor's first failed check moved with the line map: :782 -> :825.
        (a0,) = [r for r in census_rows if (r["config"], r["harness"]) == ("U2", self.anchors[0])]
        self.assertEqual((a0["anchor_verdict"], a0["n8_prev_failed_location"]),
                         ("MATCH", "library/core/src/slice/sort/shared/smallsort.rs:825"))
        # V2b rows carry the V2 row of the same harness for comparison.
        (v2b,) = [r for r in census_rows if (r["config"], r["harness"]) ==
                  ("V2b", self.prev_names[3])]
        self.assertEqual((v2b["n8_prev_config"], v2b["n8_prev_outcome"],
                          v2b["n8_prev_kani_commit"][:10]), ("V2", "TIMEOUT", "59ef3a579c"))
        self.assertIn("| V2b | V2 | `", md)
        # Controls: v2b from this run; pin, v1 and u2 carried; old v2 dropped.
        ctl = {r["invocation"]: r["row_origin"] for r in rows if r["partition"] == "0"}
        self.assertEqual(ctl, {"v2b-V2b": "this run", "pin-U": "carried", "v1-V1": "carried",
                               "u2-U2": "carried"})
        self.assertIn("| U | pin | 16 | 239 | 255 |", md)
        self.assertIn("## Carry checks\n\nOK:", md)

    def test_anchor_sets(self):
        """The anchor criterion is the outcome and the whole multiset of failed checks, not the
        first one: a permuted export matches, an extra or a missing check stops."""
        a0 = self.anchors[0]
        ss = "/w/head/library/core/src/slice/sort/shared/smallsort.rs"
        first = prop("mem::transmute_neo::<x>.safety_check.1", "safety_check", "UB",
                     file=ss, line="782")
        second = prop("ptr::read::<usize>.safety_check.1", "safety_check", "UB2",
                      file="/w/head/library/core/src/ptr/mod.rs", line="1801")
        moved = dict(first, line="825")
        self.props[("old", "U2", a0)] = [first, second]
        self.write_old()
        for new_props, rc_want, verdict in (([second, moved], 0, "MATCH"),
                                            ([moved, second], 0, "MATCH"),
                                            ([moved, second, second], 3, "MISMATCH"),
                                            ([moved], 3, "MISMATCH"),
                                            ([dict(moved, description="UB3"), second], 3,
                                             "MISMATCH")):
            self.props[("new", "U2", a0)] = new_props
            self.write_new()
            rc, meta, rows, md = self.carry()
            got = [a for a in meta["anchors"] if (a["config"], a["harness"]) == ("U2", a0)][0]
            self.assertEqual((rc, got["verdict"]), (rc_want, verdict), new_props)
            self.assertEqual({a["verdict"] for a in meta["anchors"] if a is not got}, {"MATCH"})
            self.assertTrue(all(len(v) == 64 for v in got["export_sha256"].values()))
        self.assertIn("first failed check is shown, not compared", md)
        # The export must agree with the pinned row: a first failed check outside it is not
        # compared at all (NO_SET), which also stops.
        self.props[("new", "U2", a0)] = [second]
        self.write_new(lambda rows: [r.update(n_failed="1") for r in rows])
        rc, meta, _, _ = self.carry()
        got = [a for a in meta["anchors"] if (a["config"], a["harness"]) == ("U2", a0)][0]
        self.assertEqual((rc, got["verdict"]), (3, "NO_SET"))
        self.assertTrue(any("not in it" in d for d in got["diff"]), got["diff"])
        # Without the artifact dirs no anchor is compared.
        out = os.path.join(self.tmp, "noart")
        self.assertEqual(census.main(["carry", "--new", self.new_dir, "--old", self.old_dir,
                                      "--request", self.request_path, "--out", out]), 3)

    def test_anchor_mismatch_stops(self):
        a = self.anchors[1]

        def other_check(rows):
            for r in rows:
                if (r["config"], r["harness"]) == ("U", a):
                    r.update(outcome="UNSUPPORTED", failed_id="y.unsupported_construct.1",
                             failed_class="unsupported_construct")
        self.write_new(other_check)
        rc, meta, rows, md = self.carry()
        self.assertEqual(rc, 3)
        self.assertFalse(meta["anchors_ok"])
        (bad,) = [x for x in meta["anchors"] if x["verdict"] != "MATCH"]
        self.assertEqual((bad["config"], bad["harness"], bad["verdict"]), ("U", a, "MISMATCH"))
        self.assertTrue(any("outcome: 'VERIFIED' -> 'UNSUPPORTED'" in d for d in bad["diff"]))
        self.assertTrue(any(d.startswith("extra on this head: ['y.unsupported_construct.1'")
                            for d in bad["diff"]), bad["diff"])

        def moved(rows):
            for r in rows:
                if (r["config"], r["harness"]) == ("U2", self.anchors[0]):
                    r["failed_location"] = r["failed_location"].replace(":825", ":782")
        self.write_new(moved)
        rc, meta, _, _ = self.carry()
        self.assertEqual(rc, 3)
        self.write_new(lambda rows: [r.update(outcome="TIMEOUT") for r in rows
                                     if (r["config"], r["harness"]) == ("V1", a)])
        rc, meta, _, _ = self.carry()
        self.assertEqual((rc, [x["verdict"] for x in meta["anchors"] if x["verdict"] != "MATCH"]),
                         (3, ["NO_RESULT"]))

    def test_carry_identity(self):
        name = [n for n in self.prev_names if n not in self.listed][0]

        def wrong_kani(rows):
            for r in rows:
                if (r["config"], r["harness"]) == ("V1", name):
                    r["kani_commit"] = "0" * 40
        cases = [
            (lambda: self.write_old(wrong_kani), "previous row has kani_commit"),
            (lambda: self.write_new(lambda rows: rows.remove(
                [r for r in rows if r["config"] == "U2" and r["harness"] in self.listed][0])),
             "no row in this aggregate"),
            (lambda: census.write_json(os.path.join(self.new_dir, "aggregate.json"),
                                       {"cross_run_ok": False}), "this aggregate: cross_run_ok"),
            (lambda: open(os.path.join(self.old_dir, "ub-census.csv"), "a").write("x\n"),
             "SHA-256 differs from configs.json std.previous summary_csv_sha256"),
            # A substituted aggregate.json that still claims cross_run_ok.
            (lambda: census.write_json(os.path.join(self.old_dir, "aggregate.json"),
                                       {"cross_run_ok": True, "identity_problems": []}),
             "SHA-256 differs from configs.json std.previous summary_aggregate_sha256"),
            # A substituted control verdict in summaries.json.
            (lambda: census.write_json(os.path.join(self.old_dir, "summaries.json"), [
                dict(s, control={"valid_pos": dict(s["control"]["valid_pos"], verdict="X")})
                for s in census.load_json(os.path.join(self.old_dir, "summaries.json"))]),
             "SHA-256 differs from configs.json std.previous summary_summaries_sha256"),
            (lambda: os.remove(os.path.join(self.old_dir, "summaries.json")),
             "summaries.json: missing"),
        ]
        for apply, needle in cases:
            self.write_old()
            self.write_new()
            apply()
            rc, meta, _, md = self.carry()
            self.assertEqual(rc, 1, needle)
            self.assertTrue(any(needle in p for p in meta["problems"]), (needle, meta["problems"]))
            self.assertIn("## Carry checks\n\nFAILED:", md)


MAIN4_KANI = "43434091158fb9abbcd9ab218bd9b048098b5996"
MAIN4_TREE = "b180a1866fc81d76c921096217375e8e11494bcc"
MAIN4_PARENT = "5cc279ed661517b473331148347c7c8c72523c9e"
MAIN_TOOLCHAIN_BLOB = "864a9691aa2c3f1a51f652bc52c388cdad51edb6"
MAIN4_BRANCH = "ci/ch8-ub-census-main4-20261214"
# The reviewed MAIN4 prep request of 9a9c9fd344 (go false, attempt 3); run 49395216960 ran its
# trigger cbab1c3c36 (go true, attempt 4).
MAIN4_REQUEST = os.path.join(HERE, "previous", "main4", "RUN-REQUEST.json")
MAIN4_PREP = "9a9c9fd3445e4f65132734728b9267425e2f8a3c"
MAIN4_REQUEST_SHA256 = "f0535ae377b2056ef125579a1e1b8878fed81eb1438b4d996ca6fd9a8e321083"
# Files the CRASH6 prep changed after MAIN4: their MAIN4 digests are checked against git.
CRASH6_CHANGED = ("census.py", "cbmc_wrap.py", census.WORKFLOW)
M8 = "14ac8cfc3a8ad883e52508e7442e69181fd5d211"
M9 = "7af9e6891f4abdccab4888710231eb5033934535"
# The census head C4: the #752 head ba127f03ae without the three kani::Arbitrary impls that
# Kani main's kani_core provides; M10: the M9 overlay rebuilt on C4.
PR752_HEAD = "ba127f03ae0e850257ffa8f280a82c53b784b289"
C4 = "a7281981c5f192793d680637bfa4a50853626026"
C4_TREE = "3736cfec75d251f796435e4e03db004d64ff1dd3"
C4_FILES = ["library/core/src/num/saturating.rs", "library/core/src/num/wrapping.rs",
            "library/core/src/time.rs"]
M10 = "5b4f1d881ce7825ae4c035bbd6b1c2dd1fd3dd10"
M10_TREE = "f59bf218b7721528cfd8704b4f64d4cd38e2ebfe"
UB = "slice::sort::shared::smallsort::ub_census::"
FLAGS = {"A4": ([], "none"), "V4": (["-Z", "valid-value-checks"], "validity"),
         "U4": (["-Z", "uninit-checks"], "uninit")}
# The Kani of the census configs, the discovery and the controls.
KANIS = {"main4": (MAIN4_KANI, "https://github.com/model-checking/kani.git")}
LAYOUT_JOBS = {"A4": 2, "V4": 5, "U4": 20}
HOSTS = {"A4": "A4-l2", "V4": "V4-l3", "U4": "U4-l3"}
# Run step 280 min; Kani build plus the instrumented Std compile took up to 13 + 10 min in U3.
RUN_STEP_S, OVERHEAD_S = 280 * 60, 25 * 60


def read_text(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def read_csv_rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def copy_gate_tree(dst):
    """The gate inputs of this checkout under dst/ch8-ub-census and dst/.github/workflows."""
    tmp = os.path.join(dst, "ch8-ub-census")
    os.makedirs(os.path.join(tmp, "previous"))
    for name in ("configs.json", "harnesses.tsv", "known-issues.json", "census.py",
                 "cbmc_wrap.py", "run-invocation.sh", "pack-outputs.sh", "layout-main4.tsv"):
        shutil.copy(os.path.join(HERE, name), tmp)
    shutil.copy(os.path.join(HERE, census.PREVIOUS_LIST), os.path.join(tmp, "previous"))
    os.makedirs(os.path.join(dst, ".github", "workflows"))
    shutil.copy(os.path.join(os.path.dirname(HERE), ".github", "workflows", "ch8-ub-census.yml"),
                os.path.join(dst, ".github", "workflows"))
    return tmp


def read_layout():
    with open(os.path.join(HERE, "layout-main4.tsv"), encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


class Main4Tests(unittest.TestCase):
    """The committed MAIN4 files: A4, V4 and U4 on Kani main 43434091 (main4, its own
    nightly-2026-11-23) and Std C4, all 255 harnesses each in the 27 jobs of
    layout-main4.tsv, 3600 s; the controls of that Kani on overlay M10; the pr752 controls on
    each config's last job; the build and discovery of that Kani before any census or control
    job; nothing reused."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.std = fake_std(os.path.join(self.tmp, "head"))
        self.configs, self.rows = census.load_configs(), census.load_harnesses()
        self.request = census.load_json(MAIN4_REQUEST)
        self.key = self.configs["configs"]["A4"]["kani"]
        self.assertIn(self.key, KANIS)
        self.commit, self.repo = KANIS[self.key]
        self.ctl = [f"{self.key}-off", f"{self.key}-V4", f"{self.key}-U4"]

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def workflow(self):
        import yaml
        with open(os.path.join(os.path.dirname(HERE), ".github", "workflows",
                               "ch8-ub-census.yml")) as handle:
            return yaml.safe_load(handle)

    def run_block(self, text, entry, base, env=None):
        for key, value in entry.items():
            text = text.replace("${{ matrix.%s }}" % key, str(value))
        text = text.replace("$RUNNER_TEMP", base)
        self.assertNotIn("${{", text)
        subprocess.run(["bash", "-euo", "pipefail", "-c", text], cwd=base, check=True,
                       env=dict(os.environ, **(env or {})), capture_output=True)

    def test_committed_configs(self):
        c, n8 = self.configs, _LOAD_CONFIGS(N8_DIR)
        self.assertEqual(c["configs"], {name: {"kani": self.key, "flags": flags, "ub_class": ub}
                                        for name, (flags, ub) in FLAGS.items()})
        self.assertEqual(set(c["kani"]), {"main4"})
        m = c["kani"]["main4"]
        self.assertEqual((m["repo"], m["branch"], m["commit"], m["tree"], m["parents"],
                          m["toolchain"], m["use_std_toml"]),
                         ("https://github.com/model-checking/kani.git", "main", MAIN4_KANI,
                          MAIN4_TREE, [MAIN4_PARENT], "nightly-2026-11-23", False))
        self.assertEqual(c["discovery"]["kani"], self.key)
        # Std: the census head is C4 (the N8 and U3 head ba127f03ae for Kani main); the control
        # commit is the overlay M10 on it; the harness list and the line map are N8's.
        changed = ("census_commit", "census_tree", "census_note", "control_commit",
                   "control_tree", "control_delta", "control_note")
        self.assertEqual({k: v for k, v in c["std"].items() if k not in changed},
                         {k: v for k, v in n8["std"].items() if k not in changed})
        self.assertEqual(n8["std"]["census_commit"], PR752_HEAD)
        self.assertEqual((c["std"]["census_commit"], c["std"]["census_tree"]), (C4, C4_TREE))
        self.assertEqual((c["std"]["control_commit"], c["std"]["control_tree"]),
                         (M10, M10_TREE))
        self.assertEqual(c["std"]["control_delta"][0], n8["std"]["control_delta"][0])
        self.assertEqual(c["std"]["control_delta"][1],
                         ":000000 100644 0000000000000000000000000000000000000000 "
                         "8e5aa8a9fe476838589496681f8d2028dec22cac A\tlibrary/core/src/slice/"
                         "sort/shared/smallsort/ub_census.rs")
        self.assertEqual(c["pr_controls"], n8["pr_controls"])
        # Resources as in N8 and U3 apart from the timeout (3600 s) and the layout.
        census_cfg = c["census"]
        self.assertEqual((census_cfg["jobs"], census_cfg["rss_cap_kib"],
                          census_cfg["memguard_min_available_kib"],
                          census_cfg["harness_timeout"]), (1, 13631488, 1048576, "3600s"))
        same = ("partitions", "assignment", "shards", "jobs", "rss_cap_kib",
                "runner_cap_budget_kib", "runner_cap_budget_single_kib",
                "runner_cap_budget_note", "memguard_min_available_kib")
        self.assertEqual({k: census_cfg[k] for k in same}, {k: n8["census"][k] for k in same})
        self.assertEqual((census_cfg["layout"]["file"], census_cfg["layout"]["heavy_per_job"],
                          census_cfg["layout"]["light_cap_s"]), ("layout-main4.tsv", 4, 5400))
        # Controls: the N8 roots, markers and expected checks, plus the NonZeroU8 pair.
        ctl = c["controls"]
        self.assertEqual({k: v for k, v in ctl["roots"].items() if k in n8["controls"]["roots"]},
                         n8["controls"]["roots"])
        self.assertEqual(ctl["roots"]["valid_nz_pos"],
                         {"harness": UB + "valid_nonzero_network_n18", "class": "validity",
                          "mutant": False, "marker": "nonzero"})
        self.assertEqual(ctl["roots"]["valid_nz_mut"],
                         {"harness": UB + "valid_nonzero_network_n18_zero", "class": "validity",
                          "mutant": True, "marker": "nonzero"})
        self.assertEqual(ctl["expected_checks"], n8["controls"]["expected_checks"])
        self.assertEqual(ctl["read_markers"], dict(n8["controls"]["read_markers"],
                                                   nonzero="// ub-census-read: nonzero"))
        valid = ["valid_pos", "valid_mut", "valid_nz_pos", "valid_nz_mut"]
        self.assertEqual(ctl["jobs"], {self.key: [
            {"id": self.ctl[0], "flags": [], "roots": valid + ["uninit_pos", "uninit_mut"]},
            {"id": self.ctl[1], "config": "V4", "roots": valid},
            {"id": self.ctl[2], "config": "U4", "roots": ["uninit_pos", "uninit_mut"]}]})

    def test_committed_request(self):
        req = self.request
        self.assertEqual(census.file_sha256(MAIN4_REQUEST), MAIN4_REQUEST_SHA256)
        for name, digest in req["inputs_sha256"].items():
            if name in CRASH6_CHANGED:
                path = os.path.normpath(os.path.join("ch8-ub-census", name))
                blob = subprocess.run(["git", "-C", HERE, "show", f"{MAIN4_PREP}:{path}"],
                                      capture_output=True, check=True).stdout
                self.assertEqual(hashlib.sha256(blob).hexdigest(), digest, name)
                continue
            self.assertEqual(census.file_sha256(os.path.join(HERE, name)), digest, name)
        self.assertEqual(set(req["inputs_sha256"]),
                         {"configs.json", "harnesses.tsv", "known-issues.json", "census.py",
                          "cbmc_wrap.py", "run-invocation.sh", "pack-outputs.sh",
                          "layout-main4.tsv", census.WORKFLOW, census.PREVIOUS_LIST})
        # The prep of round 1 follows the retrigger of attempt 3 (run 49389756734).
        self.assertEqual((req["branch"], req["go"], req["attempt"], req["reuse"],
                          req["proof_credit"]), (MAIN4_BRANCH, False, 3, [], "NONE"))
        self.assertEqual(req["run"], {"census_configs": ["A4", "V4", "U4"],
                                      "controls": [self.key], "discover": True,
                                      "pr_controls": {"configs": ["A4", "V4", "U4"]}})
        self.assertEqual(census.check_selection(req, self.configs), [])
        wf = self.workflow()
        self.assertEqual(wf["env"], {"STD_CENSUS_SHA": self.configs["std"]["census_commit"],
                                     "STD_CONTROL_SHA": M10})

    def test_layout_file(self):
        """27 jobs; each config lists all 255 once; a heavy job holds at most four rows that were
        TIMEOUT or OOM before, a light job none and at most 5400 s of predicted time; each
        config's last job is light; the worst heavy job fits the Run step."""
        recs = read_layout()
        jobs = census.layout_jobs(self.configs, self.rows)
        self.assertEqual({c: sum(j["config"] == c for j in jobs) for c in FLAGS},
                         LAYOUT_JOBS)
        names = sorted(r["harness"] for r in self.rows)
        heavy_basis = {"A4": 0, "V4": 8, "U4": 66}
        for config in FLAGS:
            mine = [r for r in recs if r["config"] == config]
            self.assertEqual(sorted(r["harness"] for r in mine), names)
            self.assertEqual(sum(r["basis_outcome"] in ("TIMEOUT", "OOM") for r in mine),
                             heavy_basis[config])
            self.assertEqual({r["basis"] for r in mine},
                             {{"A4": "A", "V4": "V2b", "U4": "U3"}[config]})
            self.assertEqual([j["id"] for j in jobs if j["config"] == config][-1], HOSTS[config])
        for job in jobs:
            rows = [r for r in recs if r["job"] == job["id"]]
            heavy = [r for r in rows if r["basis_outcome"] in ("TIMEOUT", "OOM")]
            predicted = sum(float(r["predicted_s"]) for r in rows)
            for r in rows:
                self.assertEqual(float(r["predicted_s"]), 3600.0 if r in heavy else
                                 float(r["basis_vt_s"]))
            if "-h" in job["id"]:
                self.assertEqual(len(heavy), len(rows))
                self.assertLessEqual(len(rows), 4)
                self.assertLess(predicted + OVERHEAD_S, RUN_STEP_S)
            else:
                self.assertFalse(heavy, job["id"])
                self.assertLessEqual(predicted, 5400)
                # Even if two of its rows ran to the new timeout, a light job fits.
                self.assertLess(predicted + 2 * 3600 + OVERHEAD_S, RUN_STEP_S)
        # Start order: heavy jobs whose rows timed out, heavy jobs whose rows ran out of memory,
        # then light jobs.
        kinds = []
        for job in jobs:
            outcomes = {r["basis_outcome"] for r in recs if r["job"] == job["id"]}
            kinds.append(0 if outcomes == {"TIMEOUT"} else 1 if outcomes == {"OOM"} else 2)
        self.assertEqual(kinds, sorted(kinds))

    def test_layout_regenerates(self):
        """With CENSUS_ARTIFACTS naming the local artifact root: make_layout.py from the U3 rows
        and the N8 summary gives the committed file byte for byte."""
        root = os.environ.get("CENSUS_ARTIFACTS")
        if not root:
            self.skipTest("CENSUS_ARTIFACTS not set")
        u3 = os.path.join(root, "ub-census-u3-48103199984", "run", "ub-census.csv")
        n8 = os.path.join(root, "ub-census-n8-47650109015-set", "final", "ub-census.csv")
        basis = self.configs["census"]["layout"]["basis"]
        self.assertIn(census.file_sha256(u3), basis["U4"])
        self.assertIn(census.file_sha256(n8), basis["V4"])
        self.assertIn(census.file_sha256(os.path.join(HERE, "baseline-a", "a.tsv")),
                      basis["A4"])
        out = subprocess.run([sys.executable, "-I", os.path.join(HERE, "make_layout.py"),
                              "--u3", u3, "--n8", n8, "--check",
                              os.path.join(HERE, "layout-main4.tsv")],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_layout_checks(self):
        root = os.path.join(self.tmp, "layout")
        os.makedirs(root)
        text = read_text(os.path.join(HERE, "layout-main4.tsv"))
        lines = text.splitlines(keepends=True)
        first = lines[1].split("\t")

        def check(new_text, needle):
            write(os.path.join(root, "layout-main4.tsv"), new_text)
            with self.assertRaises(census.CensusError) as ctx:
                census.layout_jobs(self.configs, self.rows, root)
            self.assertIn(needle, str(ctx.exception))
        check(text.replace("predicted_s", "predicted", 1), "layout header")
        check("".join(lines[:1] + lines[2:]), "must list every harness")
        check("".join(lines + lines[1:2]), "must list every harness")
        # A job id carries its config, so no job can span two configs.
        check(text.replace(first[1] + "\t", "U4-x1\t", 1), "bad job id 'U4-x1'")
        check(text.replace(first[1] + "\t", first[0] + "-p1s1\t", 1), "bad job id")
        check(text.replace(first[0] + "\t", "U3\t", 1), "unknown config U3")
        write(os.path.join(root, "layout-main4.tsv"), text)
        self.assertEqual(len(census.layout_jobs(self.configs, self.rows, root)), 27)

    def test_gate_selects_the_main4_jobs(self):
        root = os.path.join(self.tmp, "repo")
        tmp = copy_gate_tree(root)
        # The MAIN4 selection with this checkout's digests (CRASH6 changed three inputs).
        req = dict(self.request, go=True, attempt=1, inputs_sha256={
            name: census.file_sha256(os.path.join(HERE, name))
            for name in self.request["inputs_sha256"]})
        census.write_json(os.path.join(tmp, "RUN-REQUEST.json"), req)
        old = census.HERE
        census.HERE = tmp
        try:
            gh_out = os.path.join(self.tmp, "gh-output")
            self.assertEqual(census.main(["gate", "--ref", "refs/heads/" + MAIN4_BRANCH,
                                          "--github-output", gh_out]), 0)
            outputs = dict(line.split("=", 1) for line in read_text(gh_out).splitlines())
            matrix = json.loads(outputs["census_matrix"])["include"]
            self.assertEqual(outputs["census_count"], "27")
            layout_order = []
            for r in read_layout():
                if r["job"] not in layout_order:
                    layout_order.append(r["job"])
            self.assertEqual([m["id"] for m in matrix], layout_order)
            self.assertEqual({m["mode"] for m in matrix}, {"layout"})
            self.assertEqual({m["partition"] for m in matrix}, {0})
            self.assertEqual({m["id"]: m["config"] for m in matrix if m["prc"] == "yes"},
                             {v: k for k, v in HOSTS.items()})
            self.assertEqual((outputs["controls"], outputs["controls_count"],
                              outputs["discover"], outputs["reuse_runs"],
                              json.loads(outputs["pr_control_hosts"])),
                             (f'["{self.key}"]', "1", "true", "[]", HOSTS))
            for ref in ("refs/heads/ci/ch8-ub-census-20261208", "refs/heads/main"):
                self.assertEqual(census.main(["gate", "--ref", ref]), 1)
            # A changed layout file fails the digest.
            with open(os.path.join(tmp, "layout-main4.tsv"), "a") as handle:
                handle.write("\n")
            self.assertEqual(census.main(["gate", "--ref", "refs/heads/" + MAIN4_BRANCH]), 1)
            shutil.copy(os.path.join(HERE, "layout-main4.tsv"), tmp)
            del req["inputs_sha256"]["layout-main4.tsv"]
            census.write_json(os.path.join(tmp, "RUN-REQUEST.json"), req)
            self.assertEqual(census.main(["gate", "--ref", "refs/heads/" + MAIN4_BRANCH]), 1)
            census.write_json(os.path.join(tmp, "RUN-REQUEST.json"), self.request)
            self.assertEqual(census.main(["gate", "--ref", "refs/heads/" + MAIN4_BRANCH]), 1)
        finally:
            census.HERE = old

    def test_workflow_prepares_layout_jobs_and_pr752_controls(self):
        """The census job's prepare if/elif/else and the pr752 step, with the matrix entries
        the gate writes for the committed request, as the runner would execute them."""
        wf = self.workflow()
        steps = {st["name"]: st for st in wf["jobs"]["census"]["steps"]}
        script = steps["Prepare the invocation"]["run"]
        block = script[script.index("if [[ "):script.index("\nfi\n") + 4]
        prc_step = steps["Run the pr752 controls under kani_smallsort_controls (Kani already "
                         "built)"]
        self.assertEqual(prc_step["if"], "matrix.prc == 'yes'")
        self.assertEqual(steps["Run Kani through run-kani.sh"]["timeout-minutes"],
                         RUN_STEP_S // 60)
        self.assertEqual(wf["jobs"]["census"]["timeout-minutes"], 355)
        # Steps before Run, Run, pr752 controls, pack and upload fit the job.
        self.assertLess(5 + RUN_STEP_S // 60 + prc_step["timeout-minutes"] + 10, 355)
        prc_block = prc_step["run"].split("\ncp ")[0]
        matrix = json.loads(census.gate_outputs(self.request, self.configs, self.rows)
                            ["census_matrix"])["include"]
        by_id = {m["id"]: m for m in matrix}
        jobs = {j["id"]: j for j in census.layout_jobs(self.configs, self.rows)}
        positions = census.census_positions(self.rows, 4)
        base = os.path.join(self.tmp, "runner")
        os.makedirs(base)
        os.symlink(self.std, os.path.join(base, "head"))
        # The census branch as the MAIN4 run checked it out: its request names the pr752
        # controls (the committed request is the CRASH6 diagnosis).
        ctl = copy_gate_tree(os.path.join(base, "ctl"))
        census.write_json(os.path.join(ctl, "RUN-REQUEST.json"), self.request)
        layout = {"file": "layout-main4.tsv",
                  "sha256": census.file_sha256(os.path.join(HERE, "layout-main4.tsv"))}
        for inv in ("U4-h01", "U4-h17", "A4-l2", "V4-l3"):
            entry = by_id[inv]
            config = entry["config"]
            out = os.path.join(base, inv)
            self.run_block(block, entry, base, env={"out": out})
            req = census.load_json(os.path.join(out, "request.json"))
            n = len(req["harnesses"])
            self.assertEqual((req["invocation"], req["kind"], req["config"], req["kani_key"],
                              req["kani"]["commit"], req["std_commit"], req["layout"],
                              req["shard"], req["shards"]),
                             (inv, "census", config, self.key, self.commit,
                              self.configs["std"]["census_commit"], layout, jobs[inv]["shard"],
                              LAYOUT_JOBS[config]))
            self.assertEqual([h["harness"] for h in req["harnesses"]], jobs[inv]["harnesses"])
            self.assertEqual([h["partition"] for h in req["harnesses"]],
                             [positions[h["harness"]][0] for h in req["harnesses"]])
            self.assertEqual((req["jobs"], req["rss_cap_kib"], req["memguard_min_available_kib"],
                              req["harness_timeout"]), (1, 13631488, 1048576, "3600s"))
            args = read_text(os.path.join(out, "kani-args.txt")).splitlines()
            self.assertEqual(args, req["kani_args"])
            self.assertEqual(args[0:2 * n:2], ["--harness"] * n)
            self.assertEqual(args[2 * n:], ["--exact", "--jobs=1", "--output-format=terse"]
                             + FLAGS[config][0]
                             + ["--harness-timeout", "3600s", "-Z", "export-json",
                                "--export-json", os.path.join(out, "export.json"),
                                "--output-into-files"])
            env = read_text(os.path.join(out, "env.sh"))
            self.assertIn(f"export KANI_REPO_URL={self.repo}\n", env)
            self.assertIn(f"export KANI_TOML_FILE={out}/kani-version.toml\n", env)
            # run-kani.sh reads the commit with this exact grep/sed pair.
            sed = subprocess.run(["bash", "-c", "grep '^commit *=' \"$1\" | "
                                  "sed 's/^commit *= *\"\\(.*\\)\"/\\1/'", "_",
                                  os.path.join(out, "kani-version.toml")],
                                 capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(sed, self.commit)
        for config, host in HOSTS.items():
            self.run_block(prc_block, by_id[host], base)
            req = census.load_json(os.path.join(base, "census", f"{config}-prc",
                                                "request.json"))
            self.assertEqual((req["kind"], req["config"], req["rustflags"], req["partition"],
                              req["std_commit"], req["kani"]["commit"], req["flags"],
                              req["harness_timeout"]),
                             ("prcontrol", config, "--cfg kani_smallsort_controls", 0,
                              self.configs["std"]["census_commit"], self.commit,
                              FLAGS[config][0], "3600s"))
            self.assertEqual([h["harness"] for h in req["harnesses"]],
                             [h["harness"] for h in self.configs["pr_controls"]["harnesses"]])
        # The partition x shard path is closed while configs.json names a layout.
        self.assertEqual(census.main(["prepare", "--config", "U4", "--partition", "1",
                                      "--shard", "1", "--std", self.std, "--out",
                                      os.path.join(self.tmp, "p")]), 2)
        self.assertEqual(census.main(["prepare", "--config", "A4", "--layout-job", "U4-h01",
                                      "--std", self.std, "--out",
                                      os.path.join(self.tmp, "q")]), 2)

    def test_discover_job_builds_main4_and_finds_the_list(self):
        """kani-env selects main4 for run-kani.sh; the JSON list step finds kani-list.json under
        target/kani/ (Kani since PR 5278) or in the Std root (older Kani)."""
        out = os.path.join(self.tmp, "discover")
        self.assertEqual(census.main(["kani-env", "--std", self.std, "--out", out]), 0)
        env = read_text(os.path.join(out, "env.sh"))
        self.assertEqual(env, f"export KANI_REPO_URL={self.repo}\n"
                              f"export KANI_TOML_FILE={out}/kani-version.toml\n")
        sel = census.load_json(os.path.join(out, "kani-selection.json"))
        self.assertEqual((sel["kani_key"], sel["kani"]["commit"]), (self.key, self.commit))
        steps = {st["name"]: st for st in self.workflow()["jobs"]["discover"]["steps"]}
        self.assertEqual(list(steps)[4:9], [
            "Record Std identity and select the discovery Kani",
            "Build the census Kani and list harnesses with run-kani.sh",
            "Check the built Kani",
            "JSON list with the command run-kani.sh uses for partitions",
            "Compare with harnesses.tsv"])
        self.assertIn('source "$RUNNER_TEMP/discover/env.sh"',
                      steps["Build the census Kani and list harnesses with run-kani.sh"]["run"])
        self.assertIn('test "$have" = "$want"', steps["Check the built Kani"]["run"])
        script = steps["JSON list with the command run-kani.sh uses for partitions"]["run"]
        for where in ("target/kani", "."):
            head = os.path.join(self.tmp, "w-" + where.replace("/", "_"), "head")
            temp = os.path.join(os.path.dirname(head), "rt")
            os.makedirs(os.path.join(temp, "discover"))
            write(os.path.join(head, "scripts", "run-kani.sh"),
                  'unstable_args="-Z function-contracts -Z stubbing"\n')
            write(os.path.join(head, "kani_build", "scripts", "kani"),
                  "#!/bin/bash\nmkdir -p %s\necho '{}' > %s/kani-list.json\n" % (where, where),
                  mode=0o755)
            self.run_block(script.replace("$RUNNER_TEMP", temp), {}, head)
            self.assertEqual(read_text(os.path.join(temp, "discover", "kani-list.json")),
                             "{}\n")

    def test_main4_controls(self):
        out = os.path.join(self.tmp, "controls-main4")
        self.assertEqual(census.main(["control", "--kani", self.key, "--std", self.std,
                                      "--out", out]), 0)
        self.assertEqual(read_text(os.path.join(out, "invocations.txt")).split(), self.ctl)
        roots = self.configs["controls"]["roots"]
        for inv, flags, keys in (
                (self.ctl[0], [], ["valid_pos", "valid_mut", "valid_nz_pos", "valid_nz_mut",
                                   "uninit_pos", "uninit_mut"]),
                (self.ctl[1], ["-Z", "valid-value-checks"],
                 ["valid_pos", "valid_mut", "valid_nz_pos", "valid_nz_mut"]),
                (self.ctl[2], ["-Z", "uninit-checks"], ["uninit_pos", "uninit_mut"])):
            req = census.load_json(os.path.join(out, inv, "request.json"))
            self.assertEqual((req["kind"], req["flags"], req["kani"]["commit"],
                              req["std_commit"], req["std_tree"], req["harness_timeout"]),
                             ("control", flags, self.commit, M10, M10_TREE, "3600s"))
            self.assertEqual([h["harness"] for h in req["harnesses"]],
                             [roots[k]["harness"] for k in keys])
            self.assertEqual([h["marker"] for h in req["harnesses"]],
                             [roots[k].get("marker", roots[k]["class"]) for k in keys])
        # The marked reads of ub_census.rs on M10 (blob 8e5aa8a9fe, as on M9): the M8 lines and the
        # appended NonZeroU8 read.
        text = read_text(os.path.join(self.std, req["control_file"])).splitlines()
        self.assertEqual(req["read_lines"], {"validity": 70, "uninit": 110, "nonzero": 179})
        self.assertIn("let first = unsafe { *values_ptr }; // ub-census-read: valid", text[69])
        self.assertIn("unsafe { *dst.add(index) }; // ub-census-read: uninit", text[109])
        self.assertIn("let first = unsafe { *values_ptr }; // ub-census-read: nonzero",
                      text[178])
        for kani in ["pin", "u3"] + [k for k in KANIS if k != self.key]:
            self.assertNotEqual(census.main(["control", "--kani", kani, "--std", self.std,
                                             "--out", out + kani]), 0)

    def test_nonzero_control_verdicts(self):
        out = os.path.join(self.tmp, "controls-main4")
        census.main(["control", "--kani", self.key, "--std", self.std, "--out", out])
        req = census.load_json(os.path.join(out, self.ctl[1], "request.json"))
        file = "/w/head/library/" + req["control_file"].split("library/", 1)[1]

        def verdicts(nz_line, char_line=70, desc="Undefined Behavior: Invalid value of type "
                     "`num::nonzero::NonZero<u8>`"):
            rows, exported = [], {}
            for h in req["harnesses"]:
                failed = []
                if h["mutant"]:
                    line = nz_line if h["marker"] == "nonzero" else char_line
                    failed = [prop(f"m.safety_check.{n}", "safety_check", desc, file=file,
                                   line=str(line)) for n in (1, 2)]
                rows.append({"harness": h["harness"],
                             "outcome": "FAILED" if failed else "VERIFIED"})
                exported[h["harness"]] = {"failed_properties": failed}
            return {k: v["verdict"] for k, v in
                    census.control_verdicts(req, rows, exported).items()}
        self.assertEqual(verdicts(179), {"valid_pos": "MATCH", "valid_mut": "MATCH",
                                         "valid_nz_pos": "MATCH", "valid_nz_mut": "MATCH"})
        # The NonZeroU8 mutant must fail at its own marker, not at the char read.
        self.assertEqual(verdicts(70)["valid_nz_mut"], "MISMATCH")
        self.assertEqual(verdicts(179, char_line=179)["valid_mut"], "MISMATCH")
        self.assertEqual(verdicts(179, desc="Undefined Behavior: Reading from an uninitialized "
                                  "pointer")["valid_nz_mut"], "MISMATCH")

    def test_aggregate_of_a_full_main4_run(self):
        this = os.path.join(self.tmp, "in")
        prep = os.path.join(self.tmp, "prep")
        matrix = json.loads(census.gate_outputs(self.request, self.configs, self.rows)
                            ["census_matrix"])["include"]
        request_path = os.path.join(self.tmp, "request.json")
        census.write_json(request_path, self.request)
        tools = dict(CrossRunAggregateTests.TOOLS, **{self.key: {
            "kani": "0.68.0", "cbmc": "6.11.0", "rustc": "1.103.0-nightly (main4)"}})
        old_tools = CrossRunAggregateTests.TOOLS
        CrossRunAggregateTests.TOOLS = tools
        try:
            for m in matrix:
                out = os.path.join(prep, m["id"])
                self.assertEqual(census.main(["prepare", "--config", m["config"],
                                              "--layout-job", m["id"], "--std", self.std,
                                              "--out", out]), 0)
                req = census.load_json(os.path.join(out, "request.json"))
                CrossRunAggregateTests.write_inv(
                    os.path.join(this, "ub-census-" + m["id"], m["id"]), req)
                if m["prc"] == "yes":
                    pout = os.path.join(prep, m["config"] + "-prc")
                    self.assertEqual(census.main(["prepare", "--config", m["config"],
                                                  "--pr-controls", "--request", request_path,
                                                  "--std", self.std, "--out", pout]), 0)
                    preq = census.load_json(os.path.join(pout, "request.json"))
                    CrossRunAggregateTests.write_inv(
                        os.path.join(this, "ub-census-" + m["id"], m["config"] + "-prc"), preq)
            ctl = os.path.join(this, f"ub-census-controls-{self.key}", f"controls-{self.key}")
            self.assertEqual(census.main(["control", "--kani", self.key, "--std", self.std,
                                          "--out", ctl]), 0)
            for inv in self.ctl:
                req = census.load_json(os.path.join(ctl, inv, "request.json"))
                CrossRunAggregateTests.write_inv(os.path.join(ctl, inv), req)
            write(os.path.join(this, "ub-census-discover", "std-partitions.tsv"),
                  "harness\tkind\tlist_index\tstd_partition\n" + "".join(
                      f"{r['harness']}\t{r['kind']}\t{i}\t"
                      f"{2 if r['kind'] == 'standard-harnesses' else 4}\n"
                      for i, r in enumerate(self.rows)))

            def aggregate(name):
                dst = os.path.join(self.tmp, name)
                rc = census.main(["aggregate", "--input", this, "--request", request_path,
                                  "--run-id", "99", "--out", dst])
                return (rc, census.load_json(os.path.join(dst, "aggregate.json")),
                        read_csv_rows(os.path.join(dst, "ub-census.csv")))
            rc, meta, rows = aggregate("sum")
            self.assertEqual(rc, 0, meta["identity_problems"])
            self.assertEqual(meta["coverage"], {"A4": 255, "V4": 255, "U4": 255})
            self.assertEqual(meta["layout"]["jobs"], LAYOUT_JOBS)
            census_rows = [r for r in rows if r["partition"] != "0"]
            self.assertEqual(len(census_rows), 3 * 255)
            self.assertEqual({(r["config"], r["kani_commit"]) for r in census_rows},
                             {(c, self.commit) for c in FLAGS})
            layout = {(r["config"], r["harness"]): r["job"] for r in read_layout()}
            self.assertTrue(all(layout[(r["config"], r["harness"])] == r["invocation"]
                                for r in census_rows))
            self.assertEqual({r["invocation"] for r in rows if r["partition"] == "0"},
                             {"A4-prc", "V4-prc", "U4-prc", *self.ctl})
            # A job without artifacts: its rows are NOT_RUN under the job's own id.
            shutil.move(os.path.join(this, "ub-census-U4-h05"), os.path.join(self.tmp, "h05"))
            rc, meta, rows = aggregate("sum2")
            missing = [r for r in rows if r["outcome"] == "NOT_RUN"]
            self.assertEqual({(r["config"], r["invocation"], r["shard"]) for r in missing},
                             {("U4", "U4-h05", "5/20")})
            self.assertEqual(len(missing), len(layout_jobs_of(self.configs, self.rows,
                                                              "U4-h05")))
            shutil.move(os.path.join(self.tmp, "h05"), os.path.join(this, "ub-census-U4-h05"))
            # A job whose harness list or layout digest differs from the file leaves the counts.
            path = os.path.join(this, "ub-census-V4-h02", "V4-h02", "request.json")
            good = census.load_json(path)
            for change, needle in (
                    (lambda d: d["harnesses"].pop(), "harnesses differ from layout job V4-h02"),
                    (lambda d: d["layout"].update(sha256="0" * 64), "V4-h02: layout"),
                    (lambda d: d.update(harness_timeout="600s"), "harness_timeout '600s'"),
                    (lambda d: d.update(invocation="V4-p1s1"), "not a job of the census layout"),
                    (lambda d: d["kani"].update(commit=PIN), "Kani commit " + PIN)):
                doc = json.loads(json.dumps(good))
                change(doc)
                census.write_json(path, doc)
                rc, meta, _ = aggregate(f"sum-{time.monotonic_ns()}")
                self.assertEqual(rc, 1, needle)
                self.assertTrue(any(needle in p for p in meta["identity_problems"]),
                                (needle, meta["identity_problems"]))
            census.write_json(path, good)
        finally:
            CrossRunAggregateTests.TOOLS = old_tools

    def test_main4_kani_commits(self):
        """With CENSUS_KANI_REPO naming a local Kani clone that has the commit: main4 is the
        upstream head with its own nightly-2026-11-23."""
        repo = os.environ.get("CENSUS_KANI_REPO")
        if not repo:
            self.skipTest("CENSUS_KANI_REPO not set")

        def git(*args):
            return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                                  check=True).stdout
        head = git("cat-file", "-p", MAIN4_KANI).splitlines()
        self.assertEqual(head[:2], [f"tree {MAIN4_TREE}", f"parent {MAIN4_PARENT}"])
        self.assertEqual(git("rev-parse", f"{MAIN4_KANI}:rust-toolchain.toml").strip(),
                         MAIN_TOOLCHAIN_BLOB)
        self.assertIn('channel = "nightly-2026-11-23"',
                      git("cat-file", "-p", MAIN_TOOLCHAIN_BLOB))

    def test_c4_m10_overlays(self):
        """In this repository: C4's only parent is the #752 head and it only deletes lines of
        the three files of the kani::Arbitrary impls, none under slice/; M10's only parent is
        C4, its delta is configs.json's and M9's (to ba127f03ae), and against M9 it differs only
        by C4's change; M9 against M8 only appends to ub_census.rs."""
        def git(*args):
            return subprocess.run(["git", "-C", HERE, *args], capture_output=True, text=True)
        if any(git("cat-file", "-e", c).returncode for c in (M8, M9, C4, M10)):
            self.skipTest("M8/M9/C4/M10 objects not in this repository")
        std = self.configs["std"]
        self.assertEqual(std["census_commit"], C4)
        self.assertEqual(git("rev-parse", f"{C4}^@").stdout.split(), [PR752_HEAD])
        self.assertEqual(git("rev-parse", f"{C4}^{{tree}}").stdout.strip(), C4_TREE)
        self.assertEqual(git("diff", "--name-only", PR752_HEAD, C4).stdout.split(), C4_FILES)
        self.assertEqual(git("diff", "--numstat", PR752_HEAD, C4).stdout.splitlines(),
                         ["0\t10\t" + C4_FILES[0], "0\t10\t" + C4_FILES[1],
                          "0\t8\t" + C4_FILES[2]])
        removed = [line[1:] for line in git("diff", "-U0", PR752_HEAD, C4).stdout.splitlines()
                   if line.startswith("-") and not line.startswith("---")]
        self.assertEqual(sum("Arbitrary for" in line for line in removed), 3)
        self.assertEqual(git("rev-parse", f"{M10}^@").stdout.split(), [C4])
        self.assertEqual(git("rev-parse", f"{M10}^{{tree}}").stdout.strip(), M10_TREE)
        delta = git("diff", "--raw", "--no-abbrev", "--no-renames", C4, M10).stdout.splitlines()
        self.assertEqual(delta, std["control_delta"])
        self.assertEqual(git("diff", "--raw", "--no-abbrev", "--no-renames", PR752_HEAD,
                             M9).stdout.splitlines(), delta)
        self.assertEqual(git("diff", PR752_HEAD, C4).stdout, git("diff", M9, M10).stdout)
        self.assertEqual(git("diff", "--name-only", M8, M9).stdout.split(),
                         [std["control_file"]])
        old = git("show", f"{M8}:{std['control_file']}").stdout
        new = git("show", f"{M10}:{std['control_file']}").stdout
        self.assertTrue(new.startswith(old))
        self.assertEqual(read_text(os.path.join(os.path.dirname(HERE), std["control_file"])), new)


CRASH6_BRANCH = "ci/ch8-ub-census-crash6-20261216"
CRASH6_BASE_RUN = 49395216960
CRASH6_BASE_HEAD = "cbab1c3c36f938c26ced50d3a587b09fa2d4d29c"
NET = "slice::sort::shared::smallsort::verify::network::"
CRASH6_TARGET = NET + "dispatch_safety_unstable_u8_n18_31_32"
CRASH6_ANCHOR = NET + "dispatch_safety_stable_u8_n0_1_2_7_8"


class Crash6Tests(unittest.TestCase):
    """The committed CRASH6 request: one diagnosis job U4-d1 (the CRASH row of MAIN4 run
    49395216960 and an anchor of its family, regular output, replay of the target's CBMC);
    census, controls and discovery reused from that run; no aggregate."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.std = fake_std(os.path.join(self.tmp, "head"))
        self.configs, self.rows = census.load_configs(), census.load_harnesses()
        self.names = {r["harness"] for r in self.rows}
        self.request = census.load_json(os.path.join(HERE, "RUN-REQUEST.json"))
        self.request_path = os.path.join(self.tmp, "request.json")
        census.write_json(self.request_path, self.request)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def workflow(self):
        import yaml
        with open(os.path.join(os.path.dirname(HERE), ".github", "workflows",
                               "ch8-ub-census.yml")) as handle:
            return yaml.safe_load(handle)

    def test_committed_request(self):
        req = self.request
        for name, digest in req["inputs_sha256"].items():
            self.assertEqual(census.file_sha256(os.path.join(HERE, name)), digest, name)
        self.assertEqual(set(req["inputs_sha256"]), set(census.load_json(MAIN4_REQUEST)
                                                        ["inputs_sha256"]))
        self.assertEqual((req["branch"], req["go"], req["attempt"], req["proof_credit"]),
                         (CRASH6_BRANCH, False, 0, "NONE"))
        self.assertEqual(req["reuse"], [{
            "run_id": CRASH6_BASE_RUN, "head_sha": CRASH6_BASE_HEAD,
            "head_branch": MAIN4_BRANCH, "conclusion": "success", "run_attempt": 1,
            "census_configs": ["A4", "V4", "U4"], "controls": ["main4"], "discover": True}])
        self.assertEqual(req["run"], {
            "census_configs": [], "controls": [], "discover": False,
            "crash_diag": {"config": "U4", "base_run_id": CRASH6_BASE_RUN,
                           "base_invocation": "U4-h09", "base_outcome": "CRASH",
                           "target": CRASH6_TARGET, "anchor": CRASH6_ANCHOR,
                           "output_format": "regular", "replay": True}})
        self.assertEqual(census.check_selection(req, self.configs), [])
        # Target and anchor: the same dispatch_safety_cases family of network.rs.
        by_name = {r["harness"]: r for r in self.rows}
        self.assertEqual(by_name[CRASH6_TARGET]["kind"], by_name[CRASH6_ANCHOR]["kind"])
        wf = self.workflow()
        on = wf.get("on", wf.get(True))
        self.assertEqual(on["push"], {"branches": [CRASH6_BRANCH],
                                      "paths": ["ch8-ub-census/RUN-REQUEST.json"]})
        self.assertEqual(wf["env"]["STD_CENSUS_SHA"], C4)

    def test_gate_selects_only_the_diagnosis(self):
        root = os.path.join(self.tmp, "repo")
        tmp = copy_gate_tree(root)
        census.write_json(os.path.join(tmp, "RUN-REQUEST.json"),
                          dict(self.request, go=True, attempt=2))
        old = census.HERE
        census.HERE = tmp
        try:
            gh_out = os.path.join(self.tmp, "gh-output")
            self.assertEqual(census.main(["gate", "--ref", "refs/heads/" + CRASH6_BRANCH,
                                          "--github-output", gh_out]), 0)
            outputs = dict(line.split("=", 1) for line in read_text(gh_out).splitlines())
            self.assertEqual(
                {k: outputs[k] for k in ("census_matrix", "census_count", "controls",
                                         "controls_count", "discover", "crash_diag",
                                         "crash_diag_config", "reuse_runs")},
                {"census_matrix": '{"include":[]}', "census_count": "0", "controls": "[]",
                 "controls_count": "0", "discover": "false", "crash_diag": "true",
                 "crash_diag_config": "U4", "reuse_runs": f"[{CRASH6_BASE_RUN}]"})
            self.assertEqual(census.main(["gate", "--ref", "refs/heads/" + MAIN4_BRANCH]), 1)
            census.write_json(os.path.join(tmp, "RUN-REQUEST.json"), self.request)
            self.assertEqual(census.main(["gate", "--ref", "refs/heads/" + CRASH6_BRANCH]), 1)
        finally:
            census.HERE = old
        # Without crash_diag the outputs say so.
        main4 = census.gate_outputs(census.load_json(MAIN4_REQUEST), self.configs, self.rows)
        self.assertEqual((main4["crash_diag"], main4["crash_diag_config"]), ("false", ""))

    def test_crash_diag_checks(self):
        good = self.request

        def problems(diag=None, run=None, reuse=None):
            req = json.loads(json.dumps(good))
            if diag is not None:
                req["run"]["crash_diag"] = dict(req["run"]["crash_diag"], **diag)
            if run is not None:
                req["run"].update(run)
            if reuse is not None:
                req["reuse"] = reuse
            return census.check_crash_diag(req["run"]["crash_diag"], req, self.configs,
                                           self.names)
        self.assertEqual(problems(), [])
        self.assertEqual(census.check_crash_diag([], good, self.configs, self.names),
                         ["crash_diag must be an object"])
        req = json.loads(json.dumps(good))
        del req["run"]["crash_diag"]["anchor"]
        self.assertEqual(census.check_crash_diag(req["run"]["crash_diag"], req, self.configs,
                                                 self.names), ["crash_diag: anchor missing"])
        cases = [
            (dict(diag={"extra": 1}), "unknown keys ['extra']"),
            (dict(diag={"config": "U3"}), "unknown config U3"),
            (dict(diag={"base_run_id": 1}), "base_run_id 1 is not a reused run"),
            (dict(reuse=[dict(good["reuse"][0], census_configs=["A4", "V4"])]),
             "U4 is not a census config of the base run"),
            (dict(diag={"base_invocation": "V4-h09"}), "is not a U4 job id"),
            (dict(diag={"base_outcome": "OOM"}), "base_outcome must be CRASH"),
            (dict(diag={"target": NET + "nope"}), "target"),
            (dict(diag={"anchor": CRASH6_TARGET}), "target and anchor must differ"),
            (dict(diag={"output_format": "terse"}), "output_format must be regular"),
            (dict(diag={"replay": "yes"}), "replay must be true or false"),
            (dict(run={"census_configs": ["U4"]}), "must not run census configs"),
            (dict(run={"controls": ["main4"]}), "must not run census configs"),
            (dict(run={"discover": True}), "must not run census configs"),
            (dict(run={"census_retry": {}}), "has no census_retry"),
            (dict(run={"pr_controls": {"configs": ["U4"]}}), "has no pr_controls"),
        ]
        for kwargs, needle in cases:
            found = problems(**kwargs)
            self.assertTrue(any(needle in p for p in found), (needle, found))
        # check_selection reports them too.
        req = json.loads(json.dumps(good))
        req["run"]["crash_diag"]["output_format"] = "terse"
        self.assertTrue(any("output_format" in p for p in
                            census.check_selection(req, self.configs)))

    def test_prepare_crash_diag(self):
        out = os.path.join(self.tmp, "U4-d1")
        self.assertEqual(census.main(["prepare", "--config", "U4", "--crash-diag", "--request",
                                      self.request_path, "--std", self.std, "--out", out]), 0)
        req = census.load_json(os.path.join(out, "request.json"))
        positions = census.census_positions(self.rows, self.configs["census"]["partitions"])
        self.assertEqual((req["invocation"], req["config"], req["kind"], req["flags"],
                          req["jobs"], req["rss_cap_kib"], req["memguard_min_available_kib"],
                          req["harness_timeout"]),
                         ("U4-d1", "U4", "census", ["-Z", "uninit-checks"], 1, 13631488,
                          1048576, "3600s"))
        self.assertEqual(req["harnesses"], [
            {"harness": CRASH6_TARGET, "kind": "standard-harnesses",
             "partition": positions[CRASH6_TARGET][0], "role": "target"},
            {"harness": CRASH6_ANCHOR, "kind": "standard-harnesses",
             "partition": positions[CRASH6_ANCHOR][0], "role": "anchor"}])
        self.assertEqual(req["crash_diag"], self.request["run"]["crash_diag"])
        self.assertEqual(req["kani"]["commit"], MAIN4_KANI)
        self.assertEqual(req["std_commit"], C4)
        # The census argv of U4-h09 with one change: the output format.
        h09 = census.kani_args([CRASH6_TARGET, CRASH6_ANCHOR], ["-Z", "uninit-checks"],
                               self.configs["census"], os.path.join(out, "export.json"))
        self.assertEqual([a.replace("terse", "regular") for a in h09], req["kani_args"])
        self.assertIn("--output-format=regular", req["kani_args"])
        self.assertNotIn("--output-format=terse", req["kani_args"])
        self.assertIn("--jobs=1", req["kani_args"])
        with open(os.path.join(out, "kani-args.txt")) as handle:
            self.assertEqual(handle.read().splitlines(), req["kani_args"])
        # Only for the diagnosis config, and exclusive with the other modes.
        self.assertEqual(census.main(["prepare", "--config", "V4", "--crash-diag", "--request",
                                      self.request_path, "--std", self.std, "--out", out]), 2)
        self.assertEqual(census.main(["prepare", "--config", "U4", "--crash-diag",
                                      "--layout-job", "U4-h09", "--request", self.request_path,
                                      "--std", self.std, "--out", out]), 2)
        with self.assertRaises(census.CensusError):
            census.kani_args([CRASH6_TARGET], [], self.configs["census"], "x", output_format="old")

    def write_shim_log(self, out, records):
        with open(os.path.join(out, "cbmc-rss.jsonl"), "w") as handle:
            for rec in records:
                handle.write(json.dumps(rec) + "\n")

    def test_replay_argv(self):
        out = os.path.join(self.tmp, "U4-d1")
        self.assertEqual(census.main(["prepare", "--config", "U4", "--crash-diag", "--request",
                                      self.request_path, "--std", self.std, "--out", out]), 0)
        meta_root = os.path.join(self.tmp, "target")
        goto_t, goto_a = "/w/out/core-1_target.out", "/w/out/core-1_anchor.out"
        write(os.path.join(meta_root, "core.kani-metadata.json"), json.dumps({
            "proof_harnesses": [{"pretty_name": CRASH6_TARGET, "goto_file": goto_t},
                                {"pretty_name": CRASH6_ANCHOR, "goto_file": goto_a}]}))
        flags = ["--no-malloc-may-fail", "--unwind", "65", "--sat-solver", "cadical",
                 "--slice-formula", "--object-bits", "12"]
        argv_t = flags + [goto_t, "--verbosity", "9", "--json-ui"]

        def start(goto, argv):
            return {"event": "start", "goto": goto, "argv": argv, "argc": len(argv),
                    "real": "/usr/bin/cbmc"}

        def end(goto, **kw):
            return dict({"event": "end", "goto": goto, "exit": 6, "capped": False,
                         "wall_s": 281.7, "maxrss_kib": 12023916, "vmpeak_kib": 13000000}, **kw)

        def replay(records, guard=None):
            self.write_shim_log(out, records)
            guard_path = os.path.join(out, "memguard.jsonl")
            if guard:
                write(guard_path, "".join(json.dumps(g) + "\n" for g in guard))
            elif os.path.exists(guard_path):
                os.remove(guard_path)
            path = os.path.join(self.tmp, "replay.json")
            self.assertEqual(census.main(["replay-argv", "--out", out, "--metadata-root",
                                          meta_root, "--json-out", path]), 0)
            return census.load_json(path)
        anchor = [start(goto_a, flags + [goto_a, "--verbosity", "9", "--json-ui"]),
                  end(goto_a, exit=0)]
        got = replay([start(goto_t, argv_t)] + anchor + [end(goto_t)])
        self.assertEqual((got["replay"], got["goto"], got["argv"]),
                         (True, goto_t, argv_t[:-1]))
        self.assertEqual(got["kani_cbmc"], {"exit": 6, "signal": None, "capped": False,
                                            "wall_s": 281.7, "maxrss_kib": 12023916,
                                            "vmpeak_kib": 13000000})
        self.assertIn("ended on its own with exit 6", got["reason"])
        # No replay after the cap, the memguard, the harness timeout (no end record), without
        # an argv, or with replay false.
        self.assertIn("RSS cap", replay([start(goto_t, argv_t),
                                         end(goto_t, exit=137, capped=True)])["reason"])
        self.assertIn("memguard", replay([start(goto_t, argv_t), end(goto_t, exit=137)],
                                         guard=[{"event": "memguard_kill",
                                                 "goto": goto_t}])["reason"])
        got = replay([start(goto_t, argv_t)])
        self.assertEqual((got["replay"], got["argv"]), (False, argv_t[:-1]))
        self.assertIn("harness timeout", got["reason"])
        no_argv = {k: v for k, v in start(goto_t, argv_t).items() if k != "argv"}
        self.assertIn("no argv", replay([no_argv, end(goto_t)])["reason"])
        self.assertIn("0 CBMC start records", replay(anchor)["reason"])
        self.assertIn("one --json-ui", replay([start(goto_t, argv_t[:-1]),
                                               end(goto_t)])["reason"])
        req = census.load_json(os.path.join(out, "request.json"))
        req["crash_diag"]["replay"] = False
        census.write_json(os.path.join(out, "request.json"), req)
        got = replay([start(goto_t, argv_t), end(goto_t)])
        self.assertEqual((got["replay"], got["reason"]),
                         (False, "run.crash_diag.replay is false"))

    def test_shim_records_argv_and_vmpeak(self):
        real, shim = os.path.join(self.tmp, "real"), os.path.join(self.tmp, "shim")
        write(os.path.join(real, "cbmc"), FAKE_CBMC, 0o755)
        os.makedirs(shim)
        shutil.copy(os.path.join(HERE, "cbmc_wrap.py"), os.path.join(shim, "cbmc"))
        os.chmod(os.path.join(shim, "cbmc"), 0o755)
        log = os.path.join(self.tmp, "rss.jsonl")
        argv = ["--flag", "/w/core-1_h.out", "--verbosity", "9", "--json-ui"]
        proc = subprocess.run(["cbmc", *argv], capture_output=True, text=True, env=dict(
            os.environ, PATH=f"{shim}:{real}:/usr/bin:/bin", CENSUS_RSS_LOG=log,
            FAKE_PID_FILE=os.path.join(self.tmp, "pid"), FAKE_MODE="ok",
            CENSUS_SAMPLE_S="0.05", CENSUS_BEAT_S="0.2"))
        self.assertEqual(proc.returncode, 10)
        with open(log) as handle:
            records = [json.loads(line) for line in handle]
        start = [r for r in records if r["event"] == "start"][0]
        end = [r for r in records if r["event"] == "end"][0]
        self.assertEqual((start["argv"], start["argc"]), (argv, len(argv)))
        # The fake CBMC is a Python process with a 64 MiB buffer: its VmPeak is above that.
        self.assertGreater(end["vmpeak_kib"], 64 * 1024)

    def test_workflow_crash_diag_job(self):
        wf = self.workflow()
        job = wf["jobs"]["crash-diag"]
        self.assertEqual(job["needs"], "gate")
        self.assertEqual(job["if"], "needs.gate.result == 'success' && "
                                    "needs.gate.outputs.crash_diag == 'true'")
        self.assertEqual(job["runs-on"], "ubuntu-24.04")
        self.assertEqual(job["env"], {"CENSUS_BEAT_S": "2"})
        steps = {st["name"]: st for st in job["steps"]}
        prep = steps["Prepare the invocation"]["run"]
        self.assertIn('--crash-diag', prep)
        self.assertIn('--request ctl/ch8-ub-census/RUN-REQUEST.json', prep)
        self.assertIn('install -m 0755 ctl/ch8-ub-census/cbmc_wrap.py', prep)
        run = steps["Run Kani through run-kani.sh (target and anchor, regular output)"]["run"]
        self.assertIn('bash ctl/ch8-ub-census/run-invocation.sh head "$out"', run)
        for needle in ("ulimit -a", "overcommit_memory", "swapon --show", "CommitLimit"):
            self.assertIn(needle, run)
        replay = steps["Replay the target's CBMC on its goto binary (plain text output)"]
        self.assertEqual(replay["if"], "always()")
        for needle in ("replay-argv", "census.py memguard", "census.py stamp",
                       'timeout -s KILL', "cbmc.exit", "--version"):
            self.assertIn(needle, replay["run"])
        self.assertEqual(steps["Upload results"]["with"]["name"],
                         "ch8-crash-diag-${{ needs.gate.outputs.crash_diag_config }}-d1")
        self.assertFalse(steps["Upload results"]["with"]["name"].startswith("ub-census-"))
        self.assertEqual(steps["Upload the goto binary"]["with"]["name"], "ch8-crash-diag-goto")
        for name, st in steps.items():
            if "run" in st:
                subprocess.run(["bash", "-n"], input=st["run"], text=True, check=True)
        # The gate's outputs reach the job.
        self.assertEqual(wf["jobs"]["gate"]["outputs"]["crash_diag"],
                         "${{ steps.gate.outputs.crash_diag }}")

def layout_jobs_of(configs, rows, job_id):
    return [j for j in census.layout_jobs(configs, rows) if j["id"] == job_id][0]["harnesses"]


for _cls in list(globals().values()):
    if (isinstance(_cls, type) and issubclass(_cls, unittest.TestCase)
            and _cls not in (Main4Tests, Crash6Tests)):
        n8_fixture(_cls)
del _cls


if __name__ == "__main__":
    unittest.main()

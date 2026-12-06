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
                         (186, 61))
        names = {r["harness"] for r in rows}
        for n7 in ("u8", "u64"):
            self.assertIn("slice::sort::shared::smallsort::verify::merge::"
                          f"fallback_sorted_permutation_{n7}_n7", names)

    def test_partitions_and_shards_cover_all_once_for_every_config(self):
        rows = census.load_harnesses()
        total = len(rows)
        shards = self.configs["census"]["shards"]
        self.assertEqual(shards, 2)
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
        sizes = [len(self.prepare("U", p, s)[1]["harnesses"]) for p in range(1, 5)
                 for s in (1, 2)]
        self.assertEqual(sizes, [31, 31, 31, 31, 31, 31, 31, 30])
        plan = census.census_plan(self.configs, rows, ["U", "U2"])
        self.assertEqual(len(plan), 16)
        self.assertEqual(max(len(j["harnesses"]) for j in plan), 31)

    def test_resources_in_request(self):
        out, req = self.prepare("U2", 3, 2)
        census_cfg = self.configs["census"]
        self.assertEqual((req["jobs"], req["rss_cap_kib"], req["memguard_min_available_kib"]),
                         (2, 6 * 1024 * 1024, 1024 * 1024))
        self.assertIn("--jobs=2", req["kani_args"])
        self.assertLessEqual(req["jobs"] * req["rss_cap_kib"], census_cfg["runner_cap_budget_kib"])
        # The worst shard (31 harnesses, all at the 600 s timeout, 2 at a time) fits the
        # 320-minute run step with room for the ~10 minutes of setup seen in attempt 1.
        worst = -(-31 // req["jobs"]) * census.timeout_seconds(req["harness_timeout"]) / 60
        self.assertEqual(worst, 160)
        self.assertLess(worst + 15, 320)
        bad = json.loads(json.dumps(self.configs))
        bad["census"]["rss_cap_kib"] = 7 * 1024 * 1024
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
        self.assertEqual(args[2 * n:], ["--exact", "--jobs=2", "--output-format=terse",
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
        for kani, ids in (("pin", ["pin-off", "pin-U", "pin-V0"]), ("v1", ["v1-off", "v1-V1"]),
                          ("v2", ["v2-off", "v2-V2"]), ("u2", ["u2-off", "u2-U2"])):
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
        req = census.load_json(os.path.join(out + "pin", "pin-U", "request.json"))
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
        census.main(["control", "--kani", "v1", "--std", self.std, "--out", self.base])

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
        verdict, _ = self.run_inv("v1-V1", entries)
        self.assertEqual({k: v["verdict"] for k, v in verdict.items()},
                         {"valid_pos": "MATCH", "valid_mut": "MATCH"})
        self.assertEqual((verdict["valid_mut"]["n_failed"],
                          verdict["valid_mut"]["all_failed_expected"]), (2, True))
        verdict, _ = self.run_inv("v1-V1", lambda r: entries(r, line_shift=1))
        self.assertEqual(verdict["valid_mut"]["verdict"], "MISMATCH")
        for second in ({"class": "assertion"},
                       {"description": "Undefined Behavior: Reading from an uninitialized "
                                       "pointer of type `u8`"},
                       {"line": "71"}):
            verdict, _ = self.run_inv("v1-V1", lambda r: entries(r, second=second))
            self.assertEqual((verdict["valid_mut"]["verdict"],
                              verdict["valid_mut"]["all_failed_expected"]),
                             ("MISMATCH", False), second)
        verdict, _ = self.run_inv("v1-V1", lambda r: entries(r, unsupported=True))
        self.assertEqual(verdict["valid_pos"]["verdict"], "FLAG_NOT_WORKING")

    def test_off_requires_verified(self):
        verdict, _ = self.run_inv("v1-off", lambda r: [export_entry(h["harness"])
                                                       for h in r["harnesses"]])
        self.assertEqual({v["verdict"] for v in verdict.values()}, {"MATCH"})
        verdict, _ = self.run_inv("v1-off", lambda r: [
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
                         ("PASS", 247, 847))
        self.assertEqual(sum(res["per_std_partition"].values()), 247)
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
        # Every config has all 247 names; missing ones are NOT_RUN from MISSING_ARTIFACT.
        for config in ("U", "V0", "V1", "V2", "U2"):
            got = [r["harness"] for r in census_rows if r["config"] == config]
            self.assertEqual(sorted(got), sorted(names), config)
        v1 = {r["harness"]: r for r in census_rows if r["config"] == "V1"}
        self.assertEqual((v1[h3]["outcome"], v1[h3]["result_source"], v1[h3]["partition"],
                          v1[h3]["shard"], v1[h3]["invocation"]),
                         ("NOT_RUN", "MISSING_ARTIFACT", "2", "1/2", "V1-p2s1"))
        self.assertEqual(len(rows) - len(census_rows), 1)
        # Columns: VERIFIED FAILED UNSUPPORTED FAILED_NO_CHECK TIMEOUT OOM_CAP OOM_OTHER CRASH
        # NOT_RUN Excluded. V1: 1 timeout, 1 cap OOM, 245 not run. U: h1 excluded by identity.
        # (OOM_GUARD sits between OOM_CAP and OOM_OTHER.)
        self.assertIn("| V1 | v1 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 245 | 0 | 610.0 |", md)
        self.assertIn("| U | pin | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 246 | 1 | 0.0 |", md)
        self.assertIn("| V2 | v2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 247 | 0 | 0.0 |", md)
        self.assertIn("| A (baseline) | 0.0 | 50.0 | 0.0 | 0.0 |", md)
        self.assertIn("| V1 | 0.0 | 600.0 | 0.0 | 0.0 |", md)
        self.assertIn(f"V1 `{h1}` TIMEOUT 600 s", md)
        self.assertEqual((v1[h1]["std_partition"], v1[h1]["a_verification_time_s"],
                          v1[h1]["identity_ok"]), ("2", "50", "true"))

class CrossRunAggregateTests(unittest.TestCase):
    """Attempt 2: U and U2 from this run, V0/V1/V2, controls and discovery from run 1."""
    RUN1, HEAD1 = 46909974898, "906c3338a436c290a76f393fc174476a06310174"
    TOOLS = {k: {"kani": "0.68.0", "rustc": f"1.102.0-nightly ({k})", "cbmc": "6.11.0"}
             for k in ("pin", "v1", "v2", "u2")}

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
            cls.write_inv(os.path.join(this, "ub-census-" + job["id"], job["id"]), req)
        for config in ("V0", "V1", "V2"):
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
                           rss_cap_kib=13631488, harnesses=[
                               {"harness": r["harness"], "kind": r["kind"]}
                               for r in census.partition_rows(rows, part, 4)])
                cls.write_inv(os.path.join(reuse, "artifacts", "ub-census-" + inv, inv), req,
                              old=True)
        # A stray attempt-1 U invocation in the reused run must be ignored.
        stray = census.load_json(os.path.join(prep, "U-p1s1", "request.json"))
        cls.write_inv(os.path.join(reuse, "artifacts", "ub-census-U-p1", "U-p1"),
                      dict(stray, invocation="U-p1"), old=True)
        # Controls of run 1, with the stored attempt-1 verdict ("exactly one" False).
        ctl = os.path.join(reuse, "artifacts", "ub-census-controls-v1", "controls-v1")
        census.main(["control", "--kani", "v1", "--std", cls.std, "--out", ctl])
        for inv in ("v1-off", "v1-V1"):
            out = os.path.join(ctl, inv)
            req = census.load_json(os.path.join(out, "request.json"))
            cls.write_inv(out, req, old=True)
            entries = [export_entry(h["harness"]) for h in req["harnesses"]]
            if inv == "v1-V1":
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
        for kani in ("pin", "v2", "u2"):
            write(os.path.join(reuse, "artifacts", f"ub-census-controls-{kani}",
                               f"controls-{kani}", "invocations.txt"), "")
        write(os.path.join(reuse, "artifacts", "ub-census-discover", "std-partitions.tsv"),
              "harness\tkind\tlist_index\tstd_partition\n" + "".join(
                  f"{r['harness']}\t{r['kind']}\t{i}\t"
                  f"{2 if r['kind'] == 'standard-harnesses' else 4}\n"
                  for i, r in enumerate(rows)))
        write(os.path.join(reuse, "artifacts", "ub-census-summary", "ub-census.csv"), "x\n")
        census.write_json(os.path.join(reuse, "run.json"), {
            "id": cls.RUN1, "head_sha": cls.HEAD1, "head_branch": "ci/ch8-ub-census-20261202",
            "path": ".github/workflows/ch8-ub-census.yml", "conclusion": "failure",
            "status": "completed", "run_attempt": 1})
        # The attempt-2 request: U and U2 in this run, the rest from run 1.
        request = census.load_json(os.path.join(HERE, "RUN-REQUEST.json"))
        request["run"] = {"census_configs": ["U", "U2"], "controls": [], "discover": False}
        request["reuse"] = [e for e in request["reuse"] if e["run_id"] == cls.RUN1]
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
        for config, source, cap, shard in (("U", "run 99", "6291456", "/2"),
                                           ("U2", "run 99", "6291456", "/2"),
                                           ("V0", "run 46909974898", "13631488", "1/1"),
                                           ("V1", "run 46909974898", "13631488", "1/1"),
                                           ("V2", "run 46909974898", "13631488", "1/1")):
            sel = [r for r in census_rows if r["config"] == config]
            self.assertEqual(sorted(r["harness"] for r in sel), names, config)
            self.assertEqual({r["outcome"] for r in sel}, {"VERIFIED"}, config)
            self.assertEqual({(r["source"], r["rss_cap_kib"], r["jobs"]) for r in sel},
                             {(source, cap, "2")}, config)
            self.assertTrue(all(r["shard"].endswith(shard) for r in sel), config)
            self.assertEqual({r["std_partition"] for r in sel}, {"2", "4"}, config)
        self.assertEqual(meta["coverage"], {c: 247 for c in ("U", "V0", "V1", "V2", "U2")})
        self.assertEqual(meta["ignored"], ["run 46909974898: ub-census-U-p1/U-p1"])
        self.assertIn("| U | run 99 | 8 | 2 | 6.0 | 2 | 1048576 |", md)
        self.assertIn("| V1 | run 46909974898 | 4 | 2 | 13.0 | 1 | none |", md)
        self.assertIn("| U | pin | 247 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 247.0 |", md)
        self.assertIn("## Cross-run identity\n\nOK:", md)
        self.assertIn(f"run 46909974898 (head {self.HEAD1})", md)
        # The control verdict is recomputed from run 1's export with the FIX3 criterion.
        self.assertIn("| v1-V1 | run 46909974898 | ok | valid_mut | FAILED | MATCH | 2 | True | "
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
                "V2")), "neither run nor reused: V2"),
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
        # Only V1-p2 (62 harnesses) is excluded; the other V1 partitions still count.
        self.assertIn("| V1 | v1 | 185 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 62 | 185.0 |", md)
        self.assertEqual({r["identity_ok"] for r in rows if r["invocation"] == "V1-p2"},
                         {"false"})

        def foreign_run(tree):
            doc = census.load_json(os.path.join(tree, reuse, "run.json"))
            doc["head_sha"] = "f" * 40
            census.write_json(os.path.join(tree, reuse, "run.json"), doc)
        rc, meta, rows, md = self.aggregate(foreign_run)
        self.assertEqual(rc, 1)
        # Everything taken from that run leaves the counts; this run's U and U2 stay.
        self.assertIn("| V0 | pin | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 247 | 0.0 |", md)
        self.assertIn("| U | pin | 247 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 247.0 |", md)
        self.assertIn("| v1-V1 | run 46909974898 | FAILED |", md)


class GateTests(unittest.TestCase):
    def test_gate(self):
        root = tempfile.mkdtemp()
        tmp = os.path.join(root, "ch8-ub-census")
        os.makedirs(tmp)
        try:
            for name in ("configs.json", "harnesses.tsv", "known-issues.json", "census.py",
                         "cbmc_wrap.py", "run-invocation.sh", "pack-outputs.sh"):
                shutil.copy(os.path.join(HERE, name), tmp)
            write(os.path.join(root, ".github", "workflows", "ch8-ub-census.yml"), "name: x\n")
            names = os.listdir(tmp) + [census.WORKFLOW]
            digests = {n: hashlib.sha256(open(os.path.join(tmp, n), "rb").read()).hexdigest()
                       for n in names}
            req = {"schema": "ch8-ub-census-run-request-v2", "branch": "ci/x", "go": True,
                   "attempt": 1, "inputs_sha256": digests,
                   "run": {"census_configs": ["U", "U2"], "controls": [], "discover": False},
                   "reuse": [{"run_id": 7, "head_sha": "a" * 40, "conclusion": "failure",
                              "run_attempt": 1, "census_configs": ["V0", "V1", "V2"],
                              "controls": ["pin", "v1", "v2", "u2"], "discover": True}]}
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
                self.assertEqual(outputs["census_count"], "16")
                self.assertEqual({m["config"] for m in matrix}, {"U", "U2"})
                self.assertEqual(sorted(m["id"] for m in matrix if m["config"] == "U"),
                                 [f"U-p{p}s{s}" for p in range(1, 5) for s in (1, 2)])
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
                           "run_attempt": 1, "census_configs": ["V0", "V1", "V2"],
                           "controls": ["pin", "v1", "v2", "u2"], "discover": True}]}
        self.assertEqual(census.check_selection(good, configs), [])
        full = {"run": {"census_configs": list(configs["configs"]),
                        "controls": ["pin", "v1", "v2", "u2"], "discover": True}, "reuse": []}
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
            (lambda r: r["reuse"][0]["census_configs"].remove("V2"),
             "census config neither run nor reused: V2"),
            (lambda r: r["reuse"][0]["controls"].remove("u2"),
             "control job neither run nor reused: u2"),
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

    def test_committed_request_matches_inputs(self):
        req = census.load_json(os.path.join(HERE, "RUN-REQUEST.json"))
        for name, digest in req["inputs_sha256"].items():
            data = open(os.path.join(HERE, name), "rb").read()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, name)
        self.assertEqual(req["branch"], "ci/ch8-ub-census-20261202")
        self.assertEqual(census.check_selection(req, census.load_configs()), [])
        self.assertEqual({k: v for k, v in req["run"].items() if k != "census_retry"},
                         {"census_configs": [], "controls": [], "discover": False})
        self.assertEqual([(e["run_id"], e["head_sha"], e["conclusion"], e["run_attempt"])
                          for e in req["reuse"]],
                         [(46909974898, "906c3338a436c290a76f393fc174476a06310174", "failure",
                           1),
                          (46932516397, "fc52e085d644053ccf6fc5f2df2949bd7fa93efc", "success",
                           1)])


class RetryTests(unittest.TestCase):
    """Attempt 3: rerun listed rows of run 2 (U, U2) with their own resources, aggregate them
    over run 2 and the V0/V1/V2, controls and discovery of run 1."""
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
            "id": cls.RUN2, "head_sha": cls.HEAD2, "head_branch": "ci/ch8-ub-census-20261202",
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
        request = census.load_json(os.path.join(HERE, "RUN-REQUEST.json"))
        request["run"]["census_retry"]["harnesses"] = cls.lists
        request["run"]["census_retry"]["shard_size"] = 2
        census.write_json(os.path.join(tree, "request.json"), request)
        cls.request = request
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

    def test_committed_request_retry(self):
        req = census.load_json(os.path.join(HERE, "RUN-REQUEST.json"))
        retry = req["run"]["census_retry"]
        self.assertEqual((retry["base_run_id"], retry["outcomes"], retry["resources"],
                          retry["shard_size"]),
                         (self.RUN2, ["OOM_CAP", "OOM_GUARD", "TIMEOUT"],
                          {"jobs": 1, "rss_cap_kib": 13631488,
                           "memguard_min_available_kib": 1048576}, 6))
        self.assertEqual({c: len(n) for c, n in retry["harnesses"].items()}, {"U": 24, "U2": 71})
        for names in retry["harnesses"].values():
            self.assertEqual(names, [n for n in self.names if n in set(names)])
        self.assertEqual(req["run"]["census_configs"], [])
        self.assertEqual([(e["run_id"], e["head_sha"], e["conclusion"], e["run_attempt"],
                           e["census_configs"], e["controls"], e["discover"])
                          for e in req["reuse"]],
                         [(46909974898, "906c3338a436c290a76f393fc174476a06310174", "failure",
                           1, ["V0", "V1", "V2"], ["pin", "v1", "v2", "u2"], True),
                          (self.RUN2, self.HEAD2, "success", 1, ["U", "U2"], [], False)])
        plan = census.retry_plan(retry)
        self.assertEqual([j["id"] for j in plan],
                         [f"U-r{k}" for k in range(1, 5)] + [f"U2-r{k}" for k in range(1, 13)])
        self.assertLessEqual(max(len(j["harnesses"]) for j in plan), 6)
        for config, names in retry["harnesses"].items():
            got = [h for j in plan if j["config"] == config for h in j["harnesses"]]
            self.assertEqual(sorted(got), sorted(names))
        outputs = census.gate_outputs(dict(req, go=True), census.load_configs(),
                                      census.load_harnesses())
        matrix = json.loads(outputs["census_matrix"])["include"]
        self.assertEqual((outputs["census_count"], outputs["controls"], outputs["discover"],
                          outputs["reuse_runs"]),
                         ("16", "[]", "false", "[46909974898, 46932516397]"))
        self.assertEqual({(m["mode"], m["partition"]) for m in matrix}, {("retry", 0)})

    def test_prepare_retry(self):
        out = os.path.join(self.base, "prep-one")
        rc = census.main(["prepare", "--config", "U2", "--retry-shard", "3", "--request",
                          os.path.join(HERE, "RUN-REQUEST.json"), "--std", self.std,
                          "--out", out])
        self.assertEqual(rc, 0)
        req = census.load_json(os.path.join(out, "request.json"))
        job = [j for j in census.retry_plan(census.load_json(os.path.join(
            HERE, "RUN-REQUEST.json"))["run"]["census_retry"]) if j["id"] == "U2-r3"][0]
        self.assertEqual((req["invocation"], req["shard"], req["shards"], req["jobs"],
                          req["rss_cap_kib"], req["memguard_min_available_kib"]),
                         ("U2-r3", 3, 12, 1, 13631488, 1048576))
        self.assertEqual(req["retry"], {"base_run_id": self.RUN2,
                                        "outcomes": ["OOM_CAP", "OOM_GUARD", "TIMEOUT"],
                                        "shard_size": 6})
        self.assertEqual([h["harness"] for h in req["harnesses"]], job["harnesses"])
        positions = census.census_positions(census.load_harnesses(), 4)
        self.assertEqual([h["partition"] for h in req["harnesses"]],
                         [positions[h][0] for h in job["harnesses"]])
        args = req["kani_args"]
        self.assertIn("--jobs=1", args)
        self.assertEqual([args[i + 1] for i, a in enumerate(args) if a == "--harness"],
                         job["harnesses"])
        self.assertEqual(args[args.index("--harness-timeout") + 1], "600s")
        self.assertEqual(open(os.path.join(out, "kani-version.toml")).read(),
                         '[kani]\ncommit = "b66a0ebef349d092f381c4f5a1048c6e3641e242"\n')
        self.assertEqual(census.main(["prepare", "--config", "U2", "--retry-shard", "13",
                                      "--request", os.path.join(HERE, "RUN-REQUEST.json"),
                                      "--std", self.std, "--out", out]), 2)
        self.assertEqual(census.main(["prepare", "--config", "V1", "--retry-shard", "1",
                                      "--request", os.path.join(HERE, "RUN-REQUEST.json"),
                                      "--std", self.std, "--out", out]), 2)

    def test_retry_request_checks(self):
        configs = census.load_configs()
        good = census.load_json(os.path.join(HERE, "RUN-REQUEST.json"))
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
        self.assertEqual(meta["coverage"], {c: 247 for c in ("U", "V0", "V1", "V2", "U2")})
        census_rows = [r for r in rows if r["partition"] != "0"]
        for config in ("U", "U2", "V0", "V1", "V2"):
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
        self.assertIn("| U | pin | 247 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |", md)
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
        # 244 VERIFIED + lists[0] made VERIFIED in the base + lists[1], lists[2] replaced.
        self.assertIn("| U | pin | 247 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |", md)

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
        self.assertIn("| U | pin | 245 | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 2 |", md)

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
        self.assertIn("| U | pin | 246 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |", md)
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
                                                       "discover"})
        self.assertIn("--github-output", jobs["gate"]["steps"][-1]["run"])
        self.assertEqual(jobs["discover"]["if"], "needs.gate.outputs.discover == 'true'")
        self.assertEqual(jobs["census"]["if"], "needs.gate.outputs.census_count != '0'")
        self.assertEqual(jobs["census"]["strategy"]["matrix"],
                         "${{ fromJSON(needs.gate.outputs.census_matrix) }}")
        self.assertEqual(jobs["controls"]["if"], "needs.gate.outputs.controls_count != '0'")
        self.assertEqual(jobs["controls"]["strategy"]["matrix"]["kani"],
                         "${{ fromJSON(needs.gate.outputs.controls) }}")
        census_steps = {st["name"]: st for st in jobs["census"]["steps"]}
        self.assertIn('--shard "${{ matrix.shard }}"',
                      census_steps["Prepare the invocation"]["run"])
        self.assertEqual(census_steps["Upload results"]["with"]["name"],
                         "ub-census-${{ matrix.id }}")
        agg = jobs["aggregate"]
        self.assertEqual(agg["permissions"], {"contents": "read", "actions": "read"})
        steps = {st["name"]: st for st in agg["steps"]}
        self.assertIn("gh run download", steps["Download results of the reused runs"]["run"])
        run = steps["Aggregate this run and the reused runs"]["run"]
        for flag in ("--request ctl/ch8-ub-census/RUN-REQUEST.json", "--reuse-root",
                     '--run-id "$GITHUB_RUN_ID"'):
            self.assertIn(flag, run)
        self.assertEqual(steps["Upload summary"]["if"], "always()")

    def test_prepare_step_runs_both_modes(self):
        """The prepare step's if/else, with the matrix entries the gate writes, prepares the
        invocation the matrix id names, in census and in retry mode."""
        import yaml
        with open(os.path.join(os.path.dirname(HERE), ".github", "workflows",
                               "ch8-ub-census.yml")) as handle:
            wf = yaml.safe_load(handle)
        step = {st["name"]: st for st in wf["jobs"]["census"]["steps"]}["Prepare the invocation"]
        script = step["run"]
        block = script[script.index("if [[ "):script.index("\nfi\n") + 4]
        configs, rows = census.load_configs(), census.load_harnesses()
        request = census.load_json(os.path.join(HERE, "RUN-REQUEST.json"))
        retry_matrix = json.loads(census.gate_outputs(request, configs, rows)
                                  ["census_matrix"])["include"]
        old = dict(request, run={"census_configs": ["U"], "controls": [], "discover": False})
        census_matrix = json.loads(census.gate_outputs(old, configs, rows)
                                   ["census_matrix"])["include"]
        base = tempfile.mkdtemp()
        try:
            fake_std(os.path.join(base, "head"))
            os.symlink(os.path.dirname(HERE), os.path.join(base, "ctl"))
            for entry in (retry_matrix[6], census_matrix[0]):
                text = block
                for key, value in entry.items():
                    text = text.replace("${{ matrix.%s }}" % key, str(value))
                self.assertNotIn("${{", text)
                out = os.path.join(base, entry["id"])
                subprocess.run(["bash", "-euo", "pipefail", "-c", text], cwd=base, check=True,
                               env=dict(os.environ, out=out), capture_output=True)
                req = census.load_json(os.path.join(out, "request.json"))
                self.assertEqual(req["invocation"], entry["id"])
                self.assertEqual(req["jobs"], 1 if entry["mode"] == "retry" else 2)
            self.assertEqual(retry_matrix[6]["id"], "U2-r3")
        finally:
            shutil.rmtree(base)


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


if __name__ == "__main__":
    unittest.main()

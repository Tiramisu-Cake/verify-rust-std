#!/usr/bin/python3 -I
"""Synthetic tests for the UB census tooling. No cargo, rustc, Kani or CBMC is run."""

import csv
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

    def prepare(self, config, partition):
        out = os.path.join(self.tmp, f"{config}-p{partition}")
        rc = census.main(["prepare", "--config", config, "--partition", str(partition),
                          "--std", self.std, "--out", out])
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

    def test_partitions_cover_all_once_for_every_config(self):
        total = len(census.load_harnesses())
        for config in self.configs["configs"]:
            seen = []
            for part in range(1, self.configs["census"]["partitions"] + 1):
                _, req = self.prepare(config, part)
                seen += [h["harness"] for h in req["harnesses"]]
            self.assertEqual(len(seen), total)
            self.assertEqual(len(set(seen)), total)
        sizes = [len(self.prepare("U", p)[1]["harnesses"]) for p in range(1, 5)]
        self.assertEqual(sizes, [62, 62, 62, 61])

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
        def entries(req, line_shift=0, unsupported=False):
            line = str(req["read_lines"]["validity"] + line_shift)
            out = []
            for h in req["harnesses"]:
                if h["mutant"]:
                    failed = [prop("char.safety_check.1", "safety_check", "invalid value",
                                   file="/w/head/library/" + req["control_file"]
                                   .split("library/", 1)[1], line=line)]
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
        verdict, _ = self.run_inv("v1-V1", lambda r: entries(r, line_shift=1))
        self.assertEqual(verdict["valid_mut"]["verdict"], "MISMATCH")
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
        self.assertEqual((v1[h3]["outcome"], v1[h3]["result_source"], v1[h3]["partition"]),
                         ("NOT_RUN", "MISSING_ARTIFACT", "2"))
        self.assertEqual(len(rows) - len(census_rows), 1)
        # Columns: VERIFIED FAILED UNSUPPORTED FAILED_NO_CHECK TIMEOUT OOM_CAP OOM_OTHER CRASH
        # NOT_RUN Excluded. V1: 1 timeout, 1 cap OOM, 245 not run. U: h1 excluded by identity.
        self.assertIn("| V1 | v1 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 245 | 0 | 610.0 |", md)
        self.assertIn("| U | pin | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 246 | 1 | 0.0 |", md)
        self.assertIn("| V2 | v2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 247 | 0 | 0.0 |", md)
        self.assertIn("| A (baseline) | 0.0 | 50.0 | 0.0 | 0.0 |", md)
        self.assertIn("| V1 | 0.0 | 600.0 | 0.0 | 0.0 |", md)
        self.assertIn(f"V1 `{h1}` TIMEOUT 600 s", md)
        self.assertEqual((v1[h1]["std_partition"], v1[h1]["a_verification_time_s"],
                          v1[h1]["identity_ok"]), ("2", "50", "true"))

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
            req = {"schema": "ch8-ub-census-run-request-v1", "branch": "ci/x", "go": True,
                   "attempt": 1, "inputs_sha256": digests}
            census.write_json(os.path.join(tmp, "RUN-REQUEST.json"), req)
            old = census.HERE
            census.HERE = tmp
            try:
                self.assertEqual(census.main(["gate", "--ref", "refs/heads/ci/x"]), 0)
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

    def test_committed_request_matches_inputs(self):
        req = census.load_json(os.path.join(HERE, "RUN-REQUEST.json"))
        for name, digest in req["inputs_sha256"].items():
            data = open(os.path.join(HERE, name), "rb").read()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, name)
        self.assertEqual(req["branch"], "ci/ch8-ub-census-20261202")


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
        return [json.loads(line) for line in open(self.log)]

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
        child = int(open(self.pidfile).read())
        proc.kill()
        proc.wait()
        for _ in range(100):
            if not os.path.exists(f"/proc/{child}") or \
                    open(f"/proc/{child}/stat").read().split()[2] == "Z":
                break
            time.sleep(0.05)
        alive = os.path.exists(f"/proc/{child}") and \
            open(f"/proc/{child}/stat").read().split()[2] != "Z"
        self.assertFalse(alive, "real cbmc outlived the killed shim")
        self.assertTrue(any(r["event"] == "beat" for r in self.records()))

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
            # During the run, <std>/result_output_dir was a symlink to the invocation dir.
            self.assertEqual(open(os.path.join(tmp, "link")).read().strip(),
                             os.path.join(os.path.realpath(out), "result_output_dir"))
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

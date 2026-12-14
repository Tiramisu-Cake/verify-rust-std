#!/usr/bin/python3 -I
"""Synthetic tests for baseline_a.py. Run: python3 -I test_baseline_a.py"""

import csv
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import baseline_a  # noqa: E402

P = "slice::sort::shared::smallsort::verify::"
TS = "2026-12-02T13:55:16.5934321Z "


def log(lines):
    return "".join(TS + line + "\n" for line in lines)


def block(thread, name, verdict, vt):
    t = f"Thread {thread}: "
    return [t + f"Checking harness {name}...", t, t + "VERIFICATION RESULT:",
            t + " ** 0 of 93 failed (4 unreachable)", t, t + f"VERIFICATION:- {verdict}",
            t + f"Verification Time: {vt}s", ""]


class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.tsv = os.path.join(self.tmp, "harnesses.tsv")
        names = [P + n for n in ("a", "b", "c", "d", "e")]
        with open(self.tsv, "w") as handle:
            handle.write("harness\tkind\n" + "".join(
                f"{n}\t{'contract-harnesses' if n.endswith('e') else 'standard-harnesses'}\n"
                for n in names))
        self.names = names

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, name, lines):
        path = os.path.join(self.tmp, name)
        with open(path, "w") as handle:
            handle.write(log(lines))
        return path

    def build(self, *logs):
        out = os.path.join(self.tmp, "a.tsv")
        args = ["build", "--harnesses", self.tsv, "--out", out,
                "--meta", os.path.join(self.tmp, "meta.json")]
        for spec in logs:
            args += ["--log", spec]
        rc = baseline_a.main(args)
        rows = list(csv.DictReader(open(out), delimiter="\t")) if rc == 0 else []
        return rc, {r["harness"]: r for r in rows}

    def test_interleaved_threads_and_outcomes(self):
        a0 = block(0, P + "a", "SUCCESSFUL", "68.31272")
        b1 = block(1, P + "b", "SUCCESSFUL (encountered one or more panics as expected)",
                   "1.5")
        # Thread 1 starts and finishes inside thread 0's block; an unrelated harness too.
        lines = a0[:3] + b1 + a0[3:] + block(0, "num::other::h", "SUCCESSFUL", "0.1")
        lines += block(1, P + "c", "FAILED", "9.0")
        lines += ["Thread 0: Checking harness " + P + "d..."]  # never finishes
        lines += ["Manual Harness Summary:",
                  "Complete - 4 successfully verified harnesses, 1 failures, 5 total."]
        rc, rows = self.build("2=" + self.write("p2.log", lines))
        self.assertEqual(rc, 0)
        self.assertEqual({n.split("::")[-1]: (r["outcome"], r["verification_time_s"],
                                               r["std_partition"]) for n, r in rows.items()},
                         {"a": ("VERIFIED", "68.31272", "2"), "b": ("VERIFIED", "1.5", "2"),
                          "c": ("FAILED", "9.0", "2"), "d": ("INCOMPLETE", "", "2"),
                          "e": ("MISSING", "", "")})
        self.assertNotIn("num::other::h", rows)
        import json
        meta = json.load(open(os.path.join(self.tmp, "meta.json")))
        self.assertEqual(meta["logs"][0]["job_summary"], [4, 1, 5])
        self.assertEqual(meta["counts"], {"VERIFIED": 2, "FAILED": 1, "INCOMPLETE": 1,
                                          "MISSING": 1})

    def test_partitions_and_duplicates(self):
        p2 = self.write("p2.log", block(0, P + "a", "SUCCESSFUL", "1.0"))
        p4 = self.write("p4.log", block(1, P + "e", "SUCCESSFUL", "2.0"))
        rc, rows = self.build("2=" + p2, "4=" + p4)
        self.assertEqual(rc, 0)
        self.assertEqual((rows[P + "a"]["std_partition"], rows[P + "e"]["std_partition"],
                          rows[P + "e"]["kind"]), ("2", "4", "contract-harnesses"))
        dup = self.write("dup.log", block(0, P + "a", "SUCCESSFUL", "1.0"))
        self.assertEqual(self.build("2=" + p2, "3=" + dup)[0], 2)
        twice = self.write("twice.log", block(0, P + "a", "SUCCESSFUL", "1.0") * 2)
        self.assertEqual(self.build("2=" + twice)[0], 2)

    def test_report(self):
        base = os.path.join(self.tmp, "a.tsv")
        with open(base, "w", newline="") as handle:
            w = csv.DictWriter(handle, fieldnames=baseline_a.A_FIELDS, delimiter="\t")
            w.writeheader()
            for n, vt in zip(self.names, ("10", "20", "30", "40", "")):
                w.writerow({"harness": n, "kind": "standard-harnesses",
                            "outcome": "VERIFIED" if vt else "MISSING",
                            "verification_time_s": vt, "std_partition": "2"})
        summary = os.path.join(self.tmp, "sum")
        os.makedirs(summary)
        open(os.path.join(summary, "SUMMARY.md"), "w").write("# SmallSort UB census\n")
        fields = ["config", "partition", "harness", "outcome", "oom_source",
                  "verification_time_s", "identity_ok"]
        rows = [("V1", "a", "VERIFIED", "", "20", "true"),
                ("V1", "b", "VERIFIED", "", "200", "true"),
                ("V1", "c", "TIMEOUT", "", "600", "true"),
                ("V1", "e", "VERIFIED", "", "130", "true"),
                ("V1", "d", "VERIFIED", "", "400", "false"),
                ("U2", "a", "OOM", "CENSUS_RSS_CAP", "50", "true"),
                ("U2", "b", "VERIFIED", "", "60", "true")]
        with open(os.path.join(summary, "ub-census.csv"), "w", newline="") as handle:
            w = csv.DictWriter(handle, fieldnames=fields)
            w.writeheader()
            for c, h, o, src, vt, ok in rows:
                w.writerow(dict(zip(fields, (c, "1", P + h, o, src, vt, ok))))
            w.writerow(dict(zip(fields, ("U2", "0", "ctl", "VERIFIED", "", "1", "true"))))
        self.assertEqual(baseline_a.main(["report", "--summary-dir", summary, "--baseline",
                                          base, "--configs", "V1,U2", "--focus", "V1"]), 0)
        md = open(os.path.join(summary, "SUMMARY.md")).read()
        # V1: a (20/10) and b (200/20) count; c not VERIFIED, e missing in A, d excluded.
        self.assertIn("| V1 | 2 | 220.0 | 30.0 | 7.33 | 6.00 | 10.00 | 1 |", md)
        self.assertIn("| U2 | 1 | 60.0 | 20.0 | 3.00 | 3.00 | 3.00 | 1 |", md)
        self.assertIn("| `c` | TIMEOUT | 600.0 | VERIFIED | 30.0 | 20.00 |", md)
        self.assertIn("| `b` | VERIFIED | 200.0 | VERIFIED | 20.0 | 10.00 |", md)
        self.assertIn("| `e` | VERIFIED | 130.0 | MISSING |  |  |", md)
        self.assertNotIn("`d`", md)
        self.assertNotIn("`a` |", md.split("### V1 above")[1])
        tsv = list(csv.DictReader(open(os.path.join(summary, "time-vs-a.tsv")),
                                  delimiter="\t"))
        self.assertEqual([(r["config"], r["ratio"]) for r in tsv],
                         [("V1", "2.000"), ("V1", "10.000"), ("U2", "3.000")])


if __name__ == "__main__":
    unittest.main()

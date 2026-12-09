import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
MEASURE = HERE / "measure-telemetry.py"
WRAP = HERE / "cbmc_wrap.py"
HARNESS = "slice::sort::shared::smallsort::verify::fixed_inputs::advancement_merge_up_u8_n2"

# The literal messages come from scripts/run-kani.sh and Kani's standalone
# version printer and check_harness. census.py stamp prefixes each line with
# an epoch in seconds to three decimals. The timestamps below are synthetic.
VERIFY_STD_LOG = (
    "1796832100.125 Running Kani verify-std command...\n"
    "1796832100.142 Kani Rust Verifier 0.68.0 (standalone)\n"
    f"1796832145.500 Checking harness {HARNESS}...\n"
    "1796832147.812 Checking harness slice::sort::shared::smallsort::verify::"
    "network::network_correctness_u8_n10...\n"
)


def dump(path, value):
    pathlib.Path(path).write_text(json.dumps(value) + "\n", encoding="utf-8")


class TelemetryTests(unittest.TestCase):
    def make_invocation(self, root, outcome="success", include_export=True):
        out = pathlib.Path(root) / "inv"
        meta = pathlib.Path(root) / "metadata"
        (out / "result_output_dir").mkdir(parents=True)
        meta.mkdir()
        dump(out / "request.json", {
            "invocation": "u3-s1", "jobs": 1, "rss_cap_kib": 13631488,
            "memguard_min_available_kib": 1048576,
            "harnesses": [{"harness": HARNESS, "kind": "standard-harnesses"}],
        })
        dump(meta / "crate.kani-metadata.json", {"proof_harnesses": [
            {"goto_file": "crate__h.out", "pretty_name": HARNESS}]})
        (out / "run-kani.stamped.log").write_text(VERIFY_STD_LOG, encoding="utf-8")
        (out / "run-kani.exit").write_text("0\n", encoding="utf-8")
        if include_export:
            kind = ("COMPLETED" if outcome in ("success", "failed") else
                    "TIMEOUT" if outcome == "timeout" else "OUT_OF_MEMORY")
            entry = {"name": HARNESS, "outcome": {"kind": kind,
                     "verdict": "FAILURE" if outcome == "failed" else "SUCCESS"},
                     "failed_properties": ([{"id": "h.assertion.1", "class": "assertion",
                                             "description": "expected", "file": "lib.rs", "line": 4}]
                                           if outcome == "failed" else []),
                     "resources": {"verification_time_s": 1.25}}
            dump(out / "export.json", {"run_state": "PARTIAL", "harnesses": [entry]})
        return out, meta

    def measure(self, out, meta, step="success"):
        subprocess.run([sys.executable, "-B", str(MEASURE), str(out), str(meta), step], check=True,
                       stdout=subprocess.PIPE, text=True)
        return json.loads((out / "measurement.json").read_text(encoding="utf-8"))

    def test_compile_window_ends_at_first_terse_harness_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, meta = self.make_invocation(tmp)
            result = self.measure(out, meta)
            self.assertEqual(result["shared_std_compile_s"], 45.375)
            self.assertEqual(result["phase_marks"]["first_harness_check"], 1796832145.500)
            row = result["rows"][HARNESS]
            self.assertEqual((row["compile_s"], row["compile_scope"], row["compile_source"],
                              row["compile_missing_reason"]),
                             (45.375, "shared_std_repeat", "STAMPED_LOG", None))

    def test_compile_window_reason_when_markers_are_missing_or_out_of_order(self):
        start, version, first, _ = VERIFY_STD_LOG.splitlines(keepends=True)
        for log, reason in [
            (start + version, "FIRST_HARNESS_CHECK_MISSING"),
            (version + first, "VERIFY_STD_START_MISSING"),
            (start + first.replace("1796832145.500", "1796832099.500"),
             "PHASE_TIMESTAMPS_OUT_OF_ORDER"),
        ]:
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as tmp:
                out, meta = self.make_invocation(tmp)
                (out / "run-kani.stamped.log").write_text(log, encoding="utf-8")
                result = self.measure(out, meta)
                row = result["rows"][HARNESS]
                self.assertIsNone(row["compile_s"])
                self.assertIsNone(row["compile_source"])
                self.assertEqual(row["compile_missing_reason"], reason)
                self.assertEqual(row["outcome"], "VERIFIED")

    def test_success_and_cap_timeout_memguard_classification(self):
        cases = [("success", "VERIFIED", None), ("failed", "FAILED", None),
                 ("timeout", "TIMEOUT", "HARNESS_TIMEOUT"),
                 ("oom", "OOM", None)]
        for label, expected, cutoff in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as tmp:
                out, meta = self.make_invocation(tmp, label)
                if label == "oom":
                    (out / "cbmc-rss.jsonl").write_text(json.dumps({"event": "end", "goto": "crate__h.out",
                        "capped": True, "maxrss_kib": 13631489, "wall_s": 3}) + "\n", encoding="utf-8")
                result = self.measure(out, meta)
                row = result["rows"][HARNESS]
                self.assertEqual(row["outcome"], expected)

                if cutoff:
                    self.assertEqual(row["cutoff"]["kind"], cutoff)
                if label == "oom":
                    self.assertEqual(row["cutoff"]["kind"], "GROUP_RSS_CAP")
                    self.assertEqual(row["peak_rss_kib"], 13631489)
                    self.assertEqual(result["resource_limits"]["group_cap_gib"], 13)

    def test_guard_and_unattributed_step_cutoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, meta = self.make_invocation(tmp, "success")
            (out / "memguard.jsonl").write_text(json.dumps({"event": "memguard_kill",
                "goto": "crate__h.out"}) + "\n", encoding="utf-8")
            result = self.measure(out, meta)
            self.assertEqual(result["rows"][HARNESS]["cutoff"]["kind"], "MEMGUARD_RESERVE")
        with tempfile.TemporaryDirectory() as tmp:
            out, meta = self.make_invocation(tmp, include_export=False)
            result = self.measure(out, meta, "cancelled")
            self.assertEqual(result["rows"][HARNESS]["cutoff"]["kind"], "STEP_CUTOFF_UNATTRIBUTED")

    def test_partial_without_missing_cause_and_cold_build_cutoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, meta = self.make_invocation(tmp, include_export=False)
            (out / "run-kani.exit").unlink()
            (out / "run-kani.stamped.log").write_text(
                "10.0 Building Kani from commit abc\n", encoding="utf-8")
            result = self.measure(out, meta, "failure")
            self.assertEqual(result["cold_kani_build_state"], "CUTOFF_OBSERVED")
            self.assertEqual(result["cold_kani_build_cutoff"]["kind"], "COLD_KANI_BUILD_CUTOFF")
            self.assertEqual(result["rows"][HARNESS]["cutoff"]["kind"], "COLD_KANI_BUILD_CUTOFF")
            dump(out / "export.json", {"run_state": "INCOMPLETE", "harnesses": None})
            (out / "run-kani.exit").write_text("42\n", encoding="utf-8")
            result = self.measure(out, meta, "success")
            self.assertEqual(result["rows"][HARNESS]["cutoff"]["kind"], "COLD_KANI_BUILD_ERROR")
            self.assertEqual(result["run_kani_exit"], "42")

    def test_wrapper_preserves_bytes_and_extracts_json_ui_phase_messages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            shim = root / "shim"
            real = root / "real"
            shim.mkdir()
            real.mkdir()
            fake = real / "cbmc"
            payload = (b'[\n'
                       + b' {"messageType":"STATUS-MESSAGE","messageText":"progress"},\n' * 2500
                       + b' {"messageType":"STATISTICS","messageText":"Runtime Symex: 1.25s"},\n'
                         b' {"messageType":"STATISTICS","messageText":"Runtime Solver: 2e-1s"}\n]\n')
            fake.write_text("#!/usr/bin/env python3\nimport sys\nsys.stdout.buffer.write(" + repr(payload) + ")\n", encoding="utf-8")
            fake.chmod(0o755)
            wrapper = shim / "cbmc"
            wrapper.write_text(WRAP.read_text(encoding="utf-8"), encoding="utf-8")
            wrapper.chmod(0o755)
            rss, phase = root / "rss.jsonl", root / "phase.jsonl"
            env = dict(os.environ, PATH=f"{shim}:{real}:/usr/bin:/bin", CENSUS_RSS_LOG=str(rss),
                       CENSUS_PHASE_LOG=str(phase), CENSUS_SAMPLE_S="0.01")
            got = subprocess.run([str(wrapper), "--json-ui", "crate__h.out"], env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
                                 timeout=5).stdout
            self.assertEqual(got, payload)
            phases = [json.loads(x) for x in phase.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(phases[0]["symex_s"], 1.25)
            self.assertEqual(phases[1]["solver_s"], 0.2)

            # ENOSPC from /dev/full exercises an OSError other than EPIPE. The
            # child still writes beyond pipe capacity, including both late stats.
            phase.unlink()
            with open("/dev/full", "wb") as full:
                subprocess.run([str(wrapper), "--json-ui", "crate__h.out"], env=env,
                               stdout=full, stderr=subprocess.PIPE, check=True, timeout=5)
            drained = [json.loads(x) for x in phase.read_text(encoding="utf-8").splitlines()]
            self.assertEqual([row.get("symex_s") for row in drained], [1.25, None])
            self.assertEqual(drained[1]["solver_s"], 0.2)


if __name__ == "__main__":
    unittest.main()

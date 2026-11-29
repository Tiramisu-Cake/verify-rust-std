"""For every request mutation the changed tests make, load the old fixture (deepcopy + run.dump of the full request)
and the new one (light or targeted copy + compact text) and print the exact spec.load() outcome of both."""
import json, sys, shutil, tempfile
from copy import deepcopy
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import request as spec, run

F = spec.load()
tmp = Path(tempfile.mkdtemp())
def compact(d, data):
    (d / "CI-REQUEST.json").write_text(json.dumps(data, allow_nan=False, ensure_ascii=False), encoding="utf-8")
def outcome(writer, data, verify=False, bundle=None):
    d = Path(tempfile.mkdtemp(dir=tmp))
    if bundle is not None:
        (d / "std-overlay.bundle").write_bytes(bundle)
    writer(d, data)
    try:
        spec.load(d, verify_bundle=verify)
        return "LOADED"
    except ValueError as e:
        return f"ValueError: {e}"
old = lambda d, data: run.dump(d / "CI-REQUEST.json", data)
real_bundle = (spec.HERE / "std-overlay.bundle").read_bytes()
light = F | {"roster": [], "source_bindings": {}}
rows = []
def row(name, old_data, new_data, verify=False, old_bundle=None, new_bundle=None):
    a = outcome(old, old_data, verify, old_bundle); b = outcome(compact, new_data, verify, new_bundle)
    rows.append((name, a, b, a == b))
row("frozen/light-control(real bundle)", F, light, True, real_bundle, real_bundle)
for key, value in (("tool", ["1" * 40, "2" * 40]), ("base", ["3" * 40, "4" * 40]),
                   ("overlay", [spec.OVERLAY[0], "4" * 40]), ("u64_n13_overlay", list(spec.OVERLAY)),
                   ("close_overlay", list(spec.FIX1_OVERLAY)),
                   ("u64_n14_n17_overlay", list(spec.OVERLAY)), ("fix3_overlay", list(spec.CAL2_OVERLAY)),
                   ("cal2_overlay", list(spec.CAL1_OVERLAY)), ("geometries_overlay", list(spec.BINDING_OVERLAY)),
                   ("consumer_overlay", list(spec.GEOMETRIES_OVERLAY)),
                   ("merge_pair_fixed_overlay", list(spec.N20_N21_PROVIDERS_OVERLAY)),
                   ("composite_overlay", list(spec.CONSUMER_OVERLAY)),
                   ("n22_n25_providers_overlay", list(spec.N20_N21_CONSUMER_OVERLAY)),
                   ("halves_overlay", list(spec.N22_N25_CONSUMER_OVERLAY)),
                   ("merge_overlay", list(spec.HALVES_OVERLAY)),
                   ("latest_start_offsets_seconds", {spec.SLOT_IDS[0]: 2701}),
                   ("cbmc_version", "6.11.1"), ("overlay_bundle_sha256", "4" * 64),
                   ("limits", spec.LIMITS | {"singleton_kib": 5 * spec.GIB_KIB}), ("solver", "kissat")):
    row(f"frozen/key={key}", F | {key: value}, light | {key: value})
row("frozen/full-control", F, F)
for field, value in (("selector", spec.PREFIX + "extra"), ("check", "sort13_optimal"),
                     ("replace", ["bidirectional_merge"]), ("seconds", 196), ("object_bits", 11),
                     ("unwind", 37), ("geometry", "other"), ("cfg", spec.CFG[:3]), ("covers", []),
                     ("expected_outcome", "VERIFIED" if F["roster"][-1]["expected_outcome"] == "FAILED" else "FAILED"),
                     ("expected_failure", {"label": "wrong", "file": "wrong.rs", "line": 1}),
                     ("required_assertions", [])):
    a = deepcopy(F); a["roster"][-1][field] = value
    b = F | {"roster": deepcopy(F["roster"])}; b["roster"][-1][field] = value
    row(f"frozen/roster[-1].{field}", a, b)
for i in range(len(F["roster"])):
    a = deepcopy(F); a["roster"][i]["check"] = "wrong_check"
    b = F | {"roster": deepcopy(F["roster"])}; b["roster"][i]["check"] = "wrong_check"
    row(f"frozen/roster[{i}].check", a, b)
for rs in ([], F["roster"] * 2):
    row(f"frozen/roster(len={len(rs)})", F | {"roster": rs}, F | {"roster": rs})
a = deepcopy(F); a["source_bindings"]["pilot_close_roster"][0]["id"] += "_changed"
close = deepcopy(F["source_bindings"]["pilot_close_roster"]); close[0]["id"] += "_changed"
row("frozen/pilot_close_roster[0].id", a, F | {"source_bindings": F["source_bindings"] | {"pilot_close_roster": close}})
row("frozen/bundle bytes (old full, new light)", F, light, True, b"other bundle", b"other bundle")
for key, idx, changes in (("n17_n30_first_roster", 2, {"selector": spec.N19_N22_SELECTORS["GEN-N21-WIDE-WITNESS-CORRUPT"],
                                                        "stdout_delivery": "STDOUT_RELAY", "cfg": spec.CFG,
                                                        "expected_failure": 3980}),
                          ("n19_n22_roster", 2, {"selector": spec.N23_N26_SELECTORS["GEN-N25-WIDE-WITNESS-CORRUPT"],
                                                  "stdout_delivery": "STDOUT_RELAY", "cfg": spec.CFG, "expected_failure": 4709}),
                          ("n23_n26_roster", 2, {"selector": spec.N27_N28_SELECTORS["GEN-N27-WIDE-WITNESS-CORRUPT"],
                                                  "stdout_delivery": "STDOUT_RELAY", "cfg": spec.CFG, "expected_failure": 5474}),
                          ("n31_closure_roster", 3, {"check": "actual_merge_up_u64_n31", "stdout_delivery": "STDOUT_RELAY",
                                                      "cfg": spec.CFG})):
    for change, value in changes.items():
        a = deepcopy(F); r = a["source_bindings"][key][idx]
        r[change] = r["expected_failure"] | {"line": value} if change == "expected_failure" else value
        h = deepcopy(F["source_bindings"][key]); r = h[idx]
        r[change] = r["expected_failure"] | {"line": value} if change == "expected_failure" else value
        row(f"historical/{key}[{idx}].{change}", a, F | {"source_bindings": F["source_bindings"] | {key: h}})
    if key == "n31_closure_roster":
        continue
    for hist in ((F["source_bindings"][key], F["source_bindings"][key][:4]) if key == "n23_n26_roster"
                 else (F["source_bindings"][key],)):
        a = deepcopy(F); a["roster"] = a["source_bindings"]["n27_n28_roster"] = deepcopy(hist)
        row(f"historical/{key}[:{len(hist)}] as active roster", a,
            F | {"roster": hist, "source_bindings": F["source_bindings"] | {"n27_n28_roster": hist}})
for index, delivery in ((0, "STDOUT_RELAY"), (1, "STDOUT_RELAY"), (2, "STDOUT_RELAY"),
                        (3, "STDOUT_RELAY"), (3, "COMPLETE"), (0, None)):
    a = deepcopy(F); a["roster"][index]["stdout_delivery"] = delivery; a["source_bindings"]["n27_n28_roster"] = a["roster"]
    r = deepcopy(F["roster"]); r[index]["stdout_delivery"] = delivery
    b = F | {"roster": r, "source_bindings": F["source_bindings"] | {"n27_n28_roster": r}}
    row(f"relay/roster[{index}].stdout_delivery={delivery}", a, b)
    from unittest.mock import patch
    with patch.object(spec, "ROSTER_DIGEST", spec.roster_digest(b["roster"])), \
         patch.object(spec, "SOURCE_BINDINGS_DIGEST", spec.roster_digest(b["source_bindings"])):
        row(f"relay/roster[{index}].stdout_delivery={delivery} +recomputed digests", a, b)
for r in rows:
    print(" | ".join(map(str, r)))
print("ALL_EQUAL", all(r[3] for r in rows), len(rows))
shutil.rmtree(tmp)

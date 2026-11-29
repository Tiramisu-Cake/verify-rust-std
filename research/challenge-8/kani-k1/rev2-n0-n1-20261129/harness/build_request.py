"""Build the frozen N0-N1 roster, source bindings and CI-REQUEST.json from the pinned Std sources.

Usage: python3 -I build_request.py CONTROL_CH8_CAL1 STD_WORKTREE
Reads the Control request module for constants and gates, writes CI-REQUEST.json and the two digests into
request.py. Run twice: the second run must report no change."""
import hashlib
import json
import re
import sys
from pathlib import Path

control, std = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(control))
import request as spec  # noqa: E402
import run  # noqa: E402

overlay = spec.OVERLAY[0]
pilot_file = spec.PILOT_MODULE_FILE
source = spec.git_blob(std, overlay, f"library/{pilot_file}").decode("utf-8")
lines = source.splitlines()
declaration_line = source.count("\n", 0, source.index(spec.N0_N1_DECLARATION)) + 1
calls = spec.labelled_calls(source)
module_text = spec.check_n0_n1_source(source)
early, dispatch, comparators = spec.n0_n1_native_sites(std, overlay)

GEOMETRY_TEXT = {
    ("u64", 0, "actual"): "Arbitrary V2, actual stable u64 Freeze entry with an external uninit D48 on the empty S=v[1..1]; "
                          "len<2 returns at smallsort.rs:281-284 before the scratch guard, seed, fill, merge and any "
                          "comparison; both outside words unchanged",
    ("u64", 0, "corrupt"): "Literal V2 with distinct canaries, actual stable u64 entry on the empty S=v[1..1]; both "
                           "canaries checked after the return, then the harness flips v[0]^=1 with v[1] unchanged; "
                           "sole failure the outside-memory frame",
    ("wide", 0, "actual"): "Arbitrary V2, actual unstable Wide entry, Copy general branch and private D48 on the empty "
                           "S=v[1..1]; len<2 returns at smallsort.rs:281-284 before the scratch guard, seed, fill, merge "
                           "and any comparison; both outside records unchanged",
    ("wide", 0, "corrupt"): "Literal V2 with distinct canary records, actual unstable Wide entry on the empty S=v[1..1]; "
                            "both canaries checked after the return, then the harness flips v[0].payload^=1 with key, "
                            "tag and v[1] unchanged; sole failure the outside-memory frame",
    ("u64", 1, "actual"): "Arbitrary V3, actual stable u64 Freeze entry with an external uninit D48 on S=v[1..2]; len<2 "
                          "returns at smallsort.rs:281-284 before any write or comparison; the only active word and both "
                          "canaries unchanged",
    ("u64", 1, "corrupt"): "Literal V3 with active word 0x8000000000000100 and distinct canaries, actual stable u64 "
                           "entry on S=v[1..2]; frame and active word checked after the return, then the harness flips "
                           "v[1]^=1 with v[0], v[2] unchanged; sole failure the multiplicity of the active word",
    ("wide", 1, "actual"): "Arbitrary V3, actual unstable Wide entry, Copy general branch and private D48 on S=v[1..2]; "
                           "len<2 returns at smallsort.rs:281-284 before any write or comparison; the only active full "
                           "record and both canaries unchanged",
    ("wide", 1, "corrupt"): "Literal V3 with active record {7,0,0x8000000000000100} and distinct canaries, actual "
                            "unstable Wide entry on S=v[1..2]; frame and active record checked after the return, then "
                            "the harness flips v[1].payload^=1 with key, tag and both canaries unchanged; sole failure "
                            "the multiplicity of the full record",
}

rows = []
for slot, (n, kind, role, harness, stem, failure) in spec.N0_N1_GEOMETRY.items():
    selector = spec.N0_N1_SELECTORS[slot]
    head = f"    fn {harness}() {{"
    start = lines.index(head) + 1
    end = next(i for i in range(start, len(lines)) if lines[i] == "    }") + 1
    labels = [(label, coordinate) for label, coords in calls.items() for coordinate in coords
              if start < coordinate[0] <= end]
    labels.sort(key=lambda item: item[1])
    cover = [label for label, _ in labels if label.startswith("AFTER_")]
    assert len(cover) == 1 and all(len(calls[label]) == 1 for label, _ in labels), slot
    coordinates = {label: {"file": pilot_file, "line": line, "column": column, "function": selector,
                           "class": "cover" if label in cover else "assertion"}
                   for label, (line, column) in labels}
    assertions = [label for label, _ in labels if label not in cover and label != failure]
    row = {
        "id": slot, "selector": selector, "expected_outcome": "FAILED" if failure else "VERIFIED",
        "expected_failure": (dict(coordinates[failure]) if failure else None),
        "seconds": spec.slot_seconds(), "cfg": spec.CFG, "unwind": 36, "check": None, "replace": [],
        "required_assertions": assertions, "covers": cover, "object_bits": 12,
        "geometry": GEOMETRY_TEXT[(kind, n, role)],
        "native_evidence": spec.n0_n1_native_evidence(kind, early, dispatch, comparators, coordinates),
        "check_evidence": None, "stdout_delivery": spec.STOCK_PIPE,
    }
    if failure:
        row["expected_failure"] = {key: coordinates[failure][key]
                                   for key in ("file", "line", "column", "function", "class")}
        row["expected_failure"] = {"label": failure, **row["expected_failure"]}
    rows.append(row)

request_path = control / "CI-REQUEST.json"
request = json.loads(request_path.read_text(encoding="utf-8"))
bindings = request["source_bindings"]
prior = spec.N27_N28_OVERLAY[0]
for file in (pilot_file, "core/Cargo.toml"):
    bindings["historical_blobs"].setdefault(prior, {})[file] = spec.git(std, "rev-parse", f"{prior}:library/{file}")
    bindings["blobs"][file] = spec.git(std, "rev-parse", f"{overlay}:library/{file}")

# Anchors: every module line that is neither blank, a closing bracket nor part of a Kani call (those are pinned by
# the roster coordinates), the new check-cfg line, and the early-return route lines not yet anchored.
anchors = []
in_call = False
for number in range(declaration_line, len(lines) + 1):
    text = lines[number - 1]
    stripped = text.strip()
    if re.match(r"(?:crate::)?kani::(?:cover|assert)\(", stripped):
        in_call = not stripped.endswith(");")
        continue
    if in_call:
        in_call = not stripped.endswith(");")
        continue
    if not stripped or stripped in ("}", "];", ");", "]"):
        continue
    anchors.append({"file": pilot_file, "line": number, "column": len(text) - len(text.lstrip(" ")) + 1,
                    "token": stripped})
manifest = spec.git_blob(std, overlay, "library/core/Cargo.toml").decode("utf-8").splitlines()
cfg_line = manifest.index(f"    'cfg({spec.N0_N1_CFG})',") + 1
anchors.append({"file": "core/Cargo.toml", "line": cfg_line, "column": 5, "token": f"'cfg({spec.N0_N1_CFG})',"})
route = [*early, *dispatch["u64"], *dispatch["wide"]]
route += [{"file": pilot_file, "line": line, "column": len(token) - len(token.lstrip(" ")) + 1,
           "token": token.strip()} for line, token in spec.N0_N1_PARENT_ITEMS]
known = {(a["file"], a["line"], a["column"], a["token"]) for a in bindings["coordinates"]}
new = []
for anchor in anchors + route:
    key = (anchor["file"], anchor["line"], anchor["column"], anchor["token"])
    if key not in known:
        known.add(key)
        new.append(anchor)
bindings["coordinates"].extend(new)
bindings["n0_n1_roster"] = rows
request["roster"] = rows
request["schema"] = "smallsort-rev2-gen-stable-n0-n1-v1"
request["overlay"] = list(spec.OVERLAY)
request["n0_n1_overlay"] = list(spec.N0_N1_OVERLAY)
request["limits"] = spec.LIMITS
request["latest_start_offsets_seconds"] = spec.LATEST_START_OFFSETS
request["stdout_relay"] = spec.STDOUT_RELAY
bundle = hashlib.sha256((control / "std-overlay.bundle").read_bytes()).hexdigest()
request["overlay_bundle_sha256"] = bundle
run.dump(request_path, request)

module = (control / "request.py")
text = module.read_text(encoding="utf-8")
roster, bindings_digest = spec.roster_digest(rows), spec.roster_digest(bindings)
text = re.sub(r'(?m)^BUNDLE_SHA256 = "[^"]*"$', f'BUNDLE_SHA256 = "{bundle}"', text, count=1)
text = re.sub(r'(?m)^SOURCE_BINDINGS_DIGEST = "[^"]*"$', f'SOURCE_BINDINGS_DIGEST = "{bindings_digest}"', text, count=1)
text = re.sub(r'(?m)^ROSTER_DIGEST = "[^"]*"$', f'ROSTER_DIGEST = "{roster}"', text, count=1)
module.write_text(text, encoding="utf-8")
print(json.dumps({"rows": len(rows), "new_anchors": len(new), "anchors": len(bindings["coordinates"]),
                  "roster": roster, "bindings": bindings_digest, "bundle": bundle}, indent=1))

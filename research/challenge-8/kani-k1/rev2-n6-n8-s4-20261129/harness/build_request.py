"""Build the frozen N6-N8-S4 roster, source bindings and CI-REQUEST.json from the pinned Std sources.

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
declaration_line = source.count("\n", 0, source.index(spec.N6_N8_S4_DECLARATION)) + 1
calls = spec.labelled_calls(source)
spec.check_n6_n8_s4_source(source)
sites = spec.n6_n8_s4_native_sites(std, overlay)
presort, copies, sort4, dispatch, comparators = sites
call = spec.s4_full_call_site(source)

request_path = control / "CI-REQUEST.json"
request = json.loads(request_path.read_text(encoding="utf-8"))
bindings = request["source_bindings"]
# The comparator cover coordinate and the six grouped typed-copy properties come from the N27-N28 control of the
# same type: the same fn item and the same monomorphization of ptr::copy_nonoverlapping.
supports = {spec.N27_N28_GEOMETRY[row["id"]][1]: row for row in bindings["n27_n28_roster"]}
COMPARATOR_LABEL = {"u64": spec.U64_COMPARATOR_LABEL, "wide": spec.FIX1_WIDE_COMPARATOR_LABEL}


def geometry_text(n, kind):
    m, r = n // 2, n - n // 2
    s4 = spec.N6_N8_S4_BRANCH[n] == "s4"
    seed = ",".join(map(str, spec.N6_N8_S4_SEEDS[n]))
    presort = (f"S4 seeds :310/:311 on S[0..4] and S[{m}..{m + 4}] ({m}+{r}) starting {seed}, then ones" if s4 else
               f"single-record seeds S[0]->D[0], S[{m}]->D[{m}] ({m}+{r}) with key 0, then ones")
    fill = {6: "two fills per half", 7: "two left and three right fills", 8: "no fill",
            10: "one fill per half"}[n]
    center = f"one odd center copy into S[{m}]" if n % 2 else "no odd center"
    if kind == "u64":
        ones, mask, corrupted = spec.n6_n8_s4_u64_witness_masks(n)
        flip = spec.N6_N8_S4_U64_FLIP[n]
        return (f"Literal V{n + 2}, actual stable u64 Freeze entry with an external uninit D48 (len+16={n + 16}); "
                f"{presort}; {fill}, {m} merge pairs and {center}; {ones} ones, output mask {mask:#x}, flip "
                f"v[{flip}]=S[{flip - 1}] to {corrupted:#x}; two literal canaries")
    expected, corrupted = spec.n6_n8_s4_wide_orders(n)
    a, b = spec.N6_N8_S4_SWAP[n]
    return (f"Literal V{n + 2}, actual unstable Wide entry and private D48 with {presort}; {fill}, {m} merge pairs "
            f"and {center}; exact full records with tags {','.join(map(str, expected))} before and "
            f"{','.join(map(str, corrupted))} after swapping S[{a}],S[{b}] (tags {expected[a]} and {expected[b]}); "
            "two distinct literal canaries")


def root_labels(harness):
    head = f"    fn {harness}() {{"
    start = lines.index(head) + 1
    end = next(i for i in range(start, len(lines)) if lines[i] == "    }") + 1
    labels = [(label, coordinate) for label, coords in calls.items() for coordinate in coords
              if start < coordinate[0] <= end]
    labels.sort(key=lambda item: item[1])
    assert all(len(calls[label]) == 1 for label, _ in labels), harness
    return labels


rows = []
for slot in spec.N6_N8_S4_SLOT_IDS:
    selector = spec.N6_N8_S4_SELECTORS[slot]
    full = slot == spec.S4_FULL_SLOT_ID
    kind = "u64" if full else spec.N6_N8_S4_GEOMETRY[slot][1]
    labels = root_labels(spec.S4_FULL_HARNESS if full else spec.N6_N8_S4_GEOMETRY[slot][2])
    if full:
        cover = [label for label, _ in labels if label in spec.S4_FULL_COVERS]
    else:
        cover = [label for label, _ in labels if label.startswith("AFTER_") or label.endswith("_CROSS_HALF_TIE")]
    coordinates = {label: {"file": pilot_file, "line": line, "column": column, "function": selector,
                           "class": "cover" if label in cover else "assertion"}
                   for label, (line, column) in labels}
    support = supports[kind]
    comparator = COMPARATOR_LABEL[kind]
    coordinates[comparator] = dict(support["native_evidence"]["coordinates"][comparator])
    covers = [comparator, *cover]
    failure = None if full else spec.N6_N8_S4_FAILURES[slot]
    assertions = [label for label, _ in labels if label not in cover and label != failure]
    required = [dict(prop) for prop in support["native_evidence"]["required_properties"]]
    if full:
        native = spec.s4_full_native_evidence(sites, call, coordinates, required)
        geometry = ("Actual sort4_stable with u64_less on four arbitrary full-width words v[9..13] of V18 into "
                    "D[8..12) of a separate D48 with arbitrary initialized words outside the window; sorted output, "
                    "symmetric full-width probe multiplicity, frame of V and of D outside [8,12)")
    else:
        n = spec.N6_N8_S4_GEOMETRY[slot][0]
        native = spec.n6_n8_s4_native_evidence(n, kind, sites, coordinates, required)
        geometry = geometry_text(n, kind)
    row = {
        "id": slot, "selector": selector, "expected_outcome": "VERIFIED" if full else "FAILED",
        "expected_failure": None if full else {
            "label": failure, **{key: coordinates[failure][key] for key in ("file", "line", "column", "function",
                                                                             "class")}},
        "seconds": spec.slot_seconds(), "cfg": spec.CFG, "unwind": 36, "check": None, "replace": [],
        "required_assertions": assertions, "covers": covers, "object_bits": 12, "geometry": geometry,
        "native_evidence": native, "check_evidence": None, "stdout_delivery": spec.STOCK_PIPE,
    }
    rows.append(row)

prior = spec.N2_N5_OVERLAY[0]
for file in (pilot_file, "core/Cargo.toml"):
    bindings["historical_blobs"].setdefault(prior, {})[file] = spec.git(std, "rev-parse", f"{prior}:library/{file}")
    bindings["blobs"][file] = spec.git(std, "rev-parse", f"{overlay}:library/{file}")

# Anchors: every module line that is neither blank, a closing bracket nor part of a Kani call (those are pinned by
# the roster coordinates), the new check-cfg line, the parent import of sort4_stable, both presort branches, the
# sort4_stable definition and every copy and route site.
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
line, token = spec.S4_FULL_PARENT_IMPORT
anchors.append({"file": pilot_file, "line": line, "column": 5, "token": token.strip()})
manifest = spec.git_blob(std, overlay, "library/core/Cargo.toml").decode("utf-8").splitlines()
cfg_line = manifest.index(f"    'cfg({spec.N6_N8_S4_CFG})',") + 1
anchors.append({"file": "core/Cargo.toml", "line": cfg_line, "column": 5, "token": f"'cfg({spec.N6_N8_S4_CFG})',"})
smallsort = spec.git_blob(std, overlay, f"library/{spec.SMALLSORT_FILE}").decode("utf-8").splitlines()
branch = [spec.n0_n1_site(smallsort, line, token) for entries in spec.N6_N8_S4_BRANCH_LINES.values()
          for line, token in entries]
route = [*branch, spec.n0_n1_site(smallsort, *spec.S4_FULL_DEFINITION), *presort[8], *presort[6],
         *(site for n in spec.N6_N8_S4_LENGTHS for site in copies[n]), *dispatch["u64"], *dispatch["wide"]]
known = {(a["file"], a["line"], a["column"], a["token"]) for a in bindings["coordinates"]}
new = []
for anchor in anchors + route:
    key = (anchor["file"], anchor["line"], anchor["column"], anchor["token"])
    if key not in known:
        known.add(key)
        new.append(anchor)
bindings["coordinates"].extend(new)
bindings["n6_n8_s4_roster"] = rows
request["roster"] = rows
request["schema"] = "smallsort-rev2-gen-stable-n6-n8-s4-v1"
request["overlay"] = list(spec.OVERLAY)
request["n6_n8_s4_overlay"] = list(spec.N6_N8_S4_OVERLAY)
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

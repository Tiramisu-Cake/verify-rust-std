"""Build the frozen N2-N5 roster, source bindings and CI-REQUEST.json from the pinned Std sources.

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
declaration_line = source.count("\n", 0, source.index(spec.N2_N5_DECLARATION)) + 1
calls = spec.labelled_calls(source)
spec.check_n2_n5_source(source)
sites, dispatch, comparators = spec.n2_n5_native_sites(std, overlay)

request_path = control / "CI-REQUEST.json"
request = json.loads(request_path.read_text(encoding="utf-8"))
bindings = request["source_bindings"]
# The comparator cover coordinate and the six grouped typed-copy properties come from the N27-N28 control of the
# same type: the same fn item and the same monomorphization of ptr::copy_nonoverlapping.
supports = {spec.N27_N28_GEOMETRY[row["id"]][1]: row for row in bindings["n27_n28_roster"]}
COMPARATOR_LABEL = {"u64": spec.U64_COMPARATOR_LABEL, "wide": spec.FIX1_WIDE_COMPARATOR_LABEL}


def geometry_text(n, kind):
    m, r = n // 2, n - n // 2
    fill = {2: "no fill", 3: "no left fill and one right fill", 4: "one left and one right fill",
            5: "one left and two right fills"}[n]
    center = "one odd center copy into S[{}]".format(m) if n % 2 else "no odd center"
    if kind == "u64":
        ones, mask, corrupted = spec.n2_n5_u64_witness_masks(n)
        return (f"Literal V{n + 2}, actual stable u64 Freeze entry with an external uninit D48 (len+16={n + 16}); "
                f"single-record seeds S[0]->D[0], S[{m}]->D[{m}] ({m}+{r}) with key 0, then ones; {fill}, "
                f"{m} merge pair{'s' if m > 1 else ''} and {center}; {ones} ones, output mask {mask:#x}, flip "
                f"v[2]=S[1] to {corrupted:#x}; two literal canaries")
    expected, corrupted = spec.n2_n5_wide_orders(n)
    return (f"Literal V{n + 2}, actual unstable Wide entry and private D48 with single-record seeds S[0], S[{m}] "
            f"({m}+{r}) of key 0, then ones; {fill}, {m} merge pair{'s' if m > 1 else ''} and {center}; exact full "
            f"records with tags {','.join(map(str, expected))} before and {','.join(map(str, corrupted))} after "
            f"swapping S[0],S[1] (tags 0 and {m}); two distinct literal canaries")


rows = []
for slot, (n, kind, harness, stem, failure) in spec.N2_N5_GEOMETRY.items():
    selector = spec.N2_N5_SELECTORS[slot]
    head = f"    fn {harness}() {{"
    start = lines.index(head) + 1
    end = next(i for i in range(start, len(lines)) if lines[i] == "    }") + 1
    labels = [(label, coordinate) for label, coords in calls.items() for coordinate in coords
              if start < coordinate[0] <= end]
    labels.sort(key=lambda item: item[1])
    assert all(len(calls[label]) == 1 for label, _ in labels), slot
    cover = [label for label, _ in labels if label.startswith("AFTER_") or label.endswith("_CROSS_HALF_TIE")]
    coordinates = {label: {"file": pilot_file, "line": line, "column": column, "function": selector,
                           "class": "cover" if label in cover else "assertion"}
                   for label, (line, column) in labels}
    support = supports[kind]
    comparator = COMPARATOR_LABEL[kind]
    coordinates[comparator] = dict(support["native_evidence"]["coordinates"][comparator])
    covers = [comparator, *cover]
    assertions = [label for label, _ in labels if label not in cover and label != failure]
    row = {
        "id": slot, "selector": selector, "expected_outcome": "FAILED",
        "expected_failure": {"label": failure, **{key: coordinates[failure][key]
                                                  for key in ("file", "line", "column", "function", "class")}},
        "seconds": spec.slot_seconds(), "cfg": spec.CFG, "unwind": 36, "check": None, "replace": [],
        "required_assertions": assertions, "covers": covers, "object_bits": 12,
        "geometry": geometry_text(n, kind),
        "native_evidence": spec.n2_n5_native_evidence(n, kind, sites, dispatch, comparators, coordinates,
                                                      [dict(prop) for prop in
                                                       support["native_evidence"]["required_properties"]]),
        "check_evidence": None, "stdout_delivery": spec.STOCK_PIPE,
    }
    rows.append(row)

prior = spec.N0_N1_OVERLAY[0]
for file in (pilot_file, "core/Cargo.toml"):
    bindings["historical_blobs"].setdefault(prior, {})[file] = spec.git(std, "rev-parse", f"{prior}:library/{file}")
    bindings["blobs"][file] = spec.git(std, "rev-parse", f"{overlay}:library/{file}")

# Anchors: every module line that is neither blank, a closing bracket nor part of a Kani call (those are pinned by
# the roster coordinates), the new check-cfg line, the single-record branch and every copy and route site.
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
cfg_line = manifest.index(f"    'cfg({spec.N2_N5_CFG})',") + 1
anchors.append({"file": "core/Cargo.toml", "line": cfg_line, "column": 5, "token": f"'cfg({spec.N2_N5_CFG})',"})
smallsort = spec.git_blob(std, overlay, f"library/{spec.SMALLSORT_FILE}").decode("utf-8").splitlines()
branch = [spec.n0_n1_site(smallsort, line, token) for line, token in (
    (297, "let presorted_len = if const { size_of::<T>() <= 16 } && len >= 16 {"), (308, "} else if len >= 8 {"),
    (314, "} else {"), (318, "1"))]
route = [*branch, *sites[5], *(site for site in sites[4] if site not in sites[5]), *dispatch["u64"],
         *dispatch["wide"]]
known = {(a["file"], a["line"], a["column"], a["token"]) for a in bindings["coordinates"]}
new = []
for anchor in anchors + route:
    key = (anchor["file"], anchor["line"], anchor["column"], anchor["token"])
    if key not in known:
        known.add(key)
        new.append(anchor)
bindings["coordinates"].extend(new)
bindings["n2_n5_roster"] = rows
request["roster"] = rows
request["schema"] = "smallsort-rev2-gen-stable-n2-n5-v1"
request["overlay"] = list(spec.OVERLAY)
request["n2_n5_overlay"] = list(spec.N2_N5_OVERLAY)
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

#!/usr/bin/env python3
"""Require the diagnostic controls to distinguish an assertion from the fn barrier."""

import argparse
from pathlib import Path

import census

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "nobarrier_controls.rs"
FN_POINTER_BARRIER = "Kani does not support memory initialization checks across calls through function pointers."
CONTROLS = {
    "plain_reaches_assertion": ("expect-plain-assertion", "panic", "nobarrier_plain_result"),
    "union_keeps_barrier": (
        "expect-union-barrier",
        "unsupported_construct",
        FN_POINTER_BARRIER,
    ),
    "union_in_enum_keeps_barrier": (
        "expect-enum-union-barrier",
        "unsupported_construct",
        FN_POINTER_BARRIER,
    ),
}


def validate(export, pin):
    census.require(export.get("run_state") == "COMPLETE", "controls export did not complete")
    census.require(export.get("kani_commit") == pin["commit"]
                   and export.get("kani_commit_dirty") is False,
                   "controls export has a different or dirty Kani commit")
    tools = export.get("tools") or {}
    census.require(str(tools.get("cbmc")).split()[:1] == ["6.11.0"], "wrong CBMC for controls")
    entries = export["harnesses"]
    census.require(isinstance(entries, list) and len(entries) == len(CONTROLS)
                   and {entry["name"] for entry in entries} == set(CONTROLS),
                   "controls export does not contain exactly the three expected harnesses")
    source = SOURCE.read_text().splitlines()
    for entry in entries:
        name = entry["name"]
        marker, prop_class, description = CONTROLS[name]
        line, = (i for i, text in enumerate(source, 1) if marker in text)
        census.require(entry["outcome"] == {"kind": "COMPLETED", "verdict": "FAILURE"},
                       f"{name}: expected a completed failing property")
        checks = entry["failed_properties"]
        census.require(isinstance(checks, list) and len(checks) == 1,
                       f"{name}: expected one failed property")
        check = checks[0]
        message = check["description"]
        if name == "plain_reaches_assertion":
            if message.startswith('"') and message.endswith('"'):
                message = message[1:-1]
            description_matches = message == description
        else:
            description_matches = message.startswith(description)
        census.require(
            check["class"] == prop_class and description_matches
            and Path(check["file"]).name == SOURCE.name and str(check["line"]) == str(line),
            f"{name}: unexpected failed property {check}",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    try:
        validate(census.load_json(args.export), census.load_configs()["kani"]["nobarrier"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError, census.CensusError) as err:
        parser.exit(1, f"controls failed: {err}\n")
    print("All three diagnostic controls matched their expected property and source line.")


if __name__ == "__main__":
    main()

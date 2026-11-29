"""Independent check of the N0-N1 module, read from the Std source without the Control render.

Usage: python3 -I independent_literals.py PILOT_RS
Parses each root, checks entry, range, comparator, scratch and the role of every value, then evaluates every post
in Python on the state after the early return (the slice of fewer than two records is left unchanged) and after
the harness flip. Positive roots are evaluated on random arbitrary values."""
import random
import re
import sys
from types import SimpleNamespace

source = open(sys.argv[1], encoding="utf-8").read()
module = source[source.index("#[cfg(kani_smallsort_rev2_gen_stable_n0_n1)]\nmod n0_n1 {\n"):]
assert module.endswith("\n}\n") and source.endswith(module), "module must close the file"
consts = {}
for name, value in re.findall(r"(?m)^    const (\w+): u64 = (0x[0-9a-f_]+);$", module):
    consts[name] = int(value.replace("_", ""), 16)
for name, key, tag, payload in re.findall(
        r"(?m)^    const (\w+): Wide = Wide \{ key: (\d+), tag: (\d+), payload: (0x[0-9a-f_]+) \};$", module):
    consts[name] = (int(key), int(tag), int(payload.replace("_", ""), 16))
TABLE = {  # slot: (n, kind, role, expected sole failure, flip statement)
    "gen_n0_stable_u64_actual": (0, "u64", "actual", None, None),
    "gen_n0_stable_u64_corrupt": (0, "u64", "corrupt", "GEN_N0_STABLE_U64_FRAME", "v[0] ^= 1u64;"),
    "gen_n0_wide_actual": (0, "wide", "actual", None, None),
    "gen_n0_wide_corrupt": (0, "wide", "corrupt", "GEN_N0_WIDE_FRAME", "v[0].payload ^= 1u64;"),
    "gen_n1_stable_u64_actual": (1, "u64", "actual", None, None),
    "gen_n1_stable_u64_corrupt": (1, "u64", "corrupt", "GEN_N1_STABLE_U64_MULTIPLICITY", "v[1] ^= 1u64;"),
    "gen_n1_wide_actual": (1, "wide", "actual", None, None),
    "gen_n1_wide_corrupt": (1, "wide", "corrupt", "GEN_N1_WIDE_MULTIPLICITY", "v[1].payload ^= 1u64;"),
}
roots = re.findall(r"(?ms)^    #\[kani::proof\]\n    #\[kani::unwind\(36\)\]\n    fn (\w+)\(\) \{\n(.*?)^    \}\n", module)
assert [name for name, _ in roots] == list(TABLE), [name for name, _ in roots]
assert module.count("#[kani::proof]") == 8 and "proof_for_contract" not in module
for token in ("kani::assume", "for ", "while ", "loop ", "unsafe", "ptr::", "stub"):
    assert token not in module, token
assert consts["U64_LEFT"] != consts["U64_RIGHT"] and consts["U64_ACTIVE_N1"] not in (consts["U64_LEFT"], consts["U64_RIGHT"])
assert consts["ACTIVE_N1"] == (7, 0, 0x8000_0000_0000_0100) and consts["U64_ACTIVE_N1"] == 0x8000_0000_0000_0100
assert len({consts["LEFT_N0"], consts["RIGHT_N0"]}) == 2 and len({consts["LEFT_N1"], consts["ACTIVE_N1"], consts["RIGHT_N1"]}) == 3


def wide(record):
    return SimpleNamespace(key=record[0], tag=record[1], payload=record[2])


def same(a, b):
    return a.key == b.key and a.tag == b.tag and a.payload == b.payload


def evaluate(condition, scope):
    python = condition.replace("&&", " and ").replace("same_wide(", "same(")
    return eval(python, {"same": same, **{k: (wide(v) if isinstance(v, tuple) else v) for k, v in consts.items()}}, scope)


report = []
for name, body in roots:
    n, kind, role, failure, flip = TABLE[name]
    lines = [line.strip() for line in body.strip().splitlines()]
    text = " ".join(lines)
    if kind == "u64":
        call = f"<u64 as StableSmallSortTypeImpl>::small_sort(&mut v[1..{n + 1}], &mut scratch, &mut less);"
        assert "let mut scratch = [MaybeUninit::<u64>::uninit(); 48];" in lines and "let mut less = u64_less;" in lines
    else:
        call = f"<Wide as UnstableSmallSortTypeImpl>::small_sort(&mut v[1..{n + 1}], &mut less);"
        assert "let mut less = wide_less;" in lines and "scratch" not in text
    assert lines.count(call) == 1 and text.count("small_sort(") == 1, name
    array = re.fullmatch(r"let mut v = \[(.*)\];", lines[0])
    items = array[1].split(", ")
    assert len(items) == n + 2, name
    statements = re.findall(r"kani::(cover|assert)\((.*?), \"([A-Z0-9_]+)\",?\s*\);", text)
    cover = f"AFTER_{'STABLE' if kind == 'u64' else 'WIDE'}_N{n}_{role.upper()}_RETURN"
    assert statements[0] == ("cover", "true", cover) and lines[lines.index(call) + 1].startswith("kani::cover(true"), name
    posts = statements[1:]
    assert all(kind_ == "assert" for kind_, _, _ in posts), name
    samples = 200 if role == "actual" else 1
    for _ in range(samples):
        if role == "actual":
            assert set(items) == {"kani::any::<u64>()" if kind == "u64" else "any_wide()"}, name
            v = [random.getrandbits(64) if kind == "u64" else wide(tuple(random.getrandbits(64) for _ in range(3)))
                 for _ in items]
            names = re.fullmatch(r"let \((.*)\) = \((.*)\);", lines[1])
            scope = {"v": v}
            for alias, index in zip(names[1].split(", "), names[2].split(", ")):
                scope[alias] = v[int(index[2:-1])]
            assert "^=" not in text
            truth = [(label, evaluate(cond, scope)) for _, cond, label in posts]
            assert all(holds for _, holds in truth), (name, truth)
        else:
            assert all(item in consts for item in items), name
            v = [consts[item] if kind == "u64" else wide(consts[item]) for item in items]
            before = [x if kind == "u64" else wide((x.key, x.tag, x.payload)) for x in v]
            # Early return: S = v[1..n+1] has fewer than two records and is left unchanged.
            assert lines.count(flip) == 1 and text.count("^=") == 1, name
            flip_at = lines.index(flip)
            truth = []
            for statement in lines[lines.index(call) + 2:]:
                if statement == flip:
                    index = int(flip[2])
                    if kind == "u64":
                        v[index] ^= 1
                    else:
                        v[index] = wide((v[index].key, v[index].tag, v[index].payload ^ 1))
                    changed = [(i, f) for i in range(n + 2) for f in (("w",) if kind == "u64" else ("key", "tag", "payload"))
                               if (v[i] if kind == "u64" else getattr(v[i], f)) != (before[i] if kind == "u64" else getattr(before[i], f))]
                    assert changed == [(index, "w" if kind == "u64" else "payload")], (name, changed)
            # Re-run in order with the flip at its place.
            v = [consts[item] if kind == "u64" else wide(consts[item]) for item in items]
            flipped = False
            for kind_, cond, label in posts:
                if not flipped and text.index(f'"{label}"') > text.index(flip):
                    index = int(flip[2])
                    v[index] = v[index] ^ 1 if kind == "u64" else wide((v[index].key, v[index].tag, v[index].payload ^ 1))
                    flipped = True
                truth.append((label, evaluate(cond, {"v": v}), flipped))
            assert [label for label, holds, _ in truth if not holds] == [failure] and truth[-1][0] == failure, (name, truth)
            assert any(not after for _, _, after in truth) and truth[0][0].endswith("BEFORE_FRAME"), name
    report.append((name, n, kind, role, [label for _, _, label in posts], failure))
for row in report:
    print(*row)
print("INDEPENDENT_LITERALS_OK")

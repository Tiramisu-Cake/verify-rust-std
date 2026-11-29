"""Independent check of the N2-N5 module, read from the Std source without the Control render.

Usage: python3 -I independent_literals.py PILOT_RS SMALLSORT_RS
Parses every literal input of the module, runs it through an index model of the actual short route of
smallsort.rs (smallsort_model.py: seeds :315/:316, fill :329 with insert_tail, bidirectional_merge with :885/:918
and the odd center :1034), then evaluates every post of every root in Python on the returned vector and after
the harness corruption. Prints the copy trace of each root and INDEPENDENT_LITERALS_OK."""
import re
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import smallsort_model as model  # noqa: E402

source = open(sys.argv[1], encoding="utf-8").read()
smallsort = open(sys.argv[2], encoding="utf-8").read().splitlines()
declaration = "#[cfg(kani_smallsort_rev2_gen_stable_n2_n5)]\nmod n2_n5 {\n"
module = source[source.index(declaration):]
assert source.count(declaration) == 1 and module.endswith("\n}\n") and source.endswith(module)
assert module.count("#[kani::proof]") == 8 and module.count("#[kani::unwind(36)]") == 8
for token in ("kani::any", "any_wide", "kani::assume", "unsafe", "ptr::", "stub", "proof_for_contract", "memcmp"):
    assert token not in module, token
# The modelled source lines are the pinned ones.
EXPECTED_LINES = {
    297: "let presorted_len = if const { size_of::<T>() <= 16 } && len >= 16 {", 308: "} else if len >= 8 {",
    314: "} else {", 315: "ptr::copy_nonoverlapping(v_base, scratch_base, 1);",
    316: "ptr::copy_nonoverlapping(v_base.add(len_div_2), scratch_base.add(len_div_2), 1);",
    329: "ptr::copy_nonoverlapping(src.add(i), dst.add(i), 1);", 330: "insert_tail(dst, dst.add(i), is_less);",
    885: "ptr::copy_nonoverlapping(src, dst, 1);", 918: "ptr::copy_nonoverlapping(src, dst, 1);",
    1034: "ptr::copy_nonoverlapping(last_src, dst, 1);", 722: "ptr::copy_nonoverlapping(sift, gap_guard.dst, 1);",
}
for line, token in EXPECTED_LINES.items():
    assert smallsort[line - 1].strip() == token, (line, smallsort[line - 1])

consts = {name: int(value.replace("_", ""), 16)
          for name, value in re.findall(r"(?m)^    const (\w+): u64 = (0x[0-9a-f_]+);$", module)}
for name, k, tag, payload in re.findall(
        r"(?m)^    const (\w+): Wide = Wide \{ key: (\d+), tag: (\d+), payload: (0x[0-9a-f_]+) \};$", module):
    consts[name] = (int(k), int(tag), int(payload.replace("_", ""), 16))
PAYLOAD = 0x8000_0000_0000_0100


def items(name, element):
    found = re.search(rf"(?ms)^    const {name}: \[{element}; (\d+)\] =\s*\[(.*?)\];$", module)
    parts = [part.strip() for part in re.split(r",(?![^()]*\))", found[2]) if part.strip()]
    assert len(parts) == int(found[1]), name
    return parts


def literal(item, n):
    if item in consts:
        return consts[item]
    if re.fullmatch(r"\d+", item):
        return int(item)
    match = re.fullmatch(rf"input_record_n{n}\((\d+), (\d+)\)", item)
    k, tag = int(match[1]), int(match[2])
    return (k, tag, PAYLOAD + tag)


def wide(record):
    return SimpleNamespace(key=record[0], tag=record[1], payload=record[2])


def same(a, b):
    return a.key == b.key and a.tag == b.tag and a.payload == b.payload


def u64_observer(v, n):
    # stable_u64_mask_nN: bit i is S[i] == 1, canonical words are 0 or 1, ordered is v[i] <= v[i+1] on S.
    mask = sum(1 << i for i in range(n) if v[1 + i] == 1)
    canonical = all(v[1 + i] in (0, 1) for i in range(n))
    ordered = all(v[i] <= v[i + 1] for i in range(1, n))
    return mask, canonical, ordered


def wide_observer(v, expected, n):
    # observe_nN: exact full records against the expected array, key order and tag order among equal keys.
    exact = same(v[1], expected[0]) and all(same(v[i + 1], expected[i]) for i in range(1, n))
    ordered = all(v[i].key <= v[i + 1].key for i in range(1, n))
    stable = all(v[i].key != v[i + 1].key or v[i].tag < v[i + 1].tag for i in range(1, n))
    return ordered, exact, stable


class Count(int):
    def count_ones(self):
        return bin(self).count("1")


def evaluate(condition, scope):
    python = condition.replace("&&", " and ").replace("||", " or ").replace("same_wide(", "same(")
    return eval(python, {"same": same, "true": True, "U64_LEFT": consts["U64_LEFT"], "U64_RIGHT": consts["U64_RIGHT"],
                         **{k: wide(v) for k, v in consts.items() if isinstance(v, tuple)}}, scope)


roots = re.findall(r"(?ms)^    #\[kani::proof\]\n    #\[kani::unwind\(36\)\]\n    fn (\w+)\(\) \{\n(.*?)^    \}\n", module)
names = [name for name, _ in roots]
assert names == [f"gen_n{n}_{kind}_witness_literal_corrupt" for n in (2, 3, 4, 5) for kind in ("stable_u64", "wide")]
print("root copies_by_line comparisons fill(base,R,shifted) output_tags/mask posts_false")
for name, body in roots:
    n = int(name.split("_")[1][1:])
    m = n // 2
    u64 = "stable_u64" in name
    text = " ".join(line.strip() for line in body.splitlines())
    statements = re.findall(r"kani::(cover|assert)\((.*?), \"([A-Z0-9_]+)\",?\s*\);", text)
    if u64:
        source_items = items(f"U64_INPUT_N{n}", "u64")
        call = f"<u64 as StableSmallSortTypeImpl>::small_sort(&mut v[1..{n + 1}], &mut scratch, &mut less);"
        assert f"let mut v = U64_INPUT_N{n};" in text and "[MaybeUninit::<u64>::uninit(); 48]" in text
        assert "let mut less = u64_less;" in text
    else:
        source_items = items(f"INPUT_N{n}", "Wide")
        call = f"<Wide as UnstableSmallSortTypeImpl>::small_sort(&mut v[1..{n + 1}], &mut less);"
        assert f"let mut v = INPUT_N{n};" in text and "let mut less = wide_less;" in text and "scratch" not in text
    assert text.count(call) == 1 and text.count("small_sort(") == 1, name
    v0 = [literal(item, n) for item in source_items]
    assert len(v0) == n + 2
    s_keys = [model.key(x) for x in v0[1:-1]]
    # Each half starts with key 0, every other key is 1; the canaries differ from every active cell.
    assert s_keys == [0, *[1] * (m - 1), 0, *[1] * (n - m - 1)], (name, s_keys)
    assert v0[0] not in v0[1:-1] and v0[-1] not in v0[1:-1] and v0[0] != v0[-1]
    out, trace, merge, memory = model.small_sort(v0, 1, n)
    # Frame: only S is written in V, only D[0..N) in D, and S holds the same multiset as the input.
    written_v = sorted({dst for line, _, _, array, dst in trace.copies if array == "V"})
    written_d = sorted({dst for line, _, _, array, dst in trace.copies if array == "D"})
    assert written_v == list(range(1, n + 1)) and written_d == list(range(n)), (name, written_v, written_d)
    assert sorted(out[1:-1], key=repr) == sorted(v0[1:-1], key=repr) and out[0] == v0[0] and out[-1] == v0[-1]
    lines = [line for line, *_ in trace.copies]
    per_line = {line: lines.count(line) for line in sorted(set(lines))}
    assert per_line.get(315) == per_line.get(316) == 1 and per_line.get(885) == per_line.get(918) == m
    assert per_line.get(329, 0) == n - 2 and per_line.get(1034, 0) == n % 2 and 722 not in per_line
    assert all(trace.fill_first_return), (name, trace.fill_shifts)
    # The comparator is called: once per fill step and twice per merge pair.
    assert trace.comparisons == (n - 2) + 2 * m, (name, trace.comparisons)
    # Evaluate every post in source order; the corruption happens at its place.
    corruption = "v[2] ^= 1u64;" if u64 else "let left = v[1]; v[1] = v[2]; v[2] = left;"
    assert text.count(corruption) == 1 and text.index(call) < text.index(corruption)
    v = list(out) if u64 else [wide(x) for x in out]
    ones = Count(sum(1 for i in range(n) if v0[1 + i] == 1)) if u64 else None
    corrupted = False
    truth = []
    for kind, condition, label in statements:
        if not corrupted and text.index(f'"{label}"') > text.index(corruption):
            if u64:
                v[2] ^= 1
            else:
                v[1], v[2] = v[2], v[1]
            corrupted = True
        scope = {"v": v, "ones": ones}
        if u64:
            mask, canonical, ordered = u64_observer(v, n)
            scope |= {"mask": Count(mask), "canonical": canonical, "ordered": ordered}
        else:
            array = items(f"CORRUPTED_N{n}" if corrupted else f"EXPECTED_N{n}", "Wide")
            expected = [wide(v0[int(re.fullmatch(rf"INPUT_N{n}\[(\d+)\]", item)[1])]) for item in array]
            ordered, exact, stable = wide_observer(v, expected, n)
            scope |= {"ordered": ordered, "exact": exact, "stable": stable}
        truth.append((kind, label, bool(evaluate(condition, scope)), corrupted))
    failing = [label for kind, label, holds, _ in truth if kind == "assert" and not holds]
    covers = [label for kind, label, holds, _ in truth if kind == "cover"]
    target = f"GEN_N{n}_STABLE_U64_MULTIPLICITY" if u64 else f"GEN_N{n}_WIDE_STABLE_EQUAL_KEYS"
    assert failing == [target] and truth[-1][1] == target, (name, failing)
    assert all(holds for kind, _, holds, _ in truth if kind == "cover"), (name, covers)
    assert any(after for *_, after in truth) and not truth[0][3]
    if u64:
        summary = f"mask={u64_observer(out, n)[0]:#x}->{u64_observer(v, n)[0]:#x}"
    else:
        summary = f"tags={[x[1] for x in out[1:-1]]}->{[x.tag for x in v[1:-1]]}"
    print(name, per_line, trace.comparisons, trace.fill_shifts, summary, failing)
print("INDEPENDENT_LITERALS_OK")

"""Independent check of the two literal stable u64 controls of the N12-N14 module, read from the Std source without
the Control render.

Usage: python3 -I independent_literals.py PILOT_RS SMALLSORT_RS
Parses every literal input of the module, runs it through the index model of the actual short route of smallsort.rs
(smallsort_model.py, unchanged from package 4: S4 seeds :310/:311 with the sort4 copies :832-:835, fill :329 with
insert_tail, bidirectional_merge with :885/:918 and the odd center :1034), then evaluates every post of every control
in Python on the returned vector and after the harness corruption. Prints the copy trace of each control and
INDEPENDENT_LITERALS_OK."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import smallsort_model as model  # noqa: E402

source = open(sys.argv[1], encoding="utf-8").read()
smallsort = open(sys.argv[2], encoding="utf-8").read().splitlines()
declaration = "#[cfg(kani_smallsort_rev2_gen_stable_n12_n14)]\nmod n12_n14 {\n"
module = source[source.index(declaration):]
assert source.count(declaration) == 1 and module.endswith("\n}\n") and source.endswith(module)
assert module.count("#[kani::proof]") == 2 and module.count("#[kani::unwind(36)]") == 2
for token in ("kani::any", "any_wide", "kani::assume", "unsafe", "ptr::", "stub", "proof_for_contract", "memcmp",
              "sort4_stable", "Wide", "wide_less", "UnstableSmallSortTypeImpl"):
    assert token not in module, token
assert "    use super::super::super::StableSmallSortTypeImpl;\n    use super::*;\n" in module
# The modelled source lines are the pinned ones.
EXPECTED_LINES = {
    297: "let presorted_len = if const { size_of::<T>() <= 16 } && len >= 16 {", 308: "} else if len >= 8 {",
    310: "sort4_stable(v_base, scratch_base, is_less);",
    311: "sort4_stable(v_base.add(len_div_2), scratch_base.add(len_div_2), is_less);", 313: "4",
    832: "ptr::copy_nonoverlapping(min, dst, 1);", 833: "ptr::copy_nonoverlapping(lo, dst.add(1), 1);",
    834: "ptr::copy_nonoverlapping(hi, dst.add(2), 1);", 835: "ptr::copy_nonoverlapping(max, dst.add(3), 1);",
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
assert set(consts) == {"U64_LEFT", "U64_RIGHT"} and consts["U64_LEFT"] != consts["U64_RIGHT"]


def items(name):
    found = re.search(rf"(?ms)^    const {name}: \[u64; (\d+)\] =\s*\[(.*?)\];$", module)
    parts = [part.strip() for part in found[2].split(",") if part.strip()]
    assert len(parts) == int(found[1]), name
    return parts


def literal(item):
    return consts[item] if item in consts else int(item)


def u64_observer(v, n):
    # stable_u64_mask_nN: bit i is S[i] == 1, canonical words are 0 or 1, ordered is v[i] <= v[i+1] on S.
    mask = sum(1 << i for i in range(n) if v[1 + i] == 1)
    canonical = all(v[1 + i] in (0, 1) for i in range(n))
    ordered = all(v[i] <= v[i + 1] for i in range(1, n))
    return mask, canonical, ordered


class Count(int):
    def count_ones(self):
        return bin(self).count("1")


def evaluate(condition, scope):
    python = condition.replace("&&", " and ").replace("||", " or ")
    return eval(python, {"true": True, "U64_LEFT": consts["U64_LEFT"], "U64_RIGHT": consts["U64_RIGHT"]}, scope)


roots = re.findall(r"(?ms)^    #\[kani::proof\]\n    #\[kani::unwind\(36\)\]\n    fn (\w+)\(\) \{\n(.*?)^    \}\n", module)
names = [name for name, _ in roots]
assert names == ["gen_n12_stable_u64_witness_literal_corrupt", "gen_n14_stable_u64_witness_literal_corrupt"], names
# The frozen task table: input keys of each half, flipped word and masks before and after. Copied from the task
# table, not from the Control render.
TABLE = {12: ((1, 0, 1, 0, 1, 1), (1, 0, 1, 0, 1, 1), 4, (0xFF0, 0xFF8)),
         14: ((1, 0, 1, 0, 1, 1, 1), (1, 0, 1, 0, 1, 1, 1), 4, (0x3FF0, 0x3FF8))}
print("root copies_by_line comparisons fill(base,R,shifted) center mask posts_false")
for name, body in roots:
    n = int(name.split("_")[1][1:])
    m = n // 2
    left, right, flip, masks = TABLE[n]
    text = " ".join(line.strip() for line in body.splitlines())
    statements = re.findall(r"kani::(cover|assert)\((.*?), \"([A-Z0-9_]+)\",?\s*\);", text)
    source_items = items(f"U64_INPUT_N{n}")
    call = f"<u64 as StableSmallSortTypeImpl>::small_sort(&mut v[1..{n + 1}], &mut scratch, &mut less);"
    assert f"let mut v = U64_INPUT_N{n};" in text and "[MaybeUninit::<u64>::uninit(); 48]" in text
    assert "let mut less = u64_less;" in text
    assert text.count(call) == 1 and text.count("small_sort(") == 1, name
    v0 = [literal(item) for item in source_items]
    assert len(v0) == n + 2
    # Left half v[1..m+1], right half v[m+1..N+1], as in the task table.
    assert tuple(v0[1:m + 1]) == left and tuple(v0[m + 1:n + 1]) == right, (name, v0)
    assert v0[0] not in v0[1:-1] and v0[-1] not in v0[1:-1] and v0[0] != v0[-1]
    out, trace, merge, memory = model.small_sort(v0, 1, n)
    # Frame: only S is written in V, only D[0..N) in D, and S holds the same multiset as the input.
    written_v = sorted({dst for line, _, _, array, dst in trace.copies if array == "V"})
    written_d = sorted({dst for line, _, _, array, dst in trace.copies if array == "D"})
    assert written_v == list(range(1, n + 1)) and written_d == list(range(n)), (name, written_v, written_d)
    assert sorted(out[1:-1]) == sorted(v0[1:-1]) and out[0] == v0[0] and out[-1] == v0[-1]
    lines = [line for line, *_ in trace.copies]
    per_line = {line: lines.count(line) for line in sorted(set(lines))}
    assert 8 <= n < 16 and n % 2 == 0 and m == n - m
    fills = 2 * (m - 4)
    assert trace.presort == (310, 311)
    assert all(per_line.get(line) == 2 for line in (832, 833, 834, 835)) and 315 not in per_line and 316 not in per_line
    assert per_line.get(885) == per_line.get(918) == m
    # Even length: no odd center copy, the cursors meet after the m pairs.
    assert per_line.get(329, 0) == fills and 1034 not in per_line and merge["center"] is None
    # The literal fill inserts a one behind a sorted prefix ending in one: it returns on its first comparison.
    assert 722 not in per_line and all(trace.fill_first_return), (name, trace.fill_shifts)
    # The comparator is called five times per sort4, once per fill step and twice per merge pair.
    assert trace.comparisons == 10 + fills + 2 * m, (name, trace.comparisons)
    corruption = f"v[{flip}] ^= 1u64;"
    assert text.count(corruption) == 1 and text.index(call) < text.index(corruption)
    v = list(out)
    ones = Count(sum(1 for i in range(n) if v0[1 + i] == 1))
    corrupted = False
    truth = []
    for kind, condition, label in statements:
        if not corrupted and text.index(f'"{label}"') > text.index(corruption):
            v[flip] ^= 1
            corrupted = True
        mask, canonical, ordered = u64_observer(v, n)
        scope = {"v": v, "ones": ones, "mask": Count(mask), "canonical": canonical, "ordered": ordered}
        truth.append((kind, label, bool(evaluate(condition, scope)), corrupted))
    failing = [label for kind, label, holds, _ in truth if kind == "assert" and not holds]
    covers = [label for kind, label, holds, _ in truth if kind == "cover"]
    target = f"GEN_N{n}_STABLE_U64_MULTIPLICITY"
    assert failing == [target] and truth[-1][1] == target, (name, failing)
    assert covers == [f"AFTER_STABLE_N{n}_RETURN"] and all(holds for kind, _, holds, _ in truth if kind == "cover")
    assert any(after for *_, after in truth) and not truth[0][3]
    assert (u64_observer(out, n)[0], u64_observer(v, n)[0]) == masks, name
    # The flip hits the last zero of the output: S[3] is 0 before and 1 after, and order and frame hold.
    assert out[flip] == 0 and v[flip] == 1 and out[1:5] == [0, 0, 0, 0] and u64_observer(v, n)[1:] == (True, True)
    summary = f"mask={u64_observer(out, n)[0]:#x}->{u64_observer(v, n)[0]:#x}"
    print(name, per_line, trace.comparisons, trace.fill_shifts, "center=none", summary, failing)
print("INDEPENDENT_LITERALS_OK")

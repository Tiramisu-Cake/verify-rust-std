"""Reproducible small-alphabet check of the N2-N15 transfer formulas (condition 5 of the transfer review R1).

Usage: python3 -I transfer_enumeration.py
On keys 0..2 with distinguishable positions it runs the index model of smallsort.rs (smallsort_model.py):

* 357 insertions: every R = 1..7, every sorted prefix P of length R and every inserted key x. The short actual
  insert_tail on D[B..=B+R] is run at every base B = 0..7 and compared with the padded rel15 reference
  (h = 15 - R records of key 0 at D_ref[16..16+h), P at D_ref[16+h..31), x at D_ref[31]): the actual window equals
  the reference suffix D_ref[31-R..=31], the padding is unchanged, the actual call reads and writes only inside
  [B, B+R] and keeps x after every equal key.
* 6 650 merges: every N = 2..15 and every pair of sorted halves (m + r records). The actual bidirectional_merge
  writes the stable merge by (key, position) into S, both ends meet at :1042, every pair state lies in the N32
  domain (a + b = c + e = k < m <= 16) and the odd center takes the documented state of the N31 Checks.

The script checks the formulas on a finite alphabet only; the transfer argument for full keys and pointers is the
reviewed document REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER.md."""
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import smallsort_model as model  # noqa: E402

KEYS = (0, 1, 2)


class Watched(model.Memory):
    def __init__(self, v):
        super().__init__(v)
        self.touched = {"V": set(), "D": set()}

    def read(self, array, index):
        self.touched[array].add(index)
        return super().read(array, index)

    def write(self, array, index, value):
        self.touched[array].add(index)
        return super().write(array, index, value)


def insertion_cases():
    count = 0
    for r in range(1, 8):
        for prefix in itertools.combinations_with_replacement(KEYS, r):
            for x in KEYS:
                count += 1
                records = [(k, position) for position, k in enumerate(prefix)] + [(x, r)]
                expected = sorted(records)  # stable: equal keys keep their position order, x has the largest
                h = 15 - r
                # Padded rel15 reference: D_ref[16..16+h) key 0, then P, x at the tail 31.
                ref = Watched([])
                for i in range(h):
                    ref.write("D", 16 + i, (0, -1 - i))
                for j, record in enumerate(records):
                    ref.write("D", 16 + h + j, record)
                trace = model.Trace()
                model.insert_tail(ref, trace, model.make_less(trace), 16, 31, record=False)
                suffix = [ref.arrays["D"][31 - r + j] for j in range(r + 1)]
                pads = [ref.arrays["D"][16 + i] for i in range(h)]
                assert suffix == expected and pads == [(0, -1 - i) for i in range(h)], (prefix, x)
                for base in range(8):
                    actual = Watched([])
                    for j, record in enumerate(records):
                        actual.write("D", base + j, record)
                    actual.touched = {"V": set(), "D": set()}
                    trace = model.Trace()
                    model.insert_tail(actual, trace, model.make_less(trace), base, base + r, record=False)
                    window = [actual.arrays["D"][base + j] for j in range(r + 1)]
                    assert window == suffix, (prefix, x, base)
                    assert actual.touched["D"] <= set(range(base, base + r + 1)), (prefix, x, base, actual.touched)
    return count


def sorted_half(length):
    return itertools.combinations_with_replacement(KEYS, length)


def merge_cases():
    total = {}
    for n in range(2, 16):
        m, r = n // 2, n - n // 2
        count = 0
        for left in sorted_half(m):
            for right in sorted_half(r):
                count += 1
                d = [(k, i) for i, k in enumerate(left)] + [(k, m + i) for i, k in enumerate(right)]
                memory = Watched([None] * (n + 2))
                for i, record in enumerate(d):
                    memory.write("D", i, record)
                memory.touched = {"V": set(), "D": set()}
                trace = model.Trace()
                merge = model.bidirectional_merge(memory, trace, model.make_less(trace), n, 1)
                assert merge["ok"], (left, right)
                out = memory.arrays["V"][1:n + 1]
                assert out == sorted(d), (left, right, out)
                assert memory.touched["D"] <= set(range(n)) and memory.touched["V"] == set(range(1, n + 1))
                # Pair states: the forward and backward counters of pair k.
                for k, (lf, rf, lr, rr) in enumerate(merge["states"]):
                    a, b, c, e = lf, rf - m, m - 1 - lr, n - 1 - rr
                    assert a + b == c + e == k < m <= 16 and max(a, b, c, e) <= k, (n, k, a, b, c, e)
                    # Reads of the pair lie in the initialized halves: D[a], D[m+b], D[m-1-c], D[N-1-e].
                    assert a < m and b < r and c < m and e < r
                left_pos, right_pos, left_end, right_end = merge["ends"]
                assert (left_pos, right_pos) == (left_end, right_end)
                if n % 2:
                    side, lf, rf, le, re_, last = merge["center"]
                    a = lf
                    c, e = m - le, n - re_
                    if side == "left":
                        # c = m-1-a, e = 1+a, source D[a], right == right_end.
                        assert (c, e, last, rf, le) == (m - 1 - a, 1 + a, a, 2 * m - a, a + 1) and rf == re_
                        assert 0 <= a <= m - 1 <= 14
                    else:
                        # c = m-a, e = a, source D[2m-a], right_end = right + 1.
                        assert (c, e, last, le, re_) == (m - a, a, 2 * m - a, a, 2 * m - a + 1)
                        assert 0 <= a <= m <= 15
                    # The N31 reference index of the right source: D[2m-a] <-> D_ref[30-a].
                    assert (2 * m - a) + (30 - 2 * m) == 30 - a
                else:
                    # Even length: after the m pairs the prefix and suffix cover every rank, a + c = m and b + e = r.
                    a, b, c, e = left_pos, right_pos - m, m - left_end, n - right_end
                    assert merge["center"] is None and a + c == m and b + e == r, (left, right, a, b, c, e)
                # Every record is consumed exactly once: forward counts (the center included) and backward counts add up to N.
                assert (left_pos + (right_pos - m)) + ((m - left_end) + (n - right_end)) == n
        total[n] = count
    return total


inserts = insertion_cases()
merges = merge_cases()
print(f"insertions {inserts} (R=1..7, keys 0..2, each at bases 0..7)")
print("merges " + " ".join(f"N{n}:{count}" for n, count in merges.items()) + f" total {sum(merges.values())}")
assert inserts == 357 and sum(merges.values()) == 6650
print("TRANSFER_ENUMERATION_OK")

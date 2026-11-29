"""Small-alphabet check of the S4 base transfer for N8-N15 (offline step of the transfer review, condition 1).

Usage: python3 -I s4_bases.py
The S4 FULL root calls the actual sort4_stable on v[9..13] of V18 into D[8..12) of a separate D48. The actual S4
seeds of length N call it on S[B..B+4) = v[1+B..5+B) into D[B..B+4) for B = 0 and B = m. On every word pattern over
0..2 (u64, where equal words are indistinguishable) and every key pattern with positional tags (Wide, where equal
keys carry distinct records) the index model (smallsort_model.py) checks for each N = 8..15 and both bases that the
actual call reads only its four V cells, writes only its four D cells, returns the same sequence of full values as
the reference geometry and the same five comparator calls, and that the two windows of one length are disjoint.
It checks the address formula on a finite alphabet only; the transfer for full words rests on the review."""
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import smallsort_model as model  # noqa: E402


class Recorder(model.Memory):
    def __init__(self, v):
        super().__init__(v)
        self.reads, self.writes = set(), set()

    def read(self, array, index):
        self.reads.add((array, index))
        return super().read(array, index)

    def write(self, array, index, value):
        self.writes.add((array, index))
        super().write(array, index, value)


def run(v, v_base, d_base):
    memory = Recorder(v)
    trace = model.Trace()
    model.sort4_stable(memory, trace, model.make_less(trace), v_base, d_base)
    return memory.arrays["D"][d_base:d_base + 4], memory, trace


cases = 0
for kind, inputs in (("u64", list(itertools.product(range(3), repeat=4))),
                     ("wide", [tuple((k, t, 0x100 + t) for t, k in enumerate(keys))
                               for keys in itertools.product(range(3), repeat=4)])):
    for words in inputs:
        ref_v = [("pad", i) for i in range(18)]
        ref_v[9:13] = words
        reference, ref_memory, ref_trace = run(ref_v, 9, 8)
        assert ref_memory.reads == {("V", 9 + i) for i in range(4)} and ref_memory.writes == {("D", 8 + i) for i in range(4)}
        assert reference == sorted(words, key=lambda x: (model.key(x), x[1] if isinstance(x, tuple) else 0))
        for n in range(8, 16):
            m = n // 2
            windows = []
            for base in (0, m):
                v = [("canary", 0)] + [("pad", i) for i in range(n)] + [("canary", 1)]
                v[1 + base:5 + base] = words
                out, memory, trace = run(v, 1 + base, base)
                assert out == reference and trace.comparisons == ref_trace.comparisons == 5, (kind, words, n, base)
                assert memory.reads == {("V", 1 + base + i) for i in range(4)}
                assert memory.writes == {("D", base + i) for i in range(4)}
                assert [line for line, *_ in trace.copies] == [832, 833, 834, 835]
                windows.append(set(range(base, base + 4)))
                cases += 1
            assert not windows[0] & windows[1] and max(windows[1]) < n, (n, windows)
print(f"{cases} base-shifted sort4 calls (81 u64 word and 81 Wide key patterns, N8-N15, bases 0 and m) match the "
      "S4 FULL reference geometry")
print("S4_BASES_OK")

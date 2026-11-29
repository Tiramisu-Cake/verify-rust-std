"""Index model of the actual short route of small_sort_general_with_scratch (smallsort.rs blob 0b77c3dbb3).

Pointers are indices into two separate arrays, V (the caller's vector) and D (the D48 scratch). Every copy is
recorded with its source line, every comparison is counted, and every read or write is checked against the
initialized and in-bounds cells. The branches for 2 <= len < 8 (two single-record seeds :315/:316) and for
8 <= len < 16 (two sort4_stable calls :310/:311 with the copies :832-:835) are modelled; at these lengths both u64
and the 24-byte Wide skip the S8 branch :297. The comparator is a pure strict order on the key field of a record
(key, tag, payload) or on a plain word.
"""

SCRATCH = 48


class Trace:
    def __init__(self):
        self.copies = []          # (source line, src array, src index, dst array, dst index)
        self.comparisons = 0
        self.fill_shifts = []     # (base, R, number of shifted records) per insert_tail call
        self.fill_first_return = []


class Memory:
    def __init__(self, v):
        self.arrays = {"V": list(v), "D": [None] * SCRATCH}
        self.init = {"V": [True] * len(v), "D": [False] * SCRATCH}

    def read(self, array, index):
        assert 0 <= index < len(self.arrays[array]), ("read out of bounds", array, index)
        assert self.init[array][index], ("read of uninitialized cell", array, index)
        return self.arrays[array][index]

    def write(self, array, index, value):
        assert 0 <= index < len(self.arrays[array]), ("write out of bounds", array, index)
        self.arrays[array][index] = value
        self.init[array][index] = True


def key(value):
    return value[0] if isinstance(value, tuple) else value


def make_less(trace):
    def less(a, b):
        trace.comparisons += 1
        return key(a) < key(b)
    return less


def copy(memory, trace, line, src, dst):
    value = memory.read(*src)
    memory.write(*dst, value)
    trace.copies.append((line, *src, *dst))


def insert_tail(memory, trace, less, begin, tail, record=True):
    """:701-735 on D: begin and tail are D indices with tail > begin."""
    assert tail > begin
    sift = tail - 1
    shifted = 0
    if not less(memory.read("D", tail), memory.read("D", sift)):
        if record:
            trace.fill_shifts.append((begin, tail - begin, 0))
            trace.fill_first_return.append(True)
        return
    tmp = memory.read("D", tail)
    gap = tail
    while True:
        copy(memory, trace, 722, ("D", sift), ("D", gap))
        shifted += 1
        gap = sift
        if sift == begin:
            break
        sift -= 1
        if not less(tmp, memory.read("D", sift)):
            break
    # CopyOnDrop::drop of the gap guard at :362 writes tmp into the last gap.
    memory.write("D", gap, tmp)
    trace.copies.append((362, "TMP", None, "D", gap))
    if record:
        trace.fill_shifts.append((begin, tail - begin, shifted))
        trace.fill_first_return.append(False)


def sort4_stable(memory, trace, less, v_base, dst):
    """:791-836 from V[v_base..v_base+4) into D[dst..dst+4): five comparisons, four copies, each record once."""
    read = lambda index: memory.read("V", index)
    c1 = less(read(v_base + 1), read(v_base))
    c2 = less(read(v_base + 3), read(v_base + 2))
    a, b = v_base + c1, v_base + (not c1)
    c, d = v_base + 2 + c2, v_base + 2 + (not c2)
    c3 = less(read(c), read(a))
    c4 = less(read(d), read(b))
    minimum = c if c3 else a
    maximum = b if c4 else d
    unknown_left = a if c3 else (c if c4 else b)
    unknown_right = d if c4 else (b if c3 else c)
    c5 = less(read(unknown_right), read(unknown_left))
    lo = unknown_right if c5 else unknown_left
    hi = unknown_left if c5 else unknown_right
    for line, src, offset in ((832, minimum, 0), (833, lo, 1), (834, hi, 2), (835, maximum, 3)):
        copy(memory, trace, line, ("V", src), ("D", dst + offset))


def merge_up(memory, trace, less, left, right, dst, src_array="D", dst_array="V", dst_base=0):
    is_l = not less(memory.read(src_array, right), memory.read(src_array, left))
    src = left if is_l else right
    copy(memory, trace, 885, (src_array, src), (dst_array, dst_base + dst))
    return left + is_l, right + (not is_l), dst + 1


def merge_down(memory, trace, less, left, right, dst, src_array="D", dst_array="V", dst_base=0):
    is_l = not less(memory.read(src_array, right), memory.read(src_array, left))
    src = right if is_l else left
    copy(memory, trace, 918, (src_array, src), (dst_array, dst_base + dst))
    # wrapping_sub: an index of -1 is the one-before sentinel and is never read.
    return left - (not is_l), right - is_l, dst - 1


def bidirectional_merge(memory, trace, less, length, dst_base):
    """:984-1046 reading D[0..length) and writing S = V[dst_base..dst_base+length)."""
    half = length // 2
    left, right, dst = 0, half, 0
    left_rev, right_rev, dst_rev = half - 1, length - 1, length - 1
    states = []
    for _ in range(half):
        states.append((left, right, left_rev, right_rev))
        left, right, dst = merge_up(memory, trace, less, left, right, dst, dst_base=dst_base)
        left_rev, right_rev, dst_rev = merge_down(memory, trace, less, left_rev, right_rev, dst_rev,
                                                  dst_base=dst_base)
    left_end, right_end = left_rev + 1, right_rev + 1
    center = None
    if length % 2:
        left_nonempty = left < left_end
        last_src = left if left_nonempty else right
        center = ("left" if left_nonempty else "right", left, right, left_end, right_end, last_src)
        copy(memory, trace, 1034, ("D", last_src), ("V", dst_base + dst))
        left += left_nonempty
        right += not left_nonempty
    ok = left == left_end and right == right_end
    return {"states": states, "ends": (left, right, left_end, right_end), "center": center, "ok": ok}


def small_sort(v, start, length):
    """Actual entry on S = v[start..start+length) with a separate D48, 2 <= length < 16."""
    assert 2 <= length < 16 and SCRATCH >= length + 16
    memory = Memory(v)
    trace = Trace()
    less = make_less(trace)
    half = length // 2
    if length >= 8:
        trace.presort = (310, 311)
        sort4_stable(memory, trace, less, start, 0)
        sort4_stable(memory, trace, less, start + half, half)
        presorted = 4
    else:
        trace.presort = (315, 316)
        copy(memory, trace, 315, ("V", start), ("D", 0))
        copy(memory, trace, 316, ("V", start + half), ("D", half))
        presorted = 1
    for offset in (0, half):
        desired = half if offset == 0 else length - half
        for i in range(presorted, desired):
            copy(memory, trace, 329, ("V", start + offset + i), ("D", offset + i))
            insert_tail(memory, trace, less, offset, offset + i)
    merge = bidirectional_merge(memory, trace, less, length, start)
    assert merge["ok"], "panic_on_ord_violation"
    return memory.arrays["V"], trace, merge, memory

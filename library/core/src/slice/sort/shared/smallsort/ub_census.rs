//! Controls for the UB-class census of the SmallSort harnesses.
//!
//! Only the census overlay commit carries this module; the pr752 branch never does. The census
//! control jobs select these roots by exact name, so they never run with the ordinary harnesses.
//! Each class has one positive root and one mutant on the same real SmallSort route. The two roots
//! differ only in the marked statement, so with the census flag the mutant must fail at its marked
//! read and the positive root must not. With the organizer flags both roots must pass.
//!
//! - Value validity (`-Z valid-value-checks`): the stable route on nine `char`s, then a raw
//!   surrogate write into the first output slot before a typed read. The body is the REV2 FIX7
//!   control (`validity_main::stable_char_n09_body`), unchanged apart from cover labels.
//! - Initialization (`-Z uninit-checks`): the real `bidirectional_merge` writes four `u8`s into a
//!   scratch buffer allocated as in `small_sort_general`, then a typed read of the last written
//!   slot or of the first slot the merge never writes.

use super::{StableSmallSortTypeImpl, bidirectional_merge};
use crate::hint::black_box;
use crate::mem::MaybeUninit;
use crate::{kani, ptr};

fn char_less(a: &char, b: &char) -> bool {
    a < b
}

fn u8_less(a: &u8, b: &u8) -> bool {
    a < b
}

// Ranked inputs. The route observes its keys only through the comparator and moves whole
// elements, so N values below N reach every weak order of length N, ties included.
fn ranked_chars<const N: usize>() -> [char; N] {
    let values: [char; N] = kani::any();
    for i in 0..N {
        kani::assume((values[i] as u32) < N as u32);
    }
    values
}

fn valid_char_stable_n09_body<const CORRUPT_OUTPUT: bool>() {
    const N: usize = 9;
    const SCRATCH: usize = N + 16;
    let original: [char; N] = ranked_chars();
    let mut values = original;
    let mut scratch = [MaybeUninit::<char>::uninit(); SCRATCH];
    let mut less = char_less;

    kani::cover(original[0] != original[8], "ub_census valid: nontrivial input");
    <char as StableSmallSortTypeImpl>::small_sort(&mut values, &mut scratch, &mut less);
    kani::cover(true, "ub_census valid: normal return after two sort4, tail insertion, odd merge");

    // Taken while every element is a valid char; the read below goes through this pointer.
    let values_ptr = values.as_mut_ptr();
    if CORRUPT_OUTPUT {
        let bits = 0xD800_u32.to_ne_bytes();
        // SAFETY: the destination is one live, aligned char slot; byte writes intentionally avoid
        // forming or reading a char reference while replacing its representation.
        unsafe {
            ptr::copy_nonoverlapping(bits.as_ptr(), values_ptr.cast::<u8>(), bits.len());
        }
        kani::cover(
            true,
            "ub_census valid mutant: raw surrogate write completed before typed read",
        );
    } else {
        kani::cover(true, "ub_census valid: original output ready for typed read");
    }

    // SAFETY: this is the explicit typed consumer read after the actual stable route. In the
    // mutant, the preceding raw write intentionally makes this char representation invalid.
    let first = unsafe { *values_ptr }; // ub-census-read: valid
    black_box(first);
    kani::cover(true, "ub_census valid: typed output read reached");
}

/// Positive root of the value-validity control.
#[kani::proof]
#[kani::unwind(96)]
fn valid_char_stable_n09() {
    valid_char_stable_n09_body::<false>();
}

/// Value-validity mutant: a surrogate code point in the first output slot before a typed read.
#[kani::proof]
#[kani::unwind(96)]
fn valid_char_stable_n09_corrupt() {
    valid_char_stable_n09_body::<true>();
}

fn uninit_merge_scratch_u8_n04_body<const READ_UNWRITTEN: bool>() {
    const N: usize = 4;
    const SCRATCH: usize = N + 4;
    let input: [u8; N] = kani::any();
    // Two sorted halves, so the merge consumes its input exactly once and returns normally.
    kani::assume(input[0] <= input[1] && input[2] <= input[3]);
    let mut less = u8_less;
    // Scratch allocated as in `small_sort_general`: one uninitialized array viewed as elements.
    let mut scratch = MaybeUninit::<[u8; SCRATCH]>::uninit();
    let dst = scratch.as_mut_ptr().cast::<u8>();

    kani::cover(input[1] > input[2], "ub_census uninit: halves interleave");
    // SAFETY: the source is four initialized u8s in a separate live array, `dst` is valid for
    // eight writes and does not overlap the source, and both halves are sorted.
    unsafe { bidirectional_merge(&input, dst, &mut less) };
    kani::cover(true, "ub_census uninit: normal return of the merge into scratch");

    // The merge writes exactly `dst[0..N]`; `dst[N]` is never written.
    let index = if READ_UNWRITTEN { N } else { N - 1 };
    // SAFETY: `index < SCRATCH`, so the read is in bounds and aligned. In the mutant, the slot
    // was never written, which is the uninitialized read the census flag must report.
    let value = unsafe { *dst.add(index) }; // ub-census-read: uninit
    black_box(value);
    kani::cover(true, "ub_census uninit: typed scratch read reached");
}

/// Positive root of the initialization control.
#[kani::proof]
#[kani::unwind(8)]
fn uninit_merge_scratch_u8_n04() {
    uninit_merge_scratch_u8_n04_body::<false>();
}

/// Initialization mutant: a typed read of a scratch slot the merge never writes.
#[kani::proof]
#[kani::unwind(8)]
fn uninit_merge_scratch_u8_n04_unwritten() {
    uninit_merge_scratch_u8_n04_body::<true>();
}

// Value validity on the network route with a merge (kani#5233). Appended after the controls above,
// which keep their text and line numbers; new paths are written out instead of added to the
// imports at the top.
//
// `small_sort_network` on 18 `NonZeroU8`s sorts both nine-element halves, takes its merge scratch
// as `stack_array.as_mut_ptr() as *mut T` (the cast of kani#5233, reported as an unsupported
// mutable cast before kani#5235), merges into it and copies back. The output pointer below is
// taken with the same array-to-element cast. The mutant writes a zero byte into the first output
// slot through that pointer before the typed read, so with `-Z valid-value-checks` it must fail
// at the marked read and the positive root must not. With the organizer flags both roots pass.

fn nonzero_less(a: &crate::num::NonZeroU8, b: &crate::num::NonZeroU8) -> bool {
    a < b
}

// Ranked inputs as for the chars: N values in 1..=N reach every weak order of length N.
fn ranked_nonzero<const N: usize>() -> [crate::num::NonZeroU8; N] {
    let values: [crate::num::NonZeroU8; N] = kani::any();
    for i in 0..N {
        kani::assume(values[i].get() as usize <= N);
    }
    values
}

fn valid_nonzero_network_n18_body<const ZERO_OUTPUT: bool>() {
    const N: usize = 18;
    let original: [crate::num::NonZeroU8; N] = ranked_nonzero();
    let mut values = original;
    let mut less = nonzero_less;

    kani::cover(
        original[17] < original[0],
        "ub_census nonzero: right last element precedes left first element",
    );
    super::small_sort_network(&mut values, &mut less);
    kani::cover(true, "ub_census nonzero: both sort9 halves, merge through scratch, copy-back");

    // Taken while every element is a valid NonZeroU8; the read below goes through this pointer.
    let values_ptr = (&raw mut values) as *mut crate::num::NonZeroU8;
    if ZERO_OUTPUT {
        // SAFETY: the destination is the first byte of one live, aligned NonZeroU8 slot; a byte
        // write intentionally avoids forming or reading a NonZeroU8 while replacing its value.
        unsafe { values_ptr.cast::<u8>().write(0) };
        kani::cover(true, "ub_census nonzero mutant: zero byte written before typed read");
    } else {
        kani::cover(true, "ub_census nonzero: original output ready for typed read");
    }

    // SAFETY: this is the explicit typed consumer read after the actual network route. In the
    // mutant, the preceding byte write intentionally makes this NonZeroU8 representation invalid.
    let first = unsafe { *values_ptr }; // ub-census-read: nonzero
    black_box(first);
    kani::cover(true, "ub_census nonzero: typed output read reached");
}

/// Positive root of the network value-validity control (kani#5233 route).
#[kani::proof]
#[kani::unwind(96)]
fn valid_nonzero_network_n18() {
    valid_nonzero_network_n18_body::<false>();
}

/// Network value-validity mutant: a zero byte in the first output slot before a typed read.
#[kani::proof]
#[kani::unwind(96)]
fn valid_nonzero_network_n18_zero() {
    valid_nonzero_network_n18_body::<true>();
}

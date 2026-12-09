// Copyright Kani Contributors
// SPDX-License-Identifier: Apache-2.0 OR MIT

use std::mem::MaybeUninit;

fn less(left: &u8, right: &u8) -> bool {
    left < right
}

fn greater(left: &u8, right: &u8) -> bool {
    left > right
}

#[inline(never)]
fn invoke_plain(cmp: fn(&u8, &u8) -> bool) -> bool {
    cmp(&1, &2)
}

#[kani::proof]
fn plain_reaches_assertion() {
    let cmp: fn(&u8, &u8) -> bool = if kani::any() { less } else { greater };
    assert!(!invoke_plain(cmp), "nobarrier_plain_result"); // expect-plain-assertion
}

union Value {
    byte: u8,
    word: u16,
}

fn seven(_: Value) -> u8 {
    7
}

fn eight(_: Value) -> u8 {
    8
}

#[inline(never)]
fn invoke_union(call: fn(Value) -> u8, value: Value) -> u8 {
    call(value) // expect-union-barrier
}

#[kani::proof]
fn union_keeps_barrier() {
    let call: fn(Value) -> u8 = if kani::any() { seven } else { eight };
    assert!(matches!(invoke_union(call, Value { word: 0 }), 7 | 8));
}

type OptionalByte = Option<MaybeUninit<u8>>;

fn optional_seven(_: OptionalByte) -> u8 {
    7
}

fn optional_eight(_: OptionalByte) -> u8 {
    8
}

#[inline(never)]
fn invoke_optional(call: fn(OptionalByte) -> u8, value: OptionalByte) -> u8 {
    call(value) // expect-enum-union-barrier
}

#[kani::proof]
fn union_in_enum_keeps_barrier() {
    let call: fn(OptionalByte) -> u8 = if kani::any() { optional_seven } else { optional_eight };
    assert!(matches!(invoke_optional(call, Some(MaybeUninit::new(0))), 7 | 8));
}

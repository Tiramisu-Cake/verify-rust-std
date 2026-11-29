#!/bin/bash
# usage: workspace.sh OUT TRIGGER  -> fresh depth-2 control (trigger), std (dab03cf510) and tool (9834c96ce9)
set -eu
OUT=$1 TRIG=$2
W=$(mktemp -d "$OUT/ws.XXXX")
git init -q "$W/control" && git -C "$W/control" fetch -q --depth 2 file://${CONTROL_REPO:-/root/kani-rev2-gen-stable-n6-n8-s4-control-w11} "$TRIG" && git -C "$W/control" checkout -q --detach FETCH_HEAD
git init -q "$W/std" && git -C "$W/std" fetch -q --depth 2 file://${STD_REPO:-/root/verify-rust-std-rev2-gen-stable-n6-n8-s4-w11} dab03cf510df5c35141cde49f1368b1242f5035e && git -C "$W/std" checkout -q --detach FETCH_HEAD
git init -q "$W/tool" && git -C "$W/tool" fetch -q --depth 2 file://${CONTROL_REPO:-/root/kani-rev2-gen-stable-n6-n8-s4-control-w11} 9834c96ce90ff57d8495416530b080dc3d52ce25 && git -C "$W/tool" checkout -q --detach FETCH_HEAD
mkdir -p "$W/tmp"
echo "$W"

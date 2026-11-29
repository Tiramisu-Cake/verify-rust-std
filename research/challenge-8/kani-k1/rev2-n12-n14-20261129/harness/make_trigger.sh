#!/bin/bash
# usage: make_trigger.sh CONTROL_WORKTREE TRIGGER_DIR LABEL
# Detached review-only trigger: the tree of the Control HEAD with sole parent 467af9cb8d, made by commit-tree in a
# separate clone (no push).
set -eu
C=$1 T=$2 LABEL=$3
PARENT=467af9cb8dba0e3be78a8d7d07672a1943c4806b
HEAD_SHA=$(git -C "$C" rev-parse HEAD); TREE=$(git -C "$C" rev-parse HEAD^{tree})
[ -d "$T/control/.git" ] || { mkdir -p "$T" && git clone -q --no-checkout "$C" "$T/control"; }
git -C "$T/control" fetch -q "$C" "$HEAD_SHA"
git -C "$T/control" cat-file -e "$PARENT^{commit}"
SHA=$(git -C "$T/control" -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com commit-tree "$TREE" -p "$PARENT" \
  -m "[skip ci] REV2 N12-N14 review trigger${LABEL}: control ${HEAD_SHA:0:10}, tree ${TREE:0:10}" \
  -m "Review-only detached trigger with the Control tree and sole parent ${PARENT:0:10}. Not for dispatch.")
git -C "$T/control" checkout -q --detach "$SHA"
git -C "$T/control" log -1 --format='%H %T %P'

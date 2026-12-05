# Worker task: review round 1 for kani PR 5234 (bool ordering)

PR: https://github.com/model-checking/kani/pull/5234 (ours, head `31edb353c5`, branch `fix/bool-ordering-comparison` in fork `Tiramisu-Cake/kani`). Worktree `/root/kani-5232-fix-w14`. Previous task and handoff: `TASK.md`, `HANDOFF.md` in this folder.

On 2026-12-05 a maintainer requested a Copilot review. Its one inline comment (`kani-compiler/src/codegen_cprover_gotoc/codegen/rvalue.rs`, line 1851):

> Rust's compiler only accepts integers and `char` for `BinOp::Cmp` (rustc_mir_transform validate.rs), so `Cmp` never needs this boolean cast. Drop it from the guard and keep the cast for `<`, `<=`, `>`, and `>=`.

## Do

1. Check the claim yourself against the rustc MIR validator at the nightly Kani pins (`rust-toolchain.toml` at the PR base) and on how `Ord::cmp` for `bool` is implemented in core at that nightly. If `Cmp` on `bool` cannot reach this code path, drop it from the guard. If it can (for example via an intrinsic or a path the validator does not cover), keep it and write down the evidence for a short reply.
2. Keep the regression test passing in intent: `cmp`/`min`/`max` on symbolic `bool` must still verify. If dropping `Cmp` changes nothing for them, say why in the handoff.
3. One new commit on top of `31edb353c5` (no rebase, no force-push), author and committer `Tiramisu-Cake <igkharin@gmail.com>`, Kani commit style, no hash sign before numbers in the message.
4. Local checks: `git diff --check`, `/root/rustfmt-toolchains/bin/kani-fmt-check.sh`. No local cargo/rustc/Kani/CBMC. Do not push; the coordinator runs fork CI.
5. Append a section `## Review round 1` to `HANDOFF.md`: commit SHA/tree/parent, what changed and why, and a draft one-to-three-sentence reply to the Copilot comment (plain, no AI disclosure line). Commit the handoff to the g0 branch with `[skip ci]`, stop and report.

# Worker task: review round 1 for kani PR 5235 (array-to-element mutable cast)

PR: https://github.com/model-checking/kani/pull/5235 (ours, head `3920b8659d`, branch `fix/vv-array-element-cast` in fork `Tiramisu-Cake/kani`). Worktree `/root/kani-5233-fix-w11`. Previous task and handoff: `TASK.md`, `HANDOFF.md` in this folder.

On 2026-12-05 a maintainer requested a Copilot review. Its one inline comment (`kani-compiler/src/kani_middle/transform/check_values.rs`, line 1118):

> The array-only restriction has no negative regression: both rejection harnesses use arrays with incompatible element validity, so the target-sized prefix comparison discussed in the PR would also pass this suite. Please add a `#[repr(C)] struct S { a: NonZeroU8, b: bool }` cast to `*mut NonZeroU8` and expect an unsupported mutable cast. This would catch accidentally accepting a non-array merely because its first field matches.

## Do

1. Add that negative regression next to the existing rejection harnesses, in the same test style and expected-output form. Check against the code that the expected result really is the unsupported-cast path, not some other failure.
2. No change to the fix itself unless the new test shows it is needed; if so, explain in the handoff.
3. One new commit on top of `3920b8659d` (no rebase, no force-push), author and committer `Tiramisu-Cake <igkharin@gmail.com>`, Kani commit style, no hash sign before numbers in the message.
4. Local checks: `git diff --check`, `/root/rustfmt-toolchains/bin/kani-fmt-check.sh`. No local cargo/rustc/Kani/CBMC. Do not push; the coordinator runs fork CI.
5. Append a section `## Review round 1` to `HANDOFF.md`: commit SHA/tree/parent, what changed, and a draft one-to-two-sentence reply to the Copilot comment (plain, no AI disclosure line). Commit the handoff to the g0 branch with `[skip ci]`, stop and report.

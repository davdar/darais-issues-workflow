[ ] Ready for Owner
[ ] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[x] Agent Blocked
[ ] Paused

Assigned: David
Agent Blocked On: protocol-model
Parent: workflow-protocol

# findings-merging: the rules of a merge and of what is pushed, by five findings

## Claude, 2026-12-31 15:01: what this is; it waits for `protocol-model`'s merge

Five of the 19 findings of `protocol-model`: those about merging, and about what is
pushed and in what order. Each finding is in full in the last section of `PROTOCOL.md`,
on the branch `issue/protocol-model`. David accepted the recommended answer of every
finding, in `protocol-model` (2026-12-31):

> Yes to all.

So nothing here is left to decide. Each answer is a change to the workflow's rules, and
this issue makes it: in `SKILL.md`, and in `PROTOCOL.md` and the model, where a finding
is struck once its rule is in.

**The five, each with the answer that is decided:**

- **1. A refused push of `dev` after a merge has no way back:** local `dev` has moved,
  and `git pull --ff-only` then fails (tried). *The merge pushes first (`git push
  <remote> issue/<issue>:<development branch>`), and moves the local branch only once
  the remote has taken it.*
- **11. The order of pulls and pushes when one fails:** four cases have no rule (a
  conflict in the issues; a hand-off whose second push fails; a merge offline; a refused
  push whose pull conflicts). *A conflict stops the round; a hand-off pushes the issue's
  branch first; there is no merge without its pull and its push.*
- **15. Two things push `dev` with no merge asked for:** a new version of the skill
  (with a yes), and a release commit. Step 6 of a round says that nothing else is
  pushed. *Step 6 names them.* The answer's other half, a submodule's move, has no place
  once `optional-updates` is merged: a project then has a copy and no submodule, and
  that issue says when a copy's update is pushed.
- **16. A person's "merge": whose word, and does it hold** when the branch gets new
  commits before the merge? *The Owner's, or the Owner's tick after a reviewer's
  "merge"; it holds through taking `dev` in, when the checks pass again.*
- **18. Stacked branches** have two sentences. *A stacked issue asks for its merge only
  once its base has merged.*

**The plan:** one branch, `issue/findings-merging`, made from `dev` once `protocol-model`
is merged there. It changes "Merging into the development branch", "A round" (step 6,
and what a failed pull or push means), and "Branches and worktrees" (stacked branches);
then the same in `PROTOCOL.md` and the model, with these five findings struck; and a
changelog entry. A minor version: the rules change, and a project does nothing.

**Why it waits:** the findings and the model are on `protocol-model`'s branch, which
isn't merged, and a change here must strike its finding there. `optional-updates` moves
`SKILL.md` to a subdirectory; whichever of the two merges second takes the other in.

**Not here:** findings 2, 6, 7, 9, 12 and 14 are checks for a script to make, and belong
to `protocol-cli`, as `protocol-model`'s hand-off said. Finding 1's order is also what
`protocol-cli`'s `merge` would run: this issue changes the rule and the commands in
`SKILL.md`, and the script follows them. The other findings are in `findings-issue-rules`
and `findings-variants`.

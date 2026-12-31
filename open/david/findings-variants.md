[ ] Ready for Owner
[ ] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[x] Agent Blocked
[ ] Paused

Assigned: David
Agent Blocked On: protocol-model
Parent: workflow-protocol

# findings-variants: three findings about the workflow's variants

## Claude, 2026-12-31 15:06: what this is; one question

Three of the 19 findings of `protocol-model`: those about a variant of the workflow (a
setting's value, or a person's `make` target). Each finding is in full in the last
section of `PROTOCOL.md`, on the branch `issue/protocol-model`. David accepted the
recommended answer of every finding, in `protocol-model` (2026-12-31):

> Yes to all.

Each answer is a change to the workflow, and this issue makes it: in `SKILL.md`, in the
`Makefile`, and in `PROTOCOL.md` and the model, where a finding is struck once its
change is in. One answer depends on a fact that only David has, and that is the
question below.

**The three, each with the answer that is decided:**

- **10. The no-remote variants:** the skips hold together, step by step. One combination
  is odd: issues that have a remote, and a development branch that has none, so that a
  merge request names a branch that nobody else can read. *`SKILL.md` says that
  `development.remote: none` is for a project of one person.*
- **17. `make issues-pull` pulls without committing first,** the very case that step 1
  of a round explains is unsafe. *It runs `issues.py commit` first.*
- **19. `worktrees: per-issue`** has one sentence in `SKILL.md`. *It is kept only if a
  project uses it.* Whether one does is the question.

**The plan:** one branch, `issue/findings-variants`, made from `dev` once
`protocol-model` is merged there (the findings and the model are on its branch, and a
change here must strike its finding there). It changes "The development branch and the
release branch" and the `Makefile`'s `issues-pull`, with its test; then `PROTOCOL.md`
and the model; and a changelog entry. Findings 10 and 17 are a minor version.

**Not here:** findings 2, 6, 7, 9, 12 and 14 are checks for a script to make, and belong
to `protocol-cli`. The other findings are in `findings-merging` and
`findings-issue-rules`.

### Question

1. **Does any project of yours, or of anyone you know of, use `worktrees: per-issue`?**
   It is for a setup where an Agent can commit in a worktree that it made itself, which
   Claude Code's sandbox hasn't allowed since November. If none does, I recommend
   removing the setting: every project then works as `temporary` says, and "Branches and
   worktrees" loses its last paragraph. Removing a key from `config.yaml` asks every
   project to delete a line, so it belongs in a major version: I'd put it in 4.0.0, with
   `optional-updates`, which migrates every project anyway. If one does use it, the
   variant stays and gets the rules that it lacks (where its checks run, who removes the
   worktree and when).

---------------------------------------------
RESPONSE FROM DAVID

> ### Question
> 
> 1. **Does any project of yours, or of anyone you know of, use `worktrees: per-issue`?**
>    It is for a setup where an Agent can commit in a worktree that it made itself, which
>    Claude Code's sandbox hasn't allowed since November. If none does, I recommend
>    removing the setting: every project then works as `temporary` says, and "Branches and
>    worktrees" loses its last paragraph. Removing a key from `config.yaml` asks every
>    project to delete a line, so it belongs in a major version: I'd put it in 4.0.0, with
>    `optional-updates`, which migrates every project anyway. If one does use it, the
>    variant stays and gets the rules that it lacks (where its checks run, who removes the
>    worktree and when).

No project uses that setting, so let's rip it out.

---------------------------------------------

## Claude, 2026-12-31 15:53: decided; `worktrees` goes with 4.0.0; it waits for a merge

Your answer, as I've taken it: no project uses `worktrees: per-issue`, so the setting is
removed. Every project then works as `temporary` says today, and "Branches and
worktrees" loses its last paragraph.

**Where it is removed:** on the branch of `optional-updates`, not here. Removing a key
from `config.yaml` asks every project to delete a line, and that branch has 4.0.0's
other changes to the settings and the migration that says what a project does. I add it
there when that issue next comes back to me, and finding 19 is struck there too. This
issue keeps findings 10 and 17, which are a minor version by themselves.

So nothing here is left to decide. The work starts when `protocol-model` is merged (its
merge request is with you): the branch is made from `dev` then, as the plan above says.
Until then this is "Agent Blocked" on it.

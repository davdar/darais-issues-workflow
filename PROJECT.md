# This project's settings for the Darais Issues Workflow

The workflow (`SKILL.md`, in the skill's checkout) refers to these by
name. This project is the skill's own repository: its work is tracked
with the skill itself. Keep this file to these settings: what the project
adds to the workflow goes in `README.md`, beside this file. Everyone who
works in the project shares this file, so nothing in it differs from
person to person: whose checkout one is goes in `ME.md`, beside this
file, which git ignores.

- **The people:** who works in the project. `Name` is how a person is
  named in issues, `Folder` their folder in `open/` (lower case, no
  spaces), and `Agent` the name their agent signs its sections with.

  | Name  | Folder  | Agent  |
  |-------|---------|--------|
  | David | `david` | Claude |

- **The issues directory:** `issues/`, a clone of the project's branch
  `issues`, which each person makes with the skill's `issues-setup.sh`.
  The development branch and the release branch both ignore the folder.
- **The skill's checkout:** `~/.claude/skills/darais-issues-workflow` for
  everyone: a clone of this repository of its own, on the release branch
  (`main`), kept current by a `SessionStart` hook running its
  `update.sh`, as `SKILL.md` says. It is *not* the project's checkout:
  the workflow that tracks this project is the released skill, and the
  project's checkout, on `dev`, is only where the next version is made.
  Its `issues.py` is run as `python3
  ~/.claude/skills/darais-issues-workflow/issues.py`, never as the
  project's own `issues.py`, which is the code being worked on.
- **Workflow version:** `2.9.0`, the version of the skill whose changes
  this project has applied (an Agent updates it, as `SKILL.md` says).
- **The development branch:** `dev`, pushed with `git push origin dev`.
  An Agent merges an issue's branch into it only when a person has
  written "merge" in the issue, as `SKILL.md` says.
- **The release branch:** `main`, which has the latest release, pushed
  with `git push origin main`. Every project that uses the skill pulls
  it, so a push of it reaches them all at their next session. A release
  is cut only when a person asks for it, as the project's `CLAUDE.md`,
  "Releases", says: its steps, and what is pushed.
- **Worktrees:** as `SKILL.md` says: an issue has a branch but no worktree
  of its own; subagents work on it in temporary worktrees that Claude Code
  makes under `.claude/worktrees/`, and the full checks run in
  `.worktrees/<issue>-checks` (git ignores both folders).
- **The full checks:** the tests, `python3 test_issues.py` (about 40
  seconds). Their steps are in `checks.sh`, beside this file, and are run
  with `sh ~/.claude/skills/darais-issues-workflow/full-checks.sh
  <issue>`.
- **Anything else the workflow needs to run here:** in Claude Code's
  sandbox, the tests that need to create a git repository skip
  themselves (one test, as of 2.9.0), so a run there reports `OK
  (skipped=1)`.

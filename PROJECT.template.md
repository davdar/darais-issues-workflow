# This project's settings for the Darais Issues Workflow

The workflow (`SKILL.md`, in the skill's checkout) refers to these by
name. Copy this file to the issues directory as `PROJECT.md` and fill it
in. Keep it to these settings: what the project adds to the workflow goes
in the issues directory's `README.md`. Everyone who works in the project
shares this file, so nothing in it differs from person to person: whose
checkout one is goes in `ME.md`, beside this file, which git ignores.

- **The people:** who works in the project. `Name` is how a person is
  named in issues, `Folder` their folder in `open/` (lower case, no
  spaces), and `Agent` the name their agent signs its sections with.

  | Name     | Folder     | Agent    |
  |----------|------------|----------|
  | `<Name>` | `<folder>` | `Claude` |

- **The issues directory:** `issues/`, <a clone of the project's branch
  `issues`, which each person makes with the skill's `issues-setup.sh` |
  a clone of the branch `issues` of a repository of its own, `<url>`,
  which each person makes with the skill's `issues-setup.sh --from <url>`
  | a repository of its own, with no remote: the folder is the one copy,
  and nothing in it is pulled or pushed>. The folder is ignored <by the
  development branch | in each checkout's `.git/info/exclude`, so that
  the project's repository has no trace of it>.
- **The skill's checkout:** `~/.claude/skills/darais-issues-workflow` for
  everyone: `<a clone of the skill's repository | a symbolic link to a
  clone that the person keeps elsewhere | a link to a git submodule of the
  project, such as submodules/darais-issues-workflow>`, updated by the
  Agent at the start of every round, `<and by a SessionStart hook running
  its update.sh, at a session's start | and by nothing else>`, as
  `SKILL.md` says. Its `issues.py` is run as `python3
  ~/.claude/skills/darais-issues-workflow/issues.py`.
- **Workflow version:** `2.12.0`, the version of the skill whose changes
  this project has applied (an Agent updates it, as `SKILL.md` says).
- **The development branch:** `<main | dev>`, <pulled from and pushed to
  `origin` | pulled from and pushed to the remote `<name>`, not `origin`,
  which has only the release branch | with no remote: it is local, never
  pulled nor pushed>. An issue's branch goes to the same remote, or
  nowhere. An Agent merges an issue's branch into it only when a person
  has written "merge" in the issue, as `SKILL.md` says. <Who else must
  review a merge, if anyone.>
- **The release branch:** <the same branch: the project cuts no releases
  on a branch apart | `<main>`, which has the latest release, pushed with
  `<git push origin main>`. A release is cut only when a person asks for
  it, as `<the project's CLAUDE.md, "Releases">` says: its steps, and
  what is pushed (the branch, a tag)>.
- **Worktrees:** <as `SKILL.md` says: an issue has a branch but no worktree
  of its own; subagents work on it in temporary worktrees that Claude Code
  makes under `.claude/worktrees/`, and the full checks run in
  `.worktrees/<issue>-checks` (git ignores both folders) | one long-lived
  worktree per issue, in `<a folder git ignores>/<issue>`, where the Agent
  can commit in a worktree it made itself>.
- **The full checks:** <the build, the tests, and anything else that must
  pass before an issue closes>. Their steps are in `checks.sh`, beside
  this file, and are run with `sh <path>/full-checks.sh <issue>`.
- **Anything else the workflow needs to run here:** <sandbox rules for its
  commands, ...>, or nothing.

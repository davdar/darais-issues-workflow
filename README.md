# The issues of the Darais Issues Workflow

This branch, `issues`, has the issues of the Darais Issues Workflow's own
repository: the skill's work is tracked with the skill. Each file in
`open/` and `closed/` is one issue, the whole conversation about one
task. `SKILL.md`, on the branch `main`, is the workflow, and `PROJECT.md`,
beside this file, has this project's settings for it.

## What this project adds to the workflow

- **Two copies of the skill, and which is which.** The skill that tracks
  this project is the released one, in
  `~/.claude/skills/darais-issues-workflow` (a clone on `main`). The
  project's checkout, on `dev`, and an issue's branch, have the skill
  being worked on. Every command of the workflow (`issues.py`,
  `full-checks.sh`) is run from the released clone. So a mistake on `dev`
  can't break the tracking of the work that fixes it.
- **An issue's branch never sets a version number.** What it changes for
  the skill's users goes in `CHANGELOG.md`, under the heading `##
  Unreleased` at the top, as an entry like any version's: what changed
  and why, and "What a project does". It leaves alone the version in
  `SKILL.md`, in `PROJECT.template.md` and in the first line of
  `COLLABORATION.template.md`. A release sets the number, for everything
  gathered on `dev` since the last one (the project's `CLAUDE.md`,
  "Releases").
- **Two branches that both add to `## Unreleased`** conflict there when
  `dev` is merged into the later one. That conflict is mechanical: both
  entries are kept.
- **This project applies a release like any other project,** at the
  first session after it: the Agent brings part one of `COLLABORATION.md`
  up to date, on `dev`, and sets the workflow version in `PROJECT.md`, as
  `SKILL.md`, "Keeping this skill current", says. An issue's branch that
  changes `COLLABORATION.template.md` doesn't change `COLLABORATION.md`.

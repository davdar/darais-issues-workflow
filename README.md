# The Darais Issues Workflow

A skill for AI coding agents: Claude Code, and Codex.

People and their AI agents work through a project's tasks asynchronously,
through markdown files in the repository: one per issue, each the whole
conversation about it. Each issue is assigned to a person, its Owner, and
worked on by that person's Agent (usually Claude), in its own branch.
Several people can share a repository this way, and pass an issue to each
other for an answer. The issues are in a branch of their own, `issues`,
and work reaches the development branch only when a person asks for the
merge.

## Two skills, in one repository

- **The starting skill,** `darais-issues-workflow`, is this repository's
  root. A person installs it once, as a clone, and it does one thing: it
  gives a project its copy of the project skill, and hands over to it.
- **The project skill,** `darais-issues-workflow-project`, is the folder
  of that name: the workflow itself, with its scripts. Each project that
  uses the workflow has its own copy of that folder, committed on its
  development branch at `skills/darais-issues-workflow-project/`, so
  everyone who works in the project has the same version, and a new
  version is a commit of the project's.

At the root:

| File                              | What it is                                              |
|-----------------------------------|---------------------------------------------------------|
| `SKILL.md`                        | the starting skill: how a project gets the workflow     |
| `project-setup.sh`                | puts the copy, and the two links to it, in a project    |
| `README.md`                       | this file, for people reading the repository            |
| `update.sh`                       | what is left of the `SessionStart` hook of before 4.0.0 |
| `test_issues.py`                  | the tests of the scripts: `python3 test_issues.py`      |
| `CLAUDE.md`, `COLLABORATION.md`   | this repository's own: how its work is tracked          |
| `darais-issues-workflow-project/` | the project skill, which a project gets a copy of       |

In `darais-issues-workflow-project/`:

| File                        | What it is                                                    |
|-----------------------------|---------------------------------------------------------------|
| `SKILL.md`                  | the workflow, with the skill's front matter                   |
| `README.md`                 | for a project's people: watching, updating, the settings      |
| `CHANGELOG.md`              | what changed between versions, and what a project does        |
| `issues.py`                 | takes, assigns, lists, logs, closes and commits issues        |
| `issues-setup.sh`           | makes a checkout's `issues/`: a clone of the `issues` branch  |
| `config.template.yaml`      | the settings each project fills in, as `issues/config.yaml`   |
| `COLLABORATION.template.md` | the guide for a project's people, as its `COLLABORATION.md`   |
| `checkout.sh`               | brings an issue's checks checkout to its branch               |
| `full-checks.sh`            | runs a project's full checks there, from `issues/config.yaml` |
| `Makefile`                  | `make status`, `watch`, `issues-log`, `issues-pull`, `-push`, |
|                             | `skill-update`                                                |
| `watch.sh`                  | the loop behind `make watch`, which can be run on its own     |

## Installing the starting skill

Clone this repository where your agent finds your own skills. For Claude
Code:

    git clone https://github.com/davdar/darais-issues-workflow \
        ~/.claude/skills/darais-issues-workflow

For Codex, whose documentation gives `$HOME/.agents/skills` as the place
of a person's skills:

    git clone https://github.com/davdar/darais-issues-workflow \
        ~/.agents/skills/darais-issues-workflow

That is the whole installation, and you need it only to start a project,
or to move one that had the workflow before 4.0.0. **Someone who joins a
project that has the workflow installs nothing:** their clone of the
project has the project skill in it, and the project's `COLLABORATION.md`
says what to run.

An agent that is asked to set the workflow up, and given this repository,
does the same: it makes the clone (or, where a sandbox keeps it from
writing there, gives its person the line to run), then reads the clone's
`SKILL.md` as a file and follows it. (A session may not list a skill
that was installed while it ran, until `/reload-skills` or a new
session.)

## Starting a project

**Ask your agent,** in the project: "use the Darais Issues Workflow in
this project". The starting skill's `SKILL.md` has the steps, and says
who does each: it asks you what the project needs to decide (the people,
the branches, where the issues live, how the skill is updated, the full
checks), and there are two commands that you run yourself where your
agent works in a sandbox.

**Or by hand,** from the project's root, on its development branch
(`SKILL.md` has the details of each step):

1. **The copy and the links:**

       sh ~/.claude/skills/darais-issues-workflow/project-setup.sh

   It fetches the latest release, makes
   `skills/darais-issues-workflow-project/` from it, and makes the two
   symbolic links by which agents find the copy as a skill:
   `.claude/skills/darais-issues-workflow-project` (Claude Code) and
   `.agents/skills/darais-issues-workflow-project` (Codex).
2. **Ignore, and commit:** in `.gitignore`, the lines `/issues/`,
   `/.worktrees/` and `/.claude/worktrees/`; then commit that, the copy
   and the two links, and push.
3. **The issues directory:**

       sh skills/darais-issues-workflow-project/issues-setup.sh --new

   (with `--from <url>` for issues in a repository of their own, or
   `--no-remote` for issues that are in the folder alone).
4. **The settings:** fill in `issues/config.yaml`, until
   `python3 skills/darais-issues-workflow-project/issues.py config`
   prints them; write your folder name in `issues/ME.md`; commit and push
   in `issues/`.
5. **Beside the code:** the project's `COLLABORATION.md`, from the copy's
   `COLLABORATION.template.md`; a line in its `CLAUDE.md` that points to
   the skill; and the copy's `Makefile`, or its targets in the project's
   own.

**A project that had the workflow before 4.0.0** is moved to a copy at
its next round ("make progress on issues"): the starting skill sees an
issues directory with no copy beside it, and walks you through the steps
of `darais-issues-workflow-project/CHANGELOG.md`, 4.0.0, with one command
for you to run.

## In a project

What a project's people need is in the project skill's own `README.md`,
which a project has in its copy
(`skills/darais-issues-workflow-project/README.md`):

- **"Watching the issues":** `make status`, `make watch`, `make
  issues-log`.
- **"Working with other people":** assigning, asking and answering, what
  is published and when.
- **"Updating":** the four values of `skill.update`, `make skill-update`,
  and what an Agent does when it takes a new version.
- **"Sandboxes and permissions":** the settings that Claude Code needs
  for the workflow's commands.
- **"Trust":** whose text an Agent follows.

## How the skill itself is improved

An improvement to the skill is an issue of this repository, tracked with
the skill itself (`COLLABORATION.md`). It merges into `dev` with an entry
under "Unreleased" in `darais-issues-workflow-project/CHANGELOG.md`; a
release gives it a version and moves `main` (`CLAUDE.md`, "Releases"),
and each project takes it as its own `skill.update` says. Nobody edits a
project's copy: what should change there is an issue here.

The tests are `python3 test_issues.py`, from the repository's root; they
need `python3` and `git`. Those that need a git repository skip
themselves where none can be made, as in Claude Code's sandbox.

**Trust:** a project's Agents follow the release that the project took
from this repository, so only people you trust should be able to push to
it. The project skill's `README.md` says more ("Trust").

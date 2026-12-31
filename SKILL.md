---
name:
  darais-issues-workflow
description:
  Start a project with the Darais Issues Workflow, in which people and
  their AI agents work through a project's tasks as issue files. Use when
  asked to use, set up or install the Darais Issues Workflow in a project,
  and when asked to "make progress on issues" in a project that has an
  issues/ directory and no skills/darais-issues-workflow-project/ folder.
  In a project that has that folder, use the project's own skill,
  darais-issues-workflow-project, and not this one.
---

# The Darais Issues Workflow: starting a project

The Darais Issues Workflow is a way for people and their AI agents to
work through a project's tasks asynchronously, through issue files in the
repository. It is two skills, in one repository:

- **This one, the *starting skill*,** `darais-issues-workflow`: the root
  of the skill's repository, which a person has as a clone, where their
  agent finds a person's skills (for Claude Code,
  `~/.claude/skills/darais-issues-workflow`). It gives a project its copy
  of the project skill, and has nothing to say after that. It has no
  version of its own: everything that changes from version to version is
  in the project skill.
- **The *project skill*,** `darais-issues-workflow-project`: the folder
  of that name in this clone, which is the workflow itself. Each project
  that uses the workflow has its own copy of that folder, whole, committed
  on its development branch at `skills/darais-issues-workflow-project/`,
  with two symbolic links to it, by which Claude Code and Codex find it as
  a skill.

Here `<clone>` is the folder that this file is in, "the Agent" is the AI
agent that reads this, and "its person" is the person it works for.

**Until version 4.0.0, the file in this place was the workflow itself.**
An Agent that works by that text, in a round whose first step pulled this
clone, finds no version here and no `issues.py` beside this file: its
project is case (b), below.

## Which case this project is

Look in the project's root:

- **(a) It has `skills/darais-issues-workflow-project/`:** nothing here
  applies. Go by that copy's `SKILL.md`: as the skill
  `darais-issues-workflow-project`, if the session lists it; if not, read
  `skills/darais-issues-workflow-project/SKILL.md` as a file, whole, and
  follow it.
- **(b) It has an issues directory** (`issues/config.yaml`, or
  `issues/PROJECT.md` from before version 3.0.0) **and no copy:** it has
  the workflow of before 4.0.0, and is moved to a copy. The steps are in
  `<clone>/darais-issues-workflow-project/CHANGELOG.md`, read once this
  clone is up to date (below): its 4.0.0 entry, and, for a project whose
  version (its `workflow-version`) is older than 3.2.0, the entries from
  that version up to it. The 4.0.0 entry starts with a pull of the
  development branch and of the issues: if a copy or the new `skill`
  settings arrive (`skill.url` and `skill.update` in
  `issues/config.yaml`), someone has moved the project already, and it is
  case (a). Otherwise the Agent shows its person the steps first, as for
  every major version, and does them once they have said yes, and nothing
  else in that round.
- **(c) Neither:** the project is new to the workflow. "Starting a new
  project", below. (A folder `issues/` that is something else is the
  person's to say what to do with, before anything is made.)

## Bringing this clone up to date

The Agent does this first in cases (b) and (c). Three commands, each a
call of its own:

    cd <clone>
    pwd
    git pull --ff-only

then `cd` back to the project. **The Agent pulls only if `pwd` prints the
clone's path:** where the `cd` didn't carry over, the shell is still in
the project, whose own branch the pull would move. Where the pull can't be
run (the `cd` doesn't carry over, or the command is blocked) or fails, the
Agent goes on with the clone as it is, says so, and tries no other form.
(The copy that a project gets is the latest release all the same:
`project-setup.sh` fetches it. Only this file and that script may then be
old.)

## Starting a new project

Each step says who does it. The commands are run from the project's root,
on its development branch.

1. **The Agent asks its person,** before anything is made, and decides
   none of these itself:
   - **the people** who will work in the project: each one's name, their
     folder (lower case, no spaces) and their Agent's name; and which of
     them this checkout's person is;
   - **the development branch,** which work is merged into, and **the
     release branch,** which is the same branch, or one apart that moves
     only when a release is cut; and for each the remote that it is
     pulled from and pushed to (`origin`, another by its name, or `none`);
   - **where the issues live:** in a branch `issues` of the project's
     repository, which is the usual way; in a repository of their own,
     which the person makes, empty, and gives the URL of; or in the
     folder alone, with no remote. And what ignores the folder `issues/`:
     the development branch's `.gitignore`, or each checkout's
     `.git/info/exclude`, for a project that should have no trace of the
     issues;
   - **how the project's copy of the skill is updated,** `skill.update`:
     `every-round-auto` (the Agent looks for a newer release at the start
     of every round, and takes it), `every-round-confirm` (the same look,
     and the Agent takes it once its person has said yes to a summary of
     what it changes), `on-request` (the Agent looks and takes when asked)
     or `manual` (a person takes it, and the Agent never changes the
     copy). The Agent recommends `every-round-confirm`;
   - **the full checks,** which must pass before an issue closes: each
     step's name, the directory that it runs in, and its command line.
2. **The Agent brings this clone up to date,** as above.
3. **The copy and the two links:**

       sh <clone>/project-setup.sh

   It fetches the latest release from the `origin` of this clone (or from
   `--url <url>`), makes `skills/darais-issues-workflow-project/` from it,
   with a file `SOURCE` that says what it is a copy of, and makes the two
   links, `.claude/skills/darais-issues-workflow-project` and
   `.agents/skills/darais-issues-workflow-project`. It commits nothing,
   leaves alone what is there already, and prints what is next. **The
   Agent runs it where it can. In a sandbox that keeps it from writing
   under `.claude/skills/`, or from reaching the remote, its person runs
   it,** in their own terminal, in the project's root: the Agent gives
   them the exact line, with the clone's path written out, such as

       sh ~/.claude/skills/darais-issues-workflow/project-setup.sh

   and waits. It doesn't make the links another way.
4. **The Agent commits the copy and the links on the development branch,**
   with the ignore lines. In `.gitignore`: `/issues/`, `/.worktrees/`
   (the checks checkouts) and `/.claude/worktrees/` (subagents'
   worktrees). (For a project that should have no trace of the issues,
   the three lines go in each checkout's `.git/info/exclude` instead, and
   the commit has no `.gitignore`.) Nothing may ignore the copy or the
   links: `project-setup.sh` prints a note when something does. Then,
   each a command of its own, with the copy's version in the commit's
   name:

       git add skills/darais-issues-workflow-project
       git add .claude/skills/darais-issues-workflow-project
       git add .agents/skills/darais-issues-workflow-project
       git add .gitignore
       git commit -m "darais-issues-workflow: <version>"

   The Agent shows its person the commit, and pushes it once they have
   said yes (`git push <remote> <development branch>`; not where the
   development branch has no remote).
5. **The person makes the issues directory,** in their own terminal (an
   Agent in a sandbox can't: a sandbox may not create a repository):

       sh skills/darais-issues-workflow-project/issues-setup.sh --new

   It starts the branch `issues` in the folder `issues/`, with a
   `.gitignore`, `config.yaml` from the template, `open/unassigned/` and
   `closed/`, and pushes it to the project's `origin`. (A project with no
   remote is set up the same way: the branch is kept in the project's own
   repository.) Its options, by the person's answer in step 1:
   - `--new --from <url>`: the issues in a repository of their own, at
     that URL;
   - `--new --no-remote`: the issues in the folder alone, and nothing
     pushed.
6. **The Agent fills in `issues/config.yaml`** from the answers of step
   1: everything between `<` and `>`, and the steps of the full checks at
   its end. (`issues-setup.sh --new` has filled in where the issues are,
   and the skill's URL. `worktrees` is `temporary`, unless its person
   wants one long-lived worktree for each issue, where an Agent can
   commit in a worktree that it made itself.) It checks the file until
   this prints the settings:

       python3 skills/darais-issues-workflow-project/issues.py config

   What the project has to say in prose (its own conventions for issues,
   how a release is cut, who else reviews a merge) goes in
   `issues/README.md`, if there is any.
7. **The Agent writes `issues/ME.md`:** one line, its person's folder
   name, as step 1 answered it. (git ignores it: each person has their
   own.)
8. **The Agent commits and pushes that in `issues/`:** `git -C issues add
   config.yaml` (and `README.md`), `git -C issues commit`, then `cd
   issues`, `git push origin issues` and `cd ..`, each a command of its
   own; no push where the issues have no remote.
9. **The Agent gives the project its `COLLABORATION.md`,** at the root of
   the development branch, from
   `skills/darais-issues-workflow-project/COLLABORATION.template.md`:
   part one as it is, and part two filled in from `issues/config.yaml`
   and `issues/README.md`. It is what each further person reads to join.
10. **The Agent proposes a line for the project's `CLAUDE.md`** (and its
    `AGENTS.md`, where the project has one), and adds it once its person
    has said yes, such as: "Work is tracked in `issues/` with the Darais
    Issues Workflow: the skill `darais-issues-workflow-project`, which is
    the project's own copy, in `skills/darais-issues-workflow-project/`.
    Read its `SKILL.md`, and `issues/config.yaml` and `issues/README.md`,
    before working on an issue."
11. **The Agent gives the project the `Makefile`'s targets** (`make
    status`, `watch`, `issues-log`, `issues-pull`, `issues-push`,
    `skill-update`): `skills/darais-issues-workflow-project/Makefile`,
    copied to the project's root, or its targets copied into the
    project's own `Makefile`.
12. **The Agent commits steps 9 to 11 on the development branch,** with
    the files staged by name, shows its person the commit, and pushes it
    once they have said yes.

## Handing over

Then the Agent reads `skills/darais-issues-workflow-project/SKILL.md` as a
file, whole, and goes by it: from here on, this file has nothing more to
say in the project.

**The session that set the project up may not list the new skill.**
(Tried: a skill whose folder in `.claude/skills/` was made during a
session was not found by that session. Claude Code's documentation says:
"If a new skill doesn't appear, run `/reload-skills`".) So the Agent
tells its person that a new session, or `/reload-skills`, lists
`darais-issues-workflow-project`, and until then works from the file.

## Joining a project that has the workflow

There is nothing to install: a clone of the project has the copy of the
project skill and the two links. The project's `COLLABORATION.md` says
what to run, once per checkout (`issues-setup.sh`, from the copy, and
`issues/ME.md`). This starting skill is for starting a project, and
nobody needs it to work in one.

## A person who had the workflow before 4.0.0

Until 4.0.0 this clone was the skill of every project of a person's, kept
current by their Agent's pull and by a `SessionStart` hook. Once every
project of theirs has its copy, two of their own settings can go, in
`~/.claude/settings.json`: the `SessionStart` hook that runs this clone's
`update.sh`, and the clone's entry in
`permissions.additionalDirectories`. (`update.sh` is still here so that a
hook that is still set up doesn't fail: it prints a line that says to
remove the hook.) The settings are the person's to change: the Agent says
which, and changes none.

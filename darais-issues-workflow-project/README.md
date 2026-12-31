# The Darais Issues Workflow, in a project

This folder is a project's copy of the Darais Issues Workflow: people and
their AI agents work through the project's tasks asynchronously, through
markdown files, one per issue, in a branch of their own, `issues`.
`SKILL.md` is the workflow itself, which an agent reads; the project's
`COLLABORATION.md` is what a person who joins reads first; and this file
is for the project's people, about the tools around it: watching the
issues, updating this copy, and the settings that an agent's commands
need.

The copy is at `skills/darais-issues-workflow-project` in the project,
committed on its development branch, with two symbolic links to it, by
which Claude Code and Codex find it as a skill
(`.claude/skills/darais-issues-workflow-project` and
`.agents/skills/darais-issues-workflow-project`). **Nobody edits it
here:** an improvement to the skill is an issue of the skill's own
repository, whose URL is in the file `SOURCE`, and reaches this project
with a release ("Updating").

| File                        | What it is                                                    |
|-----------------------------|---------------------------------------------------------------|
| `SKILL.md`                  | the workflow, with the skill's front matter                   |
| `README.md`                 | this file                                                     |
| `CHANGELOG.md`              | what changed between versions, and what a project does        |
| `SOURCE`                    | what this copy is of: the URL, the commit, the version, and   |
|                             | each file's hash (in a project's copy only)                   |
| `issues.py`                 | takes, assigns, lists, logs, closes and commits issues        |
| `issues-setup.sh`           | makes a checkout's `issues/`: a clone of the `issues` branch  |
| `config.template.yaml`      | the settings each project fills in, as `issues/config.yaml`   |
| `COLLABORATION.template.md` | the guide for a project's people, as its `COLLABORATION.md`   |
| `checkout.sh`               | brings an issue's checks checkout to its branch               |
| `full-checks.sh`            | runs a project's full checks there, from `issues/config.yaml` |
| `Makefile`                  | `make status`, `watch`, `issues-log`, `issues-pull`, `-push`, |
|                             | `skill-update`                                                |
| `watch.sh`                  | the loop behind `make watch`, which can be run on its own     |

Every command here is run from the project's root.

## Watching the issues

`issues.py list` prints one line per issue (and your `TODO.md`): who it
is assigned to, its status, what it's blocked on, its parent, whether a
response is written in it or awaited, whether it needs you or waits for
someone else, and whether an Agent holds its lock. The lines come in
sections, each under its header: "Blocked on Me" (other people's issues
that need you), "My Issues" (with your `TODO` first), "Unassigned", and
"Other People's Issues" (those that don't need you); within a section
they are sorted by status. It reads local files only, and never fetches
or pulls: what others pushed shows after your next pull.
`Makefile` wraps it, for a person following the work; copy it to the
project's root (or its targets into the project's own `Makefile`). Its
`ISSUES_SKILL` is this folder, `skills/darais-issues-workflow-project`:

- **`make status`** prints the list once, each status in bold, in its
  own color (`issues.py list --color`): "Ready for Owner" green, "Ready
  for Agent" purple, "Agent Working" yellow, "Owner Blocked" and "Agent
  Blocked" red, "Paused" gray. A section's header is a bar across the
  window, in your terminal's own colors swapped, and the lines of
  "Blocked on Me" are on light yellow.
- **`make watch`** prints it again whenever an issue's file changes, using
  [`entr`](https://eradman.com/entrproject/) (your package manager's
  `entr`), until Ctrl-C. Issues added, assigned and closed are picked up
  as they come and go, and the list is printed again, at the new width,
  when the terminal changes size. A change that comes while the list is
  being printed is answered too (`entr -a`).
  **It prints the list last first** (`issues.py list --reverse`), each
  header still above its section's lines, so that "Blocked on Me" is at
  the bottom of the window, and above it your issues, `TODO` the lowest
  of them. A terminal shows the end of what is printed, and no program
  can scroll it back, so this is what keeps the top of a long list in
  view. Scroll up for the rest.
  `make watch` runs this folder's `watch.sh`, which has the loop, so a
  fix to it reaches the project with the skill's next version. It can be
  run directly too (`--dir` names another issues directory, as for
  `issues.py`):

      sh skills/darais-issues-workflow-project/watch.sh [--dir DIR]

- **`make issues-log`** shows the issues opened and closed, newest
  first, one line each, with the time, the issue's name and its title
  (`issues.py log --color`), in your pager (`$PAGER`, or `less`): for
  finding a past issue whose name you've forgotten. It is made from the
  git history of `issues/`, so there is no file to keep, and an issue
  shows once its file is committed.

## Working with other people

`SKILL.md` has the rules ("The people", "Assignment", "Passing an issue
between people", "Merging into the development branch"), and the project's
`COLLABORATION.md` has them for its people. In short, with `issues.py`
standing for `python3 skills/darais-issues-workflow-project/issues.py`:

- **What needs doing is shared as issues,** never in `TODO.md`, which is
  your own and which git ignores. `issues.py new <issue> --unassigned`
  makes an issue for whoever takes it, and `--for <person>` one for a
  person.
- **Assign an issue to yourself before working on it:** `issues.py assign
  <issue> --sync` pulls, moves the issue to your folder as a commit of
  its own, and pushes. If someone else took it first, it says so and
  leaves the issue with them. (Where the issues have no remote, it only
  moves the issue, as `make issues-push` only commits.)
- **Write only in your own issues,** and in someone else's only when they
  asked you: `issues.py ask <issue> <person> <what for>` leaves a block
  for the person, who writes in it and runs `issues.py answer <issue>`.
- **What you write in `issues/` is published at your Agent's next
  round,** finished or not: a round starts by committing everything you
  changed there, whatever each issue's status (`issues.py commit`, which
  leaves out only an issue an Agent is writing), then pulls and pushes.
  Your Agent still works only on what you've ticked "Ready for Agent",
  so a half-written answer is seen, not acted on. To publish without a
  round, a pause say, `make issues-push` commits the same way and
  pushes; `make issues-pull` pulls. Nothing does them behind your back:
  only a round you started, or the targets you ran.
- **The files an Agent leaves for you to look at,** in
  `issues/mocks/<issue>/`, are shared the same way: a pull brings those of
  every open issue, and a push publishes those of your own issues. They
  aren't in the `issues` branch, but in a ref for each issue, which is
  deleted when the issue closes (`SKILL.md`, "Copies for review").
- **Work reaches the development branch when you write "merge"** in the
  issue, in answer to your Agent's merge request. It never merges unasked.
  Where the project has a release branch apart, work reaches that when
  you ask for a release, which the project's own steps cut.

## Updating

A new version of the skill replaces this folder, whole, as one commit on
the project's development branch, named for the two versions
(`darais-issues-workflow: 4.0.0 → 4.1.0`). So everyone in the project has
the same version, and gets a new one with their next pull of the code.
The releases are the commits of the branch `main` of the skill's
repository. Who looks there for a newer one, and who takes it, is the
project's setting `skill.update`, in `issues/config.yaml`:

- **`every-round-auto`:** your Agent looks at the start of every round
  ("make progress on issues"). If there is a newer release, it takes it
  and applies it without asking, and its report says what changed.
- **`every-round-confirm`:** the same look. If there is a newer release,
  your Agent summarizes what it changes, and asks you. It takes it once
  you say yes; until then each round goes on as before, with a line in
  its report that repeats the offer.
- **`on-request`:** nothing looks. When you tell your Agent "update the
  skill", it looks, takes and applies.
- **`manual`:** your Agent never changes this folder. You take a new
  version yourself, below.

Whatever the setting:

- **A major version is always shown to you first,** and waits for your
  yes. It means that the issues directory must be migrated, once for
  everyone in the project, after the others have pushed their changes to
  issues.
- **`every-round-auto` approves the skill's new versions, and nothing
  else.** It is the one change that an Agent makes to the development
  branch with no issue and no "merge" of yours: no merge of an issue, no
  release, and nothing that an issue asks for is approved by it.
- **Taking a version by hand:**

      make skill-update

  (or `python3 skills/darais-issues-workflow-project/issues.py skill take
  --fetch`). It fetches the skill's latest release, puts it in the place
  of this folder, commits nothing, and prints what is left to do: the
  `git add` and the `git commit`, which you run, and then push the
  development branch. At its next round your Agent finds the copy newer
  than the project's `workflow-version`, shows you what the version asks
  of the project, and applies it once you say yes.
- **What your Agent does when it takes one:** it compares the commit of
  this copy with what the skill's `main` has (`git ls-remote`); fetches
  the newer release (`git fetch <the skill's URL> main`) and reads its
  changelog; replaces this folder (`issues.py skill take FETCH_HEAD`);
  reads the new `SKILL.md`; applies what `CHANGELOG.md` says a project
  does, from the project's version to the new one; brings part one of
  the project's `COLLABORATION.md` up to date; commits all of that on the
  development branch as one commit, and pushes it; then sets
  `workflow-version` in `issues/config.yaml`, and commits and pushes
  that. `SKILL.md`, "Keeping this skill current", has every step.
- **`issues.py skill`** says what this copy is: its version, the commit
  and the URL that it was taken from, the project's `skill.update`, and
  whether a file here was edited. An Agent that finds the copy edited
  tells you, and takes no new version over the edits unless you say so.
- **Several people:** a version is taken and applied once, by whoever's
  Agent (or whoever) pushes it first, and reaches everyone else with
  their next pulls of the code and of the issues.

## Sandboxes and permissions

Claude Code's sandbox and permissions may stop an Agent from reaching a
remote, or from writing where the workflow needs it to. What follows is
what a person's own Claude Code settings need for the workflow's
commands.

- **Some of the workflow's git commands can't run in the sandbox:** it
  can't reach SSH remotes or the SSH agent (`git pull`, `git push`, `git
  fetch`, `git ls-remote`), and `git worktree` and `git branch -d` write
  under `.git/` where it doesn't allow them. Exclude them from the
  sandbox, and allow them, since an excluded command runs outside the
  sandbox, where `autoAllowBashIfSandboxed` doesn't approve it. (The
  workflow has an Agent push five things, and nothing else: the `issues`
  branch; the issues' mocks (`refs/mocks/<issue>`, deleted when the issue
  closes); an issue's own branch; the development branch, once a person
  has written "merge"; and the development branch with a new version of
  the skill, as the project's `skill.update` allows. A project that cuts
  releases on a branch apart has it push what its own steps say, once a
  person has asked for the release: the release branch, a tag.) In
  `~/.claude/settings.json`:

      "permissions": {
        "allow": [
          "Bash(git branch -d *)", "Bash(git fetch *)", "Bash(git ls-remote *)",
          "Bash(git pull *)", "Bash(git push *)", "Bash(git worktree *)"
        ],
        "deny": [
          "Bash(git push -f*)", "Bash(git push * -f*)", "Bash(git push *--force*)",
          "Bash(git * push -f*)", "Bash(git * push * -f*)", "Bash(git * push *--force*)"
        ]
      },
      "sandbox": {
        "excludedCommands": [
          "git branch -d *", "git fetch *", "git ls-remote *",
          "git pull *", "git push *", "git worktree *"
        ]
      }

  The deny rules keep force pushes out, whichever way they're written.
  `git ls-remote *` and `git fetch *` are also what an Agent's look for a
  newer release of the skill, and its fetch of one, go through
  ("Updating"): `git ls-remote <the skill's URL> refs/heads/main` and
  `git fetch <the skill's URL> main`, each a plain command at the
  project's root.
- **An exclusion matches only a plain command that is the whole call.**
  `git -C <dir> pull`, `cd <dir> && git pull`, a pipe or a chain all stay
  sandboxed, and fail. So the Agent `cd`s into a repository as a command
  of its own, then runs the git command as another. That is also why
  `issues.py` never pulls, fetches or pushes for an Agent: `issues.py
  assign --sync` and `issues.py skill take --fetch` (`make
  skill-update`), which do, are for a person's terminal.
- **Claude can't write under `.claude/skills/`,** which Claude Code
  protects by default. So the project's copy of the skill is a folder of
  its own, `skills/darais-issues-workflow-project`, which an Agent's file
  tools and its sandboxed commands can write like any other folder of the
  project: that is how an Agent takes a new version. What is under
  `.claude/skills/` and `.agents/skills/` is only a symbolic link to the
  folder, which never changes. **The two links are made by a person,**
  once per project, by the `project-setup.sh` of the skill's repository,
  and committed: everyone else gets them with their clone of the project.
- **The copy needs no setting of its own.** It is inside the project, so
  an Agent reads `SKILL.md` and runs `issues.py` there like anything else
  in the project: no entry in `permissions.additionalDirectories`, and
  none under `sandbox.filesystem`.
- **A worktree made with `git worktree add` can't be committed in.** Since
  Claude Code 2.1.323 (November 2026), the sandbox keeps `.git/worktrees/`
  read-only except for worktrees Claude Code made itself, and no setting
  short of turning off its filesystem isolation lifts that. So an issue's
  branch is worked on by subagents started with `isolation: "worktree"`,
  whose worktrees Claude Code makes (under `.claude/worktrees/`), and the
  full checks run in a plain checkout that `checkout.sh` keeps
  (`.worktrees/<issue>-checks`), as `SKILL.md`'s "Branches and worktrees"
  says. `git worktree` is still excluded above, for removing a subagent's
  worktree that outlived it.
- **The sandbox can't create a git repository** inside a project (it may
  not write a new repository's `.git/hooks` or `.git/config`). So
  `issues-setup.sh` is yours to run, once per checkout. An Agent commits,
  pulls and pushes in an `issues/` that exists like in any repository.
- **What a person who had the workflow before 4.0.0 can remove,** once
  every project of theirs has its copy: the `SessionStart` hook that runs
  `update.sh`, in `~/.claude/settings.json`, and the entry for the
  skill's clone in `permissions.additionalDirectories` there. Until
  4.0.0 one clone of the skill, in
  `~/.claude/skills/darais-issues-workflow`, served all of a person's
  projects, and an Agent or the hook pulled it. That clone is now the
  *starting skill*, which sets a project up and is read by nothing after
  that.

**Trust:** an Agent follows what this folder says, so only people you
trust should be able to change it. It changes in two ways. A new version
comes from the skill's repository, at `skill.url`: whoever can push to
its `main` writes what the project's Agents will follow, at once under
`every-round-auto`, and after a person's yes under the other settings. And
whoever can push to the project's development branch can change the
folder itself: such a change shows in the project's history, and
`issues.py skill` says that the copy was edited. The same holds for a
project's issues: an issue's text is instructions to an Agent, and whoever
can push to the project, or to the issues' own repository, can write one.
The workflow limits that (an Agent takes only its own person's issues, and
an issue made for someone else reaches their Agent only once they have
ticked "Ready for Agent" themselves), but doesn't remove it.

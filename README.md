# The Darais Issues Workflow

A Claude Code skill.

People and their AI agents work through a project's tasks asynchronously,
through markdown files in the repository: one per issue, each the whole
conversation about it. Each issue is assigned to a person, its Owner, and
worked on by that person's Agent (usually Claude), in its own branch.
Several people can share a repository this way, and pass an issue to each
other for an answer. The issues are in a branch of their own, `issues`,
and work reaches the development branch only when a person asks for the
merge. `SKILL.md` is the workflow itself, which Claude reads; this file is
for people setting it up. `PROTOCOL.md` is the same workflow as a
protocol, for people who want its states, who may make each transition
and what the project's settings change, with four diagrams (an issue, its
branch, the project's repository, a round); `protocol/` is that protocol
again as a Rust model, which `cargo check` checks for completeness. Where
either differs from `SKILL.md`, `SKILL.md` is right.

| File                        | What it is                                                    |
|-----------------------------|---------------------------------------------------------------|
| `SKILL.md`                  | the workflow, with the skill's front matter                   |
| `PROTOCOL.md`               | the workflow as state machines: who may do what, and when     |
| `protocol/`                 | the same as a Rust model, which is read and never run         |
| `issues.py`                 | takes, assigns, lists, logs, closes and commits issues        |
| `issues-setup.sh`           | makes a checkout's `issues/`: a clone of the `issues` branch  |
| `test_issues.py`            | the tests of both: `python3 test_issues.py`                   |
| `workflow.py`               | runs a step of the workflow, or prints it: `sync`, `publish`  |
| `config.template.yaml`      | the settings each project fills in, as `issues/config.yaml`   |
| `COLLABORATION.template.md` | the guide for a project's people, as its `COLLABORATION.md`   |
| `COLLABORATION.md`          | this repository's own guide: how its work is tracked          |
| `CHANGELOG.md`              | what changed between versions, and how to upgrade             |
| `checkout.sh`               | brings an issue's checks checkout to its branch               |
| `full-checks.sh`            | runs a project's full checks there, from `issues/config.yaml` |
| `update.sh`                 | a `SessionStart` hook that keeps a clone current ("Updating") |
| `Makefile`                  | `make status`, `watch`, `issues-log`, `issues-pull`, `-push`  |
| `watch.sh`                  | the loop behind `make watch`, which can be run on its own     |

## Using it in a project

1. **Check it out where Claude Code finds skills:** a skill is a folder
   in `~/.claude/skills/` (all of your projects) or in a project's
   `.claude/skills/`. The simplest, and what a project's
   `COLLABORATION.md` tells its people:

       git clone <url> ~/.claude/skills/darais-issues-workflow

   Whichever way you choose, the skill is at
   `~/.claude/skills/darais-issues-workflow` for everyone who works in a
   project, so that the project's shared files can name one path.
2. **Or check it out elsewhere, with a symbolic link there,** which
   Claude Code follows. Two reasons to:
   - **You improve the skill with Claude:** Claude can't write under
     `.claude/skills/` (see "Sandboxes and permissions"), so the clone is
     kept in a folder of your own:

         git clone <url> <your folder>/darais-issues-workflow
         ln -s <your folder>/darais-issues-workflow ~/.claude/skills/darais-issues-workflow

   - **The project pins the skill's version, as a submodule:**

         git submodule add -b main <url> submodules/darais-issues-workflow
         ln -s ../../submodules/darais-issues-workflow .claude/skills/darais-issues-workflow

     `-b main` makes `git submodule update --remote` follow `main`, and a
     fresh clone of the project then needs `git submodule update --init`.
     The link is relative, so that it works in every clone.
3. **Create the issues directory.** The issues live in a branch of their
   own, `issues`, and `issues/` is a clone of it inside the project's
   checkout (`SKILL.md`, "Where the issues live"). In the development
   branch's `.gitignore`, ignore `/issues/`, `/.worktrees/` (the checks
   checkouts) and `/.claude/worktrees/` (subagents' worktrees), and commit
   that. (The development branch is the one that work is merged into:
   `main`, or `dev` in a project that keeps `main` for its releases. Such
   a project's release branch ignores `/issues/` too: `SKILL.md`, "The
   development branch and the release branch".) Then, from the project's
   root, in your own terminal:

       sh ~/.claude/skills/darais-issues-workflow/issues-setup.sh --new

   It starts the branch in `issues/`, with a `.gitignore` (`/ME.md`,
   `/TODO.md` and `/locks/`, each person's own, `/mocks/`, which is
   published apart from the branch, and `.DS_Store`, which macOS's Finder
   writes in every folder that it shows), `config.yaml` from the template,
   `open/unassigned/` and `closed/`, and pushes it to the project's
   `origin`. (A project with no remote is set up the same way: the branch
   is kept in the project's own repository, and the issues are pulled and
   pushed between `issues/` and that repository.)
   Two options are for issues that the project's repository shouldn't
   have (`SKILL.md`, "Where the issues live"):
   - **`--new --from <url>`** keeps them in a repository of their own,
     which you've made for them, empty: the branch is pushed there. Each
     further person makes their `issues/` with `--from <url>`.
   - **`--new --no-remote`** keeps them in `issues/` alone, a repository
     with no remote: nothing is pushed, and the folder is the one copy.

   For a project that should have no trace of the issues, put those three
   ignore lines in each checkout's `.git/info/exclude`, in place of the
   `.gitignore`. Then fill in, commit and push (where there is a remote),
   in `issues/`:
   - `config.yaml`: the project's settings, which say who works in it and
     which variant of the workflow it is (`SKILL.md`, "The project's
     settings"). Its comments say what each one is. What is between `<`
     and `>` is for you to fill in: the people, what ignores the folder,
     the development branch and the release branch, each with the remote
     that it is pulled from and pushed to (`origin`, another, or `none`),
     how you have the skill, and the worktrees. `--new` has filled in
     which repository the issues are in. At its end, in comments until you
     write your own, are the steps of the project's full checks, such as

         checks:
           - name: tests
             directory: .
             run: cargo test --workspace

     (a name, a directory of the checkout, and the command to run there).
     `issues.py config` checks the file, says what is wrong with it, or
     prints the settings;
   - optionally `README.md`, for readers of the branch: what the
     directory is, pointing to this skill and to `config.yaml`, and
     whatever the project has to say in prose: what it adds to the
     workflow, such as its own conventions for issues, how a release is
     cut, who else reviews a merge.
4. **Say who you are,** each person in their own checkout: `issues/ME.md`,
   one line, your `folder` in `config.yaml`. `issues.py` makes your
   `issues/TODO.md` when it is missing.
5. **Point the project's `CLAUDE.md` at it,** in a line such as "Work is
   tracked in `issues/` with the Darais Issues Workflow skill; read its
   `SKILL.md`, and `issues/config.yaml` and `issues/README.md`, before
   working on an issue."
6. **Give the project its `COLLABORATION.md`,** at the root of the
   development branch, from `COLLABORATION.template.md`: an Agent fills in
   its second part (`SKILL.md`, "The collaboration guide"). It is what
   each further person reads to join: they get the skill, clone the
   project, and run `issues-setup.sh` (without `--new`, and with `--from
   <url>` where the issues are in a repository of their own) to get their
   own `issues/`.

A project that used a version before 2.0.0 has its issues in its
development branch: `CHANGELOG.md`, 2.0.0, has the steps that move them,
which an Agent does in its first round, with one command for you to run.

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
project's root (or its targets into the project's own `Makefile`), and
change the skill's path in it, `ISSUES_SKILL`, if the skill isn't in
`~/.claude/skills`:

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
  `make watch` runs the skill's `watch.sh`, which has the loop, so a fix
  to it reaches every project with the skill's next pull. It can be run
  directly too, from the project's root (`--dir` names another issues
  directory, as for `issues.py`):

      sh ~/.claude/skills/darais-issues-workflow/watch.sh [--dir DIR]

- **`make issues-log`** shows the issues opened and closed, newest
  first, one line each, with the time, the issue's name and its title
  (`issues.py log --color`), in your pager (`$PAGER`, or `less`): for
  finding a past issue whose name you've forgotten. It is made from the
  git history of `issues/`, so there is no file to keep, and an issue
  shows once its file is committed.

## Working with other people

`SKILL.md` has the rules ("The people", "Assignment", "Passing an issue
between people", "Merging into the development branch"), and a project's
`COLLABORATION.md` has them for its people. In short, with `issues.py`
standing for `python3 ~/.claude/skills/darais-issues-workflow/issues.py`:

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

Each project records the version it has applied (`workflow-version` in
its `config.yaml`), so a clone shared by every project can be updated in
one project's round and still applied in each of the others at theirs:
when `SKILL.md`'s version is newer than the project's, an Agent reads
`CHANGELOG.md` and applies it. A project that several people work in is
migrated once, by one person's Agent, after the others have pushed; an
Agent whose copy of the skill is older than the project's version updates
the skill before working. The checkout itself is kept current by the
Agent, at every round, and by a hook as well, at a session's start, where
you set one up:

- **By the Agent, at the start of every round** ("make progress on
  issues"): for a clone, `cd <checkout>`, `pwd` and `git pull --ff-only`,
  each a command of its own, and the pull only if `pwd` prints the
  clone's path; for a submodule, `git submodule update --remote
  <checkout>`. This is what brings a release to a project: a session can
  last for days and many rounds, and each of them starts from the current
  skill. Claude Code loads a skill's text once in a session, so when the
  pull brings a newer `SKILL.md` than the Agent has read in the session,
  it reads the file again and goes by it. The pull of a clone needs two
  settings of yours, both in "Sandboxes and permissions": the clone as a
  working directory of the session (`permissions.additionalDirectories`),
  so that the Agent's `cd` into it carries over to its next command, and,
  in a sandbox, `git pull *` excluded from it
  (`sandbox.excludedCommands`) and allowed. Where the pull can't be run,
  or fails, the Agent goes on with the checkout as it is, and tells you
  so, with the setting that would allow it.
- **By a hook, at the start of a session** (an addition to the Agent's
  pull, recommended for a clone that every project shares): `update.sh`
  pulls the clone and prints one line, with the skill's version and the
  project's, into the session's context. So a session that runs no round
  has a current checkout too, you see the two versions as it starts, and
  a checkout whose `issues/` isn't made yet is told so. Hooks run outside
  the Bash sandbox, so the pull reaches an SSH remote with your agent. In
  `~/.claude/settings.json` (`startup|resume`, so that `/clear` and
  compaction don't pull again; the timeout keeps an offline start from
  hanging):

      "hooks": {
        "SessionStart": [
          {
            "matcher": "startup|resume",
            "hooks": [
              {
                "type": "command",
                "command": "~/.claude/skills/darais-issues-workflow/update.sh",
                "timeout": 20
              }
            ]
          }
        ]
      }

  In a project that doesn't use the workflow, with neither
  `issues/config.yaml` nor `issues/PROJECT.md`, it prints nothing, so other
  projects' sessions see no line (the pull still happens). In a project
  that hasn't been migrated to 3.0.0, it finds the version in
  `issues/PROJECT.md`. A round doesn't rely on the hook: the Agent pulls
  whether or not the line is there.

An improvement to the skill is an issue of this repository, tracked with
the skill itself (`COLLABORATION.md`). It merges into `dev` with an entry
under "Unreleased" in `CHANGELOG.md`; a release gives it a version and
moves `main`, and each project picks it up at its next round.

## Sandboxes and permissions

Claude Code's sandbox and permissions may stop the Agent from updating
the skill (network access), from running its `issues.py`, or from writing
under `.claude/skills/` (protected by default).

- **Claude can't write under `.claude/skills/`.** That is no trouble for
  using the skill: a clone there is pulled outside the sandbox, by the
  Agent's `git pull`, which is excluded from it (below), and by the hook
  of "Updating". To improve the skill with Claude, keep the clone in a
  folder of your own, with a symbolic link there (step 2 above).
- **Some of the workflow's git commands can't run in the sandbox:** it
  can't reach SSH remotes or the SSH agent (`git pull`, `git push`, `git
  fetch`), and `git worktree` and `git branch -d` write under `.git/`
  where it doesn't allow them. Exclude them from the sandbox, and allow
  them, since an excluded command runs outside the sandbox, where
  `autoAllowBashIfSandboxed` doesn't approve it. (The workflow has an
  Agent push four things, and nothing else: the `issues` branch, the
  issues' mocks (`refs/mocks/<issue>`, deleted when the issue closes), an
  issue's own branch, and, once a person has written "merge", the
  development branch. A project that cuts releases on a branch apart has
  it push what its own steps say, once a person has asked for the
  release: the release branch, a tag.) In `~/.claude/settings.json`:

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

  The deny rules keep force pushes out, whichever way they're written. For
  a submodule checkout, also exclude and allow the update exactly as the
  Agent runs it, such as
  `"git submodule update --remote submodules/darais-issues-workflow"`.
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
- **An exclusion matches only a plain command that is the whole call.**
  `git -C <dir> pull`, `cd <dir> && git pull`, a pipe or a chain all stay
  sandboxed, and fail. So the Agent `cd`s into a repository as a command
  of its own, then runs the git command as another. That is also why
  `issues.py` never pulls or pushes for an Agent: `issues.py assign
  --sync`, which does, is for a person's terminal.
- **The sandbox can't create a git repository** inside a project (it may
  not write a new repository's `.git/hooks` or `.git/config`). So
  `issues-setup.sh` is yours to run, once per checkout, and the tests of
  `test_issues.py` that need a repository skip themselves where none can
  be made. An Agent commits, pulls and pushes in an `issues/` that
  exists like in any repository.
- **The skill's clone must be a working directory of every session,**
  wherever it is. In `~/.claude/settings.json`, for every project, with
  the folder the clone is really in (`<your folder>/darais-issues-workflow`
  for a clone in a folder of your own, behind a symbolic link, as in step
  2 above):

      "permissions": {
        "additionalDirectories": ["~/.claude/skills/darais-issues-workflow"]
      }

  The Agent pulls the clone at the start of every round ("Updating"),
  with `cd <clone>`, `pwd` and `git pull --ff-only`, each a command of
  its own, and a `cd` carries over to the next command only into a
  working directory: anywhere else, the next command runs in the project
  again, `pwd` shows it, and the Agent doesn't pull. A clone in a folder
  of your own is, besides, outside what Claude Code lets a session reach.
  As a working directory it is readable and writable by Claude's file
  tools and by sandboxed commands, so the Agent can read the skill, run
  its `issues.py` with `python3`, and improve the skill and commit there,
  with no `sandbox.filesystem` entries. (A submodule is inside the
  project, and needs none of this.)

**Trust:** an Agent follows what this repository says, in every project
that uses it, so only people you trust should be able to push to it. The
same holds for a project's issues: an issue's text is instructions to an
Agent, and whoever can push to the project, or to the issues' own
repository, can write one. The workflow limits that (an Agent takes only
its own person's issues, and an issue made for someone else reaches their
Agent only once they have ticked "Ready for Agent" themselves), but
doesn't remove it.

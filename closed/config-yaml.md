Assigned: David

# config-yaml: a project's settings in `config.yaml`, in place of `PROJECT.md`

## Claude, 2026-12-30 17:03: the request; it waits for `own-repos-and-remotes`

### The request

David, in `TODO.md` (2026-12-30):

> I want a proper "config file" for this skill. Right now, lots of settings live
> in and are parsed from PROJECT.md. I want all of the appropriate
> configurations to instead live in `config.yaml`. I also want all of the
> settings related to which "variant" of the skill being used to be explicitly
> reflected in this settings file, e.g., what the release, development and
> issues branches are, whether or not they are branches or separate repos, and
> whether or not they are pushed to remote or just purely local. (per the
> `own-repos-and-remotes` issue...).
>
> Let's wait until the `own-repos-and-remotes` issue is finished before working
> on this new feature.

### Where it stands

As asked, this waits: it is "Agent Blocked" on `own-repos-and-remotes`, and nothing is
analyzed or decided here until that issue closes, since that issue settles which variants
there are, and so which settings the file must have.

Noted for then, and not questions yet:

- **What reads `PROJECT.md` today, as code:** `issues.py` reads the table of the people
  (`people()`), and `update.sh` reads the workflow version, with `sed`. `watch.sh` and
  `issues-setup.sh` only name the file. Every other setting (the branches, the skill's
  checkout, the worktrees, the full checks) is prose that an Agent reads.
- **Python's standard library has no YAML parser,** and `update.sh` is a shell script. So
  `config.yaml` means one of: a dependency (PyYAML), which every person who uses the skill
  would have to install; a parser of our own for the small part of YAML that the file uses;
  or another format that Python reads by itself (TOML, since Python 3.11, or JSON). That is
  a decision for David, to be asked with the design.
- **A migration:** every project's `PROJECT.md` would move to the new file, so this is
  likely a major version, with a migration that `CHANGELOG.md` describes.

## Claude, 2026-12-30 17:38: unblocked; a draft of the file, and four questions

`own-repos-and-remotes` is closed (released as 2.10.0), so this is unblocked. Nothing is
built: this is the analysis, with a draft to react to.

### What a project's settings are today (2.10.0)

`PROJECT.md` is prose with values in it. Of its settings, only two are read by code (the
table of the people, by `issues.py`, and the workflow version, by `update.sh`); an Agent
reads the rest and acts on them.

| Setting in `PROJECT.md`   | What it holds                                             |
|---------------------------|-----------------------------------------------------------|
| The people                | a table: name, folder, Agent's name                       |
| The issues directory      | the folder; its repository (the project's, or its own     |
|                           | with a URL, or its own with no remote); how it is ignored |
| The skill's checkout      | where, what kind, and how it is kept current              |
| Workflow version          | a version                                                 |
| The development branch    | its name; its remote (`origin`, another, none); and, in   |
|                           | prose, who else reviews a merge                           |
| The release branch        | the same branch, or its name and how it is pushed; and,   |
|                           | in prose, how a release is cut                            |
| Worktrees                 | temporary ones, or one per issue                          |
| The full checks           | prose; the steps are in `checks.sh`                       |
| Anything else             | prose                                                     |

### A draft, for this project

    workflow-version: 2.10.0

    people:
      - name: David
        folder: david
        agent: Claude

    issues:
      directory: issues
      repository: project      # project | own
      remote: origin           # the remote that issues/ pulls from and pushes to, or none
      ignored-by: gitignore    # gitignore | exclude

    development:
      branch: dev
      remote: origin           # origin | another remote's name | none

    release:
      branch: main             # the development branch's name, when it isn't apart
      remote: origin

    skill:
      checkout: ~/.claude/skills/darais-issues-workflow
      kind: clone              # clone | link | submodule
      updated-by: hook         # hook | agent

    worktrees: temporary       # temporary | per-issue

    checks:
      - name: tests
        directory: .
        run: python3 test_issues.py

A project like the PETs one would differ in three lines: `issues.repository: own` with
`issues.remote: none`, and `development.remote: none`. A project whose issues are in a
repository of their own with a remote also has `issues.url`.

That covers what you listed: which branches the release, development and issues ones are,
whether the issues are a branch or a repository of their own, and what is pushed or local.

### The plan, unless the answers change it

- **The file is `config.yaml`, in the issues directory,** where `PROJECT.md` is: shared by
  everyone, on the `issues` branch. (A new checkout of a project whose issues are in a
  repository of their own still can't read it before it has the clone, as today.)
- **The scripts read it, and refuse what they don't know:** an unknown key, or a value that
  isn't one of a setting's alternatives, stops the script with the line and what is allowed.
- **A major version, 3.0.0,** since every project's issues directory changes: the Agent that
  applies it writes `config.yaml` from the project's `PROJECT.md`, and shows its person. A
  script that finds no `config.yaml` says so, and how to migrate, as 2.0.0's did.

### Questions

1. **The format: YAML, read by a small reader of our own?** Python has no YAML reader of its
   own, and PyYAML isn't installed on this machine. Three ways:
   - **(a) YAML, a subset:** what the draft uses (nested keys, lists of records, plain
     values, comments), read by about a page of our own Python, which refuses anything
     else. No dependency. `update.sh` can still get the version with `sed`.
   - **(b) YAML, all of it, with PyYAML:** everyone who uses the skill installs it.
   - **(c) TOML (`config.toml`):** Python reads it by itself since 3.11 (this machine has
     3.15), so no reader of our own. It isn't what you asked for, and a macOS system
     Python (3.9) can't read it.

   I recommend (a). It is the file you asked for, with no dependency. The cost is a reader
   to keep, and that a YAML feature outside the subset is an error, not silently accepted.
2. **What becomes of `PROJECT.md`?** Its values move to the file. Its prose that is no value
   stays somewhere: who else reviews a merge, how a release is cut, "anything else".
   - **(a) `PROJECT.md` goes away,** and that prose moves to the issues directory's
     `README.md`, which already has "what the project adds to the workflow". Two files
     where there were three.
   - **(b) `PROJECT.md` stays,** for the prose, beside `config.yaml`.

   I recommend (a): with the values gone, what is left of `PROJECT.md` is what `README.md`
   is for.
3. **Do the full checks' steps move into the file,** as in the draft, in place of
   `checks.sh`? I recommend yes: they are configuration, the file then has all of it, and
   `full-checks.sh` reads them from there. The cost is that a step is a command line, no
   longer a line of shell that can use the shell's own syntax (a pipe, a variable), unless
   it names a script.
4. **The draft's names and shape:** is anything missing, wrongly named, or better left out?
   `skill` and `worktrees` are there because `PROJECT.md` has them today; nothing reads
   them but an Agent.

### The order

In `workflow-protocol` I proposed that the protocol's model comes first, since this file's
fields are the model's parameters (its question 5). If you agree there, this issue waits for
`protocol-model`, and your answers here are used then. If not, it can be built now.

---------------------------------------------
RESPONSE FROM DAVID

> ### Questions
> 
> 1. **The format: YAML, read by a small reader of our own?** Python has no YAML reader of its
>    own, and PyYAML isn't installed on this machine. Three ways:
>    - **(a) YAML, a subset:** what the draft uses (nested keys, lists of records, plain
>      values, comments), read by about a page of our own Python, which refuses anything
>      else. No dependency. `update.sh` can still get the version with `sed`.
>    - **(b) YAML, all of it, with PyYAML:** everyone who uses the skill installs it.
>    - **(c) TOML (`config.toml`):** Python reads it by itself since 3.11 (this machine has
>      3.15), so no reader of our own. It isn't what you asked for, and a macOS system
>      Python (3.9) can't read it.
> 
>    I recommend (a). It is the file you asked for, with no dependency. The cost is a reader
>    to keep, and that a YAML feature outside the subset is an error, not silently accepted.

Yes, (a) sounds good.

> 2. **What becomes of `PROJECT.md`?** Its values move to the file. Its prose that is no value
>    stays somewhere: who else reviews a merge, how a release is cut, "anything else".
>    - **(a) `PROJECT.md` goes away,** and that prose moves to the issues directory's
>      `README.md`, which already has "what the project adds to the workflow". Two files
>      where there were three.
>    - **(b) `PROJECT.md` stays,** for the prose, beside `config.yaml`.
> 
>    I recommend (a): with the values gone, what is left of `PROJECT.md` is what `README.md`
>    is for.

Yes, (a).

> 3. **Do the full checks' steps move into the file,** as in the draft, in place of
>    `checks.sh`? I recommend yes: they are configuration, the file then has all of it, and
>    `full-checks.sh` reads them from there. The cost is that a step is a command line, no
>    longer a line of shell that can use the shell's own syntax (a pipe, a variable), unless
>    it names a script.

Yes.

> 4. **The draft's names and shape:** is anything missing, wrongly named, or better left out?
>    `skill` and `worktrees` are there because `PROJECT.md` has them today; nothing reads
>    them but an Agent.

Everything looks good. Go ahead with next steps.

---------------------------------------------

## Claude, 2026-12-31 10:10: built, on `issue/config-yaml`; a merge request

Built as you answered: a YAML subset read by a reader of our own; `PROJECT.md` gone, its
prose to `README.md`; the full checks' steps in the file. The branch is pushed, the full
checks pass, and nothing is merged.

### What the branch changes

- **`config.yaml`, in the issues directory, has the project's settings,** and
  `config.template.yaml` replaces `PROJECT.template.md`. The keys are the draft's:
  `workflow-version`, `people`, `issues`, `development`, `release`, `skill`, `worktrees`,
  `checks`.
- **`issues.py config`** checks the file and prints the settings, one `key: value` a line;
  `issues.py config <key>` prints one value (`config development.branch` prints `dev`), for
  a script or a `Makefile`. A file that is wrong is refused with its line, the key, and what
  the key takes.
- **Every command of `issues.py` reads the file,** for the people, and stops without it,
  with a message that names 3.0.0 and the changelog. `PROJECT.md` is no longer read.
- **`full-checks.sh` takes its steps from `checks`,** and `checks.sh` is gone.
  `update.sh` takes the project's version from `config.yaml` (from `PROJECT.md` still, in a
  project not yet migrated, so that its line still names both versions).
- **`issues-setup.sh --new`** writes `config.yaml` from the template, with what it knows
  filled in (`issues.directory`, `repository`, `remote`, `url`).
- **`SKILL.md`, `README.md`, the collaboration guide's template, the changelog** follow.
  The changelog has how a project is migrated, in seven steps.

The commits (`git log --oneline dev..issue/config-yaml`):

    ea32399 README: when update.sh prints nothing
    82d59dc config.yaml's checks: a step's `<` and `>`, and the issues' remote
    4a3d19f The test of the filled-in template doesn't name the version
    9151054 CLAUDE.md: a release sets the version in config.template.yaml
    a073c07 The changelog: config.yaml, and how a project is migrated
    4da5caf SKILL.md, README.md and the collaboration guide: config.yaml
    a9a6f36 The settings are in config.yaml, and PROJECT.md is no longer read
    601e978 update.sh takes the project's version from config.yaml
    528172f full-checks.sh takes the project's steps from config.yaml
    79b878c issues.py config: the project's settings, from a file config.yaml

The files (`git diff --stat dev...issue/config-yaml`):

    CHANGELOG.md              | 183 +++++++++-
    CLAUDE.md                 |   2 +-
    COLLABORATION.template.md |  19 +-
    PROJECT.template.md       |  57 ---
    README.md                 |  63 ++--
    SKILL.md                  | 286 +++++++++------
    config.template.yaml      |  86 +++++
    full-checks.sh            |  43 ++-
    issues-setup.sh           |  48 ++-
    issues.py                 | 439 +++++++++++++++++++----
    test_issues.py            | 861 ++++++++++++++++++++++++++++++++++++++++++----
    update.sh                 |   9 +-
    watch.sh                  |   8 +-
    13 files changed, 1722 insertions(+), 382 deletions(-)

### The full checks

`full-checks.sh config-yaml`, on `ea32399`: **PASS tests** (269 tests, `OK (skipped=1)`;
the one skipped needs a terminal, which the sandbox has none of). `dev` is contained in the
branch, so this is the commit that `dev` would become. The checks were run by the released
skill's `full-checks.sh` (2.9.0), from `issues/checks.sh`, as this project still has it;
the branch's own `full-checks.sh` is tested by 8 of those tests, and I ran it nowhere else.

### To look at it

In `issues/mocks/config-yaml/`, all from `ea32399`:

- `config.template.yaml`: the template, a copy of the branch's file. Its comments are what
  a person filling it in reads.
- `this-project.config.yaml`: not on the branch. What this project's own file would be
  after its migration, written by me from `issues/PROJECT.md`.
- `config-output.txt`: what the branch's `issues.py config` prints for that file; what it
  prints for two mistakes in it; and what every command says with no `config.yaml`.
- `SKILL.md`: the branch's. "The project's settings" is the section rewritten.
- `CHANGELOG.md`: the branch's. The entry is under `## Unreleased`, with "Migrating to
  config.yaml".
- `README.md`, `COLLABORATION.template.md`: the branch's.
- `branch.diff`: `git diff dev...issue/config-yaml`, whole.

The branch is `issue/config-yaml`, on `origin`.

### What I decided while building, for you to overrule

1. **A step's `run` is a line of shell** (run with `sh -c`, in its directory). In my
   question 3 I had said the cost of moving the steps was that a step could no longer use
   the shell's syntax. That cost turned out not to be needed, so a pipe or a `&&` works as
   it did in `checks.sh`.
2. **No command converts a `PROJECT.md`.** The changelog has a table, setting by setting,
   and an Agent writes the file from it: `PROJECT.md` is prose, and each project's differs.
3. **Without `config.yaml`, every command stops,** `issues.py commit` too. So the
   migration's first step commits its person's changes with plain git, as the changelog
   says.
4. **The reader refuses more than YAML's obvious extras:** anything that a real YAML reader
   would read differently from ours (a tab, a duplicate key, `{`, `[`, `|`, `>`, `&`, `*`,
   `!` or `%` first in a value, a backslash in `"..."`, a `: ` in a plain value). So the
   file means the same to any YAML tool.
5. **A value with both a `<` and a `>` is refused as a placeholder not filled in,** except
   a step's `run`, where they are the shell's.
6. **`issues.remote` is `origin` or `none`,** and `none` is refused with `repository:
   project` (such a folder is a clone, and always has an `origin`).
7. **The template's `checks:` is commented out,** so that a new project has no steps until
   it writes some, and `full-checks.sh` then says that there are none, with status 0.
8. **A folder name with a capital letter is refused** (`SKILL.md` always said "lower
   case"; nothing checked it).

### What it asks of you, beyond "merge"

- **`CLAUDE.md` changes by one line,** in "Releases", step 3. It is this project's
  instructions, so it is yours to allow by name:

      -   - the version in `SKILL.md` and in `PROJECT.template.md`;
      +   - the version in `SKILL.md` and in `config.template.yaml`;

  With your "merge" I take this line as allowed, unless you say otherwise.
- **Its release would be 3.0.0, a major version:** every project's issues directory must
  be migrated, by its Agent, with its person's yes. By `CLAUDE.md` a major release is shown
  to you before it is cut, and "merge" here asks for no release.
- **The order, against `workflow-protocol`.** There you agreed to `protocol-model` first,
  then this. I built this on your "Go ahead with next steps" here, and should have asked
  which you meant. Nothing is lost by it: `protocol-model` started today, and takes these
  keys as its parameters. If the model finds that a key is wrong or missing, changing it
  is cheap before 3.0.0 is released and a migration after. So I recommend: **merge this
  into `dev` now, and release 3.0.0 only once `protocol-model` has been through its
  first review.** `sharing-mocks` is being built on top of this branch, and would go in
  the same release.
- **This project's own migration** comes with the release, like any project's: its
  `config.yaml` (the sample above), `PROJECT.md` and `checks.sh` removed, and two files
  that still name `issues/PROJECT.md` (`CLAUDE.md`, line 4, and `COLLABORATION.md`), which
  I would show you then.

### Not done, and not tested

- **A real project's migration** was not run: the steps are in the changelog, and the
  tests cover what the script does before and after, not an Agent following the steps.
- **`issues-setup.sh --new`** is run whole by the tests, on repositories in a temporary
  folder with a local "remote" (those tests ran here: one test was skipped, and it is not
  one of them). It was not run on a real project, nor against GitHub.
- **A `make watch` that is running** keeps the old script until it is restarted.

## Merge request

`issue/config-yaml` at `ea32399`, into `dev`: the summary, the commits, the files and the
checks are above. To read it: the copies in `issues/mocks/config-yaml/`, then `git diff
dev...issue/config-yaml` (or `branch.diff`).

Answer "merge" to merge it into `dev` (no release), or say what should change first. And:

1. **The release of 3.0.0: after `protocol-model`'s first review, as I recommend, or as
   soon as this is merged?**

---------------------------------------------
RESPONSE FROM DAVID

> 1. **The release of 3.0.0: after `protocol-model`'s first review, as I recommend, or as
>    soon as this is merged?**

Let's release 3.0.0 now, as soon as this issue (`config-yaml`) is merged.

Go ahead and merge, release and close.

---------------------------------------------

## Claude, 2026-12-31 10:41: merged, released as 3.0.0, closed

**Merged:** `dev` moved by a fast-forward to `ea32399`, the commit that the full checks
passed on (`dev` had not moved since), and was pushed. The line of `CLAUDE.md` went with
it, as the merge request said.

**Released, as you asked ("Let's release 3.0.0 now"):** the release commit on `dev` is
`7f65593`, "3.0.0: a project's settings in config.yaml": `## Unreleased` became `## 3.0.0
(2026-12-31)`, and the version is 3.0.0 in `SKILL.md`, in `config.template.yaml`, and in
the first line of `COLLABORATION.template.md`, whose part one changed. The tests at that
commit: 269, `OK (skipped=1)`. Pushed: `dev`, then `main` moved to it by a fast-forward.

**What the release means from now on:**

- **Every project that uses the skill meets 3.0.0 at its next session,** when the hook
  pulls the clone: `issues.py` then stops in an issues directory with no `config.yaml`,
  and the project's Agent shows its person the migration and does nothing else in that
  round, as `SKILL.md` says for a major version.
- **This project too.** Its clone of the skill is still at 2.9.0 in this session, which is
  why this round could go on. Its migration is in `skill-version-here`, where you set the
  order (the update at every round first, then the roll forward). If a new session starts
  before that, its first round will be the migration.

**Closed.** The branch `issue/config-yaml` is deleted here and on `origin`; `dev` has its
commits. `issue/sharing-mocks`, which was stacked on it, takes `dev` in.

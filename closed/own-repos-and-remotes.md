Assigned: David

# The issues in a repository of their own; the development branch with its own remote, or none

Filed from another project of David's, the PETs evaluation guidelines, where this was the
issue `workflow-own-repos`. That project's issues aren't readable from here, so everything
that was decided there is in this text.

From David there (2026-12-23), on where the issues live, having chosen to keep that
project's `issues/` a git repository of its own, with no remote:

> I want (2), but also want to update the skill to allow the issues branch to be a separate
> repo, and also to support that separate repo having its own different remote, or no remote
> at all.

And on the development branch, which is local there (the project's `origin`, Overleaf, hosts
only the release branch):

> I want (1), but also to update the skill to allow for the development branch to be its own
> repo, either with separate remote or no remote, just like I answered in your question about
> the issues branch.

## Claude, 2026-12-30 15:54: the design, as David decided it

David answered every question of the design on 2026-12-30, in `workflow-own-repos`. This
section is the design with his answers folded in. Nothing is built yet, and I have no
question: the issue is ready to work on.

### What the skill has today (2.9.0)

- **The issues are a branch of the project's repository,** always: `SKILL.md`, "Where the
  issues live". `issues-setup.sh` clones from the project's `origin`, or, in a project with
  no remote, from the project's repository itself, which then has the branch as
  `refs/heads/issues`.
- **The issues always have an `origin`** to pull from and push to: a round's step 1, every
  hand-off, `issues.py assign --sync`, and the `Makefile`'s `issues-pull` and `issues-push`.
- **The code is on the project's `origin`,** or the project has no remote at all (2.9.0):
  then every pull and push of the code is skipped, and `issues.py close` leaves out its
  hint to delete the issue's branch on the remote. The test is whether the project's
  repository has an `origin` (`project_has_origin` in `issues.py`).

A project like the PETs one fits neither half. Its repository has an `origin` that must
never get the issues, nor the development branch, nor an issue's branch. Today
`issues-setup.sh` would give its folder that `origin`, and `issues.py close` prints a
deletion on it.

### The decisions

| Question                                          | David's answer (2026-12-30)              |
|---------------------------------------------------|------------------------------------------|
| What "the development branch as its own repo"     | A remote of its own, or none. All the    |
| means                                             | branches stay in one repository on disk. |
| Whether the skill gains "the folder is the one    | Yes, as a kind of project, beside        |
| copy, with no `origin`"                           | 2.9.0's layout, which stays.             |
| The names of `issues-setup.sh`'s new options      | `--from <url>`, and `--new --no-remote`. |
| How the scripts know that the issues have no      | By the folder's repository having no     |
| remote                                            | `origin`. They don't parse `PROJECT.md`. |
| What part one of the collaboration guide says     | The usual layout, plus a short paragraph |
|                                                   | "Where a project differs".               |
| How the skill says where the code is pushed       | One setting, on the development branch:  |
|                                                   | `origin`, another remote, or none.       |

### The design: the issues' repository

`PROJECT.md`'s setting "The issues directory" says which of three kinds the project has:

1. **A branch of the project's repository** (the usual one, unchanged, 2.9.0's case of a
   project with no remote included): the folder is a clone of the project's branch `issues`.
2. **A repository of its own, with a remote:** the folder is a clone of the branch `issues`
   of another repository, whose URL the setting gives. Every command in the folder is as
   today, since inside the folder `origin` is whatever the folder's own repository says.
3. **A repository of its own, with no remote:** the folder is the one copy. Nothing is
   pulled or pushed: a round's step 1 is `issues.py commit` alone, a hand-off is committed
   and not pushed, and assigning is `issues.py assign` alone (with one copy, no two people
   can take one issue at once).

In all three the folder is `issues/`, on a branch `issues`, and every branch that a checkout
is switched to ignores it: by `.gitignore`, or locally by `.git/info/exclude`, for a project
that wants no trace of the issues in its repository.

What changes, by file:

- **`issues-setup.sh`** gets two options, and does what it does today without them:
  - `--from <url>`: clone from `<url>`, not from the project's `origin`. Alone, it makes the
    clone of kind 2; with `--new`, it starts the branch in the folder and pushes it there.
  - `--new --no-remote`: start the repository in the folder with no `origin`, and push
    nothing (kind 3).
- **`Makefile`:** `issues-pull` and `issues-push` skip their `git pull` and `git push` when
  the folder's repository has no `origin`, and say so in a line.
- **`issues.py assign --sync`,** when the folder's repository has no `origin`, does what
  `assign` does, and says that there was nothing to pull or push.
- **`update.sh`** is unchanged. Its line about a missing clone is for kind 1 only: for kind
  2 the hook can't know the URL, and the project's guide says how to set up.
- **`SKILL.md`,** "Where the issues live": the three kinds, in place of "a branch of the
  project's repository"; and, wherever it pulls or pushes the issues, that kind 3 doesn't.
- **`PROJECT.template.md`:** the setting's three alternatives. For kind 2 it records the
  URL, though a new checkout can't read `PROJECT.md` before it has the clone: the person
  gives the URL to the script, and part two of the project's guide tells them.
- **`README.md`,** the setting up: the two options.

### The design: the code's remote

`PROJECT.md`'s setting "The development branch" says where the branch is pulled from and
pushed to, one of:

1. **`origin`** (the usual one, unchanged);
2. **another remote of the project's repository,** by its name: for a project whose `origin`
   has only its release branch;
3. **no remote:** the branch is local.

An issue's branch goes where the development branch goes: to the same remote, or nowhere.
The release branch's remote is the project's own already, in its "pushed with" setting. All
the branches are in one repository on disk, one checkout, since a merge needs them together.

This is independent of the issues' kind. 2.9.0's "project with no remote" is then the usual
kind of issues with a development branch that has no remote, with nothing special about it.

What changes, by file:

- **`SKILL.md`** writes `<remote>` where it has `origin` in the commands for the development
  branch and for an issue's branch, as it writes `<development branch>`, and says once what
  it stands for. Those commands are: `git pull --ff-only origin <development branch>` (a
  round's step 1, and merging), `git push origin <development branch>` (merging), `git push
  origin issue/<issue>` (every hand-off, and after a merge) and `git push origin --delete
  issue/<issue>` (closing). With no remote, each of them is skipped. The rest holds, the
  rules that come from pushing included (an issue's branch is never rebased nor amended), so
  that a project that gets a remote later has nothing to unlearn. 2.9.0's paragraph "A
  project with no remote" is folded into this.
- **`issues.py close`** prints `git push <remote> --delete issue/<issue>` for each remote of
  the project's repository that has the branch (`refs/remotes/<remote>/issue/<issue>`), and
  nothing where none has. This replaces `project_has_origin`.
- **`PROJECT.template.md`:** the setting's three alternatives.

### The design: the collaboration guide

Part one of `COLLABORATION.template.md` keeps describing the usual layout, and gains a short
paragraph, "Where a project differs": the issues may be in a repository of their own, and
the issues or the development branch may have no remote, and part two says which. Part two's
template asks for both, under "Setting up here" and "The branches".

Not part of this: a setting for where a project keeps its guide.

### Tests, and the changelog

- Tests in `test_issues.py` for each script's change: `issues-setup.sh`'s two options (which
  need to create a repository, so they skip themselves in a sandbox, as the others like them
  do), `assign --sync` with no `origin`, `close`'s hint with no remote, one remote and two
  remotes that have the branch, and the `Makefile`'s two targets with no `origin`.
- `CHANGELOG.md`, under `## Unreleased`. What a project does: nothing, unless it is of one
  of the new kinds; then its `PROJECT.md` says so in the skill's words, in "The issues
  directory" and "The development branch", and a copy of the `Makefile` that it changed by
  hand for want of this can be the skill's again. Nothing to migrate.

### Seen along the way

`COLLABORATION.template.md`'s first line names 2.8.0 at version 2.9.0. A release sets that
number (`README.md` here), so the release of 2.9.0 may have missed it, or left it because
part one's text didn't change. `SKILL.md` says that the line names the version the guide was
copied from. Not this issue's to change, since an issue's branch sets no version: for the
next release, or a word from David.

### Afterwards, in the PETs project

Its issue `workflow-own-repos` stays open until the release that has this: then its
`PROJECT.md` says "a repository of its own, with no remote" and "no remote" in the skill's
words, its local `Makefile` is the skill's copy again, and its guide's part one is replaced.

## Claude, 2026-12-30 17:13: built as designed; what differs from the design, and the limits

The design above is built, on `issue/own-repos-and-remotes`, by two subagents (the build,
then five corrections that I asked for after reading the whole diff). Nothing of the design
was left out.

### What was built, by the design's headings

- **The issues' repository:** `issues-setup.sh` has `--from <url>` and `--new --no-remote`
  (and refuses `--no-remote` without `--new`, or with `--from`). `make issues-pull` and `make
  issues-push` say "issues has no `origin`: nothing to pull" (or "push") where the folder's
  repository has no `origin`; the push still commits. `issues.py assign --sync` says the
  same there, and assigns. `update.sh` is unchanged.
- **The code's remote:** `SKILL.md` defines `<remote>` once, in "The development branch and
  the release branch", with 2.9.0's "A project with no remote" folded into it, and uses it in
  every command of the code. `issues.py close` prints the deletion for each remote that has
  the issue's branch (`remotes_with`, which replaces `project_has_origin`).
- **The documents:** `SKILL.md`, "Where the issues live", has the three kinds, and a bullet
  "Issues with no remote"; `PROJECT.template.md` has both settings' three alternatives;
  `COLLABORATION.template.md` has "Where a project differs" at the end of "Where things
  are", and part two asks for both; `README.md`, step 3, has the two options.
- **Tests:** 14 more (196 on `dev`, 210 here), and all of them ran in the sandbox: a test
  that needs a repository makes it in a temporary folder, which the sandbox allows. Not
  tested: a real remote over the network. The tests use local repositories.

### Where it differs from the design: four things, each small

1. **"What a project does"** in the changelog doesn't say "nothing". The design had
   "nothing, unless it is of one of the new kinds", but this change touches part one of the
   guide's template and the `Makefile`'s targets, and `SKILL.md` has every project copy
   those again when a version changes them. The paragraph now says so:

   > What a project does: set the workflow version in its `PROJECT.md`; and on
   > its development branch, so after its person's yes, copy part one of its
   > `COLLABORATION.md` again from the template, which gains "Where a project
   > differs", and take the `Makefile`'s issue targets again, if it has a copy
   > of them. Nothing else, unless it is of one of the new kinds. Then its
   > `PROJECT.md` says so in the skill's words, [...]

2. **A sentence of `SKILL.md` that was already untrue,** in the section this issue rewrites:
   "The project's own repository gets no local branch `issues`". It now adds "(except in a
   project with no remote, whose repository is where the branch is kept)".
3. **A line of `issues.py`'s usage text that isn't this issue's:** the heading `commit` was
   missing there (on `dev` too), so that command's description ran on from `close`'s. This
   branch rewraps the paragraph just above it, so a separate branch for the one line would
   have conflicted with this one. It is added here. Say if you'd rather have it apart.
4. **Three additions to `issues-setup.sh` that the design doesn't name:** a `--from` that
   names a local folder is read from where you run the script; the "no branch `issues`"
   error mentions `--from`; and the note "this branch doesn't ignore the folder" mentions
   `.git/info/exclude`.

### The limits, as designed

- **`issues.py close` knows a remote has the branch by the remote-tracking ref**
  (`refs/remotes/<remote>/issue/<issue>`), as the design says. So a branch that someone else
  deleted on the remote still gets its hint until a `git fetch --prune`, and a checkout
  cloned with `--single-branch`, which keeps no such refs, gets no hint.
- **A project that wants no trace of the issues** still has the `--from` URL in part two of
  its `COLLABORATION.md`, which is in its repository. The design leaves out where a project
  keeps its guide, so this is as it was left.

### One blemish in the history

The first commit (`d1325e6`) has no blank line after its title, so git shows its title and
first paragraph as one long subject. Its content is right. A pushed commit isn't amended, so
it stays.

## Merge request

### What the branch changes

Issues in a repository of their own (with a remote or with none), and a development branch
whose remote is `origin`, another, or none: the scripts, the documents, the templates and
the tests, with the entry under `## Unreleased` in `CHANGELOG.md`. No version number is set.

Its commits (`git log --oneline dev..issue/own-repos-and-remotes`):

    e5bb15a Five corrections to the documents, the Makefile and the usage text
    39a4805 CHANGELOG.md, Unreleased: issues in a repository of their own, and the code's remote
    6bda774 The documents: where the issues' repository is, and the code's remote
    d1325e6 The scripts: issues in a repository of their own, or with no remote, [...]

Its files (`git diff --stat dev...issue/own-repos-and-remotes`):

    CHANGELOG.md              |  73 ++++++++++++
    COLLABORATION.template.md |  23 +++-
    Makefile                  |  16 ++-
    PROJECT.template.md       |  25 +++--
    README.md                 |  42 ++++---
    SKILL.md                  | 221 +++++++++++++++++++++++--------------
    issues-setup.sh           |  85 ++++++++++----
    issues.py                 |  68 ++++++++----
    test_issues.py            | 276 ++++++++++++++++++++++++++++++++++++++++------
    9 files changed, 636 insertions(+), 193 deletions(-)

### The full checks

`full-checks.sh own-repos-and-remotes`, on `e5bb15a`: `PASS tests` (`Ran 210 tests in
41.927s`, `OK (skipped=1)`). The one skipped is an old test that needs a pty, which the
sandbox doesn't give; it is skipped on `dev` too. `dev` hasn't moved since the branch was
made, so `e5bb15a` is the commit that `dev` would become.

### To look at it

In `issues/mocks/own-repos-and-remotes/`, all from the commit `e5bb15a`:

| Copy                        | What it is                                             |
|-----------------------------|--------------------------------------------------------|
| `branch.diff`               | the whole change: `git diff dev...e5bb15a`             |
| `SKILL.md`                  | the branch's `SKILL.md`                                |
| `CHANGELOG.md`              | the branch's `CHANGELOG.md`: the entry is at the top   |
| `PROJECT.template.md`       | the branch's `PROJECT.template.md`                     |
| `COLLABORATION.template.md` | the branch's `COLLABORATION.template.md`               |
| `README.md`                 | the branch's `README.md`                               |

The branch is `issue/own-repos-and-remotes`, pushed, and `git diff
dev...issue/own-repos-and-remotes` shows the same as `branch.diff`.

Answer "merge" to merge it into `dev`, or say what should change first. A merge reaches
`dev` only: your projects get it with the next release, which you ask for by itself.

---------------------------------------------
RESPONSE FROM DAVID

Merge this, then upstream it to the release branch, and then close this issue.

---------------------------------------------

## Claude, 2026-12-30 17:52: merged, released as 2.10.0, and closed

- **Merged into `dev`:** `dev` moved to `e5bb15a` by a fast-forward, the commit that the full
  checks had run on, and was pushed.
- **Released as 2.10.0,** as `CLAUDE.md`, "Releases", says. The number is a minor one: the
  workflow changes, and nothing is to migrate. The release commit, on `dev`, is `a4ba215`
  ("2.10.0: issues in a repository of their own, and the code on any remote or none"): the
  changelog's "Unreleased" is "2.10.0 (2026-12-30)", and the version is set in `SKILL.md`,
  in `PROJECT.template.md` and, since its part one changed, in the first line of
  `COLLABORATION.template.md`. The tests pass at that commit (`Ran 210 tests`, `OK
  (skipped=1)`, the skipped one the old pty test). `main` moved to `a4ba215` by a
  fast-forward, on `origin` and here.
- **What else the release has:** all that `dev` had and `main` lacked, which is also the
  commit that set this repository up to track its own work (`8d7ca6e`: `CLAUDE.md`,
  `COLLABORATION.md`, and `README.md`'s paragraph on how an improvement is published). I
  added a line on that to the changelog's entry. `watch-section-headers` isn't in it: it
  isn't merged.
- **What follows from the release,** and isn't this issue's:
  - Each project applies 2.10.0 at its next session: its workflow version, and, with its
    person's yes, part one of its `COLLABORATION.md` and its copy of the `Makefile`'s
    targets. This project too, at its next session.
  - The PETs project's issue `workflow-own-repos` can now be finished there: its
    `PROJECT.md` in the skill's words, the skill's `Makefile` again, and its guide's part
    one replaced.
  - `config-yaml` was blocked on this issue alone, and is unblocked.
- **Closed,** as asked: the branch `issue/own-repos-and-remotes` is deleted here and on
  `origin`, with its checks checkout and its copies in `mocks/`.

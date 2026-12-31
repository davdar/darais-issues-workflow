---
name:
  darais-issues-workflow-project
description:
  Work through a project's tasks asynchronously through issue files in the
  repository, between Owners (the people issues are assigned to, who direct
  and decide) and their Agents (AI agents who do the work, on a branch per
  issue). Use when asked to "make progress on issues", to work on, file,
  assign, split or close an issue, or to look at TODO.md or the issues
  directory. This is the project's own copy of the workflow, in
  skills/darais-issues-workflow-project: in a project that has it, it is
  the skill to go by.
---

# The Darais Issues Workflow

Version 3.2.0. `CHANGELOG.md`, beside this file, lists what changed
between versions.

This is the *project skill*: each project that uses the workflow has its
own copy of this folder, committed on its development branch, and "beside
this file" means in that folder (see "Keeping this skill current").

A way for people and their AI agents to work through a project's tasks
asynchronously, through files in the repository. Each task is an *issue*,
a markdown file that holds the whole conversation about it. Each issue is
assigned to one person, its Owner, who answers in the file when it suits
them; that person's Agent works on whatever is ready for it, each issue on
its own branch. Several people can work in one repository this way, each
with their own issues, and pass an issue to each other for an answer. The
issues are in a branch of their own, apart from the code, and work reaches
the development branch only when a person asks for the merge.

## Roles

- **An Owner** is the person an issue is assigned to: they direct its work
  and decide. They write requests in their `TODO.md`, answer questions in
  their issues, and say when an issue may be closed.
- **An Agent** is an AI agent, such as Claude, that does the work for one
  person: the person whose checkout it runs in, called *its person* here.
  It turns its person's requests into issues, analyzes and implements
  the issues assigned to them, asks them whatever needs their decision,
  and reports what it did with evidence.

Design decisions are the Owner's: the Agent raises them as questions,
with a recommendation, rather than deciding them itself.

`config.yaml` lists the people, and each one's Agent's name, such as
"David" and "Claude". This file says "the Owner" and "the Agent"
throughout; in an issue's text, the Agent uses the names.

## The project's settings

Each project's settings are in `config.yaml`, in its issues directory.
They say who works in the project, and which variant of this workflow it
is: where its issues are, what its branches are and where they are pushed,
where its copy of this skill is and how that is updated, and what its
full checks run. This file refers to
them by their keys (`development.branch`). `config.template.yaml`, beside
this file, is a template, with a comment on each. All of them are in every
project's file, but for the two that are marked optional:

- **`workflow-version`:** the version of this skill whose changes the
  project has applied, as `2.0.0` (see "Keeping this skill current").
- **`people`:** a record for each person who works in the project, with
  their `name`, their `folder` and their `agent`'s name (see "The
  people").
- **`issues`:** where the issues are (see "Where the issues live"):
  - `directory`: the issues directory, by its path from the project's
    root (usually `issues`). It is for people and Agents to read: the
    scripts find the directory as "The script, and locks" says.
  - `repository`: whose branch the issues are in: `project`, the
    project's repository's, or `own`, that of a repository of their own.
  - `remote`: the remote that the directory is pulled from and pushed to:
    `origin`, the directory's own, or `none`, for a repository of its own
    whose one copy it is. Nothing else, and never `none` with `repository:
    project`, since a clone of the project's branch always has an
    `origin`.
  - `url` (optional): the URL of a repository of their own. It is there
    when `repository` is `own` and `remote` isn't `none`, and only then.
  - `ignored-by`: what ignores the directory: `gitignore`, the
    development branch's `.gitignore`, or `exclude`, each checkout's
    `.git/info/exclude`.
- **`development`:** the development branch: its name, `branch`, and the
  `remote` that it is pulled from and pushed to (`origin`, another by its
  name, or `none`; see "The development branch and the release branch").
- **`release`:** the release branch, in the same way. In a project with no
  release branch apart, it has the development branch's name and remote.
- **`skill`:** the project's copy of this skill (see "Keeping this skill
  current"):
  - `checkout`: the copy's folder, by its path from the project's root:
    `skills/darais-issues-workflow-project`.
  - `url`: the URL of the skill's repository, whose branch `main` has its
    releases.
  - `update`: who looks for a newer release, and who takes it:
    `every-round-auto`, the Agent looks at the start of every round, and
    takes what it finds; `every-round-confirm`, the same look, and the
    Agent takes it once its person has said yes; `on-request`, the Agent
    looks and takes when its person asks; or `manual`, a person takes it,
    and the Agent never changes the copy.
- **`worktrees`:** `temporary`, as "Branches and worktrees" says, or
  `per-issue`, its one long-lived worktree for each issue (whose folder
  goes in the `README.md` below).
- **`checks`** (optional): the full checks, which must pass before an
  issue closes: a record for each step, in the order they are run, with
  its `name` (unique, and the name of its log), the `directory` of the
  checkout that it runs in (`.` is the root), and the command line to
  `run` there, in a shell. With no `checks`, the project has no steps.

**The file is a small part of YAML,** which `issues.py` reads by itself:
blank lines, comments, `key: value` on one line, and under a `key:` either
such lines, indented by two spaces, or a list of records, as `people` is.
There is nothing else: no deeper nesting, no value over several lines, no
`[...]`. Every value is a string. One that has ` #` or `: ` in it, or that
starts with a character that YAML reserves, goes in quotes: `'...'`, or
`"..."` if it has no backslash. There are no escapes.

**The scripts refuse what they don't know:** a line that isn't of that
form, a key that isn't one of these, one that is missing, a value that
isn't one of its alternatives, and one that is still the template's
(`<main | dev>`). They name the line and say what is allowed. `issues.py
config` checks the file and prints the settings, and `issues.py config
<key>` prints one of them.

`config.yaml` is shared by everyone who works in the project, so it holds
nothing that differs from person to person: who a checkout's person is
goes in `ME.md` (see "The people").

`config.yaml` has only values. What a project has to say in prose goes in
the issues directory's `README.md`, if there is any: what it *adds* to the
workflow (its own conventions for issues, such as how measurements are
reported, or which rules of its `CLAUDE.md` apply to issues), and whatever
else the workflow needs to know to run there (who else reviews a merge,
how a release is cut or where that is written, how to run commands in its
sandbox). It points to this skill and to `config.yaml`, then lists these.
The Agent reads both, with this file, before working on an issue.

## The development branch and the release branch

Two of a project's branches have a part in this workflow, and its
`config.yaml` names them (`development.branch` and `release.branch`):

- **The development branch** is where the project's work comes together.
  Every issue's branch is made from it and merged into it, the main
  checkout stays on it, and the files this workflow keeps beside the code
  (the project's copy of this skill and the two links to it,
  `COLLABORATION.md`, the `Makefile`'s targets, the `.gitignore` line for
  the issues directory) are changed there. It is `dev` in one project,
  `future` in another, and `main` in many.
- **The release branch** is where the project's releases are: it has the
  latest one, and moves only when a release is cut. It is `main` in one
  project and `release` in another, and is often the branch that a new
  clone starts on.

A project has them in one of two ways:

- **Apart** (`dev` and `main`, say): work gathers on the development
  branch, and reaches the release branch only when a release is cut. How a
  release is cut is the project's own: the issues directory's `README.md`
  says, or says where it is written (who asks for one, its steps, and what
  is pushed: the release branch, a tag). This workflow has only these
  rules for it:
  - **A release is cut only when a person asks for that release.** "Merge"
    in an issue asks for the merge into the development branch, and never
    for more.
  - **No issue's branch is made from the release branch, nor merged into
    it.** Work reaches it through the development branch, by the
    project's procedure.
  - **The main checkout doesn't leave the development branch for it.**
    What a release changes on the release branch is done by a subagent in
    a temporary worktree, as the work on an issue's branch is (see
    "Branches and worktrees"), and the main session pushes it.
- **As one branch** (`main`, usually): the project cuts no releases, or
  marks them with tags where they are. The one branch is both: it is the
  development branch wherever this file says so, issues merge straight
  into it, and nothing here about a release branch applies.

**This file never means a branch by its name.** "The development branch"
is whichever branch `config.yaml` names. In an issue's text, and in its
replies, the Agent calls the project's branches by their own names (`dev`,
`main`), as it calls the people by theirs.

**Nor does it name the code's remote: `<remote>`, in its commands, is the
one that the development branch is pulled from and pushed to,** which is
`development.remote` in `config.yaml`. An issue's branch goes to the same
remote. The remote is one of:

- **`origin`,** usually;
- **another remote of the project's repository,** by its name: in a
  project whose `origin` has only its release branch, say, and must never
  get the development branch or an issue's;
- **`none`:** the development branch is local, and so is every issue's
  branch. **Each command with `<remote>` in it is then skipped:** the pull
  of the development branch (in a round's step 1, and before a merge), its
  push after a merge or with a new version of this skill, and an issue's
  branch's push (at a hand-off, and after a merge) and its deletion there
  at a close. All else holds: a
  merge waits for a person's "merge" and for the full checks, and an
  issue's branch is still never rebased nor amended, so that a project
  that gets a remote later has nothing to unlearn.

Whichever it is, the project's branches are all in one repository on
disk, the checkout's, since a merge needs them together. The release
branch's remote is the project's own matter, in `release.remote`. And the
code's remote says nothing of the issues', which is `issues.remote` (see
"Where the issues live").

**Every branch that a checkout is switched to ignores the issues
directory, and tracks no file in it.** The issues directory is a clone
inside the checkout, which the development branch ignores (see "Where the
issues live"). Because the folder is ignored, git takes its files for ones
it may replace: switching the main checkout to a branch that still tracks
files there (a release branch that the issues' move to their own branch
hasn't reached, an old line of work) writes that branch's files over the
clone's, with no warning, and switching back deletes them. So the release
branch has the line `/issues/` in its `.gitignore` too (where the
checkout's `.git/info/exclude` has the line instead, that serves every
branch), and no file in the folder. A branch that isn't so is read with
`git show`, or in a worktree, where there is no clone to harm, and the
main checkout is never switched to it. (A file lost this way comes back as
it was last committed, with `git -C issues restore <file>`; what wasn't
committed in it is gone.)

## Keeping this skill current

**Each project has its own copy of this skill, and that is the only
kind.** The copy is a plain folder of files (no clone, no submodule),
committed on the development branch like any other file of the project's,
at `skill.checkout`: `skills/darais-issues-workflow-project`. So everyone
who works in the project has the same version, a clone of the project has
the skill in it, and a new version reaches the project as a commit that
says so. The skill itself lives in a git repository of its own, at
`skill.url`. That repository's branch `main` has the releases and nothing
else: its latest commit is the latest release. (`main`, here, is the
skill's repository's own branch, whatever the project's are called.)

- **`<checkout>`, in this file's commands, is the copy's folder,** by its
  path from the project's root, where the commands are run:

      python3 skills/darais-issues-workflow-project/issues.py list --mine

- **`SOURCE`, a file in the copy, says what it is a copy of:** the URL
  that it was taken from, the commit, the version, and each file's
  SHA-256. `issues.py skill take` writes it, and `issues.py skill` reads
  it (see "The script, and locks").
- **Two symbolic links to the copy,** committed with it, are how an agent
  finds it as a skill: `.claude/skills/darais-issues-workflow-project`
  (Claude Code) and `.agents/skills/darais-issues-workflow-project`
  (Codex), each to `../../skills/darais-issues-workflow-project`. A
  person makes them, once per project, with the `project-setup.sh` of
  the skill's repository: an Agent in a sandbox may not write under
  `.claude/skills/`. For the same reason an Agent names the copy by its
  real path, in its commands and its edits, never by a link's.
- **Nobody edits the copy in a project.** An improvement to the skill is
  an issue of the skill's own repository, and reaches the project with a
  release. `issues.py skill` says whether the copy was edited here, and
  which files. An Agent that finds it edited tells its person, with the
  files, and takes no new version; the round goes on with the copy as it
  is. `skill take --discard-edits` puts a release in the place of the
  edits, and an Agent runs it only on its person's word.

**How the copy is updated is the project's setting, `skill.update`:**

- **`every-round-auto`:** at the start of every round the Agent looks for
  a newer release. If there is one, it takes it and applies it without
  asking, and says what changed in its report.
- **`every-round-confirm`:** the same look. If there is a newer release,
  the Agent summarizes what it changes, from its changelog, and asks its
  person. It takes it once they have said yes. Until then each round goes
  on with the project as it is, and repeats the offer in a line of its
  report.
- **`on-request`:** nothing looks. When its person asks ("update the
  skill"), the Agent looks, takes and applies, as under
  `every-round-auto`.
- **`manual`:** the Agent never changes the copy. A person takes a new
  version, in their own terminal, from the project's root:

      make skill-update

  (which is `python3 <checkout>/issues.py skill take --fetch`), then
  makes the commit that it prints. At its next round the Agent finds the
  copy's version newer than the project's (below), shows its person what
  the version asks of the project, and applies it once they have said
  yes.

Under every one of them, a major version is shown to its person first,
and waits for their yes ("A major version", below). A person's yes, and
their request for an update, are said to the Agent in the session.

**The two versions are compared at every round, whatever the setting:**
the copy's, which is the `version:` line of

    python3 <checkout>/issues.py skill

and the project's, which is `workflow-version` in `config.yaml`: the
version whose changes the project has applied. The Agent compares them in
step 1 of "A round", after the pull of the issues, which brings the
project's version as it is now, and the pull of the development branch,
which brings the copy as anyone else has updated it.

- **They are the same:** there is nothing to apply.
- **The copy's is newer:** a version was taken, and not applied to the
  project. Either a person took it themselves (as under `manual`), or
  another person's Agent has pushed the development branch and not yet
  the issues: so the Agent first pulls the issues again, which may bring
  the project's version up to the copy's. If the copy's is still the
  newer, the Agent applies it ("Taking a release, and applying it",
  below, from its step 2): under `every-round-auto` without asking,
  unless it is a major version; under the other three settings, it first
  shows its person what the version asks of the project, from the
  changelog, and applies it once they have said yes. Until then the round
  goes on with the project as it is.
- **The project's is newer:** this checkout's copy is behind what the
  project has applied. The Agent pulls the development branch again, and
  if the copy is still behind, it stops the round and tells its person:
  the copy's scripts and its text are an older version's than the issues
  directory is laid out for. (Whoever applies a version pushes the
  development branch before the issues, so this is rare.) A command of
  step 1 that stops on a `config.yaml` that it can't read, after the pull
  of the issues, is this case too: the Agent goes on to the pull of the
  development branch, and runs the command again after it.

**A session may have this skill's old text.** A session loads the text of
this file once, and the copy may have changed since: by a pull of the
development branch, or by the Agent's own take. So whenever it has run
`issues.py skill`, the Agent compares the copy's version with the version
of the text that it last read in the session: the text that the session
loaded, or the file, as it read it again since. **If the two differ,**
the Agent reads the whole of `<checkout>/SKILL.md` again, from the file,
before it does anything else in the round: the session's text is another
version's than the copy's, usually an older one's, and invoking the skill
again may give the same text back. The round then goes by the file, which
is what counts. So the file is read again once for each new version, and
not once a round.

**The look for a newer release** comes next in step 1, when `skill.update`
is `every-round-auto` or `every-round-confirm`; and, under every setting
but `manual`, whenever its person asks for an update, after a pull of the
development branch like step 1's. Under `on-request` that is the only
look there is. Under `manual` the Agent makes none: it answers a request
with the command for its person, `make skill-update`. The look is two
commands, each a call of its own, from the project's root:

    python3 <checkout>/issues.py skill
    git ls-remote <skill.url> refs/heads/main

The first prints the commit that the copy is of (its `commit:` line; the
round has run it already, for the two versions), and the second the
commit that the skill's `main` has now. **The same commit: there is
nothing more to do.** A look that can't be run (the command is blocked)
or that fails (offline, say) is said in the round's report, with the
setting that would allow it where one would, as "Blocked commands" says
for any blocked command. The round goes on with the copy as it is, and
the Agent tries no other form.

**Another commit is a newer release.** The Agent fetches it, with a plain
command of its own, so that a sandbox's exclusion lets it reach the
remote, and reads what it is without taking it:

    git fetch <skill.url> main
    git show FETCH_HEAD:darais-issues-workflow-project/CHANGELOG.md

The changelog's first heading has the new version, and its entries from
there down to the project's `workflow-version` (that one not included)
say what changed, and what a project does. (The entries are newest first,
so only the top of the file is read.) Then, by the setting:

- **Under `every-round-auto`,** and whenever its person has asked for
  the update: the Agent takes the release and applies it, and says what
  changed in its report.
- **Under `every-round-confirm`:** the Agent summarizes the release for
  its person, in its reply (what changes in the workflow, what the
  version asks of the project, and what it changes on the development
  branch besides the copy), and asks. It takes it and applies it once
  they have said yes. Until then each round goes on with the project as
  it is, and repeats the offer in a line of its report. A person who
  wants no more offers changes the setting.
- **A major version,** under every setting: the Agent shows its person
  the migration first, and takes the release only once they have said yes
  ("A major version", below).

**`FETCH_HEAD` is what the last fetch or pull in the project brought,**
whatever it was of. So a take that names it follows the fetch of the
skill directly, with no other fetch or pull at the project's root between
them. A take that waited for its person's yes names the commit instead,
by the hash that `git ls-remote` printed: a yes is for the release that
was shown, and the next look finds whatever came after it. (Where the
project's repository no longer has that commit, `skill take` says so, and
the Agent fetches again.)

**Taking a release, and applying it,** in the main checkout, on the
development branch, from the project's root:

1. **Take it:**

       python3 <checkout>/issues.py skill take FETCH_HEAD

   It puts the release's files in the place of the copy's, with a new
   `SOURCE`, and prints the two versions, the files that changed, and the
   commit that is left to make. It commits nothing. It refuses a copy
   that was edited here, an older version than the copy's, and a commit
   that is no release, and then changes nothing.
2. **Read the whole of `<checkout>/SKILL.md` again,** from the file, as
   above: what follows is done by the new text.
3. **Read `<checkout>/CHANGELOG.md`,** from the project's
   `workflow-version` (not included) up to the copy's version: it says
   what each version asks of a project (a new status, a renamed file, a
   changed setting, a migration of the issues directory), which steps 4
   and 5 apply, in the order of the versions.
4. **The development branch's part, in one commit:** the copy, and
   whatever the version changes beside it there, which is part one of the
   project's `COLLABORATION.md`, brought up to date (see "The
   collaboration guide"), the `Makefile`'s targets, where the project has
   copies of them, and what the changelog names. The files are staged by
   name, and the commit is named as `skill take` printed it, with the old
   version and the new; then it is pushed. Each is a command of its own:

       git add <checkout> COLLABORATION.md
       git commit -m "darais-issues-workflow: 4.0.0 → 4.1.0"
       git push <remote> <development branch>

   (The push is skipped where `development.remote` is `none`.)
5. **The issues directory's part,** once that push has gone through: the
   project's `workflow-version`, set to the copy's version, and what the
   changelog asks for in the issues directory. It is committed by name,
   and pushed, as any commit of the Agent's there is (see "Where the
   issues live"). **The development branch goes first,** so that whoever
   sees the new `workflow-version` can get the copy that goes with it.
6. **Tell its person what changed,** in the round's report.

A version that was taken already, and is only to be applied (a person's
own take), starts at step 2. The commit of step 4 then has the copy only
if it isn't committed yet, and there is no such commit when nothing is
left to change on the development branch. The push is made all the same
when the development branch is ahead of its remote by the commit of the
copy, which its person's yes to the version covers.

**A push of the development branch that is refused** means that someone
pushed first: an issue's merge, or the same release, taken by another
person's Agent. The Agent takes its own commit back,

    git reset --keep HEAD~1

(it is unpushed, and the copy is the old one again), pulls the development
branch, and starts again from the two versions and the look: the copy may
be current by then. Nothing in the issues directory was changed yet, by
the order of steps 4 and 5. A commit of its person's own is not the
Agent's to take back: if the pull is no fast-forward because of one, the
Agent says so, and leaves it to them.

**This is the one change that an Agent makes to the development branch
with no issue and no "merge".** The development branch is everyone's, and
every other change reaches it through an issue's branch, once a person has
written "merge" (see "Merging into the development branch"). Here the
project's setting stands in for that. Under `every-round-auto`, the
setting is the project's standing yes to every new version that isn't a
major one. Under the other three, a person has said yes to the version, or
has taken the copy themselves. **The setting approves nothing else:** no
merge, no release, and nothing that an issue asks for. And the commit has
nothing else in it: the copy, and what that version's changelog changes
beside it.

**A major version** (the first number of the new version is greater than
that of the project's `workflow-version`) means that the issues directory
needs migrating, and the changelog says how. Under every setting, the
Agent shows its person the migration, from the changelog that it fetched,
before it takes the release, and takes it only once they have said yes. A
project is migrated once, for everyone who works in it, after the others
have pushed their changes to issues: the Agent asks its person to make
sure of that first. The migration is the only thing done in the round
that applies it. Where a major version was taken already (a person's own
take), the Agent does nothing else in the project until it is applied:
the copy's scripts may refuse the issues directory as it is.

**Several people** work in one project, and each one's Agent may look at
the start of its round. Two Agents that take the same release make the
same commit, and the second one's push of the development branch is
refused: the rule above settles it, and the copy that its pull brings is
current. So a version is applied once, by the Agent whose push went
through, and everyone else gets the copy and the project's new version
with their next pulls.

## Files

In the issues directory:

- `.gitignore`: `/ME.md`, `/TODO.md` and `/locks/`, which are each
  checkout's own, `/mocks/`, which is published apart from the branch, and
  `.DS_Store`, which macOS's Finder writes in every folder that it shows.
- `config.yaml`: the project's settings, and nothing else (see "The
  project's settings"). The steps of the full checks are among them:
  `full-checks.sh`, beside this file, runs them.
- `README.md` (optional): for people reading the repository, what the
  directory is (pointing to this skill and to `config.yaml`), what the
  project adds to the workflow, and what else it has to say in prose.
- `ME.md`: who this checkout's person is (ignored by git).
- `TODO.md`: this person's new requests, not yet issues (ignored by git).
- `open/<folder>/<issue>.md`: an open issue, named in kebab case
  (`check-speed`), in the folder of the person it is assigned to.
- `open/unassigned/<issue>.md`: an open issue assigned to no one.
- `closed/<issue>.md`: a closed one.
- `locks/`: the locks held, one file each (ignored by git).
- `mocks/<issue>/`: files for an issue's Owner to look at: copies of its
  branch's files, and mocks made to ask a question. The branch `issues`
  ignores them: they are published by a ref of their own,
  `refs/mocks/<issue>` (see "Copies for review").

An issue's name is unique across all of these folders, open and closed:
its branch, its lock, and other issues' `Parent:` and `Agent Blocked On:`
lines all use the bare name, and `issues.py` finds an issue by it,
whichever folder it is in.

On the project's development branch, beside the code:

- `skills/darais-issues-workflow-project/`: the project's copy of this
  skill, with its file `SOURCE`, which says what it is a copy of (see
  "Keeping this skill current").
- `.claude/skills/darais-issues-workflow-project` and
  `.agents/skills/darais-issues-workflow-project`: the two symbolic links
  to the copy, by which Claude Code and Codex find it as a skill.
- `COLLABORATION.md`, at the root (see "The collaboration guide"), which
  tells a person who is new to the project how to set this up and how the
  people in it work together.
- The line `/issues/` in `.gitignore` (unless each checkout's
  `.git/info/exclude` has it), and the `Makefile`'s targets for the
  issues, where the project has them.

## Where the issues live

The issues are in a branch of their own, `issues`. It holds the issues
directory's files and nothing else, and shares no history with the code.
The settings under `issues`, in `config.yaml`, say which repository the
branch is in, one of three:

1. **The project's repository** (the usual one; `repository: project`,
   `remote: origin`): the folder is a clone of the project's branch
   `issues`. In a project whose repository has no remote, the folder is a
   clone of that repository itself, which has the branch as
   `refs/heads/issues`, and nobody checks it out there: the issues are
   pulled and pushed as this file says, with no network.
2. **A repository of its own, with a remote** (`repository: own`, `remote:
   origin`): the folder is a clone of the branch `issues` of another
   repository, whose URL is `issues.url`. Every command in the folder is
   the same, since `origin` there is the folder's own, whatever the
   project's is.
3. **A repository of its own, with no remote** (`repository: own`,
   `remote: none`): the folder is the one copy of the issues, and
   **nothing in it is pulled or pushed** ("Issues with no remote", below).

In all three the folder is `issues/`, on a branch `issues`, and no branch
of the code has issue files. The development branch ignores the folder
(`/issues/` in its `.gitignore`), and so does the release branch, where
the project has one apart (see "The development branch and the release
branch"). A project that wants no trace of the issues in its repository
has that line in each checkout's `.git/info/exclude` instead, which git
doesn't share. `issues.ignored-by` says which.

- **The issues directory is a clone of that one branch,** an ordinary
  clone (or, with no remote, an ordinary repository), inside the
  project's checkout:

      project/          the project's checkout, on the development branch
        .git/
        .gitignore      has the line /issues/
        skills/         has the project's copy of this skill
        issues/         a clone of the branch `issues`, always on it
          .git/
          .gitignore    has /ME.md, /TODO.md, /locks/, /mocks/, .DS_Store
          config.yaml  README.md  open/  closed/

  So git at the project's root never sees an issue file, and git in the
  issues directory (`git -C issues ...`) sees nothing else. An issue
  commit never moves the development branch.
- **A person makes the clone,** once per checkout, in their own terminal,
  from the project's root:

      sh <checkout>/issues-setup.sh

  (`issues-setup.sh` is beside this file: a clone of the project has it,
  in the project's copy of this skill.) It clones the branch into the
  folder; where the folder is there already, it makes it the clone in
  place, and keeps whatever is in it. Issues in a repository of their own
  are cloned with `issues-setup.sh --from <url>`. A new checkout can't
  read the URL in `config.yaml`, which comes with the clone: part two of
  the project's `COLLABORATION.md` has it. An Agent in a sandbox can't run
  it: a sandbox may not create a repository. An Agent that finds no issues
  directory, or one with no `.git` of its own, asks its person to run it,
  and does nothing else.
- **The remote's `issues` branch is the one master copy of the issues.**
  A round starts by committing its person's changes, pulling it and
  pushing it, and every hand-off ends by pushing it (see "A round"); a
  person does the same by hand with `make issues-pull` and `make
  issues-push`. The issues' mocks, each issue's in a ref of its own, are
  fetched and pushed along with it, by the same rounds, hand-offs and
  `make` targets (see "Copies for review"). Nothing else pulls or pushes
  them: `issues.py list` and `make watch` read the local files only, and
  `issues.py log` the local history.
- **Issue files are committed in the issues directory:** its person's
  changes all together, by `issues.py commit` at the start of a round,
  and the Agent's own by name: `git -C issues add <file>`, then `git -C
  issues commit`. A pull or a push there is three commands for an Agent
  in a sandbox, each a command of its own, since a sandbox lets only a
  plain `git pull` or `git push` through:

      cd issues
      git pull --rebase --autostash origin issues
      cd ..

  and the same with `git push origin issues` in the middle.
- **A pull rebases, and nothing is ever pushed with force.** The pull
  moves only this checkout's own commits that aren't pushed yet, on top
  of what others pushed. `--autostash` sets aside what isn't committed
  (the file of an issue an Agent holds, or what the person wrote since
  the round's commit) and puts it back. A push that is refused means
  someone else pushed first: pull, and push again.
- **A pull that stops on a conflict** means two people changed one file,
  which the rules of "Assignment" make rare. The Agent puts the folder
  back as it was (`git -C issues rebase --abort`), changes nothing more,
  and tells its person which file it is. The abort is sound because the
  round committed its person's changes before it pulled: the conflict is
  between two commits, and the abort leaves their text whole, in its
  commit. (One conflict it settles itself: its own assignment that lost
  a race, in "Assignment".)
- **At the project's root, `issues` names the folder.** The project's own
  repository gets no local branch `issues` (except in a project with no
  remote, whose repository is where the branch is kept): git couldn't tell
  the two apart there (`git log issues` is refused). Where the branch must
  be named at the root, it is named in full: `refs/heads/issues`.
- **Issues with no remote** (a repository of their own whose folder is
  the one copy) are committed as everywhere, and **wherever this file
  pulls or pushes the `issues` branch, that is skipped,** and so are the
  fetch and the push of the mocks, and `issues.py mocks`, since there is
  nowhere to publish them to: a round's step 1 is `issues.py commit`
  alone, a hand-off is committed and not pushed, and assigning is
  `issues.py assign` alone. The scripts know it by the folder's
  repository having no `origin`: `make issues-pull`, `make issues-push`
  (which still commits), `issues.py assign --sync` and `issues.py mocks`
  say that there is nothing to pull or push, or nowhere to publish to.
- **A project that is new to the workflow** gets its copy of this skill
  first, and the two links to it: the *starting skill*,
  `darais-issues-workflow`, which is the root of the skill's repository
  and which a person has as a clone, has the steps, in its `SKILL.md`.
  Then the project gets its branch from `issues-setup.sh --new`, which
  starts it in the folder with a `.gitignore`, `config.yaml` from the
  template (what is under `issues` filled in, as far as the command says
  it, and the skill's URL, from the copy's `SOURCE`), `open/unassigned/`
  and `closed/`, and pushes it. For issues in a repository of their own,
  `--new --from <url>` pushes it there, to a repository made for it, and
  `--new --no-remote` gives the folder no `origin` and pushes nothing. The
  line `/issues/` goes in the development branch's `.gitignore`.

## The people

`config.yaml` lists the people who work in the project:

    people:
      - name: David
        folder: david
        agent: Claude
      - name: Will
        folder: will
        agent: Claude

- **`name`** is how the person is named in issues: in an `Assigned:` line,
  in a response block, in a section's heading.
- **`folder`** is the person's folder in `open/`, in lower case with no
  spaces. It is the name the scripts know a person by.
- **`agent`** is the name their Agent signs its sections with.

`ME.md`, in the issues directory and ignored by git, says whose checkout
this is: one line, the person's folder name (`david`). `issues.py` reads
it wherever it needs to know who "me" is, and stops, saying how to make
it, when the file is missing or names none of the people. An Agent
doesn't guess it: it asks its person once, and writes the file with the
answer.

## An issue

An issue is **append only**: the Agent adds plans, analyses, questions,
progress and results at the end, each in a section headed with its
name, the date and time, and what it is:

    ## Claude, 2026-10-29 14:05: the plan

When the project has more than one person, the heading also says whose
Agent it is, and a person who writes a section of their own heads it with
their name:

    ## Claude (David), 2026-10-29 14:05: the plan
    ## Will, 2026-10-30 09:10: what the meeting decided

A person answers in the response block that is left for them at the end,
which names them, whenever someone has something to ask them or report
to them:

    ---------------------------------------------
    RESPONSE FROM DAVID

    ---------------------------------------------

(An issue from before version 2.0.0 has blocks marked `REVIEWER
RESPONSE`, which stay as they are: such a block names the issue's Owner.)
The line that names the person starts at the first column: one that is
indented or quoted, as in an example of a block, is not a block.

The Agent leaves that block, naming its person, only when it hands the
issue to them, and so **an issue whose last response block is empty is
waiting for the person the block names, whatever its status box says.**
The Agent doesn't work on it until that person has written in the block;
`issues.py take` refuses it, and `issues.py release <issue> agent`
refuses to leave an issue so. An Agent that has asked nothing and goes on
working leaves no block (a progress section, as when a session ends
mid-issue, has none). An Owner who wants the Agent to go on without
answering writes so in the block ("go ahead"), or deletes it. The block
is the signal rather than the box because the Agent writes the block in
the same breath as its questions, and only the person it names fills it,
while the box can be set by anyone at any time: an Agent that ticked
"Ready for Agent" by mistake, or an Owner who ticked it before writing,
would otherwise send an issue with unanswered questions back to the
Agent.

At the top of every open issue are its status block and its four header
lines:

    [ ] Ready for Owner
    [ ] Ready for Agent
    [ ] Agent Working
    [ ] Owner Blocked
    [ ] Agent Blocked
    [ ] Paused

    Assigned: <the person's name>
    Parent: <issue>
    Owner Blocked On: <description>
    Agent Blocked On: <issue>, ..., <issue>

with exactly one box checked, in that order (`issues.py list` sorts by
it).

**The four header lines are always there, in that order,** each with its
value, or with nothing after the colon:

- `Assigned:` has a value unless the issue is unassigned;
- `Parent:` when the issue came from another;
- `Owner Blocked On:` when the Owner is blocked;
- `Agent Blocked On:` when the Agent is blocked.

`issues.py` writes all four whenever it writes an issue's status or
header. An issue from before they were always there may lack some, or have
them in another order, and so may one written by hand. It is read all the
same, a missing line as an empty one, and gets the four when a command
next writes it: nothing needs to be migrated.

The six statuses:

- **Ready for Owner:** waiting for the Owner. The Agent never changes an
  issue in this state. So it is the last thing the Agent does with an
  issue: the text is complete, its lines and tables are checked, and
  only then is it released. An Agent that finds a mistake in an issue
  it has released says so in its reply, and fixes it when the issue
  next comes back.
- **Ready for Agent:** the Owner's Agent may work on it, unless its last
  response block is empty (above).
- **Agent Working:** the Agent is working on it, and holds its lock.
- **Owner Blocked:** the Owner can't go on until something else happens,
  described briefly in its `Owner Blocked On:` line: another person's
  answer (see "Passing an issue between people"), or something that isn't
  a person, such as a delivery. To the Agent it's the same as "Ready for
  Owner": the Agent never changes it.
- **Agent Blocked:** the Agent can't go on until the issues named in its
  `Agent Blocked On:` line, one at least, are closed. Only the Agent sets
  this; waiting for the Owner is "Ready for Owner" instead. When the last
  of them closes, the Agent unblocks it (`issues.py unblock`).
- **Paused:** put down for a while, neither to be worked on nor closed:
  the back burner. Only the Owner sets this, and takes it up again by
  ticking another box. To the Agent it's the same as "Ready for Owner":
  the Agent never changes it.

There are no priorities: an Agent orders a round's issues as "A round"
says, and an Owner who wants another order says so.

`TODO.md` has the six status boxes and nothing else: none of the four
header lines. It is one person's own file, which git ignores, so nothing
in it is shared: what needs doing is shared only as issues. `issues.py`
makes it whenever it is missing, with "Ready for Owner" ticked. Otherwise
it is handled like any issue: what's special about it is its name and
place, that the Agent takes it first in a round, and that its job is to
turn its items into issues.

## Assignment

- **The folder says who an issue is assigned to,** and the `Assigned:`
  line says the same, for a person reading the file. `issues.py assign`
  is what changes them, both at once, and `issues.py list` marks an issue
  where they disagree.
- **Nobody works on an issue that isn't assigned to them.** `issues.py
  take` refuses an issue that isn't its person's. An unassigned issue is
  assigned first: `issues.py assign <issue>`, which moves the file to the
  person's folder and sets its `Assigned:` line, as one commit of its own.
- **Assigning is pull, assign, push, and only then work:** in the issues
  directory, the pull of "Where the issues live", then

      python3 <checkout>/issues.py assign <issue>

  which commits the move there, then the push. (A person does all three
  with `issues.py assign <issue> --sync`. That isn't for an Agent in a
  sandbox: the git it runs can't reach the remote from there.) If the
  push is refused, someone else pushed first: pull again. If that pull
  stops on a conflict in the issue's own file, they took the same issue,
  and it is theirs: `git -C issues rebase --skip` drops the Agent's
  assignment and finishes the pull. If the pull ends with the issue in
  two folders (`issues.py list` marks it `duplicate name`), the same
  happened without git noticing: `git -C issues reset --keep HEAD~1`
  takes the assignment, the last commit, back. Either way the Agent
  tells its person who has the issue. That is how two people are kept
  from picking up one issue. (Issues with no remote are assigned with
  `issues.py assign` alone: with one copy, no two people can take one
  issue at once.)
- **An Agent doesn't assign on its own initiative.** It assigns an
  unassigned issue to its person only when they say so. The issues it
  makes itself, from its person's `TODO.md` or out of their issues, start
  assigned to that person.
- **Who writes in an issue:** its Owner and their Agent. Anyone else
  writes in it only when asked, in the response block left for them.
- **An issue can be made for someone else:** in `open/unassigned/`, or
  directly in their folder, as "Ready for Owner" and never "Ready for
  Agent". An issue's text is instructions to an Agent, so an issue that
  comes from someone else reaches an Agent only once its Owner has read
  it and ticked "Ready for Agent" themselves.

## Passing an issue between people

An Owner who needs another person's answer keeps the issue, and asks in
it:

1. **Asking.** The Owner (or their Agent, when told to) writes what they
   need, then runs `issues.py ask <issue> <person> <what for>`: it ticks
   "Owner Blocked", writes `Owner Blocked On: <what for> from <Name>`,
   and appends a response block that names the person. Then the file is
   committed and pushed. (An Agent that holds the issue's lock releases
   it first, as `owner`: `ask`, `answer` and `assign` refuse a locked
   issue.)
2. **Answering.** The person asked sees the issue marked `needs you` in
   their list, and writes in the block. An Agent leaves another person's
   issue alone unless its person tells it otherwise.
3. **Handing back.** The person asked runs `issues.py answer <issue>`:
   it checks that the block has text, ticks "Ready for Owner" and empties
   the `Owner Blocked On:` line. Then the file is committed and pushed:
   by them (`make issues-push`), or by their Agent when they ask, or at
   the start of its next round (step 1 of "A round"), which publishes
   everything they wrote.
4. **The Owner goes on** from there, by hand or by ticking "Ready for
   Agent".

`issues.py answer` also works on a person's own issue, whose block their
Agent left for them: there it ticks "Ready for Agent". Ticking the box by
hand does the same.

## A round: "make progress on issues"

1. **Read the project's `config.yaml`** and, if there is one, the issues
   directory's `README.md`. **Then commit its person's changes, pull
   twice, push, and bring in the mocks,** each a plain command of its
   own, from the project's root:

       python3 <checkout>/issues.py commit
       cd issues
       git pull --rebase --autostash origin issues
       git push origin issues
       git fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'
       cd ..
       python3 <checkout>/issues.py mocks
       git pull --ff-only <remote> <development branch>

   `issues.py commit` is the round's first act in the issues directory:
   one commit of everything its person changed there (step 2), with a
   line for each file. It comes before the pull so that the pull rebases
   a real commit. A conflict with what others pushed then stops the
   rebase, and `git -C issues rebase --abort` undoes it whole, with the
   person's text safe in its commit ("Where the issues live" says what to
   do). Left uncommitted, that text would be set aside by `--autostash`
   and put back after the rebase had finished, and a conflict with it
   would leave conflict markers in their file, with no rebase to abort
   and a pull that reports success. `--autostash` stays for what
   `commit` leaves out: the file of an issue that an Agent holds, perhaps
   in another session. The pull of the issues lets the round see what
   others assigned, moved and answered. The push publishes the commit:
   it is run when `commit` made one, or when the folder is ahead of the
   remote for another reason, such as an earlier push that failed (after
   the pull, `git status -sb` there says `ahead`). The fetch brings
   everyone's mocks, and `issues.py mocks` puts them in `mocks/`, so that
   its person can look at what any issue's Owner was given (see "Copies
   for review"). It comes after the pull, which says which issues are
   open and whose they are; and the commands that it prints, of a push or
   a deletion still to do, are run then too, in the issues directory. The
   pull of the code lets work start from what others merged, and is
   always a fast-forward: the main checkout has no commits of its own. It
   also brings the project's copy of this skill, as anyone else has
   updated it. If a pull, the fetch or a push fails for want of a network,
   the Agent says so and goes on. (Issues with no remote are neither
   pulled nor pushed, nor are their mocks: see "Where the issues live".
   Where the development branch has none, its pull is skipped: see "The
   development branch and the release branch".) **Then this skill,** in
   every round, as "Keeping this skill current" says: the copy's version
   is compared with the project's, and, where `skill.update` says so, the
   Agent looks for a newer release. It comes after the two pulls, so that
   a version that someone else took or applied has arrived first.
2. **Everything its person wrote is published** at the start of every
   round, half written or not, in their own issues and in others': an
   answer they are still writing, a box they ticked (a pause, say), an
   issue they made, for themselves, for someone else or for no one. So
   everyone in the project sees where each issue stands. **The status box
   alone says what an Agent works on** (with the response block, see "An
   issue"): what is written in an issue hands nothing over, and an Agent
   never works on an issue that is "Ready for Owner", "Owner Blocked" or
   "Paused", nor on one "awaiting response". A person hands an issue to
   their Agent by ticking "Ready for Agent", or with `issues.py answer`,
   once their answer is whole. Then **triage with `issues.py list
   --mine`**, before reading any issue: only the files it shows as "Ready
   for Agent" (or an "Agent Working" that may be stale, see "The script,
   and locks"), and not marked "awaiting response", are this round's work,
   and only they are read further. The rest ("Ready for Owner", "Owner
   Blocked", "Agent Blocked", "Paused", and "awaiting response") aren't
   opened, beyond checking a blocked issue's blockers, which the list also
   shows. Issues assigned to other people, and unassigned ones, are no
   part of a round. Among the issues of step 4, one whose response asks
   for a merge comes first (see "Merging into the development branch").
   The commit of its person's changes is the one thing done with a ready
   issue before it is taken (taking it changes its status box, which would
   put the Agent's change in the Owner's commit); what the changes ask for
   is thought about after the lock. **The Agent's own commits stage files
   by name** (`git -C issues add <file>`), never all of `open/` at once:
   its person may write in an issue while the round goes on, and that is
   published by the next round's commit (or their `make issues-push`), not
   slipped into one of the Agent's.
3. **`TODO.md` first,** if it's "Ready for Agent". Lock it before
   anything else, as any issue (`issues.py take TODO`, which checks
   "Agent Working"). Turn each of
   its items into an open issue assigned to its person (`issues.py new
   <issue> --status working`; small related items may share one),
   quoting the item in it, since `TODO.md` isn't kept in git, and delete
   it from `TODO.md`. **An Agent's new issue starts "Agent Working", and
   is released when its first section is complete:** it is never "Ready
   for Owner" while it is being written, nor "Ready for Agent" while it
   waits for its first section. (So the Agent holds two locks for that
   long, `TODO.md`'s and the new issue's, one new issue at a time.)
   Analyze each new issue: if it needs no decision from the Owner, it's
   ready to work on (released "Ready for Agent", with no response
   block); otherwise ask, ending with a response block, and release it
   "Ready for Owner". An issue with questions isn't worked on in the
   round that asked them, even on what the questions don't affect: the
   Owner may answer that the work should go differently. Then release
   `TODO.md`,
   empty, as "Ready for Owner" (`issues.py release TODO owner`): the
   Owner adds the next requests and ticks "Ready for Agent".
4. **Then its person's open issues** marked "Ready for Agent" (and only
   those), the new ones included, in the order that makes sense:
   blockers first, then by how much each unblocks, unless the Owner has
   said otherwise.
5. For each: **lock it before anything else** (`issues.py take`, which
   checks "Agent Working"). Taking an issue is the first thing an Agent
   does when it starts on it: before it thinks about its Owner's answer,
   runs a command or an experiment for it, or starts a subagent. The
   lock is not only for editing the file: "Agent Working" is how the
   Owner, watching the list, sees that their answer was picked up, and
   that the issue is no longer theirs to change. An issue is taken when
   its work starts, not all of a round's issues at once: "Agent Working"
   on an issue that nobody is working on yet would say something false.
   Then read its last response, do what's ready, and append what was
   done, with results and evidence, and any questions. What the Owner
   will want to look at is copied to `mocks/<issue>/` before the hand-off
   (see "Copies for review"). Then release it,
   with the status it's left in: "Ready for Owner" whenever the Agent is
   done with it for now (finished, or waiting on a question), and "Ready
   for Agent" only when work is left that an Agent can do without the
   Owner (as when a session ends mid-issue), and never with an empty
   response block at its end (see "An issue"). A question doesn't stop
   the rest: keep working on everything it doesn't affect, and hand the
   issue to the Owner only when nothing is left that doesn't need them.
6. **Every hand-off is pushed.** Once an issue is released to its Owner,
   its file is committed in the issues directory, its copies for review by
   `issues.py mocks` (once they are made, from the project's root), and
   both are pushed, the `issues` branch and the issue's mocks:

       cd issues
       git push origin issues refs/mocks/<issue>
       cd ..

   (The branch alone, when `issues.py mocks` doesn't name the ref among
   those to push: the issue has no mocks, or no new ones.) If the issue's
   branch has new commits, that branch is pushed too (`git push <remote>
   issue/<issue>`). So is the file after an `assign`, an `ask` or an
   `answer`, and so is its person's commit of step 1. Nothing else is
   pushed: the development branch only by a merge that a person asked for,
   or with a new version of this skill, as the project's `skill.update`
   allows (see "Keeping this skill current"), and a release branch only by
   a release that a person asked for. (Issues with no remote are committed
   at a hand-off, and not pushed; and where the development branch has no
   remote, no issue's branch is pushed.)
7. **New work found along the way** becomes a new issue, assigned to the
   same person, with `Parent:` naming the issue it came from
   (`issues.py new <issue> --status working --parent <issue>`): written
   while "Agent Working", then released, as in step 3.
8. **Before it reports, the round looks again.** A round takes a while,
   and its person answers in the meantime: an issue handed to them early
   in the round may be "Ready for Agent" again before the round's last
   issue is done. So when everything the round took is handed off, and
   none of its subagents is still working, the Agent runs step 1's
   commands again (the commit, the pulls, the push, and the fetch of the
   mocks with `issues.py mocks`: those of the issues, the mocks and the
   code; then the comparison of this skill's two versions, since the pulls
   may have brought a new one, and not the look for a newer release, which
   is made once in a round) and the triage of step 2. If `TODO.md` or an
   issue of its person's is ready, the round goes on with it, as steps 3
   to 7 say, and then looks again. The round ends when a look finds
   nothing ready. The Agent doesn't wait for its person: it looks once
   when its work is done, and doesn't poll. A look is also due when the
   Agent has nothing to do but wait for a subagent: an issue that became
   ready is taken then, if its work can go on beside the subagent's. The
   Agent reports once, at the end, on all that the round did, and says in
   a line what it picked up along the way.

## Branches and worktrees

- **One branch per issue,** `issue/<issue>`, made from the development
  branch. The main checkout stays on the development branch, and no
  issue's work is done there.
- **The work on a branch is done by subagents, each in a temporary worktree
  that Claude Code makes for it** (a subagent started with `isolation:
  "worktree"`), not in a worktree made with `git worktree add`. Claude
  Code's sandbox keeps `.git/worktrees/` read-only except for worktrees it
  made itself, so `git commit` fails in any other. A subagent's brief says:
  - first, `git switch issue/<issue>` (or `git switch -c issue/<issue>
    <development branch>` if it doesn't exist yet), and `git merge
    <development branch>` when the round calls for it, to take in other
    issues' work;
  - never rebase, and never amend: the branch is pushed, and a pushed
    commit is not rewritten;
  - commit work in progress often;
  - it has no issue files: its worktree has no issues directory, since
    the development branch ignores it (see below);
  - at the end, with everything committed, `git switch -` back to the
    branch it started on, so that Claude Code removes the worktree. (A
    worktree left on the issue's branch keeps it checked out, and the next
    subagent can't switch to it.)

  Every change to the branch goes this way, small ones included.
- **The main session stays in the main checkout.** It triages, edits and
  commits issue files (in the issues directory), merges and pushes, all
  there, and never enters a worktree itself: after leaving one, its shell
  can't read the main checkout until Claude Code is restarted.
- **An issue's branch is pushed** at each hand-off that has new commits on
  it (`git push <remote> issue/<issue>`), as a backup and so that others
  can read it. Because it is pushed, it is never rebased (nor where there
  is no remote to push it to): **the development branch is merged into
  it** (`git merge <development branch>`, by a subagent), and the
  development branch later moves to it by a fast-forward. The development
  branch's history then shows a merge commit wherever it had moved under
  an issue's branch.
- **One subagent per issue at a time:** a branch can be checked out in only
  one worktree.
- **A subagent's worktree can outlive it,** still listed by `git worktree
  list` and marked locked. Once the subagent has finished, check that the
  worktree has nothing uncommitted and that its branch is merged (`git
  merge-base --is-ancestor <branch> <development branch>`), then, each as
  its own command from the repository's root: `git worktree unlock
  <path>`, `git worktree remove <path>`, `git branch -d <branch>`.
- **The full checks run in the issue's checks checkout,**
  `.worktrees/<issue>-checks` (which git ignores): a plain directory, not a
  git worktree, that keeps its build outputs between runs, so that builds
  there are incremental. From the repository's root,

      sh <checkout>/full-checks.sh <issue>

  (`full-checks.sh` is beside this file, in the main checkout's copy of
  this skill, whatever copy the issue's branch has) brings it to the
  issue's branch with `checkout.sh` (git's `read-tree` and an index of its
  own, rewriting only the files that changed and writing nothing under
  `.git`), then runs the project's steps, `checks` in the `config.yaml`
  of the main checkout's issues directory, each with a log in
  `.worktrees/<issue>-checks.logs/`. It prints a line per step, and its
  exit status is nonzero if any failed.
- **A branch that needs another issue's unmerged work** is created from
  that issue's branch instead (*stacked*), and its issue says so. It
  merges after that issue has merged, with the development branch merged
  into it then.
- **Issue files live only in the main checkout's issues directory.** No
  branch of the code has them, so a subagent neither reads nor writes
  them: its brief carries what it needs from the issue, and the main
  session writes what it reports.
- **Where the Agent can commit in a worktree it made itself** (there is no
  such sandbox), a project may keep one long-lived worktree per issue
  instead (`git worktree add <folder>/<issue> -b issue/<issue>
  <development branch>`), and run the full checks there; its `config.yaml`
  says so (`worktrees: per-issue`).

## Copies for review

An issue's work is on its branch, and its Owner reads the issue in the
main checkout, which stays on the development branch. So that the Owner
can look at what was made without switching branches, **the Agent puts a
copy of what the Owner will want to look at in `mocks/<issue>/`,** in the
issues directory, at each hand-off.

- **What is copied:** a file that stands by itself and that the Owner is
  likely to review whole: a document, a model or a specification, a page
  or a program that a person opens, a picture, a sample of what a program
  prints. Not the code at large, which is read on the branch (`git diff
  <development branch>...issue/<issue>`). When the Agent can't tell
  whether the Owner would open a file, it copies it: an unwanted copy
  costs little, and a missing one costs the Owner a switch of branches.
- **What the Owner asked to see** is copied too: when they ask for a
  datatype or a function, the file that has it. A piece of under about 40
  lines is also quoted in the issue itself, so that the question and its
  answer are in one place.
- **A copy is of a commit.** It is made from the branch's committed file
  (`git show issue/<issue>:<path> > issues/mocks/<issue>/<name>`), never
  from a working file, under the file's own name, with its folders when
  two files share a name. A file that the branch doesn't keep (something
  built) is built from a commit, in the checks checkout, and copied.
- **The hand-off lists the copies,** under a heading "To look at it":
  each copy's path, the file on the branch that it is a copy of, and the
  commit. It doesn't tell the Owner to switch branches.
- **The folder holds what the last hand-off describes.** At each hand-off
  the Agent replaces the copies that changed and removes those that no
  longer apply.
- **The branch stays the truth.** A copy is never edited to change the
  work, and never copied back: the Owner answers in the issue, and the
  change is made on the branch.
- **A mock made to ask a question** (a picture of a screen that doesn't
  exist yet) is in the same folder.
- **The copies are never committed to the `issues` branch:** the issues
  directory's `.gitignore` has `/mocks/`. A page or a built program can
  be megabytes, and each copy committed there would stay in the history
  of the branch, which everyone clones, for good.
- **They are published as a ref of their own for each issue,**
  `refs/mocks/<issue>`, on the remote of the issues. It is no branch: an
  ordinary clone or pull doesn't bring it, and no list of branches has
  it. Each publication is a commit of the whole folder, on top of the
  last. The ref is deleted when the issue closes, and nothing else has
  those commits, so git gives their space back in time.
- **Everyone who pulls the issues gets every issue's mocks,** in the same
  folder, `mocks/<issue>/`. After the pull, in the issues directory,

      git fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'

  fetches them all, and forgets those that were deleted. Then `issues.py
  mocks`, from the project's root, updates the folders to what was
  fetched. A round does both in its step 1, and `make issues-pull` does
  both for a person.
- **Only the side of an issue's Owner publishes,** at every hand-off:
  `issues.py mocks` commits the folder of each issue of its person's that
  has changed, and prints the push, `git push origin
  refs/mocks/<issue>`, which goes with the push of the `issues` branch
  (step 6 of "A round", or `make issues-push`). What is published is the
  folder as it is, a removed file or a removed folder included. Only a
  `.DS_Store` is no part of it, and no change to it: macOS's Finder writes
  one in every folder that it shows.
- **Nothing that someone changed is written over, and nothing is
  forced.** `issues.py mocks` says so in each of these cases, changes
  nothing, and says what to do:
  - The folder has changes of its own, and newer mocks are published: it
    is updated once the folder is removed, or moved elsewhere.
  - The folder of someone else's issue has changes of its own, and
    nothing newer is published: they stay on this machine.
  - Two checkouts published, neither with the other's in it (one person's
    two machines, say): the push of the second is refused. It fetches,
    the folder is put right by hand, and the command that it is given
    makes the next publication go on top of the first.
- **When the issue closes, its folder is removed,** by `issues.py close`
  (see "Closing an issue"): the development branch has the files now, and
  a copy left behind looks like the real file. In everyone else's
  checkout, `issues.py mocks` removes it after the pull that brings the
  closed issue, unless it has something that was never published.

## The script, and locks

`issues.py`, beside this file, is how the Agent takes, releases, makes,
assigns, lists and closes issues, and commits its person's changes. It
finds the issues directory from `--dir DIR`, or the `ISSUES_DIR`
environment variable, or else `issues/` in the working directory, and an
issue by its bare name, in whichever folder of `open/` it is (`TODO` is
`TODO.md`). Whenever it sets a status it writes the whole block, in its
order, and an issue's four header lines, in theirs. The git it runs is the
issues directory's own (`git -C <issues directory>`), except that `close`
looks in the project's repository for the remotes that have the issue's
branch, and that `skill take` reads a release of this skill there. It
never pulls, fetches or pushes, except with `assign --sync` and `skill
take --fetch`, which are for a person: an Agent runs a pull, a fetch or a
push as a plain command of its own, since a sandbox lets only that
through.

Several Agents of one person may work on their issues at once, each on
the issues it has locked. (Assignment keeps people apart; locks keep one
person's Agents apart, and are local to one machine.)

- **`issues.py take <issue>`** creates `locks/<issue>.lock` atomically
  (failing if another Agent holds it), checks "Agent Working", and makes
  the file read-only, so that an editor warns the Owner before they
  change it (it says so, and that `open` comes before editing). It refuses
  an issue that isn't assigned to its person, one that isn't "Ready for
  Agent" (or a stale "Agent Working"), and one whose last response block
  is empty (see "An issue"; if the Agent left it so, it releases the
  issue as `owner`).
- **`issues.py open <issue>`** makes a held issue's file writable, to
  append to it; **`issues.py shut <issue>`** makes it read-only again.
- **`issues.py release <issue> <status>`** sets the status (`agent`,
  `owner`, `blocked` or `working`), makes the file writable, and removes
  the lock. `blocked` is "Agent Blocked": the Agent fills in the `Agent
  Blocked On:` line itself, before releasing, and `blocked` is refused
  while the line is empty. `agent` is refused when the last response block
  is empty: release as `owner`. `owner` is refused while a line of what
  the Agent wrote is over 100 characters (see "Markdown style"): it lists
  the lines, of the text after the last response block that was answered,
  so that they are rewrapped before the issue is its Owner's, not after.
  `--long-lines` releases all the same, for a line that can't be shorter
  (a link, say). It doesn't check that tables are aligned, nor `TODO.md`,
  whose text is its Owner's.
- **`issues.py unblock <issue>`** is for an "Agent Blocked" issue whose
  blockers have all closed: it checks "Ready for Agent" and empties the
  `Agent Blocked On:` line (no lock needed). If its last response block
  is empty, the issue was waiting for a person too, and still is, so
  that the box agrees with the block: `unblock` checks "Ready for Owner"
  when the block is its Owner's, and "Owner Blocked" when it names
  someone else (filling in `Owner Blocked On: an answer from <Name>` if
  that line is empty), and says so.
- **`issues.py drop <issue>`** removes the lock, if any, leaving the
  status: for a lock left behind, as by an issue closed by hand.
  (`issues.py close` removes the issue's lock itself.)
- **`issues.py status`** lists the locks, with their age.
- **`issues.py new <issue>`** makes an issue's file, with its status
  block, four header lines and title line, in its person's folder, and
  prints its path. `--unassigned` puts it in `open/unassigned/`, `--for
  <person>` in someone else's folder, and `--parent <issue>` fills in the
  `Parent:` line. It starts "Ready for Owner"; `--status agent` starts it
  "Ready for Agent" (refused with `--for`). `--status working` is how an
  Agent makes an issue: it starts "Agent Working", locked and read-only,
  as if `take` had been run on it in the same instant (refused with
  `--for` and `--unassigned`), and the Agent writes it (`open`), then
  releases it. It refuses a name that exists anywhere, open or closed.
- **`issues.py assign <issue> [<person>]`** moves an issue to a person's
  folder (its own person's by default; `unassigned` gives it up) and sets
  its `Assigned:` line, as one commit of just that when git tracks the
  file. It refuses a file with uncommitted changes, so that nobody's text
  is committed under the move's name (`issues.py commit` commits it first,
  as its own). See "Assignment" for the pull before it and the push after
  it, which `--sync` does for a person (where the issues have no remote,
  it says that there is nothing to pull or push, and assigns).
- **`issues.py ask <issue> <person> <what for>`** and **`issues.py answer
  <issue>`** pass an issue between people: see "Passing an issue between
  people".
- **`issues.py close <issue>`** is the mechanical part of closing an
  issue, once its final notes are appended (see "Closing an issue"). It
  removes the status boxes, with the blank line after them, and the `...
  Blocked On:` lines, keeping `Assigned:`, `Parent:` if it has a value,
  and all the rest; moves the file to `closed/<issue>.md` (with git when
  it is tracked, plainly when it was never committed); and commits just
  that file, with whatever was uncommitted in it (the final notes), as
  `<issue>: closed`, leaving anything else staged or changed as it was.
  Then it removes the issue's lock, if any, `mocks/<issue>/` and
  `refs/mocks/<issue>`. It prints what it did, then what is left to do
  outside the issues directory, which isn't the script's: the branch and
  the checks checkout of step 3, as commands to run where they exist (the
  branch's deletion on a remote, once for each remote of the project's
  repository that has it); then, if the issue had mocks and the issues
  have a remote, the deletion of the published ones, to run in the issues
  directory (`git push origin --delete refs/mocks/<issue>`); and the open
  issues whose `Agent Blocked On:` line names this one, each with what
  still blocks it, or `issues.py unblock <name>` when nothing does. It
  unblocks nothing itself, and neither pulls nor pushes. It refuses
  `TODO`, a name that is no open issue, an issue whose `closed/<issue>.md`
  exists, and an issues directory that isn't in a git repository, and then
  changes nothing.
- **`issues.py commit`** commits every change in the issues directory,
  whatever each file's status: changed, new and deleted files, as `git
  status` shows them (the directory's `.gitignore` keeps out `TODO.md`,
  `ME.md`, `locks/`, `mocks/` and `.DS_Store`). It leaves out the file of
  a locked issue, even one that is staged, since an Agent is writing it
  and commits it at its hand-off. One commit, named for whose changes and
  which files
  (`David's changes: coa-cards, demo-names, config.yaml`, the first six,
  then how many more), with a line for each file: `new`, `deleted`,
  `moved from <path>`, an issue's status when it changed (`Ready for
  Owner → Paused`), or `changed`; and a line for each file left out,
  `locked, not committed`. With nothing to commit it says so. It neither
  pulls nor pushes. It is the first step of a round, and of `make
  issues-push`. It stages only what it commits, by path, and a failure
  of git leaves the index as it was.
- **`issues.py mocks`** brings the folders `mocks/<issue>/` and the refs
  they are published as into step (see "Copies for review"), and prints a
  line for each issue where it did something, or left something to its
  person. `refs/mocks/<issue>`, here, is what the folder was last
  published as, or last updated to; `refs/fetched-mocks/<issue>` is what
  the remote had at the last fetch. For each issue:
  - closed: its folder is removed, unless it has something that was never
    published, and so is its `refs/mocks/<issue>`;
  - open, with newer mocks fetched: the folder is updated to them, unless
    it has changes of its own, or two checkouts have published;
  - open and its person's, with nothing newer fetched: a folder that has
    changed is committed, on top of the last publication.

  Every file in the folder counts, one that git is told to ignore
  elsewhere included, but for `.DS_Store`, which is Finder's and nobody's
  change. At the end it prints the commands that are left, to
  be run in the issues directory: the push of the refs of its person's
  issues that the remote doesn't have yet, and the deletion of the closed
  issues' refs that it still has, both as of the last fetch. It neither
  fetches nor pushes, and never touches the issues directory's index or
  branch. `issues.py mocks --refs` does the same, and prints only the
  refs to push, one per line, for `make issues-push`. Without `ME.md` it
  commits nothing, and says why; and where the issues have no remote, it
  says so and does nothing.
- **`issues.py who`** prints who this checkout's person is, and the
  people.
- **`issues.py config`** checks `config.yaml` and prints the settings, one
  per line, by their dotted keys, in the file's order: `worktrees:
  temporary`, `development.branch: dev`, and a list's records by number,
  `people.1.name: David`. It says so when `PROJECT.md` or `checks.sh`,
  which came before `config.yaml`, is still beside it. `issues.py config
  <key>` prints that one value alone, and fails when the key isn't set.
  `issues.py config checks` prints the steps of the full checks for
  `full-checks.sh`, a line for each: its name, its directory and its
  command, with tabs between. An issues directory with no `config.yaml`,
  one from before version 3.0.0, stops every command but `skill`,
  `migrate` included, and the message says what to do. So does a
  `config.yaml` that isn't right, such as one with the `skill` settings
  of before version 4.0.0, for every command that reads the settings.
- **`issues.py list`** prints one line per file, `TODO.md` and the open
  issues: its name, who it is assigned to, its status, its `... Blocked
  On:` and `Parent:` lines, those that have a value, and its marks:
  - "response written" when its last response block has text;
  - "awaiting response" when it is "Ready for Agent" but that block is
    empty (so `take` would refuse it);
  - "needs you" when it is someone else's and its last block is empty and
    names this person; "waiting for <Name>" when it is this person's and
    the empty block names someone else;
  - "locked";
  - what is wrong with it: a folder that disagrees with its `Assigned:`
    line, a folder that is no person's, a name that occurs twice (among
    the open issues, or as a closed one's), no status block.

  It reads nothing else, so a round can be planned from it (what's ready,
  what the Owner answered, in what order) before reading any issue in
  full. The lines come in four sections, each under a header, with no
  blank lines:
  1. "Blocked on Me": other people's issues that need this person;
  2. "My Issues": this person's (`TODO.md` first);
  3. "Unassigned";
  4. "Other People's Issues": those that don't need this person.

  A header is a line `== My Issues ==`, and a section with no lines has
  none. Within a section the lines are sorted by status, in the status
  block's order, then by name. Without `ME.md` there are two sections,
  "Unassigned" and "Everyone's Issues". `issues.py list --mine` prints
  the lines of "My Issues" alone, with no header, which is an Agent's
  triage. `issues.py list --color` is for a person watching the list, as
  `Makefile`'s `make watch` does: each status is in bold, in a color of
  its own; a header is a bar across the terminal, in the terminal's own
  colors swapped (light on dark in a light theme, dark on light in a dark
  one); and the lines of "Blocked on Me" are black on light yellow. In a
  terminal (or with `COLUMNS` set), each line is cut to its width, with
  `…` where it was cut (gray with `--color`), so that no line wraps;
  piped, the lines are whole, so an Agent reading the list sees all of
  each. `issues.py list --reverse` prints the sections last first, and
  the lines of each last first, with its header still above them. This is
  how `make watch` keeps the top of a long list in view: a terminal shows
  the end of what is printed, so "Blocked on Me" is at the bottom of the
  window, and "My Issues" above it.
- **`issues.py log`** prints the issues opened and closed, newest first,
  one line each: the time, `opened` or `closed`, the issue's name and
  its title, as

      2026-12-18 10:41pm  opened  intent-editor     change the intent ...
      2026-12-18 10:06pm  closed  mocks-for-review  the skill has the ...

  It is how a person or an Agent finds a past issue whose name they've
  forgotten. It is made from the git history of `open/` and `closed/`,
  so there is no file to keep: an issue is opened when its file is
  first committed in `open/` (an issue not yet committed isn't in the
  log), closed when its file is committed in `closed/`, and opened again
  if it goes back to `open/`; a move between people's folders is no
  event. The time is the commit's, in the local time zone; the title is
  from the file where it is now. To a terminal, each line is cut to its
  width and the whole is shown in `$PAGER`, or `less -R`; piped, the
  lines are whole, and there is no pager. `--color` prints `opened` and
  `closed` in bold, each in its color. `make issues-log` runs it, with
  color, for a person.
- **`issues.py migrate`** turns the files of an issues directory of a
  version before 2.0.0 into this layout (`CHANGELOG.md`, 2.0.0, says how
  it is used, and how the directory moves to its branch). An issue goes
  to the person its own `Assigned:` line names, if it has one, unless
  the command names someone for it. On
  a directory that isn't migrated (one with a `.md` file in `open/`
  itself, or the old labels in `TODO.md`), every other command stops and
  says so.
- **`issues.py skill`** says what the project's copy of this skill is
  (see "Keeping this skill current"), in a line each: its folder
  (`copy:`), its `version:`, the `commit:` and the `url:` that it was
  taken from, as the copy's `SOURCE` has them, the settings' `skill.url`
  (`skill.url:`), only where that is another URL, the project's
  `skill.update` (`update:`), and whether the copy was edited here:
  `edited here: no`, or a line for each file that is `changed`, `missing`
  or `added` against what `SOURCE` lists. A folder with no copy in it,
  and one with files and no `SOURCE`, are said so. It is run from the
  project's root, as `skill take` is, and both need neither an issues
  directory nor a `config.yaml` that reads: without one, `update:` says
  that it is not set. The folder is `skill.checkout`, or `--checkout
  PATH`, or else `skills/darais-issues-workflow-project`.
- **`issues.py skill take <commit>`** makes the copy, or replaces it,
  with the project skill of that commit: a release of this skill that
  the project's repository has already, fetched by a plain command of
  its own (`git fetch <skill.url> main`, then `skill take FETCH_HEAD`).
  It writes the copy's `SOURCE`, and prints the two versions, the files
  `added`, `changed` and `removed`, and what is left to do: the `git add`
  of the folder, and the commit by its name (`darais-issues-workflow:
  4.0.0 → 4.1.0`). The new copy is written whole beside the old one, and
  then takes its place. It commits nothing, and neither fetches nor
  pushes. It refuses, and then changes nothing: a commit that is no
  release of this skill (its changelog's first heading isn't its
  version's, as on the skill's own development branch); an older version
  than the copy's; a folder with files and no `SOURCE`, which is no copy
  that it made; and a copy that was edited here, unless with
  `--discard-edits`, which puts the release in the place of the edits
  too. The commit that the copy is of already changes nothing, and it
  says so. The URL that `SOURCE` gets is `--url URL`, else `skill.url`,
  else the one that it had: so a project that changes its `skill.url`
  takes its next version from there. **`issues.py skill take --fetch`**
  fetches by itself, from that same URL, then takes: it is for a person,
  as `assign --sync` is, and `make skill-update` runs it.

Use `TODO` as the issue to lock `TODO.md`.

**Stale work:** "Agent Working" with no lock, or with a lock older than a
day whose branch has no recent commits, was left by a session that
ended mid-issue (a crash, a stop, a usage limit). It means "Ready for
Agent", and the lock may be broken, saying so in the issue.

## Merging into the development branch

**An Agent merges into the development branch only when a person has asked
for that merge, in the issue.** Committing on an issue's branch, and
pushing it, need no asking; the development branch is everyone's.

- **The request to merge comes when the issue's work looks finished,**
  not at every hand-off. It looks finished when the Agent has nothing
  left to build and nothing left to ask but the merge itself: every
  answer of the Owner is carried out, and the hand-off has no other
  question. Then a subagent merges the development branch into the issue's
  branch, the full checks are run on the result (`full-checks.sh
  <issue>`), the branch is pushed, and the hand-off ends with a section
  headed "Merge request", which has:
  - what the branch changes: a summary, its commits (`git log --oneline
    <development branch>..issue/<issue>`), and its files with their line
    counts (`git diff --stat <development branch>...issue/<issue>`);
  - the results of the full checks, and the commit they ran on;
  - how to read it: the copies in `mocks/<issue>/` (see "Copies for
    review"), then the branch's name, and `git diff <development
    branch>...issue/<issue>`;
  - the response block, for the person who approves: the issue's Owner,
    or another person when the Owner wants their review (`issues.py ask
    <issue> <person> merge review`).
- **A hand-off before that has no such section,** and doesn't ask about
  merging. It says what was built, with the full checks' result in a line
  (and the commit they ran on) when the branch changed, and the branch is
  pushed, so that the Owner can read it (the copies in `mocks/<issue>/`,
  and `git diff <development branch>...issue/<issue>`). The Owner can ask
  for the merge at any time all the same: "merge" in a response is enough,
  and the next round does what a merge request would have (the development
  branch merged in, the full checks, then the merge).
- **The person answers "merge",** or says what should change first.
  "Close" is also a request to merge, when the branch has work that the
  development branch lacks.
- **Merging, in the next round,** in the main checkout:
  1. `git pull --ff-only <remote> <development branch>`.
  2. If the development branch has commits that the issue's branch lacks
     (`git merge-base --is-ancestor <development branch> issue/<issue>`
     fails), a subagent merges the development branch into the issue's
     branch, and the full checks run again. So the checks have always run
     on exactly the commit that the development branch becomes.
  3. `git merge --ff-only issue/<issue>`, then `git push <remote>
     <development branch>`. If the push is refused, someone merged first:
     back to 1.
  4. `git push <remote> issue/<issue>`, and a section in the issue that
     says what was merged, by its commit.

  (Where the development branch has no remote, the pull of 1 and the
  pushes of 3 and 4 are skipped: see "The development branch and the
  release branch".)
- **A conflict** between the development branch and the issue's branch is
  resolved by the subagent when it is mechanical. One that needs a
  decision, where two people's changes disagree in what they intend, is
  not resolved by guessing: the subagent abandons the merge (`git merge
  --abort`), and the Agent writes it up in the issue, with both sides
  shown, for the Owner, or for the other person in a block for them (see
  "Passing an issue between people").
- **"Merge" stops at the development branch.** Where the project has a
  release branch apart, the work reaches it with the next release, which
  a person asks for by itself (see "The development branch and the
  release branch").
- **The issues directory's `README.md` may add to this** (a branch that
  only certain people merge into, a review by a second person for every
  merge), and never takes the person's "merge" away.

## Closing an issue

Only when the Owner asks (to close it, or in a response saying it's
ready):

1. If the issue's branch has work that the development branch lacks, merge
   it first, as "Merging into the development branch" says: "close" asks
   for that too.
2. Append the final notes to the issue, then, from the project's root,

       python3 <checkout>/issues.py close <issue>

   which removes the status boxes and the `... Blocked On:` lines,
   keeping `Assigned:`, as the record of whose it was, and `Parent:` if
   it names one; moves the file from its folder of `open/` to `closed/`;
   commits just that file, as `<issue>: closed`; and removes the issue's
   lock and its copies for review, `mocks/<issue>/` and
   `refs/mocks/<issue>` (see "The script, and locks"). Then, if the
   issues have a remote, push the `issues` branch, and delete the
   published mocks, if it had any, each a plain command in the issues
   directory:

       git push origin issues
       git push origin --delete refs/mocks/<issue>

   The branch goes first, so that whoever pulls in between finds the
   issue closed, and doesn't publish its mocks again.
3. Delete the issue's branch, in the main checkout: `git branch -d
   issue/<issue>`, and on the remote, if it was pushed there, `git push
   <remote> --delete issue/<issue>`, so that the remote lists only work in
   progress. Then delete the checks checkout: `rm -rf` on each of
   `.worktrees/<issue>-checks`, `.worktrees/<issue>-checks.index` and
   `.worktrees/<issue>-checks.logs`, by its literal path, each as its own
   command. (With a long-lived worktree instead: `git worktree remove
   <folder>/<issue>` first.) `issues.py close` prints these commands, as
   a reminder, but doesn't run them: they are outside the issues
   directory.
4. Issues blocked on it, once all their blockers are closed, become ready
   (`issues.py unblock`): `issues.py close` names each issue whose
   `Agent Blocked On:` line names this one, with what still blocks it,
   or the `unblock` to run. And the development branch is merged into the
   branches stacked on it.

## The collaboration guide

`COLLABORATION.md`, at the root of the project's development branch, is
what a person who is new to the project reads first: how to set the
workflow up, and how the people in the project work together through
issues. It is about this workflow only (coding style and testing rules
belong in a `CONTRIBUTING.md`).

- **Part one is this skill's,** copied from `COLLABORATION.template.md`,
  beside this file, and not edited in the project. Its first line names
  the version of the skill it was copied from. It describes the usual
  layout, and says that part two has what differs.
- **Part two is the project's own:** setting up (with the issues'
  repository, when it is one of their own), the people, the branches (the
  development branch's name, its remote when that isn't `origin`, and the
  release branch's name when it is apart), the full checks and what they
  need. The template has its headings, and an Agent fills them in from
  `config.yaml` and the issues directory's `README.md`, and shows its
  person the result.
- **When the skill's version changes,** the Agent that applies the
  change (see "Keeping this skill current") replaces part one with the
  template's, from the top of the file down to the heading "Part two:
  this project", and leaves part two as it is.
- **Where the release branch is apart,** the guide is changed on the
  development branch like any other file, and reaches the release branch
  with a release. A new clone often starts on the release branch, so part
  two says which branch to switch to.

## Splitting

The Agent may split an issue into several (closing it, with a note
naming the new ones) or spawn sub-issues (keeping it open as their
parent, and closing it when they have all closed). Each new issue names
the one it came from in its `Parent:` line, and is assigned to the same
person.

## Markdown style

Issues are read in a plain text editor as much as rendered, so:

- **Lines at most 100 characters.**
- **Tables aligned:** columns padded so that the `|`s line up in the raw
  text.
- **A table too wide for that** becomes a list (one item per row, as in
  "The script, and locks" above), or a grid table whose cells wrap over
  several lines:

      +---------+------------------------------------+
      | Command | What it does                       |
      +=========+====================================+
      | take    | creates the lock atomically, and   |
      |         | checks "Agent Working"             |
      +---------+------------------------------------+

## Blocked commands

When a command is blocked, by a sandbox or by a permission rule or check,
don't ask to run it unsandboxed or retry it some other way round the
block. (A command that a setting should allow may just be written in a
form the setting doesn't match. A sandbox exclusion matches only a plain
command that is the whole call: no pipes, no chaining, no `cd` in the same
call, and no options before the subcommand, such as `git -C <repo>` or
`git -c ...`. So `cd <repo>` as a command of its own, if the shell isn't
there already, then run `git push origin main` as another; never
`git -C <repo> push origin main`.) Find a different approach that stays
within it (such as a `python3` script, a path under `$TMPDIR`, or a
file-editing tool). If there is none, write in the issue what was blocked
and why, and move on to other work. In either case, recommend the change
to the project's settings (for Claude Code, `.claude/settings.local.json`)
that would stop the same block next time: an entry in
`sandbox.excludedCommands`, a path for `sandbox.filesystem.allowRead` or
`allowWrite`, or a rule in `permissions.allow`, with the exact JSON to add
and why. Offer a command for the Owner to run
themselves only for what no setting can cover, such as an interactive
login. `README.md`, beside this file, has the settings that the
workflow's own commands need ("Sandboxes and permissions").

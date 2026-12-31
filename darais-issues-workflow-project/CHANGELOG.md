# Changes to the Darais Issues Workflow

Each version, newest first: what changed in `SKILL.md` and `issues.py`
(`lock.py` before 2.0.0), so that a project on an older version can see
what to do differently after updating, and how to migrate its issues
directory when it must.

## Unreleased

Each project has its own copy of the skill, committed in the project, and
how that copy is updated is a setting of the project's. Until now the
repository's root was the skill, and every person kept one clone of it,
in `~/.claude/skills/darais-issues-workflow`, which served all of their
projects and was pulled at the start of every session (the `SessionStart`
hook) and of every round (3.2.0). So a release reached every project on a
machine at once, whether or not the project was ready for it; two people
in one project could run two versions; and everyone who joined a project
had a skill to install and settings to make. David (2026-12-30): "Right
now when someone is using this skill, it automatically pulls in updates
to the skill. I want this to be optional, and for there to be a
configuration flag for it in the config yaml". And the next day: "I wonder
if instead each project should include a copy of this skill local to the
project [...] And then collaborators would automatically get the right
version of the skill when they just do regular pulls on the repo. This
would also allow different projects to use different versions of the
skill if they'd like, because the checkout is local to the project." By
his decisions of that day, the copy is the only kind there is ("I'd like
to make it the only kind"); it is a plain copy, with no `.git` and no
submodule; updating stays a setting ("I want automatic updating to either
be `every-round-auto`, `every-round-confirm`, `on-request` or `manual`,
where `auto` vs `confirm` is just that `confirm` asks the user to confirm
the upgrade after summarizing the changes."); a major version always asks
("Yes, let's always ask for major versions."); and the repository is two
skills ("let's actually make the "root" skill the "init" skill (still
called `darais-issues-workflow`), and then have a subdirectory that
contains the "project" skill (called `darais-issues-workflow-project`),
which is where everything that is in the skill now will move to."). A
major version: every project is moved to a copy, once, by the steps under
"Moving a project to its copy of the skill" below, and until then nothing
else can be done in it.

- **Two skills in one repository.** The repository's root is the
  *starting skill*, still named `darais-issues-workflow`: a new
  `SKILL.md`, which says how a project gets the workflow, with
  `project-setup.sh`, `README.md`, `update.sh`, `test_issues.py`, and the
  repository's own `CLAUDE.md` and `COLLABORATION.md`. The folder
  `darais-issues-workflow-project/` is the *project skill*, named so:
  everything that was the skill until now (`SKILL.md`, `CHANGELOG.md`,
  `issues.py`, `issues-setup.sh`, `full-checks.sh`, `checkout.sh`,
  `watch.sh`, `Makefile`, the two templates), and a `README.md` of its
  own. A person installs the starting skill as before, by cloning the
  repository to `~/.claude/skills/darais-issues-workflow`. The starting
  skill has no version of its own: the version is the project skill's.
- **A project's copy** (`SKILL.md`, "Keeping this skill current"): the
  project skill's folder, whole, as plain files, committed on the
  project's development branch, at
  `skills/darais-issues-workflow-project/`.
  A file `SOURCE` in it says what it is a copy of: the URL, the commit,
  the version, and each file's SHA-256. Two symbolic links to it, also
  committed, are how agents find it as a skill:
  `.claude/skills/darais-issues-workflow-project` (Claude Code) and
  `.agents/skills/darais-issues-workflow-project` (Codex). An Agent can
  write the copy by its real path, and can't write under
  `.claude/skills/`, so the links are made once, by a person. Nobody
  edits the copy in a project: an improvement is an issue of the skill's
  own repository.
- **Someone who joins a project installs nothing:** their clone of the
  project has the copy and the links, and they run
  `sh skills/darais-issues-workflow-project/issues-setup.sh` from it.
- **`project-setup.sh`,** new, at the repository's root, is run from a
  project's root (`sh <clone>/project-setup.sh [--url <url>]`): it
  fetches the latest release, makes the first copy, makes the two links,
  warns if git ignores any of them, and prints what is next. It commits
  nothing, and leaves alone what is there already. It is a person's
  command wherever an Agent's sandbox keeps it from writing under
  `.claude/skills/` or from reaching the remote.
- **How a copy is updated is the setting `skill.update`,** with four
  values:
  - `every-round-auto`: at the start of every round the Agent looks for a
    newer release; if there is one, it takes it and applies it without
    asking, and says what changed in its report;
  - `every-round-confirm`: the same look; the Agent summarizes what the
    release changes, and takes it once its person has said yes, and until
    then each round goes on with the project as it is;
  - `on-request`: nothing looks, and the Agent looks and takes when its
    person asks;
  - `manual`: the Agent never changes the copy; a person takes a new
    version (`make skill-update`), and the Agent applies it to the
    project at its next round, once they have said yes.

  A major version is shown to its person first under every one of them,
  as before. And `every-round-auto` approves new versions of the skill
  and nothing else: no merge, no release, nothing that an issue asks for.
  David: "I want "every-round-auto" to only apply to updating the skill
  version."
- **The settings** (`SKILL.md`, "The project's settings", and
  `config.template.yaml`): the `skill` record is `checkout`, the copy's
  folder; `url`, the skill's repository; and `update`, above.
  `skill.kind` and `skill.updated-by` are gone. A `config.yaml` that
  still has them stops every command of this version's `issues.py` that
  reads the settings (`list`, `commit` and nearly all the others; not
  `skill`), and an older `issues.py` refuses the new keys: so a project's
  copy and its `config.yaml` change together. The skill's own release
  branch is `main`, which is a fact about its repository and no setting.
- **`issues.py skill`,** a new command, prints the copy's folder, its
  version, the commit and the URL that it was taken from, the settings'
  `skill.url` where that is another URL, the project's `skill.update`,
  and whether the copy was edited here, with the files.
- **`issues.py skill take <commit>`,** a new command, replaces the copy
  with the project skill of a commit that the project's own repository
  has already, fetched by a plain command of its own (`git fetch <url>
  main`, then `skill take FETCH_HEAD`). It refuses a commit that is no
  release of the skill, an older version than the copy's, a copy that was
  edited here (`--discard-edits` overrides that), and a folder that isn't
  a copy that it made. It commits nothing, and neither fetches nor
  pushes: it prints the `git add` and the commit's name
  (`darais-issues-workflow: 4.0.0 → 4.1.0`). `skill take --fetch` fetches
  by itself, and is for a person, as `assign --sync` is. Both commands
  work with no `config.yaml`, and with one that doesn't read.
- **`make skill-update`,** a new target of the `Makefile`, runs `skill
  take --fetch`. The `Makefile`'s `ISSUES_SKILL` is
  `skills/darais-issues-workflow-project`, where it was the personal
  clone.
- **"Keeping this skill current"** (`SKILL.md`) is written anew. At
  every round, whatever the setting, the Agent compares the copy's
  version with the project's `workflow-version`: a copy that is newer was
  taken and not applied, and is applied; a project that is newer means
  that this checkout hasn't pulled the copy. The look for a newer release
  is `issues.py skill` and `git ls-remote <skill.url> refs/heads/main`;
  the same commit ends it. A newer one is fetched, and read from the
  fetched commit before it is taken. Taking it is `skill take`, the new
  `SKILL.md` read again from the file, the changelog applied, **one
  commit on the development branch** with the copy and what the version
  changes beside it, pushed, and then the issues directory's part, with
  the new `workflow-version`. A push of the development branch that is
  refused is taken back, and the look made again. It is the one change
  that an Agent makes to the development branch with no issue and no
  "merge": the project's setting, or its person's yes, stands for it.
- **What goes away:** the personal clone as the skill of every project;
  the `SessionStart` hook; the `clone`, `link` and `submodule` kinds of a
  skill's checkout, with `skill.kind` and `skill.updated-by`; 3.2.0's
  `cd`, `pwd` and `git pull` in a clone at the start of a round; and the
  clone's entry in each person's `permissions.additionalDirectories`.
- **`update.sh` is a stub,** kept so that a hook that someone still has
  set up doesn't fail: it pulls the clone, quietly, and in a project that
  uses the workflow it prints one line, which says to remove the hook
  (and, in a project with no copy yet, that the project is still to be
  moved). A later version removes the file.
- **"A round"** (`SKILL.md`): step 1 no longer starts with the update of
  a checkout. The skill's turn comes after the pulls of the issues and of
  the development branch, which brings the copy as anyone else has
  updated it. Step 6 names the one more push that there is, and step 8,
  the second look, compares the two versions again and doesn't look for
  a release.
- **`issues-setup.sh --new`** fills in the skill's URL in `config.yaml`
  too, from the copy's `SOURCE`.
- **`README.md`:** the root's is for a person reading the repository
  (the two skills, installing the starting one, starting a project).
  What a project's people need is in the project skill's own
  `README.md`, which a project has in its copy: "Watching the issues",
  "Working with other people", "Updating", "Sandboxes and permissions"
  and "Trust".
- **`COLLABORATION.template.md`,** part one: "Setting up, once" is a
  clone of the project and `issues-setup.sh` from its copy, with nothing
  of a person's own to install; the commands name
  `skills/darais-issues-workflow-project/`; and "Day to day" says how
  the copy is updated.

### Moving a project to its copy of the skill

Once per project, by one person and their Agent, in the first round
after that person's clone of the skill's repository has become this
version. The round does this and nothing else. Here `<clone>` is that
clone (`~/.claude/skills/darais-issues-workflow`), `<copy>` is
`skills/darais-issues-workflow-project`, and the issues directory is
`issues`. Each step says who does it.

**The clone's root is the starting skill from then on,** and what was at
its root is in its folder `darais-issues-workflow-project/`. So every
project of that person's that still runs the clone's root finds no
`issues.py` there (its Agent's rounds, its `Makefile`, the commands of
its guide), and each is moved in turn, at its next round. The clone is
brought to this version by the Agent's own pull at the start of a round,
as 3.2.0 has it, or by the hook; or by the person, in their terminal
(`git -C ~/.claude/skills/darais-issues-workflow pull --ff-only`).

First the Agent commits what its person has changed in the issues, with
git itself (`git -C issues add --all`, then `git -C issues commit`):
there is no `issues.py` to do it, since the clone's root has none any
more, and this version's stops on the project's `config.yaml` as it is.
Then it pulls the issues (`cd issues`, `git pull --rebase --autostash
origin issues` and `cd ..`, each a command of its own; not where they
have no remote) and the development branch (`git pull --ff-only <remote>
<development branch>`; not where it has no remote). If the pulls bring
the folder `<copy>`, someone has moved the project already: the Agent
reads `<copy>/SKILL.md` as a file, and the round goes on by it, as any
other. Otherwise the Agent shows its person these steps, before any of
them is done; asks them which `skill.update` the project is to have (it
recommends `every-round-confirm`); and asks them to make sure that the
others have pushed their changes to issues.

1. **The person makes the copy and the links,** in their own terminal,
   in the project's root, on the development branch:

       sh ~/.claude/skills/darais-issues-workflow/project-setup.sh

   (An Agent in a sandbox can't: it may not write under
   `.claude/skills/`, and can't reach the remote.) It fetches the latest
   release from the clone's `origin` (or from `--url <url>`), makes
   `<copy>` from it, with its `SOURCE`, and makes the two links. It
   commits nothing. A project that has the skill as a git submodule runs
   the submodule's `project-setup.sh` instead, once `git submodule update
   --remote <its folder>` has brought it to this version.
2. **The Agent reads `<copy>/SKILL.md`,** as a file, whole: the rest is
   done by its text. `python3 <copy>/issues.py skill` now prints the
   copy's version and what it is a copy of, and says that `update` is not
   set.
3. **The Agent changes the settings,** in `issues/config.yaml`. The
   `skill` record, which was, for a clone,

       skill:
         checkout: ~/.claude/skills/darais-issues-workflow
         kind: clone
         updated-by: hook

   becomes, with the comments that `<copy>/config.template.yaml` has for
   it,

       skill:
         checkout: skills/darais-issues-workflow-project
         url: <the URL in the line `url:` of `<copy>/SOURCE`>
         update: <what its person chose>

   and `workflow-version` becomes this version, `4.0.0`. It checks the
   file with `python3 <copy>/issues.py config`, until that prints the
   settings. Where the issues directory's `README.md` speaks of the skill
   (its clone, its path, the hook), the Agent makes that true. Then it
   commits there, and doesn't push yet:

       git -C issues add config.yaml README.md
       git -C issues commit -m "The skill is a copy in the project"

   (Without `README.md`, where it didn't change.)
4. **The Agent makes one commit on the development branch,** with the
   files staged by name:
   - the copy and the two links (`git add <copy>
     .claude/skills/darais-issues-workflow-project
     .agents/skills/darais-issues-workflow-project`). If git ignores one
     of them, `project-setup.sh` has said so: the `.gitignore` is
     narrowed until it doesn't;
   - part one of the project's `COLLABORATION.md`, copied again from
     `<copy>/COLLABORATION.template.md` (`SKILL.md`, "The collaboration
     guide"), and what part two says of the skill: there is nothing of a
     person's own to install any more;
   - the project's `Makefile`, where it has the workflow's targets:
     `ISSUES_SKILL = skills/darais-issues-workflow-project`, and the new
     target `skill-update`, from `<copy>/Makefile`;
   - where the project had the skill as a submodule: its removal, and
     that of the project's own link to it (`git rm`);
   - the line of the project's `CLAUDE.md` that points to the skill,
     which the Agent proposes to its person and changes once they have
     said yes, to such as: "Work is tracked in `issues/` with the Darais
     Issues Workflow: the skill `darais-issues-workflow-project`, which
     is the project's own copy, in
     `skills/darais-issues-workflow-project/`. Read its `SKILL.md`, and
     `issues/config.yaml` and `issues/README.md`, before working on an
     issue."

   The commit is named for the project's old version and the copy's:
   `darais-issues-workflow: 3.2.0 → 4.0.0`. Whatever else in the project
   names the clone's path and isn't the Agent's to change (a permission
   rule in the project's Claude Code settings, say), it proposes to its
   person, with the exact text.
5. **The Agent shows its person the two commits, and pushes them once
   they have said yes:** the development branch first, then the issues,
   so that whoever sees the new settings can get the copy.

       git push <remote> <development branch>
       cd issues
       git push origin issues
       cd ..

   (Each a command of its own; none where the branch has no remote.) If
   the push of the development branch is refused, someone pushed first:
   the Agent takes its commit back with its changes kept (`git reset
   --soft HEAD~1`: it is unpushed), pulls, commits again and pushes. If
   that pull brings a copy, someone else has moved the project: the
   Agent stops, and tells its person.
6. **Everyone else pulls,** the development branch and the issues, by
   hand (`git pull`, then `make issues-pull`) or at their Agent's next
   round, and installs nothing: their checkout then has the copy and the
   links, and their `ME.md` and `TODO.md` are as they were. A session
   that started before the pull may not list the project's skill: a new
   session, or `/reload-skills`, does. **Each of them brings their own
   clone of the skill's repository to this version too,** if they keep
   one (`git pull` in it), or removes it: a clone that stays behind still
   answers to "make progress on issues" with the old text, and its
   `issues.py` refuses the project's new settings.
7. **What each person removes from their own settings,** once every
   project of theirs has its copy, in `~/.claude/settings.json`: the
   `SessionStart` hook that runs `update.sh` (which, until then, prints a
   line that says so), and the clone's entry in
   `permissions.additionalDirectories`. The rules of the copy's
   `README.md`, "Sandboxes and permissions", stay as they were. The clone
   itself stays for whoever starts new projects: its root is the starting
   skill. The Agent says which settings, and changes none of them.

If the copy is of a later version than this one, the project's
`workflow-version` is behind it after these steps, and the next round
applies the rest, as `SKILL.md` says ("Keeping this skill current").

A project of a version before 3.0.0 applies the earlier entries first,
from its own version up, each as that entry describes it. The commands
that those entries name are run from the copy, so step 1 here comes
before them: `python3 <copy>/issues.py` wherever they say `<checkout>`
or `~/.claude/skills/darais-issues-workflow`. And where 3.0.0's step 1
writes the `skill` record of `config.yaml`, it is written as step 3 here
has it, since this version's `issues.py` refuses `skill.kind` and
`skill.updated-by`.

## 3.2.0 (2026-12-31)

The Agent updates the skill's checkout at the start of every round, and
no longer once per session. Until now the checkout was made current once
in a session: by the `SessionStart` hook as the session started, or by
the Agent in the session's first round. A session can last for days and
many rounds, and a release then reached it only when a new session
started. David (2026-12-31): "I want to change the skill so that it
auto-updated on every "round" (i.e., every "make progress on issues"
command), not every "session"."

- **The update, every round** (`SKILL.md`, "Keeping this skill
  current"): in step 1 of every round the Agent pulls a clone, with the
  three plain commands there were and a `pwd` among them (`cd
  <checkout>`, `pwd`, `git pull --ff-only`, and `cd` back to the project,
  each a call of its own), or runs `git submodule update --remote
  <checkout>` for a submodule, whose move is committed on the development
  branch as before. A clone that is up to date already is the usual
  result, and costs a second.
- **The Agent pulls only if `pwd` prints the checkout's path.** After a
  `cd` that didn't carry over, the shell is still in the project, whose
  own branch the pull would move. `pwd` is a call of its own, made after
  the `cd` has returned: in one call with the `cd` it says nothing of the
  next call, and sent together with the `cd` it can print the old
  directory.
- **What the pull of a clone needs:** the checkout as a working directory
  of the session, so that the `cd` carries over to the next command, and,
  in a sandbox, a plain `git pull` let through to the remote. For Claude
  Code these are settings of the person's own: the checkout's path in
  `permissions.additionalDirectories`, and `git pull *` in
  `sandbox.excludedCommands`. Where the pull can't be run (the `cd`
  doesn't carry over, or the command is blocked) or fails (offline, say),
  the Agent goes on with the checkout as it is, says so in its report,
  once in a session, with the setting that would allow it, and tries no
  other form.
- **The `SessionStart` hook stays, as an addition to the Agent's pull.**
  It was one of two ways to keep a clone current, and the Agent ran
  nothing when the hook's line was in context. Now a round doesn't rely
  on it: the Agent pulls whether or not the line is there. The hook still
  runs `update.sh`, which does what it did (only its comment changed): it
  pulls the clone at the start of a session and prints the line with the
  two versions. So a session that runs no round has a current checkout, a
  person sees the versions as the session starts, and a checkout with no
  clone of the issues is told so.
- **A session that has the old text:** a session loads the skill's text
  once, and a pull in a later round may bring a newer one. So after the
  update the Agent reads the version at the top of `SKILL.md` in the
  checkout: the file, not the text that the session loaded. If it is
  newer than the version of the text that the Agent last read in the
  session (the text that the session loaded, or the file, as it read it
  again in an earlier round), it reads the whole of `SKILL.md` again,
  from the file, before anything else in the round, and the round goes by
  the file. So the file is read again once for each new version, and not
  once a round.
- **The comparison with the project's `workflow-version`** is as it was,
  with all that follows from it, but for one clause: where this file's
  version is the newer, the Agent re-reads the file "unless it has just
  read it, above". The version compared is the file's; the hook's line
  may serve in a session's first round, when it is in context.
- **"A round"** (`SKILL.md`): step 1 starts with the update of the
  skill's checkout, in every round. Step 8, the second look before a
  report, repeats the commit, the pulls, the push and the fetch of the
  mocks, and not the update.
- **`README.md`:** "Updating" has the Agent's update at every round and
  the hook's at a session's start, what each is for, and the settings
  that the Agent's pull needs; a release reaches a project at its next
  round. In "Sandboxes and permissions", the setting that makes the clone
  a working directory is for every clone, where it was only for one in a
  folder of the person's own.
- **`skill.updated-by`** (the comment in `config.template.yaml`, and
  `SKILL.md`, "The project's settings"): the key and its two values are
  as they were, and mean something else. The Agent updates the checkout
  at the start of every round in either case, and the setting says what
  else does: with `hook`, a `SessionStart` hook that runs its `update.sh`
  pulls it too, at a session's start; with `agent`, nothing else does. It
  was a choice between the hook and the Agent, "once per session".
- **`COLLABORATION.template.md`** is unchanged.

What a project does: in the issues directory, set `workflow-version` in
`config.yaml`, commit, and push the `issues` branch (where it has a
remote). There is nothing to migrate, and nothing changes on its
development branch, so an Agent applies this without asking. Besides:

- **Each person makes the skill's clone a working directory of their
  sessions,** if it isn't one, so that their Agent can pull it. In their
  `~/.claude/settings.json`, with the folder the clone is really in:

      "permissions": {
        "additionalDirectories": ["~/.claude/skills/darais-issues-workflow"]
      }

  `git pull *` is in `sandbox.excludedCommands` and in
  `permissions.allow` already, where the settings of `README.md`,
  "Sandboxes and permissions", are in place. Until the clone is a working
  directory, the Agent says in its report, once in a session, that it
  couldn't pull, and a hook that is set up still pulls the clone at a
  session's start.
- **Nothing else changes in `config.yaml`:** `skill.updated-by` keeps its
  key and its two values, so a project's file is right as it is.
- **Part one of `COLLABORATION.md` is not copied again:** the template's
  didn't change.

## 3.1.0 (2026-12-31)

The files that an Agent leaves for an issue's Owner to look at, in
`mocks/<issue>/`, reach everyone who works in the project. Until now git
ignored them and nothing else carried them, so they were on one machine
only. David (2026-12-30): "It's not easy to share mocks with other
collaborators, because they're purely local and not pushed to the repo
[...] Is there any lightweight solution for sharing files through the repo
to collaborators, but in a way where they don't just accumulate space in
the repo?" By his decisions of the next day, each issue's mocks are a git
ref of their own, deleted when the issue closes ("Yes, I like the "one ref
per issue" idea."); they are published at every hand-off; the copies of a
branch's files stay among them ("It's nice to have a folder that has them
all in one easy to find place, and they will get deleted and garbage
collected eventually."); and "I want everyone to pull all mocks on every
pull."

- **A ref for each issue,** `refs/mocks/<issue>`, in the repository of the
  issues (`SKILL.md`, "Copies for review"). Each publication is a commit
  of the folder `mocks/<issue>/`, on top of the last. The ref is deleted
  when the issue closes, and git then gives the space back in time. The
  branch `issues` never has the files: its `.gitignore` still has
  `/mocks/`.
- **`issues.py mocks`,** a new command, brings the folders and the refs
  into step. It updates the folders to the mocks that were fetched,
  commits the changed folders of its person's own issues, removes those of
  closed issues, and prints the push and the deletion that are left to
  run. Like the rest of `issues.py`, it neither fetches nor pushes.
  `--refs` prints only the refs to push.
- **The fetch** is a plain command in the issues directory, after the
  pull:

      git fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'

  A round runs it, then `issues.py mocks`, in its step 1 and when it looks
  again; and a hand-off runs `issues.py mocks`, then pushes the issue's
  ref with the `issues` branch ("A round").
- **`issues.py close`** deletes the issue's `refs/mocks/<issue>` with its
  folder, and prints the deletion of the published one, `git push origin
  --delete refs/mocks/<issue>`, which the Agent runs after the push of the
  `issues` branch.
- **`make issues-pull`** fetches the mocks and updates the folders after
  its pull, and **`make issues-push`** publishes those of its person's
  issues with the `issues` branch.
- **An ordinary clone, fetch or pull doesn't get the mocks,** nor does a
  list of the branches show them: only the fetch above brings them, and it
  brings those of every issue that isn't closed.
- **Nothing is forced, and nobody's change is written over.** A folder
  that has changes of its own is left as it is when newer mocks are
  published, and `issues.py mocks` says how to get them. Only the side of
  an issue's Owner publishes. When two checkouts of theirs both did, the
  second's push is refused, and `issues.py mocks` says that they diverged
  and how to publish on top of the other.
- **Where the issues have no remote,** there is nowhere to publish to:
  `issues.py mocks` says so and does nothing, and the folder is as it was.
- **`.DS_Store` is left out of everything.** macOS's Finder writes one in
  every folder that it shows. David (2026-12-31): "Yes, I want `.DS_Store`
  left out of everything." In `mocks/<issue>/`, at any depth, `issues.py
  mocks` never publishes it, and it is no change to the folder. From the
  issues' own commits, the line `.DS_Store` in the issues directory's
  `.gitignore` keeps it out, which `issues-setup.sh --new` now writes.

What a project does:

1. In the issues directory, set `workflow-version` in `config.yaml`, and
   add the line `.DS_Store` to `.gitignore`. If git tracks one there
   already, stop tracking it: `git -C issues rm --cached <path>`. Commit,
   and push the `issues` branch (where it has a remote).
2. On its development branch, so after its person's yes: copy part one of
   its `COLLABORATION.md` again from the template (`SKILL.md`, "The
   collaboration guide"), since part one changed, and take the
   `Makefile`'s issue targets again, if it has a copy of them.

An Agent's round and hand-off follow `SKILL.md`. There is nothing to
migrate: the mocks that a checkout already has are published at their
issue's next hand-off, or by its next round, if that comes first.

## 3.0.0 (2026-12-31)

A project's settings are in a config file, `config.yaml`, in its issues
directory. Until now they were in `PROJECT.md`, in prose, a table of the
people that `issues.py` parsed out of it, and a line that `update.sh`
found the version in, with the steps of the full checks in a script of
their own, `checks.sh`; and which variant of the workflow a project is
could be read there only by an Agent. David (2026-12-30): "I want a proper
"config file" for this skill. Right now, lots of settings live in and are
parsed from PROJECT.md. I want all of the appropriate configurations to
instead live in `config.yaml`. I also want all of the settings related to
which "variant" of the skill being used to be explicitly reflected in this
settings file, e.g., what the release, development and issues branches
are, whether or not they are branches or separate repos, and whether or
not they are pushed to remote or just purely local." By his decisions of
the next day, the file is a subset of YAML, read by a small reader of our
own with no dependency; `PROJECT.md` goes away, and what it said that is
no value moves to the issues directory's `README.md`; and the steps of the
full checks move into the file. A major version: every project is
migrated, once, by the steps under "Migrating to config.yaml" below, and
until then nothing else can be done in it, since `issues.py` stops in an
issues directory that has no `config.yaml`.

- **The file and its keys** (`SKILL.md`, "The project's settings"):
  `workflow-version`; `people`; `issues`, with the directory, whose
  repository it is, its remote, its URL and what ignores it;
  `development` and `release`, each with a branch and a remote; `skill`,
  with where the checkout is, what kind it is and what updates it;
  `worktrees`; and `checks`. Each choice that a project has is a key with
  named alternatives (`repository: project` or `own`, `remote: none`),
  and all but `issues.url` and `checks` are in every project's file.
  `issues.remote` is `origin` or `none`, and `none` only with `repository:
  own`; the other two remotes may have any name. There is no new variant:
  the file says which of those there were a project is, and an Agent goes
  by it as it went by `PROJECT.md`.
- **The reader** is in `issues.py`, which still needs nothing but Python.
  It takes comments, `key: value` lines, and one level under a `key:`,
  either such lines or a list of records; and whatever it takes means the
  same to a real YAML reader. It refuses everything else (a tab, a key
  that occurs twice, deeper nesting, `[...]`, a value over several lines,
  an anchor), with the line and what is allowed. So are an unknown key, a
  missing one, a value that isn't one of a setting's alternatives, and a
  placeholder of the template that is still there: a mistake in the
  settings stops the script that reads them, in place of being passed
  over.
- **`issues.py config`,** a new command, checks the file and prints the
  settings, one per line (`development.branch: dev`); `issues.py config
  <key>` prints one of them, and `issues.py config checks` the steps of
  the full checks, for a shell.
- **The people** are the list `people`, with the `name`, `folder` and
  `agent` that the table's columns had. A `folder` is in lower case, with
  no spaces, as `SKILL.md` said, and is now refused if it isn't.
- **The steps of the full checks** are the records of `checks`, each with
  its `name`, its `directory` and the command line to `run`, which
  `full-checks.sh` gives to a shell (so `a && b` needs no script). They
  were the lines `step <name> <directory> <command ...>` of `checks.sh`,
  which was itself a shell script. What `full-checks.sh` prints, its logs
  and its exit status are as they were; with no steps it passes, and says
  that there are none.
- **`update.sh`** takes the project's version from `config.yaml`, and
  from `PROJECT.md` where there is no `config.yaml`, so that the line it
  prints in a project not yet migrated shows that the skill is newer.
- **`issues-setup.sh --new`** writes `config.yaml` from the template, and
  fills in what it knows: the issues' directory, whose repository it is,
  its remote, and its URL. It makes no `PROJECT.md` and no `checks.sh`.
- **The template** is `config.template.yaml`, in place of
  `PROJECT.template.md`: a comment on each setting says what it means and
  what it may be. It isn't valid until its placeholders are filled in.
- **What is prose** goes in the issues directory's `README.md`, with what
  the project adds to the workflow: who else reviews a merge, how a
  release is cut or where that is written, how to run commands in the
  sandbox (`SKILL.md`, "The project's settings").
- **`watch.sh`,** and so `make watch`, watches `config.yaml`.
- **The collaboration guide's template,** in both its parts, and
  **`README.md`** say `config.yaml` where they said `PROJECT.md` and
  `checks.sh`.

### Migrating to config.yaml

Once per project, by one person's Agent, in the first round after the
skill's checkout has become this version. The round does this and nothing
else. Here `<checkout>` is the skill's checkout, and the issues directory
is `issues`.

First the Agent commits what its person has changed in the issues, with
git itself (`git -C issues add --all`, then `git -C issues commit`), since
`issues.py commit`, like every command of `issues.py`, stops until there
is a `config.yaml`. Then it pulls the issues (`cd issues`, `git pull
--rebase --autostash origin issues` and `cd ..`, each a command of its
own; not where they have no remote). If the pull brings a `config.yaml`,
someone has migrated the project already, and the round goes on as any
other. Otherwise the Agent asks its person to make sure that the others
have pushed their changes to issues, and shows them the migration, before
it applies any of it: the `config.yaml` of step 1, with step 2's steps in
it, what step 3 moves, and the changes of step 6, which are on the
development branch and wait for their yes.

1. **Write `issues/config.yaml`,** from `config.template.yaml` and the
   project's `PROJECT.md`:

   | In `PROJECT.md`          | In `config.yaml`                          |
   |--------------------------|-------------------------------------------|
   | The people, a row each   | `people`, a record each: `name`, `folder` |
   |                          | (without its backticks) and `agent`       |
   | The issues directory:    |                                           |
   | - the folder             | `issues.directory`                        |
   | - where its branch is    | `issues.repository`, `issues.remote`,     |
   |                          | `issues.url`                              |
   | - what ignores it        | `issues.ignored-by`                       |
   | The skill's checkout:    |                                           |
   | - where it is            | `skill.checkout`                          |
   | - what is there          | `skill.kind`                              |
   | - what keeps it current  | `skill.updated-by`                        |
   | Workflow version         | `workflow-version`: this version          |
   | The development branch   | `development.branch`,                     |
   |                          | `development.remote`                      |
   | The release branch       | `release.branch`, `release.remote`: the   |
   |                          | development branch's, when it is the same |
   | Worktrees                | `worktrees`                               |
   | The full checks          | `checks` (step 2)                         |
   | Anything else            | `README.md` (step 3)                      |

   In a project whose repository has no remote, and whose issues are in
   that repository, `issues.remote` is `origin` all the same: the folder
   is a clone, whose `origin` is the project's repository.
2. **Turn each line of `checks.sh`,** `step <name> <directory> <command
   ...>`, into a record of `checks`, in the same order:

       step tests . cargo test --workspace

   is

       checks:
         - name: tests
           directory: .
           run: cargo test --workspace

   A command that has ` #` or `: ` in it goes in quotes. Anything else
   that `checks.sh` did in shell (a variable, a condition, a function)
   goes in a script in the project, which a step runs: on the development
   branch, so with step 6's changes.
3. **Move the prose of `PROJECT.md`** that is no value to the issues
   directory's `README.md` (made for it, if there is none): who else
   reviews a merge, how a release is cut, the folder of long-lived
   worktrees, what the full checks need, sandbox rules. Where that
   `README.md` names `PROJECT.md` or `checks.sh`, it now names
   `config.yaml`.
4. **Check it:** `python3 <checkout>/issues.py config`, until it prints
   the settings. It names what is wrong, one thing at a time, and then
   says that `PROJECT.md` and `checks.sh` are no longer read.
5. **Remove the old files, and commit:**

       git -C issues rm -q PROJECT.md checks.sh
       git -C issues add config.yaml README.md
       git -C issues commit -m "The settings move to config.yaml"

   (Without `checks.sh`, or `README.md`, where the project has none.)
   Then the push, as every push of the issues: `cd issues`, `git push
   origin issues` and `cd ..`, each a command of its own, and none where
   the issues have no remote.
6. **On the development branch,** after its person's yes, in one commit:
   part one of the project's `COLLABORATION.md`, copied again from the
   template (`SKILL.md`, "The collaboration guide"); and what part two and
   the project's `CLAUDE.md` say of `PROJECT.md` and `checks.sh`, which is
   now said of `config.yaml`, or of the issues directory's `README.md`.
   Then the push.
7. **Everyone else** pulls the issues, by hand (`make issues-pull`) or in
   their Agent's next round, as above, and does nothing else in their
   checkout: `ME.md` and `TODO.md` are as they were. A checkout whose
   skill is older than this version can no longer work in the migrated
   project, since its `issues.py` finds no people there: it updates the
   skill first, as `SKILL.md` says ("Keeping this skill current").

A project of a version before 2.0.0 is migrated by 2.0.0's steps, with
steps 1 to 3 here in place of what those do in `PROJECT.md`, and before
their first `issues.py migrate`, which reads the people from
`config.yaml`.

## 2.12.0 (2026-12-30)

Every open issue has the same four header lines, always, each with its
value or with nothing after the colon. Until now only `Assigned:` was in
every issue, and the others only when they had something to say. David
(2026-12-30): "I want to change the "headers" for issues to always be
there, instead of optional, although their fields may be optional. E.g.,
an issue should always have "Blocked On:", although it's optional to put
something there after it." The two "Blocked On" lines stay two, by his
decision of the same day, and the order of the four is his.

- **The four lines and their order** (`SKILL.md`, "An issue"), under the
  status block:

      Assigned: David
      Parent: review-api
      Owner Blocked On: a name from Will
      Agent Blocked On: parser, printer

  `Parent:` was the last of them until now. `TODO.md` is as it was: its
  six boxes, and no header line.
- **Whatever writes an issue's status or header writes all four:**
  `issues.py new`, `assign`, `ask`, `answer`, `unblock`, `take` and
  `release` (and `migrate`, for a directory of version 1.x). `ask` and
  `new --parent` fill a line in, `answer` and `unblock` empty one, and
  none of them adds or removes a line.
- **An issue from before this** is read as it was: with any of the lines,
  in any order, and a missing one the same as an empty one. It gets the
  four, in the new order and with its values kept, when a command next
  writes it. Existing issues are not rewritten all at once, by David's
  decision, and there is no command for it.
- **`issues.py list`** shows the header lines that have a value, and
  never an empty one. The order it shows them in is unchanged: `Owner
  Blocked On:`, `Agent Blocked On:`, `Parent:`, then the marks.
- **`issues.py release <issue> blocked`** refuses an issue whose `Agent
  Blocked On:` line is empty or missing, and changes nothing: the Agent
  writes the issues it waits for in that line first. Nothing else says
  what an "Agent Blocked" issue waits for, and the line can now be there
  with nothing in it.
- **`issues.py close`** removes the status boxes and both `... Blocked
  On:` lines, as before, and keeps `Assigned:`. It keeps `Parent:` only
  when it has a value, so a closed issue looks as it did.

What a project does: set the workflow version in its `PROJECT.md`, and
nothing else. Its open issues get their lines as commands next write them,
and an issue written by hand may have them or not. There is nothing to
migrate.

## 2.11.0 (2026-12-30)

The list of the issues has a header for each of its sections, and what
is blocked on this person comes first. Until now `issues.py list` had
four groups with only a blank line between them, and nothing said what
each was. David (2026-12-30): "I want "section headers" for each of the
"sections" in the output. Right now there are newlines between sections,
and I want to replace that newline with a section header", with the
headers "Blocked on Me", "My Issues", "Unassigned" and "Other People's
Issues", "and I want them to appear in that order"; "I want the header
to be light text on dark background when the terminal is light themed,
and the inverse when the terminal is dark themed, if possible"; and "I
want "Blocked on Me" to be highlighted with a light yellow highlight
background".

- **The sections and their order** (`issues.py list`): "Blocked on Me"
  (other people's issues whose empty response block names this person,
  marked "needs you"), "My Issues", "Unassigned", "Other People's
  Issues". They are the four groups there were, with the same issues in
  each; the unassigned issues came first until now. "Blocked on Me" is
  only what other people wait for, not this person's own issues that
  wait for them. David: "Unblocking other collaborators blocked on you
  is the top priority in a collaboration." A section with no lines has
  no header, and there are no blank lines. Without `ME.md`, the sections
  are "Unassigned" and "Everyone's Issues". `--mine` prints what it did,
  with no header.
- **A header** is the line `== My Issues ==`. With `--color` it is a bar
  across the terminal, in bold reverse video, which swaps the terminal's
  own text and background colors: so it is light on dark in a light
  theme and dark on light in a dark one, and nothing has to find out
  which theme it is.
- **The lines of "Blocked on Me"** are on light yellow with `--color`,
  across the terminal, and the header isn't. David: "I just want the
  light yellow on every line in the Blocked on Me section... and not on
  the section header." The yellow is the same in every theme (229 of the
  256 colors), and the text on it is black, since a dark theme's light
  text can't be read on it. The status keeps its own color.
- **`--reverse`,** and so `make watch`, prints the sections last first,
  and the lines of each last first, with its header still above them. At
  the bottom of the window is now "Blocked on Me", and above it a
  person's own issues, with `TODO` the lowest of them.
- **"Paused" is gray in every theme:** ANSI "bright black" (90), in
  place of white (37). A light theme shows white as a light gray, which
  recedes as "Paused" should, but a dark theme shows it as bold white,
  the most prominent text of the list. The `…` of a line that was cut,
  in `list` and in `log`, has the same color.
- **`SKILL.md`** ("The script, and locks"), **`README.md`** ("Watching
  the issues") and `watch.sh`'s comment say so.

What a project does: nothing, beyond the workflow version in its
`PROJECT.md`. The list is read by people, and an Agent's triage,
`issues.py list --mine`, prints what it did. An Agent that reads the
plain `issues.py list` sees the headers, the lines `== … ==`, which are
no issues. There is nothing to migrate.

## 2.10.0 (2026-12-30)

The issues may be in a repository of their own, with a remote or with
none, and the development branch may have a remote other than `origin`, or
none. Until now the issues were always a branch of the project's
repository, and the code was on its `origin`, or the project had no
remote at all (2.9.0). A project whose `origin` hosts only its release
branch, and must never get the issues, the development branch or an
issue's branch, fits neither: `issues-setup.sh` would have given its
issues that `origin`, and `issues.py close` printed a deletion on it.
David, setting up such a project (2026-12-23), on the issues: "I want
(2), but also want to update the skill to allow the issues branch to be a
separate repo, and also to support that separate repo having its own
different remote, or no remote at all." And on the development branch,
which is local there: "I want (1), but also to update the skill to allow
for the development branch to be its own repo, either with separate
remote or no remote, just like I answered in your question about the
issues branch." By his decision (2026-12-30), the development branch as
its own repository means a remote of its own, or none: all the branches
stay in one repository on disk, since a merge needs them together.

- **"Where the issues live"** (`SKILL.md`): the branch `issues` is in one
  of three places, which the issues directory's setting names. It is a
  branch of the project's repository (the usual one, unchanged, 2.9.0's
  project with no remote included); or in a repository of its own, whose
  URL the setting gives, where every command in the folder is the same; or
  in a repository of its own with no remote, where the folder is the one
  copy and nothing is pulled or pushed. In the last, a round's step 1 is
  `issues.py commit` alone, a hand-off is committed and not pushed, and
  assigning is `issues.py assign` alone. The folder may be ignored in
  `.git/info/exclude`, for a project that wants no trace of the issues.
- **"The development branch and the release branch"** (`SKILL.md`): the
  commands for the development branch and for an issue's branch have
  `<remote>` where they had `origin`. It is the remote that the development
  branch's setting names: `origin`, another, or none, and then each of
  those commands is skipped. An issue's branch goes where the development
  branch goes. 2.9.0's "A project with no remote" is folded into this, and
  the rest of what it said holds: an issue's branch is never rebased nor
  amended, pushed or not. "Assignment", "A round" (steps 1 and 6),
  "Branches and worktrees", "Merging into the development branch" and
  "Closing an issue" follow both.
- **`issues-setup.sh`** has two options, and does what it did without
  them. `--from <url>` clones the issues from that repository, and with
  `--new` starts the branch and pushes it there; `--new --no-remote`
  starts a repository with no `origin`, and pushes nothing.
- **`issues.py assign --sync`,** and the `Makefile`'s `issues-pull` and
  `issues-push`, say that there is nothing to pull or push where the
  issues directory's repository has no `origin`, which is how the scripts
  know that the issues have no remote (they don't read `PROJECT.md`). The
  first still assigns, and the last still commits.
- **`issues.py close`** prints the hint `git push <remote> --delete
  issue/<issue>` for each remote of the project's repository that has the
  branch, and none where none has, in place of one for `origin` wherever
  there is an `origin`.
- **`PROJECT.template.md`:** the three alternatives of "The issues
  directory" and of "The development branch".
- **The collaboration guide's template:** part one still describes the
  usual layout, with a paragraph, "Where a project differs"; part two
  asks for the issues' repository ("Setting up here") and for the
  development branch's remote ("The branches").
- **`README.md`,** step 3: the two options.
- **The skill's own repository** tracks its work with the skill, on two
  branches: `dev`, which its issues merge into, and `main`, which every
  project pulls, and which now moves only at a release. `README.md`,
  "Updating", says how an improvement is published. `CLAUDE.md` and
  `COLLABORATION.md` there are that repository's own, and nothing that
  a project reads.

What a project does: set the workflow version in its `PROJECT.md`; and on
its development branch, so after its person's yes, copy part one of its
`COLLABORATION.md` again from the template, which gains "Where a project
differs", and take the `Makefile`'s issue targets again, if it has a copy
of them. Nothing else, unless it is of one of the new kinds. Then its
`PROJECT.md` says so in the skill's words, in "The issues directory" and
"The development branch", as `PROJECT.template.md` has them; part two of
its guide says so too, in "Setting up here" and "The branches"; and a copy
of the `Makefile` that it changed by hand for want of this can be the
skill's again. There is nothing to migrate.

## 2.9.0 (2026-12-23)

A project with no remote: what the workflow skips there. Since 2.0.0
such a project keeps its `issues` branch in its own repository, with
`issues/` a clone of it, and `issues-setup.sh` has a test of that. But
`SKILL.md` still had an Agent pull and push the code through an `origin`
that the project's root doesn't have: `git pull --ff-only origin
<development branch>` in a round's first step and before a merge, `git
push origin <development branch>` after one, and `git push origin
issue/<issue>` at every hand-off. David, setting the workflow up in a
new repository (2026-12-23): "this is a purely local repo with no
remote. The latest skill version may or may not "support" this, and
let's figure out how to make it work if it's not supported (e.g., just
no pushing to remote in the workflow)".

- **"Where the issues live"** (`SKILL.md`), "A project with no remote":
  the issues are pulled and pushed as everywhere, between the folder and
  the project's own repository, with no network; and every pull and push
  at the project's root is skipped, of the development branch and of an
  issue's branch. All else holds: a merge waits for a person's "merge"
  and for the full checks, and an issue's branch is never rebased nor
  amended. "A round" (steps 1 and 6) and "Merging into the development
  branch" point there.
- **The development branch's setting** says that the project has no
  remote, in place of how the branch is pushed (`SKILL.md`, "The
  project's settings", and `PROJECT.template.md`).
- **`issues.py close`** prints the hint `git push origin --delete
  issue/<issue>` only when the project's repository has an `origin`. The
  project's repository is the one that the issues directory's folder is
  in.
- **`README.md`,** step 3: a project with no remote is set up with the
  same command.

What a project does: set the workflow version in its `PROJECT.md`. A
project with no remote says so there, in its development branch's
setting, as `PROJECT.template.md` has it. Nothing changes on the
development branch, nor in the issues directory beyond `PROJECT.md`, and
there is nothing to migrate.

## 2.8.0 (2026-12-23)

The branch that issues merge into is "the development branch", no longer
"the main branch", and a project may have a "release branch" apart from
it. Until now `SKILL.md` said "the main branch" for a branch that each
project names in its `PROJECT.md`, and it read as the branch called
`main`. David, of his CPML project, whose work gathers on `dev` and whose
releases are on `main` (in a session there, 2026-12-23): "I think in the
skill it may mention that we should keep `main` checked out, do issues on
branches, and then merge to `main`. This doesn't account for a repo where
`main` holds the latest stable version, and `dev` holds new features that
are waiting to be released in a version release." His decision on the
names: "I want it to be called "the development branch" (e.g., `dev` or
`future`) and "the release branch" (e.g., `main` or `release`)", for both
kinds of project: one where the two are apart, "in which case there will
be project specific rules for "cutting a release"", and one with a single
branch, "a degenerate case when `main` is the development branch and
there is no release branch, or `main` is the release branch and issues
merge there directly".

- **"The development branch"** wherever `SKILL.md`, `README.md`, the two
  templates and the scripts' messages and comments said "the main
  branch". `SKILL.md`'s section "Merging into the main branch" is
  "Merging into the development branch". What is done with the branch is
  unchanged. The entries below this one say "the main branch", as they
  were written: read "the development branch".
- **A new section, "The development branch and the release branch"**
  (`SKILL.md`). The development branch is where work comes together:
  issues' branches are made from it and merged into it, and the main
  checkout stays on it. The release branch has the latest release, and
  moves only when one is cut. A project has them apart, or as one branch,
  which is then the development branch wherever the workflow says so.
  Where they are apart, how a release is cut is the project's own, in its
  `PROJECT.md` or where that points, and the workflow has three rules for
  it: a release is cut only when a person asks for that release ("merge"
  in an issue never reaches further than the development branch); no
  issue's branch is made from the release branch or merged into it; and
  the main checkout doesn't leave the development branch for it (a
  subagent in a temporary worktree does what a release changes there).
  In an issue's text an Agent calls the branches by their own names.
- **Every branch that a checkout is switched to ignores the issues
  directory, and tracks no file in it** (the same section). Tried in a
  scratch repository: with the folder ignored on one branch and tracked
  on another, `git switch` to the other writes its files over the
  clone's, with no warning, and the switch back deletes them. A release
  branch still has the folder's files from before 2.0.0's move until the
  development branch is next merged into it. So the release branch
  ignores the folder too, and the main checkout is never switched to a
  branch that tracks files there.
- **"A round"** (step 6): a release branch is pushed only by a release
  that a person asked for. **"Merging into the development branch":**
  "merge" stops at the development branch. **"The collaboration guide":**
  the guide is changed on the development branch, and part two says which
  branch to switch to.
- **`PROJECT.template.md`:** the setting is "The development branch",
  and a new one, "The release branch", is the same branch, or its name
  and where the steps of cutting a release are written.
- **The collaboration guide's template,** part one: "In short" says what
  the development branch is; "Setting up, once" has a person switch to it
  after cloning; "Branches and merging" has the release branch, and the
  warning about a branch that still has files in `issues/`. Part two's
  "The branches" asks for both names.
- **`issues-setup.sh`,** on a branch that tracks the folder, also says
  that the checkout may not be on the development branch. `issues.py`
  changed in a comment only, and `test_issues.py` in two tests' names.

What a project does:

1. In its `PROJECT.md`, in the issues directory: rename the setting "The
   main branch" to "The development branch", and add "The release
   branch", as `PROJECT.template.md` has them. Set the workflow version.
2. On its development branch, so after its person's yes: copy part one
   of its `COLLABORATION.md` again from the template; in part two, "The
   branches" gives both names; and wherever its `CLAUDE.md` and documents
   say "the main branch" for the branch that issues merge into, they say
   "the development branch", or the branch's own name.
3. If a release branch apart, or any other branch that a checkout is
   switched to, still tracks files in the issues directory: its person
   chooses. Either that branch drops the folder now, or it waits for the
   next release, and until then the main checkout stays off it. To drop
   it now, a subagent in a temporary worktree switches to that branch,
   runs `git rm -r -q issues`, adds the line `/issues/` to `.gitignore`
   (removing the lines for `/issues/locks/`, `/issues/ME.md` and
   `/issues/TODO.md`, if it has them), and commits; the main session
   pushes the branch, and merges it into the development branch (`git
   merge <release branch>`, then the push), so that the next release
   still moves the release branch by a fast-forward. The pushes are its
   person's to allow: this is a commit on the release branch that is no
   release.

Nothing in the issues directory changes beyond `PROJECT.md`, and there
is nothing to migrate.

## 2.7.0 (2026-12-18)

Two new commands: `issues.py log`, the issues opened and closed, newest
first, and `issues.py close`, which closes an issue in one command. The
need, in David's words (in his simulator project's issue `issue-log`,
2026-12-18): "I find myself sometimes wanting to look back at recently
closed issues to find some information, but I've forgotten the name of
the issue. I think what I need is a simple log file of issue activity",
with "open" and "closed" the only events, and "Appending to the top would
be nice because then the most recent activity is always at the top."

A file kept in the issues directory was proposed first, and set aside:
two people adding a line at the top of one shared file would conflict at
every pull, closing an issue wasn't a script that could add the line,
and the history in git has the past already. David's decision: "Ok, if
this can always just be computed from git history, maybe all I want is a
`issues/log.sh` (or `issues/log.py`... just something that is a script)
that pulls up the log computed from git history in a `less` buffer. ...
Then there's no file to create, or manage, or check into the repo. And
I'd like a hook in the `main` branch's Makefile so that `make
issues-log` runs the `issues/log.sh` script." The script is a command of
`issues.py` rather than a file in each project's issues directory, so
that it is updated and tested with the skill. Each line has the issue's
title ("Yes. Although I'd prefer if the time format was "10:45am" and
"10:45pm" instead of "10:45" and "22:45" respectively."), and no column
for whose issue it is ("Let's leave it out for now."). Closing an issue
by hand was five steps, the commit among them, which no script did, so
the log's "closed" had no one place to come from; of making it one
command, David said: "Yes, let's make this one command. Good idea. Go
ahead and fold this into this issue's work."

- **`issues.py log [--color]`,** new: one line per issue opened or
  closed, newest first: the commit's time, in the local time zone, on a
  12-hour clock (`2026-12-18 10:41pm`, ` 9:57am`), `opened` or
  `closed`, the issue's name, and its title, from its file where it is
  now. Made from the git history of `open/` and `closed/`: an issue is
  opened when its file is first committed in `open/`, closed when it is
  committed in `closed/`, and opened again if it goes back to `open/`; a
  move between people's folders is no event, and an issue not yet
  committed isn't in the log. To a terminal, each line is cut to its
  width, as `list` cuts its lines, and the whole is shown in `$PAGER`,
  or `less -R`; piped, the lines are whole, with no pager. `--color`
  prints `opened` in green and `closed` in cyan, in bold.
- **`issues.py close <issue>`,** new: once the final notes are appended,
  it removes the status boxes and the `... Blocked On:` lines (keeping
  `Assigned:` and `Parent:`), moves the file to `closed/<issue>.md`,
  commits just that file as `<issue>: closed`, and removes the issue's
  lock and `mocks/<issue>/`. Then it prints the commands left to run
  outside the issues directory (the issue's branch, its checks
  checkout), and the open issues blocked on it, each with what still
  blocks it, or `issues.py unblock <name>`. It refuses `TODO`, an issue
  that isn't open, one whose `closed/<issue>.md` exists, and a directory
  outside git, and neither pulls nor pushes.
- **`issues.py assign`** on an issue whose file is staged but was never
  committed says so: `has never been committed: commit it first
  (issues.py commit)`, where it said the file `has uncommitted changes:
  commit them (or put them aside) first`, as if it had been committed
  and changed since. It still refuses, before it changes anything, and
  doesn't commit the file whole as `close` does: its whole text is
  uncommitted, and `assign` commits nobody's text under the move's name.
  An untracked file, as `issues.py new` leaves it, is moved as before,
  and nothing committed.
- **"Closing an issue"** (`SKILL.md`): step 2 is `issues.py close
  <issue>` after the final notes, then the push of the `issues` branch;
  step 3 no longer removes `mocks/<issue>` by hand, and says that
  `close` prints its commands; step 4 says that `close` names the issues
  that were blocked on it. `issues.py drop` stays, for a lock left
  behind.
- **"The script, and locks"** (`SKILL.md`) documents both commands, and
  how to find a past issue: `issues.py log`, or `make issues-log`.
- **`Makefile`:** a target `issues-log`, which runs `issues.py log
  --color`.
- **The collaboration guide's template,** part one: "Day to day" has
  `make issues-log`.

What a project does, on its main branch, so after its person's yes:

1. Copy the `issues-log` target, with its comment, into its `Makefile`:

       .PHONY: issues-log
       issues-log:
       	@$(ISSUES_PY) log --color

2. Copy part one of its `COLLABORATION.md` again from the template.
3. Set the workflow version in `PROJECT.md`.

Nothing in the issues directory changes, and there is nothing to
migrate.

## 2.6.0 (2026-12-18)

An Agent puts copies of what its person will want to look at in
`mocks/<issue>/`, which git now ignores. Until now a hand-off told the
person to switch to the issue's branch to look at a file there. David's
request (in his simulator project's `TODO.md`, 2026-12-18): "Currently
you tend to suggest that I switch to the issues branch manually and then
look at the files there. It's annoying for me to have to do that
locally." What goes there, in his words: "if there is a 'standalone'
artifact (a documentation file, model file, gui/application file, etc),
that you think I will want to review, that should go in there, and in
general if I ask to see something (e.g., a datatype or function
definition), then you can put that file in there too". His decisions
(issue `mocks-for-review`, 2026-12-18): the folder is ignored by git, so
that nothing in it is ever committed and the copies are each checkout's
own; an issue's folder is removed when it closes; a short piece he asked
to see is also quoted in the issue.

- **A new section, "Copies for review"** (`SKILL.md`): what is copied,
  that a copy is of a commit of the branch, that the hand-off lists the
  copies under "To look at it" and doesn't tell the person to switch
  branches, that the folder holds what the last hand-off describes, that
  the branch stays the truth, that the copies are never committed, and
  that the folder is removed at closing.
- **`mocks/` is ignored by git:** the issues directory's `.gitignore`
  has `/mocks/`, beside `/ME.md`, `/TODO.md` and `/locks/`.
  `issues-setup.sh --new` writes it so. A mock made to ask a question is
  in the same folder, and is local too.
- **"Files", "Where the issues live", "A round" (step 6), "Merging into
  the main branch" and "Closing an issue"** say the same: a hand-off's
  "how to read it" names the copies first, and closing an issue deletes
  `issues/mocks/<issue>`.
- **The collaboration guide's template,** part one: "Where things are"
  has the folder, and "Branches and merging" says what an agent copies
  there.
- `issues.py` changed in its help text only.

What a project does:

1. In the issues directory, add the line `/mocks/` to `.gitignore`.
2. If `mocks/` has files that git tracks, stop tracking them and keep
   them on disk: `git -C issues rm -r --cached mocks`. They stay in this
   checkout, and are removed from other people's at their next pull.
3. Commit both, and push the `issues` branch.
4. Copy part one of its `COLLABORATION.md` again from the template (on
   its main branch, so after its person's yes), and set the workflow
   version in `PROJECT.md`.

## 2.5.0 (2026-12-17)

A round looks again before it ends. Until now a round worked on what
was "Ready for Agent" when it started, and stopped. A person who
answered an issue while their Agent was still busy with another had to
say "make progress on issues" once more to have the answer picked up.
David's request (in his simulator project's `TODO.md`, 2026-12-17): when
a round's work is done, loop back, look for issues marked "Ready for
Agent", and go on with them unprompted.

- **A round's step 8,** new (`SKILL.md`, "A round"): when everything the
  round took is handed off and none of its subagents is still working,
  the Agent runs step 1's commands again (the commit, the pulls and the
  push) and the triage of step 2, and goes on with `TODO.md` and the
  issues that are ready, then looks again. The round ends when a look
  finds nothing ready. It looks once each time, and never waits or polls
  for its person. It also looks when it has nothing to do but wait for a
  subagent. It reports once, at the end.
- **The collaboration guide's template,** part one: "Tell your agent
  'make progress on issues'" says that an issue answered and ticked
  while the agent was working is picked up in the same round.

What a project does: copy part one of its `COLLABORATION.md` again from
the template (on its main branch, so after its person's yes), and set
the workflow version in `PROJECT.md`. Nothing in the issues directory
changes, and no script changed.

## 2.4.0 (2026-12-17)

A round begins by committing everything its person changed in the
issues directory, whatever each file's status, and pushing it. Until
now a round committed its person's changes only in their issues that
were "Ready for Agent", and left the rest uncommitted, since they "may
be half written". So when a person ticked "Paused" on an issue, that
never reached the branch, and the people they work with never saw it;
an answer still being written stayed out of sight too. David's
decision: everyone should be up to date on what is going on in every
issue, a half-written response to something paused included, so commit
all changes to the issues first (in David's simulator project,
2026-12-17).

- **`issues.py commit`,** new: one commit of every change in the issues
  directory (changed, new and deleted files, as `git status` shows them;
  `.gitignore` keeps `TODO.md`, `ME.md` and `locks/` out), but the file
  of a locked issue, which an Agent is writing and commits itself. Its
  message names whose changes and which files: `David's changes:
  coa-cards, demo-names, model-rules` (`Changes: ...` without `ME.md`;
  the first six names, then `and 4 more`). It prints a line per file,
  with what changed (`new`, `deleted`, `moved from <path>`, the status
  as `Ready for Owner → Paused`, or `changed`), and one per file left
  out, `locked, not committed`. It stages only what it commits, by path,
  so a locked file stays as it was, staged or not, and a failure of git
  leaves the index as it was. It neither pulls nor pushes.
- **A round's steps 1 and 2** (`SKILL.md`, "A round"): `issues.py
  commit`, from the project's root, is the round's first act in the
  issues directory, before the pull, so that the pull rebases a real
  commit, and a conflict is a rebase's, which `git -C issues rebase
  --abort` undoes whole. (Text left to `--autostash` met a conflict only
  after the rebase, as conflict markers in the person's file, from a pull
  that reported success.) Then the two pulls, as before, and `git push
  origin issues` in the folder. Everything its person wrote is
  published, half written or not, in their own issues and in others';
  the status box alone says what an Agent works on, and an Agent still
  never works on an issue that is "Ready for Owner", "Owner Blocked" or
  "Paused", nor on one "awaiting response". The Agent's own commits still
  stage files by name.
- **`make issues-push`** runs `issues.py commit`, then the push, so that
  a person can publish a pause without a round.

What a project does, on its main branch, so after its person's yes:
replace its `Makefile`'s `issues-push` target, and the comment above
the two issue targets, with the skill's (and the skill's version in the
header comment, where the project's copy names it):

    issues-push:
    	@$(ISSUES_PY) commit
    	@git -C issues push origin issues

and bring part one of its `COLLABORATION.md` up to date: it now says
that what a person writes in `issues/` is shared at their agent's next
round, finished or not, and how to share without a round. Then set the
workflow version in `PROJECT.md`. The first round after the update
publishes whatever was held back until then: every change its person
made in the issues directory, in any issue, finished or not.

## 2.3.0 (2026-12-17)

`make watch`'s loop is the skill's own script, `watch.sh`, and the
`Makefile`'s target runs it, so that a fix to the watching reaches every
project with the skill's next pull. Until now the loop was in each
project's `Makefile`, which had to be changed by hand for each fix, as
2.1.0's were (in David's simulator project, issue `watch-script`).

- **`watch.sh`** has the loop that was the `Makefile`'s `watch` target,
  unchanged, and its comment. It finds the issues directory as `issues.py`
  does (`--dir DIR`, else `ISSUES_DIR`, else `issues`), and runs the
  `issues.py` beside it, so a person can run it directly: `sh
  ~/.claude/skills/darais-issues-workflow/watch.sh [--dir DIR]`.
- **Without `entr`,** it says so, with entr's page, and exits with
  status 1. Until now the loop just ended.
- **`Makefile`** names the skill's path once, as `ISSUES_SKILL`;
  `ISSUES_PY` is built from it, and `make watch` is `sh
  $(ISSUES_SKILL)/watch.sh`.

What a project does, on its main branch, so after its person's yes:
replace its `Makefile`'s `watch` target, and the comment above it, with
the skill's, and add `ISSUES_SKILL` (with `ISSUES_PY` built from it), as
the skill's `Makefile` has them. A person whose `make watch` is running
starts it again.

## 2.2.0 (2026-12-17)

An issue is "Ready for Owner" only once its Agent is done with it: a new
issue is no longer in the Owner's list as ready while it is still being
written, and an issue's long lines are found before it is handed over,
not after (in David's simulator project, issue `ready-for-owner-last`).

- **`issues.py new <issue> --status working`** makes an issue "Agent
  Working", locked and read-only, as if `take` had been run on it in the
  same instant. An Agent makes its issues this way (`SKILL.md`, "A
  round", steps 3 and 7), writes the first section, and releases the
  issue as any other. Until now `new` could start an issue only "Ready
  for Owner" or "Ready for Agent", so an Agent's new issue said it was
  ready for someone for as long as its writing took. It is refused with
  `--for` and `--unassigned`.
- **`issues.py release <issue> owner` refuses long lines:** while a line
  of what the Agent wrote (the text after the last response block that
  was answered, or the whole file when none was) is over 100 characters,
  it lists those lines and leaves the issue locked. `--long-lines`
  releases all the same, for a line that can't be shorter. It doesn't
  check `TODO.md`, nor that tables are aligned.
- **"Ready for Owner" is the last thing an Agent does with an issue**
  (`SKILL.md`, "An issue"): the text is complete and checked, and only
  then is it released. An Agent that finds a mistake in an issue it has
  released says so in its reply, and fixes it when the issue next comes
  back.

It changes how an Agent makes and releases an issue, and no file of a
project beyond its workflow version.

## 2.1.1 (2026-12-16)

- **A "Merge request" section only when an issue's work looks finished**
  (`SKILL.md`, "Merging into the main branch"): when the Agent has
  nothing left to build and nothing left to ask but the merge itself. A
  hand-off before that says what was built, with the full checks' result
  in a line, pushes the branch, and doesn't ask about merging. Until now
  the request was "part of a hand-off" whenever the branch had work that
  was ready, which Agents read as nearly every hand-off, beside questions
  that could still change what was built. The Owner can still write
  "merge" at any time. An Agent no longer proposes the early merge of a
  part that stands on its own (in David's simulator project, issue
  `merge-request-when-done`).

It changes how an Agent writes a hand-off, and no file of a project
beyond its workflow version.

## 2.1.0 (2026-12-16)

`make watch` no longer stays wrong and keeps the top of a long list in
view, the collaboration guide no longer
assumes where a person keeps their projects, and a new version's changes
to a project's main branch wait for a person's yes, and an Agent locks
an issue before it does anything else for it (in David's simulator
project, issues `watch-view`, `collaboration-guide` and
`agent-working-first`).

- **`make watch` answers a change that comes while it prints the list.**
  `entr` dropped such a change, so the second of two changes a few
  hundredths of a second apart (two commands an Agent runs in a row)
  could go unseen, and the list stayed wrong until the next change. It
  now runs with `-a`, which answers every change.
- **`make watch` prints the list last first,** with the new `issues.py
  list --reverse`. A terminal shows the end of what is printed, and no
  program can scroll it back, so a list longer than the terminal showed
  its bottom. Now `TODO` and a person's own issues are at the bottom of
  the window, and the rest is above, by scrolling up. `make status`
  prints the list top first, as before.
- **`Makefile`** names `issues.py`'s path once, as `ISSUES_PY`.
- **The collaboration guide's part one** has a person clone the skill
  straight into `~/.claude/skills/darais-issues-workflow`, in place of a
  clone in `~/p/` with a symbolic link: nothing in the guide assumes how
  a person lays out their own folders. Its example of a response block
  says `RESPONSE FROM <PERSON>`.
- **`README.md`** leads with the same clone; a clone elsewhere with a
  symbolic link is for someone who improves the skill with Claude, or
  for a submodule. The hook's command is
  `~/.claude/skills/darais-issues-workflow/update.sh`, which works either
  way. `PROJECT.template.md`'s placeholders name no folder of anyone's.
- **What a new version changes on a project's main branch waits for a
  person's yes** (`SKILL.md`, "Keeping this skill current"). The Agent
  that applies a version shows its person those changes in its reply
  first, and commits them once they say yes. Until now it committed them
  unasked, the one change to the main branch that no person had asked
  for.
- **An Agent locks an issue before anything else** (`SKILL.md`, "A
  round", steps 2, 3 and 5): `issues.py take` is the first thing it does
  when it starts on an issue, before it thinks about its Owner's answer,
  runs a command or an experiment for it, or starts a subagent, since
  "Agent Working" is how the Owner sees that their answer was picked up.
  The one thing before the lock is the commit of its person's changes.
  An issue is taken when its work starts, one at a time, not all of a
  round's issues at once. Until now the lock came first in step 5's
  sentence, and nothing said that it must.

What a project does, on its main branch, so after its person's yes: copy
the skill's `Makefile` targets again (`status` and `watch`, with
`ISSUES_PY`), and bring part one of its
`COLLABORATION.md` up to date. A person whose `make watch` is running
starts it again. Nobody needs to move their clone of the skill: both
places work.

## 2.0.0 (2026-12-16)

Several people can work in one repository, each with their own issues
and their own agent, and pass an issue to each other for an answer. The
issues move out of the main branch into a branch of their own, and work
reaches the main branch only when a person asks for the merge. Until now
the workflow had one Reviewer and one Worker, and David's collaborator
had to push a plan that needed David's review into `TODO.md`, where it
was nobody's (in David's simulator project, issue `collaboration`, which
has the design and David's decisions, and its issues `workflow-2`,
`issues-branch` and `collaboration-guide`). A major version: every
project that uses the skill is upgraded, once, by the steps under
"Upgrading from 1.x" below, and until then nothing else can be done in
it, since `issues.py` refuses a directory of the old form.

What changed, in who does what:

- **The roles are renamed.** The Reviewer is the **Owner**: the person an
  issue is assigned to. The Worker is the **Agent**: an AI agent working
  for one person, the one whose checkout it runs in. `SKILL.md` says "its
  person" for that.
- **The status block** is "Ready for Owner", "Ready for Agent", "Agent
  Working", "Owner Blocked", "Agent Blocked", "Paused": the six statuses
  of before, in the same order, under new names. The lines under it are
  `Assigned:`, `Owner Blocked On:`, `Agent Blocked On:` and `Parent:`.
- **Priorities are gone.** There is no `Priority:` line. "Paused" is the
  back burner, and an Owner who wants an order says so.
- **The people** are a table in `PROJECT.md` (name, folder, agent's
  name), in place of "the Reviewer's name" and "the Worker's name".
  `ME.md`, in the issues directory and ignored by git, says whose
  checkout one is: one line, the person's folder name.
- **An issue is assigned:** it has an `Assigned:` line, and lives in
  `open/<folder>/`, or in `open/unassigned/`. The folder is the truth and
  the line its copy. A name stays unique across all folders. Nobody works
  on an issue that isn't theirs: an unassigned one is assigned first, as
  a commit of its own that is pushed before any work, which is how two
  people are kept from taking one issue. An Agent assigns only when its
  person says so.
- **A response block names a person:** `RESPONSE FROM DAVID`, in place
  of `REVIEWER RESPONSE`. An issue whose last block is empty waits for
  the person it names. Old blocks stay as they are, and name the issue's
  Owner. The line that names the person starts at the first column: an
  indented one, as in an example, is no block (1.x counted it).
- **An issue can be passed to another person for an answer,** and stays
  its Owner's: "Owner Blocked", with a block for the person asked
  (`issues.py ask`), who writes in it and hands it back (`issues.py
  answer`).
- **`TODO.md` is each person's own,** ignored by git, and made by the
  script when it is missing. What needs doing is shared only as issues.
  An Agent quotes a `TODO.md` item in the issue it makes from it.
- **A section's heading says whose agent wrote it** when the project has
  more than one person: `## Claude (David), 2026-12-15 19:05: the plan`.

What changed, in git:

- **The issues are in a branch of their own, `issues`,** which has the
  issues directory's files and nothing else. The issues directory is a
  clone of that branch, in the folder `issues/` of the project's
  checkout, and the main branch ignores the folder. So an issue commit
  no longer moves the main branch. `issues-setup.sh`, new, makes the
  clone: a person runs it once per checkout (a sandbox may not create a
  repository). Every project has this layout: there is no setting for
  it. `SKILL.md`, "Where the issues live".
- **A round starts with two pulls,** of the issues (`git pull --rebase
  --autostash origin issues`, in the folder) and of the main branch
  (`--ff-only`), and every hand-off, `assign`, `ask` and `answer` is
  pushed. Nothing else pulls or pushes.
- **An Agent merges into the main branch only when a person has written
  "merge" in the issue.** There are no checkpoint merges without asking.
  A hand-off whose branch is ready ends with a merge request: what the
  branch changes, the results of the full checks, how to read it.
  "Close" also asks for the merge. `SKILL.md`, "Merging into the main
  branch".
- **Branches are never rebased.** An issue's branch is pushed at each
  hand-off, so the main branch is merged into it, and the main branch
  then moves to it by a fast-forward. A closed issue's branch is deleted
  on the remote too.
- **A permission that a person's own instructions may need to match:**
  the workflow now has an Agent push three things: the `issues` branch,
  an issue's branch, and (after a person's "merge") the main branch. If
  its person's instructions, such as a global `CLAUDE.md`, permit only
  the main branch, the Agent says so and proposes their new text, and
  pushes nothing they don't permit.

What changed, in the files of the skill:

- **`lock.py` is `issues.py`.** Its commands keep their names, with the
  new status words (`release <issue> owner|agent|blocked|working`);
  `take` also refuses an issue that isn't its person's. New: `new`,
  `assign`, `ask`, `answer`, `who`, `migrate`. `list` shows who each
  issue is assigned to, in four groups (unassigned; mine; other people's
  that need me; other people's that don't), marks `needs you` and
  `waiting for <Name>`, and has `--mine` for an Agent's triage. `unblock`
  leaves an issue whose empty block names someone other than its Owner
  "Owner Blocked". It has tests, `test_issues.py`.
- **`issues-setup.sh`,** new: see above. `--new` starts the branch for a
  project that is new to the workflow.
- **`COLLABORATION.template.md`,** new: the guide for the people of a
  project, copied to the root of its main branch as `COLLABORATION.md`.
  Part one is the skill's, and an Agent replaces it whenever the skill's
  version changes; part two is the project's. `SKILL.md`, "The
  collaboration guide".
- **`Makefile`:** `make watch` follows the folders of `open/`; `make
  issues-pull` and `make issues-push` are the pull and the push of the
  issues, for a person.
- **`update.sh`,** the `SessionStart` hook, also says when a checkout
  has no clone of the project's `issues` branch yet.

### Upgrading from 1.x

Once per project, by one person's Agent, in the first round after the
skill's checkout has become 2.0.0. The round does this and nothing else:
`issues.py` refuses the old directory (all but `migrate`), `lock.py` is
gone, and no issue can be worked on. Each step says who does it. Here
`<issues>` is the issues directory (`issues`), `<main>` the main branch,
and `<checkout>` the skill's checkout. (Since 2.8.0 the main branch is
called the development branch, and a project that has a release branch
apart from it also does step 3 of 2.8.0's "What a project does", after
step 4 here. Since 3.0.0 a project's settings are in `config.yaml`, and no
longer in `PROJECT.md` and `checks.sh`: steps 1 to 3 of 3.0.0's migration
are done in step 2 here, before the first `issues.py migrate`, and
`config.yaml` is what steps 2, 6 and 7 here say of the other two.)

1. **The person: make sure nothing is in flight.** Everyone who works in
   the project has pushed their changes to issues, and has saved what is
   in their `TODO.md`, which stops being a shared file. No Agent is
   working: `<issues>/locks/` is empty. Issue branches may stay as they
   are. The Agent asks its person to confirm this, and asks who the
   people are: for each, a name, a folder name (lower case, no spaces)
   and their agent's name. Often it is one person.
2. **The Agent: show the plan, in its reply, and wait for a yes.** No
   issue is written for it, since the old directory can't be worked in.
   - At the root: `git pull --ff-only origin <main>`. `git status
     --short -- <issues>` shows what isn't committed there. Its person's
     finished writing is committed and pushed now. A file that was never
     committed may stay as it is: steps 5 and 6 keep it so. A
     half-written answer in a committed issue can't be kept apart from
     that issue's new header, and is committed with it in step 6: its
     person finishes it, or sets it aside, first.
   - In `<issues>/PROJECT.md`, put the table of the people in place of
     the two names (`PROJECT.template.md` has its form). Don't commit
     it: it is committed in step 6.
   - Run `python3 <checkout>/issues.py migrate --assign <person>
     --dry-run`, where `<person>` gets the open issues. Add `--assign
     <other>=<issue>,<issue>` for issues that are someone else's, with
     `unassigned` as a person for those that are nobody's. An issue that
     already has an `Assigned:` line naming someone in the table goes to
     them. It prints, for `TODO.md` and each open issue, the new status,
     the lines dropped and renamed, the `Assigned:` line, and the folder
     the file moves to; it changes nothing.
   - The plan is that output, the people, and steps 3 to 8 as they will
     be run here. Its person's yes covers the two commits on the main
     branch (steps 4 and 7) and their pushes.
3. **The Agent: split the issues' history off.** At the root:

       git subtree split --prefix=<issues>

   It prints a commit: the tip of a history that has every commit which
   touched the folder, with the folder's files at its root. Push it as
   the new branch, naming it in full:

       git push origin <commit>:refs/heads/issues

   Don't make a local branch `issues` in the project's repository: at
   the root, git couldn't tell it from the folder. (A project with no
   remote is the exception: `git update-ref refs/heads/issues <commit>`
   instead of the push, and the branch is named in full, as
   `refs/heads/issues`, wherever it is named at the root.)
4. **The Agent: drop the folder from the main branch.**

       git rm -r -q --cached <issues>

   takes the files out of the main branch's index and leaves them on
   the disk. In the root's `.gitignore`, add the line `/<issues>/` and
   remove the lines for `/<issues>/locks/`, `/<issues>/ME.md` and
   `/<issues>/TODO.md`, if it has them; then `git add .gitignore`. `git
   diff --cached --name-status` must now list `.gitignore` and the
   folder's files as deleted, and nothing else (`git restore --staged
   <file>` takes anything else out). Commit with no paths named:

       git commit -m "The issues move to the branch issues"

   (With paths named, as in `git commit -- <issues>`, git would take the
   files from the disk and put them straight back.) Push the main
   branch. From here to step 6 the folder is no repository: run no
   `issues.py` command in between.
5. **The person: make the clone,** from the project's root, in their own
   terminal:

       sh ~/.claude/skills/darais-issues-workflow/issues-setup.sh

   The folder becomes a clone of the branch `issues` where it stands.
   What isn't committed in it is kept: the table of step 2 shows as a
   change, and files that were never committed as untracked. An Agent in
   a sandbox can't do this step, so after step 4 it asks its person for
   it, and goes on when `<issues>/.git` is there.
6. **The Agent: migrate the files,** in the folder:
   - Write `<issues>/ME.md`: its person's folder name, one line.
   - Write `<issues>/.gitignore`, with the three lines `/ME.md`,
     `/TODO.md` and `/locks/`.
   - `git -C <issues> rm -q --cached TODO.md` stops tracking `TODO.md`
     and keeps the file.
   - Run the `migrate` of step 2 without `--dry-run`. It moves each
     open issue to its folder and stages that, with the file's new
     header, and commits nothing. An issue file that was never committed
     is moved too, and stays untracked: its person says when it is
     committed.
   - In `PROJECT.md`: `issues.py` for `lock.py`; the skill's checkout
     named by the path everyone has,
     `~/.claude/skills/darais-issues-workflow`; the issues directory as
     a clone of the branch `issues`; merges only when a person asks; and
     `Workflow version: 2.0.0`. In the folder's `README.md`, if it has
     one: its list of files, and the roles' names.
   - `python3 <checkout>/issues.py list` must now print every issue,
     with no problem marked.
   - Commit, in the folder. `migrate` and the `git rm` have staged
     their part; add the rest by name: `git -C <issues> add .gitignore
     PROJECT.md README.md`. `git -C <issues> diff --cached
     --name-status` must list those three, `TODO.md` as deleted, and
     each open issue as renamed, and nothing else. Then `git -C <issues>
     commit -m "Workflow version 2.0.0"`, again with no paths named.
     Then push: `cd <issues>`, `git push origin issues` and `cd ..`,
     each a command of its own.
7. **The Agent: bring the main branch in step.**
   - The project's copy of `Makefile`'s targets: the skill's `Makefile`
     has the new ones.
   - `COLLABORATION.md`, at the root, from `COLLABORATION.template.md`:
     part one as it is, part two filled in from `PROJECT.md` and
     `checks.sh` (`SKILL.md`, "The collaboration guide").
   - Whatever the project's `CLAUDE.md` and documents say of this
     workflow: `lock.py`, "Reviewer" and "Worker", where the issues are,
     and merging or pushing without being asked.
   - Anything in the main branch that reads a file of the issues
     directory by its path (a script, a test, a link in a document):
     the folder is still at the same path on the disk, but is no longer
     part of the main branch, so a fresh clone lacks it until
     `issues-setup.sh` has run.

   One commit, pushed. Then the Agent tells its person what changed,
   and what their own instructions permit against what the workflow now
   pushes (see "A permission", above).
8. **Everyone else,** each in their own checkout: update the skill; `git
   pull` the main branch, which removes the old issue files from their
   folder (it refuses if one of them has changes that aren't committed:
   step 1 was skipped, and the change is saved elsewhere first); run
   `issues-setup.sh`, which brings the files back from the branch, and
   keeps what the pull left; and write their `ME.md`. `COLLABORATION.md`
   says the same.

If something stops half way:

- **After step 3,** nothing has changed for anyone: the remote has one
  more branch. The step can be run again; the split prints the same
  commit.
- **After step 4 and before step 5,** the Agent has nothing it can do
  until its person has run the one command. Its reply says so, and the
  next round starts at step 5.
- **In step 6,** `migrate` can be run again on a directory that is half
  migrated: it finishes what is left.
- **An issue of the old form that turns up later** (a file that was never
  committed, in `open/` itself): `issues.py migrate --assign <person>`
  moves it; until then every other command says so.

## 1.6.0 (2026-11-24)

An issue whose last REVIEWER RESPONSE block is empty is waiting for the
Reviewer, whatever its status box says. A Worker had turned a `TODO.md`
item into an issue, asked the Reviewer questions in it, and then worked
on it in the same round, before they were answered (in David's PETs
evaluation project, issue `workflow-empty-response`). `SKILL.md` already
said to hand such an issue to the Reviewer, but the box was ticked "Ready
for Worker" by mistake, and nothing checked it. The response block is the
better signal: the Worker writes it with its questions, and only the
Reviewer fills it. So:

- `SKILL.md`, "An issue": the Worker leaves a response block only when it
  hands the issue to the Reviewer, and doesn't work on an issue whose last
  block is empty. A Reviewer who wants the Worker to go on without
  answering writes so ("go ahead"), or deletes the block.
- A round's step 3: a new issue whose analysis asks the Reviewer anything
  is created "Ready for Reviewer", and isn't worked on in that round.
- `lock.py take` refuses an issue whose last block is empty, and `lock.py
  release <issue> worker` refuses to leave one so (release it as
  `reviewer`). `lock.py unblock` hands such an issue to the Reviewer:
  it checks "Ready for Reviewer" rather than "Ready for Worker", so that
  the box agrees with the block.
  `lock.py list` marks a "Ready for Worker" file whose last block is empty
  as "awaiting response".

An issue with no response block at all (a new one whose analysis asked
nothing, or `TODO.md`) is unaffected.

Migrating: nothing to change in the issues. `lock.py list` shows any open
issue that `take` now refuses ("awaiting response"): the Reviewer writes
in it, or the Worker hands it to them (`lock.py release <issue>
reviewer`). Set `Workflow version: 1.6.0`.

## 1.5.2 (2026-11-20)

`TODO.md` has the six status boxes and nothing else: no `Priority:`
line, nor any other line of the status block. `SKILL.md` said that
`TODO.md` has "the same status block" as an issue, and that a file
without a priority gets one added, which gave `TODO.md` a priority it
has no use for. The text now says so; `lock.py` is unchanged, and
already worked so.

Migrating: delete the `Priority:` line from `TODO.md`, if it has one.
Set `Workflow version: 1.5.2`.

## 1.5.1 (2026-11-19)

`make watch` prints the list again when the terminal changes size. Since
1.4.1 `lock.py list` cuts its lines to the terminal's width, but `entr`
runs it again only when a file changes, so a list printed in a narrow
terminal stayed cut after the terminal was widened. `Makefile`'s `watch`
target now runs `entr` in the background and starts it again on
`SIGWINCH`; its comment says how. (David's change.)

Migrating: a project with its own copy of the `watch` target copies it
again from `Makefile`, with its comment. Set `Workflow version: 1.5.1`.

## 1.5.0 (2026-11-18)

An issue has a branch but no long-lived worktree. Since Claude Code
2.1.323 (November 2026), its sandbox keeps `.git/worktrees/` read-only
except for worktrees Claude Code made itself, so `git commit` fails in a
worktree made with `git worktree add` (`Unable to create
'.git/worktrees/<name>/index.lock': Operation not permitted`), and no
setting short of turning off the sandbox's filesystem isolation lifts it.
(Worked out in David's `research-ideas` project, 2026-11-16.) So
"Branches and worktrees" now says:

- every change to an issue's branch is made by a subagent started with
  `isolation: "worktree"`, which switches to the branch, commits there, and
  switches back at the end so that its worktree is removed;
- the main session stays in the main checkout, and never enters a
  worktree;
- the full checks run in a checks checkout, `.worktrees/<issue>-checks`, a
  plain directory that keeps its build outputs. Two new scripts beside
  `SKILL.md` do it: `checkout.sh <issue>` brings the checkout to the
  issue's branch, and `full-checks.sh <issue>` runs that, then the
  project's steps, from a new file in the issues directory, `checks.sh`
  (one `step <name> <directory> <command ...>` line each).

"Closing an issue" changes with it: a subagent does the rebase, and there
is a checks checkout to delete instead of a worktree to remove. A project
whose Worker can commit in a worktree it made itself may keep long-lived
worktrees, saying so in its `PROJECT.md`.

Migrating:

1. Add `/.worktrees/` and `/.claude/worktrees/` to `.gitignore`.
2. Write `checks.sh` in the issues directory, from the full checks in
   `PROJECT.md`. If the project has its own copies of `checkout.sh` and
   `full-checks.sh`, their steps move to `checks.sh`, and the copies are
   deleted.
3. In `PROJECT.md`, rewrite the "Worktrees" and "The full checks"
   settings as `PROJECT.template.md` has them, and set `Workflow version:
   1.5.0`. If the issues directory's `README.md` describes this
   arrangement as the project's own addition, cut that down to what is
   particular to the project.
4. An open issue with a long-lived worktree keeps it until the issue next
   resumes. Then check that it has nothing uncommitted (`git -C <worktree>
   status --short`) and remove it (`git worktree remove <worktree>`), so
   that its branch is free for subagents.

## 1.4.1 (2026-11-09)

`lock.py list` fits the terminal: in a terminal (or with `COLUMNS` set),
each line is cut to its width, with `…` as its last column where it was
cut, gray with `--color` ("Paused by Reviewer"'s color), so that no line
wraps. Piped, with no width to fit, the lines are whole, as before.

Nothing to migrate: set `Workflow version: 1.4.1`.

## 1.4.0 (2026-11-06)

A new status, "Paused by Reviewer": an issue put down for a while,
neither to be worked on nor closed. Only the Reviewer sets it; to the Worker it's the
same as "Ready for Reviewer". The status block's lines have a new order:

    [ ] Ready for Reviewer
    [ ] Ready for Worker
    [ ] Worker Working
    [ ] Blocked for Reviewer
    [ ] Blocked for Worker
    [ ] Paused by Reviewer

`lock.py list` sorts its lines by status, in that order (`TODO.md` first
among its status's files, then by name), and `lock.py list --color`
prints each status in bold, in a color of its own. A new `Makefile`, to
copy into a project, has `make status` (the list, in color) and `make
watch` (the list again whenever an issue changes, with `entr`);
`README.md` says how to use them.

`lock.py` reads a status block in any order of its lines, with or without
"Paused by Reviewer", and writes it in the new order whenever it sets a
status, so nothing breaks before a project migrates.

Migrating: rewrite the status block of `TODO.md` and of each open issue in
the new order, with "Paused by Reviewer" added and the same box checked,
except in files with the Reviewer's uncommitted changes (one "Ready for
Reviewer" being written, say): leave those to be rewritten when `lock.py`
next sets their status. Commit the rest on the main branch, and set `Workflow
version: 1.4.0`.

## 1.3.0 (2026-11-05)

`lock.py list`: one line per file (`TODO.md`, then the open issues) with
its status, its `Priority:`, `... Blocked On:` and `Parent:` lines,
whether its last REVIEWER RESPONSE block has text, and whether it's
locked, so that a round can be planned without reading every issue in
full. A file without a status block is listed as such. A round's step 1
now ends with triage by `lock.py list`: only the files it shows as
"Ready for Worker" (or a possibly stale "Worker Working") are read
further. Nothing to migrate; set `Workflow version: 1.3.0`.

## 1.2.2 (2026-11-05)

A round's step 3 says that the Worker locks `TODO.md` (`lock.py take
TODO`, so it shows "Worker Working" while its items become issues) and,
once they're issues, releases it, empty, as "Ready for Reviewer"; step 5
says which status a released issue gets: "Ready for Reviewer" when the
Worker is done with it for now, "Ready for Worker" only when work is
left that needs no Reviewer. (Workers had left an emptied `TODO.md`
"Ready for Worker".) Nothing to migrate: a `TODO.md` left "Ready for
Worker" and empty waits until a Worker releases it. Set `Workflow
version: 1.2.2`.

## 1.2.1 (2026-11-03)

`lock.py take` says that it made the issue's file read-only and that
`lock.py open` comes before editing it, so that the Worker doesn't find
out from a refused edit; `lock.py drop` no longer fails on an issue with
no lock (one handed to the Reviewer before being closed). Nothing to
migrate; set `Workflow version: 1.2.1`.

## 1.2.0 (2026-11-03)

Checking that the skill's checkout is current costs the Worker less (the
CPML project's issue `skill-update-cost`): it's done once per session,
not at every round, and a clone can be kept current by a Claude Code
`SessionStart` hook running the new `update.sh`, outside the sandbox,
which prints one line with the skill's version and the project's into the
session's context, so that the Worker runs nothing. `README.md` says how
to set the hook up.

Migrating: nothing required; set `Workflow version: 1.2.0`. To use the
hook, add it to `~/.claude/settings.json` as `README.md` says, and say so
in `PROJECT.md`'s *skill's checkout* setting.

## 1.1.0 (2026-10-29)

`PROJECT.md` is the skill's settings only; what a project adds to the
workflow goes in the issues directory's `README.md` (optional), which the
Worker reads with `PROJECT.md` at the start of a round.

Migrating: move anything in `PROJECT.md` that isn't a setting `SKILL.md`
refers to (the project's own conventions for issues, say) into
`issues/README.md`, creating it if needed, with a pointer to the skill and
to `PROJECT.md` at its top; set `Workflow version: 1.1.0`.

## 1.0.1 (2026-10-29)

Clearer rules for commands a sandbox excludes; nothing to migrate.

- An exclusion matches only a plain command that is the whole call, so
  `git -C <dir> pull` and `cd <dir> && git pull` stay sandboxed. Updating
  a clone, and pushing from another repository, is a `cd` as a command of
  its own, then the git command as another.
- `git worktree remove` and `git branch -d`, when closing an issue, run in
  the main checkout.
- A blocked command's recommended settings change may also be a path for
  `sandbox.filesystem.allowRead`.

## 1.0.0 (2026-10-29)

The first version.

**Adopting it in a project that already tracks issues as files,** with
its own copy of rules like these:

1. In every open issue and in `TODO.md`, replace the status block with
   this version's five boxes ("Ready for Worker", "Ready for Reviewer",
   "Blocked for Worker", "Blocked for Reviewer", "Worker Working"), in that
   order, keeping which one is checked; a blocked issue's line becomes
   `Worker Blocked On: <issue>, ...`.
2. In every open issue, the last response block's heading becomes
   `REVIEWER RESPONSE`. Older blocks, and closed issues, can stay as they
   are.
3. Move the workflow's rules out of the project's own files, since
   `SKILL.md` has them, and keep only the project's settings, in
   `PROJECT.md` (from `PROJECT.template.md`), with the Reviewer's and the
   Worker's names, and `Workflow version: 1.0.0`.
4. Release every lock, then use this `lock.py` in place of any copy.

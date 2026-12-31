[ ] Ready for Owner
[x] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[ ] Agent Blocked
[ ] Paused

Assigned: David

# optional-updates: updating the skill is a setting of the project, not automatic

## Claude, 2026-12-30 23:19: the request, and what it will touch; blocked on `config-yaml`

### The request

David, in `TODO.md` (2026-12-30):

> Right now when someone is using this skill, it automatically pulls in updates
> to the skill. I want this to be optional, and for there to be a configuration
> flag for it in the config yaml (that will exist after we finish the
> `config-yaml` issue). So let's block starting on this until `config-yaml` is
> done.

Blocked on `config-yaml`, as you say: nothing is built or decided here. What follows is
what I found, so that the work can start from it.

### What updates the skill today

Three places, all in "Keeping this skill current" (`SKILL.md`):

- **The hook.** `update.sh`, run by the `SessionStart` hook, pulls the skill's clone at the
  start of every session. It pulls before it looks at the directory it runs in, so the
  clone is pulled in every session on the machine, in projects that use the skill and in
  those that don't.
- **The Agent, where there is no hook:** in a session's first round it pulls the clone
  itself (`git pull --ff-only` in the clone).
- **The Agent, for a submodule:** `git submodule update --remote`, and a commit of the new
  pointer on the development branch.

Apart from the pull, the Agent **applies** a newer version to the project (the changelog's
steps, part one of `COLLABORATION.md`, the project's workflow version). That already waits
for its person's yes when it changes the development branch.

### Questions for when this starts

They need no answer now, and a response block would say otherwise, so there is none.

1. **A clone that several projects share has one state.** The usual setup is one clone in
   `~/.claude/skills/`, used by every project. A flag in one project's `config.yaml` can
   stop that project's sessions from pulling it, and the next session of another project,
   whose flag says to update, pulls it all the same. So a project's flag can mean "my
   sessions don't pull", and can't mean "the skill I run stays at this version", unless the
   project has a checkout of its own (a submodule, or its own clone). Which of the two do
   you want it to mean?
2. **What the flag turns off:** the pull only, or also the applying of a newer version that
   someone else pulled? I'd expect the pull only: a project whose `workflow-version` is
   behind the skill that runs it should still be told.
3. **When updates are off, how does a project update?** By its person asking ("update the
   skill"), I'd expect, and the hook's line then says that a newer version exists without
   pulling it. Finding that out needs a `git fetch`, which is itself a network call at each
   session's start.
4. **The default,** for a project whose `config.yaml` doesn't say: on, as today, I'd
   expect.

## Claude, 2026-12-31 10:43: unblocked; a proposal, and five questions

`config-yaml` is closed (3.0.0), so this can start. Two things changed since the section
above, and the proposal takes them in:

- **`config.yaml` has a key near this already,** `skill.updated-by: hook | agent`: what
  keeps the checkout current.
- **The updating itself is being changed,** in `skill-version-here`, by your answer there:
  the Agent pulls the checkout at the start of every round, and the `SessionStart` hook
  becomes an addition to that. That is written, on its branch, and not merged.

### The proposal

**One setting says whether the skill is updated by itself:**

    skill:
      update: every-round      # or: on-request

- **`every-round`:** as `skill-version-here` has it. The Agent pulls at the start of every
  round.
- **`on-request`:** nothing pulls in this project's sessions: not the Agent, and not the
  hook. The skill is updated when its person asks for it ("update the skill"), with the
  same commands.

Either way, after a round's first step the Agent still compares the skill's version with
the project's `workflow-version`, and applies a newer one as now, with its person's yes
where `SKILL.md` asks for it.

**`skill.updated-by` goes.** Under the new rule its two values no longer say anything
about the project: the Agent updates in both, and whether a hook is set up is each
person's own setting, which `config.yaml` isn't for.

**No project has to change its file:** `update` may be left out, and means `every-round`;
`updated-by` is still accepted where a file has it, and ignored. So this is a minor
version, with nothing to migrate.

**The hook goes by the project it starts in.** `update.sh` pulls only where the current
directory is a project whose setting is `every-round`. Today it pulls first and looks
after, so it pulls in every session on the machine, in projects that don't use the skill
too. It would still print its line with the two versions, pull or no pull.

It would be built on top of `skill-version-here`'s branch (the same section of
`SKILL.md`), and merged after it.

### Questions

1. **A clone that several projects share has one state.** With `on-request` in project A
   and `every-round` in project B, B's next round pulls the clone that A runs too. So the
   setting can mean "this project's sessions don't pull", and can't mean "the skill this
   project runs stays where it is", unless the project has a checkout of its own
   (`skill.checkout` naming a clone of its own, or a submodule). I recommend the first
   meaning, said plainly in `SKILL.md`, with the second way named for whoever needs a pin.
   Is that the "optional" you want?
2. **`on-request` turns off the pull only?** A newer version that got there another way (a
   shared clone, your own pull) is still noticed and applied as now. I recommend yes: a
   project that is behind the skill that runs it should be told.
3. **With `on-request`, nothing looks for new versions.** Telling you that one exists
   would need a fetch at every round or session, which is the network call that the
   setting turns off. I recommend none: you ask when you want one.
4. **The key:** `skill.update: every-round | on-request`, optional, with `updated-by`
   dropped but still accepted, as above? The alternative is to keep `updated-by` and give
   it a third value (`person`), which adds no key and keeps two values that mean nothing
   any more.
5. **The hook stops pulling outside projects that use the skill,** and in `on-request`
   projects, as above?

---------------------------------------------
RESPONSE FROM DAVID

Ok, let's think about this at a higher level...

Right now, each human has a checkout of the skill on their own machine. I forget
if there is anything that automatically updates that checkout or not. Then,
projects automatically check the version of the skill the project is using, and
migrates things as appropriate.

I wonder if instead each project should include a copy of this skill local to
the project, e.g., under `<project>/.claude/skills/`.

Then, something in the project would trigger updating the skill, which would
pull the latest skill, and migrate appropriately. And then collaborators would
automatically get the right version of the skill when they just do regular pulls
on the repo.

This would also allow different projects to use different versions of the skill
if they'd like, because the checkout is local to the project.

Do you have feedback on if this is a good direction or not?

Also, I wonder how the checkout of the skill should be maintained. It could be a
git submodule. But then rolling it forward is a git commit, and if two people
roll it forward concurrently, would that pose a conflict? Alternatively, can the
skill just be a read-only (no history, no .git) copy of the lastest version, and
then we compare hashes or something to see if we need to do a pull? Something
more like how rsync works? Or would a git submodule just be easiest?

---------------------------------------------

## Claude, 2026-12-31 11:29: a copy of the skill in each project: yes, I think so; five questions

**It is a good direction, and I'd take it.** It answers this issue's request better than
the setting I proposed, and it removes a problem that today's releases just showed.

To your "I forget if anything updates that checkout": yes. Each person's clone is pulled by
the `SessionStart` hook at the start of every session, in every project (and, with
`skill-version-here`, by the Agent at every round). So a release reaches every project on
a machine at once, whether or not the project is ready for it.

### Why it is better

- **A project meets a new version only when someone rolls it forward.** Today's 3.0.0 is
  the case against the shared clone: it reaches every project of yours at its next
  session, and `issues.py` then stops in each until its issues directory is migrated. With
  a copy, the skill and the migration arrive together, when a person chose to do it.
- **The skill that runs is the one the project is at,** for everyone, always: no "this
  checkout of the skill is behind the project", and no "ahead of it" either.
- **"Optional updates" is then the way it works,** with no setting: nothing pulls. And
  projects can be at different versions, which a shared clone can't give (my question 1,
  above, goes away).
- **Collaborators set up less:** no clone of the skill, no hook, no path in their own
  settings. And they need no access to the skill's repository, only to the project's.
- **"Keeping this skill current" shrinks to almost nothing.** A round already pulls the
  development branch, and that pull is then the update: no `cd`, `pwd`, `git pull` in
  another repository, which is what `skill-version-here` had to write rules for.

### What it costs

- **A fix reaches a project only when someone rolls it forward,** project by project. The
  skill's first sentence about itself ("improvements made in one project reach every
  project that uses it") stops being automatic.
- **A new project needs the skill from somewhere before it has a copy:** a first command
  that fetches it (below).
- **A copy can be edited in place,** and then it is no longer the release it says it is.
  That can be checked (below).

### Three facts that shape it

I had Claude Code's documentation looked up (code.claude.com), and read this session's
sandbox configuration. Quoted where it is the documentation's words.

1. **A personal skill wins over a project's of the same name:** "Enterprise over personal,
   and personal over project." So while a person still has the clone in
   `~/.claude/skills/`, Claude Code loads *its* text, not the project's copy. The scripts
   are not affected (`config.yaml`'s `skill.checkout` names where they are run from), and
   `skill-version-here`'s rule (read the checkout's `SKILL.md` when its version isn't the
   loaded text's) covers the text. Cleanest is that a person whose projects all carry a
   copy removes the personal clone.
2. **`.claude/` is a protected path, and in a sandbox like yours the Agent can't write the
   copy.** This session's sandbox lists `<project>/.claude/skills` among the paths where
   writes are denied (I read that in its configuration; I didn't try a write). So there,
   the copy changes only by a command outside the sandbox: a plain `git pull` (excluded in
   yours, so a collaborator's roll forward arrives fine), a hook, or a person's terminal.
   The roll forward itself is therefore a command that a person runs, as
   `issues-setup.sh` is today. A sandboxed `git merge` that changed the copy would fail
   halfway, so a roll forward can't come through an issue's branch in the usual way.
3. **Project skills are found by themselves,** from `.claude/skills/` at the repository's
   root, in a worktree too, and a changed skill is picked up within a session. So your
   place for it works as a skill with nothing else set up.

(A plugin is the other way Claude Code distributes skills. A project's settings can enable
one for everyone, and each person still installs it; a version is pinned by the plugin's
author, not by the project. So it doesn't give a project its own version.)

### Submodule, or a plain copy: a plain copy

- **A submodule doesn't give "regular pulls".** After `git pull`, a submodule's folder
  stays where it was until `git submodule update` (or `submodule.recurse` set by each
  person), and a fresh clone has it *empty* without `--recurse-submodules`: no skill at
  all, and nothing says so. It also needs every collaborator to reach the skill's
  repository. Your concurrency worry is the smaller problem: two people who move it to the
  same release don't conflict, and when the releases differ I believe git settles it
  itself, one being ahead of the other (I'd try that before relying on it).
- **A plain copy is files in the project's repository,** with no `.git` and no history of
  its own. A pull brings it, a clone has it. Two people who roll forward to the same
  release make the same change; to different ones, the later release wins, by running the
  update again.
- **"Compare hashes" needs no rsync: git has it.** The copy records the commit of the
  skill's repository that it was made from, in a line of a file. Then:
  - *is there a newer release?* is `git ls-remote <url> main`, one call, compared with
    that line (and the version at the top of `SKILL.md` says it for a person);
  - *is the copy still that release?* is a comparison of git's own hashes of the files,
    with no download.
- **The update is three steps of plain git, in a script of the skill:** `git fetch <url>
  main` into the project's own repository; replace the folder's files with that commit's;
  commit. No second clone. (`git subtree` does much the same and is installed here; it is
  an extra of git's that not every installation has, so I'd not depend on it.)
- **The copy is what a project runs and reads,** about 330 KB: not the skill's own tests
  (225 KB), nor its `CLAUDE.md` and `COLLABORATION.md`, which are about the skill's
  repository and would mislead a session that came across them.

### What I'd build

- **A new value, `skill.kind: copy`,** with `skill.checkout:
  .claude/skills/darais-issues-workflow`. `clone`, `link` and `submodule` stay, so no
  project has to move, and this is a minor version.
- **A script that rolls a project's copy forward** to the latest release, or to a named
  one; with `--check` it only says whether there is a newer one. A person runs it
  ("update the skill" is then: you run it, and the Agent does the rest).
- **After it, the Agent applies the version as now:** the changelog's steps, part one of
  `COLLABORATION.md`, `workflow-version`, with your yes for what changes on `dev`.
- **A first command for a new project,** which fetches the skill into the folder, so that
  nobody needs a personal clone even to start.
- **This project stays as it is,** on the release clone: a copy of the skill inside the
  skill's own repository would be a copy of itself, one release behind.

### Questions

1. **The direction: a copy in the project, as `skill.kind: copy`, beside the kinds there
   are?** I recommend yes. The other way is to make it the only kind, which makes every
   project move, and is a major version.
2. **A plain copy, not a submodule?** I recommend the plain copy, for the reasons above.
3. **The place: `.claude/skills/darais-issues-workflow/`, as you say?** I recommend yes,
   knowing fact 2: in your sandbox, rolling forward is a command you run in a terminal
   (or one you exclude from the sandbox), never the Agent's own edit. The other way is a
   plain folder outside `.claude/` (say `.issues-workflow/`) with a line in the project's
   `CLAUDE.md` that points to it: the Agent could then update it like any file, and it
   would no longer be a skill that Claude Code finds by itself.
4. **The setting I proposed above (`skill.update: every-round | on-request`) is dropped?**
   I recommend yes: a project that wants no automatic update takes a copy, and that is
   one way to say it and not two.
5. **`skill-version-here` (the update at every round, waiting for your "merge"): still
   merge it?** I recommend yes. It is written and checked, it is right for every project
   that keeps a clone, this one included, and its rule for a session that has the skill's
   old text is needed for copies too. If you'd rather not add rules that most projects
   will soon not use, say so there, and I cut it down to that one rule.

**Next,** once you've answered: the design in full here (the script's steps, the file
that records the commit, how a first copy is made, what `SKILL.md` says for a copy), then
a branch. Three things would be tried in a scratch project of yours before it is built
on, since only a real session shows them: which text loads when both a personal clone and
a copy exist; a `git pull` that changes the copy, in your sandbox; and what the edit tools
do with that folder in auto mode.

---------------------------------------------
RESPONSE FROM DAVID

> ### Questions
> 
> 1. **The direction: a copy in the project, as `skill.kind: copy`, beside the kinds there
>    are?** I recommend yes. The other way is to make it the only kind, which makes every
>    project move, and is a major version.

I'd like to make it the only kind... but it also brings up the following
question: this would mean everyone (including me) should not load the skill in
their global configuration. But without anything in the global configuration,
there is no skill for initializing a new project to use the skill.

Do we need something like `darais-issues-workflow-init`, which is just a simple
skill that lives in everyone's global/system configuration and knows how to
initialize a project with `darais-issues-workflow`, which is the skill that
should be copied into each repo?

> 2. **A plain copy, not a submodule?** I recommend the plain copy, for the reasons above.

Plain copy sounds good.

> 3. **The place: `.claude/skills/darais-issues-workflow/`, as you say?** I recommend yes,
>    knowing fact 2: in your sandbox, rolling forward is a command you run in a terminal
>    (or one you exclude from the sandbox), never the Agent's own edit. The other way is a
>    plain folder outside `.claude/` (say `.issues-workflow/`) with a line in the project's
>    `CLAUDE.md` that points to it: the Agent could then update it like any file, and it
>    would no longer be a skill that Claude Code finds by itself.

Let's put it somewhere else: `submodules/darais-issues-workflow`, and have
`.claude/skills/darais-issues-workflow` be a softlink to that location. This
allows Claude (or Codex) to automatically manage its contents.

> 4. **The setting I proposed above (`skill.update: every-round | on-request`) is dropped?**
>    I recommend yes: a project that wants no automatic update takes a copy, and that is
>    one way to say it and not two.

No, I still want this configured. Even if it's a copy, I still want it
automatically managed. I want automatic updating to either be
`every-round-auto`, `every-round-confirm`, `on-request` or `manual`, where
`auto` vs `confirm` is just that `confirm` asks the user to confirm the upgrade
after summarizing the changes.

> 5. **`skill-version-here` (the update at every round, waiting for your "merge"): still
>    merge it?** I recommend yes. It is written and checked, it is right for every project
>    that keeps a clone, this one included, and its rule for a session that has the skill's
>    old text is needed for copies too. If you'd rather not add rules that most projects
>    will soon not use, say so there, and I cut it down to that one rule.

Yes, go ahead.

> **Next,** once you've answered: the design in full here (the script's steps, the file
> that records the commit, how a first copy is made, what `SKILL.md` says for a copy), then
> a branch. Three things would be tried in a scratch project of yours before it is built
> on, since only a real session shows them: which text loads when both a personal clone and
> a copy exist; a `git pull` that changes the copy, in your sandbox; and what the edit tools
> do with that folder in auto mode.

Sounds good.

---------------------------------------------

## Claude, 2026-12-31 12:28: the design, with your answers in it; one trial; seven questions

Your answers, as I've taken them: the copy is the **only** kind; a **plain copy**; in
`submodules/darais-issues-workflow`, with `.claude/skills/darais-issues-workflow` a link
to it; updating is a **setting with four values**; and `skill-version-here` is merged
(done: it is 3.2.0, released and closed). Nothing here is built.

### Your question: yes, a small skill of its own for starting a project

**Yes: `darais-issues-workflow-init`, and I'd make it as small as it can be.** You have
the reason right: a personal skill wins over a project's of the same name, so nobody
keeps `darais-issues-workflow` in their own configuration, and then nothing there knows
how to start. What I'd build:

- **One file, `SKILL.md`, of some twenty lines,** in this repository under `init/`, named
  `darais-issues-workflow-init`. Its other name keeps it from shadowing anything.
- **It knows one thing: how to fetch the skill and hand over.** It has the repository's
  URL, and says: get the latest release, run *its* `project-setup.sh`, then read the
  copy's `SKILL.md` and go on from there. All that can change (what a new project gets,
  what is asked of the person) is in the release that it fetches, so the init skill
  itself almost never needs a new version, and an old one still starts a project right.
- **Installing it is one command,** which downloads that one file to
  `~/.claude/skills/darais-issues-workflow-init/` (and Codex's place, for whoever uses
  that). No clone to keep.
- **Someone who joins a project that has the workflow needs nothing of their own:** the
  clone of the project has the copy and the link, and they run
  `sh submodules/darais-issues-workflow/issues-setup.sh` as they run its like today.

The other way is no skill at all, and one line in `README.md` that a person pastes into a
terminal. You start projects by asking Claude ("set up the skill in this folder"), and
that sentence only works if something global answers to it, so I recommend the skill.

### What I found about the link

From Claude Code's and Codex's documentation (looked up; quoted where it is their words):

- **A linked skill folder works in Claude Code:** "a `<skill-name>` entry in the
  enterprise, personal, or project location can be a symlink to a directory elsewhere on
  disk. Claude Code reads `SKILL.md` from the target".
- **A write to the copy's real path is not a write to `.claude/`:** the edit tools judge
  a write by where the path resolves, and `submodules/...` resolves outside `.claude/`.
  So your place does what you want it for: an Agent can manage the copy's contents. What
  the documentation doesn't say is whether the *sandbox* sees it the same way, and
  whether a change at the link's target is picked up within a session. Both are in the
  trial below.
- **Making the link itself is a write in `.claude/skills/`,** which an Agent in your
  sandbox can't do. It is made once, by `project-setup.sh`, which a person runs (as
  `issues-setup.sh` is today), and git carries it to everyone after that.
- **Codex reads other folders:** "Codex scans `.agents/skills` in every directory from
  your current working directory up to the repository root", and "follows the symlink
  target". It doesn't mention `.claude/skills`, and Claude Code doesn't mention
  `.agents/skills`. So a project that both are used in needs two links to the one copy.

### The design

**The layout,** on the development branch:

    project/
      submodules/darais-issues-workflow/    the copy: plain files, no .git
        SKILL.md  CHANGELOG.md  README.md  issues.py  full-checks.sh  ...
        SOURCE                              the release it is a copy of
      .claude/skills/darais-issues-workflow -> ../../submodules/darais-issues-workflow
      .agents/skills/darais-issues-workflow -> ../../submodules/darais-issues-workflow
      issues/                               as today

- **The copy is what a project runs and reads,** by a list that the skill's repository
  keeps (a file `COPY`): not its tests, nor its own `CLAUDE.md` and `COLLABORATION.md`,
  nor its own copy of itself. An update goes by the *new* release's list, so a release
  can add a file without the old script knowing of it.
- **`SOURCE` records where the copy is from:** the URL, the commit and the version. With
  it, "is there a newer release?" is one `git ls-remote`, and "was the copy edited here?"
  is a comparison of git's own hashes, with nothing downloaded.

**The settings,** in `config.yaml`:

    skill:
      checkout: submodules/darais-issues-workflow
      url: git@github.com:davdar/darais-issues-workflow.git
      update: every-round-auto     # every-round-confirm | on-request | manual

`kind` and `updated-by` go. The four values, as I read you:

- **`every-round-auto`:** at the start of every round, the Agent looks for a newer
  release. If there is one, it takes it, applies it, and says what changed in its report.
- **`every-round-confirm`:** the same look. If there is one, the Agent summarizes what it
  changes, from the changelog, and asks; it takes it on a yes, and the round goes on with
  the project as it is until then.
- **`on-request`:** nothing looks. When its person says "update the skill", the Agent
  does what `every-round-auto` does.
- **`manual`:** the Agent never changes the copy. A person does, with the same commands
  or `make skill-update`, and the Agent then applies the new version to the project.

**An update, as commands.** Each is plain, so an Agent in a sandbox runs them one by one,
and a person runs them all with `make skill-update`:

    git ls-remote <url> refs/heads/main      is there a newer release?
    git fetch <url> main                     into the project's own repository
    python3 <copy>/issues.py skill take FETCH_HEAD
    git add submodules/darais-issues-workflow
    git commit -m "darais-issues-workflow: 4.0.0 → 4.1.0"
    git push <remote> <development branch>

- **`issues.py skill`** (new) prints the copy's version, its source and the project's
  `update`. **`issues.py skill take <commit>`** replaces the copy's files with that
  commit's, and writes `SOURCE`. It refuses a copy that was edited here (it lists the
  files), a commit that is no release of the skill, and an older release than the copy's.
  It changes files in the copy's folder and nothing else: the commit and the push are
  the Agent's, as with every change outside the issues directory.
- **Then the version is applied as today:** the changelog's steps, part one of
  `COLLABORATION.md`, `workflow-version`. One commit on the development branch has the
  copy and those changes together.
- **Two Agents that update at once** make the same change. The second one's push is
  refused; it takes its own commit back, pulls, and finds the project up to date.
- **"Keeping this skill current" becomes short:** the look, by the setting; the commands
  above; and the rule for a session that has the skill's old text, which stays.

**What goes away:** the personal clone, the `SessionStart` hook and `update.sh`, the
path in each person's settings, `skill.kind` and `skill.updated-by`, and 3.2.0's `cd`,
`pwd` and `git pull` in a clone.

**This project takes a copy like any other.** `submodules/darais-issues-workflow/` on
`dev` is the released skill that tracks the work, and the root is the skill being worked
on. That is today's "two copies" with the release clone moved into the repository, and
the link makes a session here load the released text.

**It is 4.0.0, a major version:** every project takes a copy. A project's migration is
one command that a person runs (`project-setup.sh`: the copy and the links), the three
settings, and one commit on its development branch. While a person still has projects of
both kinds, their personal clone stays, at 4.0.0, and its text says to go by a project's
own copy where there is one. When their last project has moved, they remove the clone
and the hook, and install the init skill.

### One trial, which needs one command from you

The documentation leaves three things open, and one session shows all three. In this
project's root, in your terminal:

    mkdir -p .claude/skills submodules
    ln -s ../../submodules/trial-skill .claude/skills/trial-skill

(I can't make that link: `.claude/skills` is write-protected for me.) Then I put a
throwaway skill at `submodules/trial-skill/SKILL.md` and see: that this session lists
it, through the link; that the sandbox lets me write and change it by its real path;
and that a change to it is picked up without a restart. I remove the folder after, and
tell you the one `rm` for the link. Nothing of it is committed.

### Questions

1. **The init skill, as above** (one file, in this repository under `init/`, installed
   by one command)? I recommend yes.
2. **`submodules/` as the folder's name?** It is your choice and I'll build it so. I ask
   once because the folder is no git submodule, and a reader who knows git will look for
   `.gitmodules` and `git submodule update`. `vendor/` is the usual name for a copy kept
   in a repository. Keep `submodules/`?
3. **`on-request` and `manual`: have I read the difference right?** `on-request`: the
   Agent updates when asked. `manual`: the Agent never touches the copy, and a person
   runs the update. If you meant something else by one of them, say what.
4. **In `every-round-auto`, does a major version still wait for a yes?** You wrote that
   `confirm` differs from `auto` "just" in asking. A major version migrates the issues
   directory, once for everyone, and today it is always shown first, with the others'
   changes pushed before it. I recommend that it still asks, in every mode, and that
   `auto` covers minor versions and patches.
5. **The links: `.claude/skills/` and `.agents/skills/` both, in every project?** I
   recommend both, made by `project-setup.sh`: a link costs nothing, and a collaborator
   on Codex then needs nothing set up. The other way is a setting that lists them.
6. **The `SessionStart` hook goes, with nothing in its place?** What it did besides
   pulling (print the two versions; say that a checkout has no clone of the issues) an
   Agent finds at the start of a round. I recommend yes.
7. **`every-round-auto` and your global `CLAUDE.md`.** Its "Issues" section lets an Agent
   push a new version's changes to the development branch "only once I have said yes to
   those changes, shown in the session's reply". In a project set to `auto`, the setting
   is that yes. When this is built I'd propose a changed sentence for that file. Is that
   what you intend, or do your own projects stay on `every-round-confirm`?

**Next:** the trial, when the link is there; then, with your answers, the branch
(`issue/optional-updates`), built in this order: `issues.py skill` and `take` with their
tests, `project-setup.sh`, the init skill, then `SKILL.md`, `README.md` and the
changelog's migration.

---------------------------------------------
RESPONSE FROM DAVID

I just realized that we aren't using a proper submodule for the skill, so I've
changed the directory from `submodules` to `skills` as where the location of the
skill should be, i.e., `skills/darais-issues-workflow`.

> ### Questions
> 
> 1. **The init skill, as above** (one file, in this repository under `init/`, installed
>    by one command)? I recommend yes.

Yes, let's actually make the "root" skill the "init" skill (still called
`darais-issues-workflow`), and then have a subdirectory that contains the
"project" skill (called `darais-issues-workflow-project`), which is where
everything that is in the skill now will move to.

I want it to be seamless to ask Claude "I want to use Darais Issues Workflow
(here is the github repo link...) for this project", and Claude will know to
install the `darais-issues-workflow` skill globally for the user (this is the
new "init" skill), and then that skill that was just installed will know how to
copy `darais-issues-workflow-project` into the project local `skills` directory,
load it as a skill that lives in the project, and then run the workflow via the
skill from there.

> 2. **`submodules/` as the folder's name?** It is your choice and I'll build it so. I ask
>    once because the folder is no git submodule, and a reader who knows git will look for
>    `.gitmodules` and `git submodule update`. `vendor/` is the usual name for a copy kept
>    in a repository. Keep `submodules/`?

As I said above, let's use `skills` as the directory instead.

> 3. **`on-request` and `manual`: have I read the difference right?** `on-request`: the
>    Agent updates when asked. `manual`: the Agent never touches the copy, and a person
>    runs the update. If you meant something else by one of them, say what.

Yes that's right.

> 4. **In `every-round-auto`, does a major version still wait for a yes?** You wrote that
>    `confirm` differs from `auto` "just" in asking. A major version migrates the issues
>    directory, once for everyone, and today it is always shown first, with the others'
>    changes pushed before it. I recommend that it still asks, in every mode, and that
>    `auto` covers minor versions and patches.

Yes, let's always ask for major versions. That's a good idea.

> 5. **The links: `.claude/skills/` and `.agents/skills/` both, in every project?** I
>    recommend both, made by `project-setup.sh`: a link costs nothing, and a collaborator
>    on Codex then needs nothing set up. The other way is a setting that lists them.

Yes sounds good.

> 6. **The `SessionStart` hook goes, with nothing in its place?** What it did besides
>    pulling (print the two versions; say that a checkout has no clone of the issues) an
>    Agent finds at the start of a round. I recommend yes.

Yes.

> 7. **`every-round-auto` and your global `CLAUDE.md`.** Its "Issues" section lets an Agent
>    push a new version's changes to the development branch "only once I have said yes to
>    those changes, shown in the session's reply". In a project set to `auto`, the setting
>    is that yes. When this is built I'd propose a changed sentence for that file. Is that
>    what you intend, or do your own projects stay on `every-round-confirm`?

I want "every-round-auto" to only apply to updating the skill version. The text
you cited is about individual issues, and I don't want the `every-round-auto`
setting to apply to those at all, so nothing is automatically approved as you
are suggesting might be the case.
> 
> **Next:** the trial, when the link is there; then, with your answers, the branch
> (`issue/optional-updates`), built in this order: `issues.py skill` and `take` with their
> tests, `project-setup.sh`, the init skill, then `SKILL.md`, `README.md` and the
> changelog's migration.

Yes, go ahead with next steps.

---------------------------------------------

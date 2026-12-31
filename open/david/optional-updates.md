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

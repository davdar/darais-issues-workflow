Assigned: David

# skill-version-here: this project runs the skill at 2.9.0, three releases behind

## Claude, 2026-12-31 10:01: the answer, what bringing it up to date takes, two questions

### The request

David, in `TODO.md` (2026-12-31):

> Is the version of this skill that is being used to track issues up to date?
>
> I see this in `PROJECT.md`:
>
> > - **Workflow version:** `2.9.0`
>
> Is there a reason we aren't auto-upgrading to new versions as we we release
> them?

### The answer

No, it isn't up to date, and there is a reason, which is a gap and not a choice.

- **What runs here is 2.9.0.** The skill that tracks this project is the clone in
  `~/.claude/skills/darais-issues-workflow`. It is at `f5f4c4c` (2.9.0) now; `main` is at
  `1a31b35` (2.12.0). The three releases since were all made in this one session.
- **Only the hook pulls the clone, and it runs when a session starts.** This session
  started before 2.10.0 was released, and no session has started since. I can't pull the
  clone myself: the sandbox doesn't let me write there, and a `cd` there doesn't hold,
  since the folder is no working directory, so the plain `git pull` that your settings let
  through can't be run in it.
- **Applying a version to the project is a session's first act** ("Keeping this skill
  current" in `SKILL.md`), and this project's `CLAUDE.md` says the same of a release:
  "This project applies the release like any other, at its next session." 2.10.0 also
  changes a file on `dev`, which waits for your yes.

What it has cost: the scripts I run are 2.9.0's. Your `make watch` has no section headers
yet, and the issues made since yesterday have one header line where 2.12.0 writes four.
Nothing is wrong in the issues.

### What bringing it up to date takes

1. **You pull the clone,** in your own terminal (or start a new session, whose hook does):

       git -C ~/.claude/skills/darais-issues-workflow pull --ff-only

2. **I apply 2.10.0, 2.11.0 and 2.12.0 here,** in the next round, with your yes to the one
   change on `dev`:
   - **On `dev`: part one of `COLLABORATION.md`, copied again from the template.** That is
     its first line, which names the version, and one new paragraph, from 2.10.0:

         -<!-- Darais Issues Workflow 2.8.0: part one is copied from its ... -->
         +<!-- Darais Issues Workflow 2.10.0: part one is copied from its ... -->

         +**Where a project differs.** This part describes the usual layout: the
         +issues in a branch of the project's repository, and everything pushed to
         +`origin`. A project's issues may instead be in a repository of their own,
         +and then `issues/` is made with another command than the one below. Its
         +code may be pushed to a remote that isn't `origin`. And its issues, or its
         +development branch (with the branches of single issues), may have no
         +remote: what has none is never pulled nor pushed, whatever this part says.
         +Part two says which of these holds here.

     Nothing else changes there: the `Makefile` here is the skill's own, and this project
     is none of 2.10.0's new kinds.
   - **In `issues/`:** `Workflow version: 2.12.0` in `PROJECT.md`.

`config-yaml` is being built, and would be released as 3.0.0. Its migration replaces
`PROJECT.md`, and is applied here after that release, in the same way. I would apply 2.12.0
now all the same: it is small, and it gives you the headers and the four lines today.

### Applying a release when it is made

This project is the one that makes the releases, so it is always a session behind them.
Two ways:

- **(a) As now:** a release is applied here at the next session's start.
- **(b) The release applies itself here:** the procedure in `CLAUDE.md` gains a last
  step. After `main` is pushed, the clone is pulled and the release is applied to this
  project in the same round, with what it changes on `dev` shown when the release is asked
  for. For that I must be able to pull the clone. The settings change that might allow it,
  in `~/p/config/claude/settings.json`, is the clone as one more working directory, so that
  a `cd` there holds and the plain `git pull --ff-only` matches your exclusion:

      "permissions": { "additionalDirectories": [ ..., "~/.claude/skills/darais-issues-workflow" ] }

  I haven't tried it, and don't know that it is enough. Without it, (b) is the same step
  with you running the pull.

I recommend (b), if the setting works: otherwise each release is used here only from the
next session on. `optional-updates` (whether a project's skill updates by itself at all)
is a neighbour of this, and waits for `config-yaml`.

### Questions

1. **May I apply 2.12.0 here,** with the change to `COLLABORATION.md` on `dev` shown above,
   once you have pulled the clone? ("Yes" is enough, and I'll check the clone's version
   before I do.)
2. **(a) or (b)** for the releases to come? With (b): will you add the setting, so that I
   can try the pull?

---------------------------------------------
RESPONSE FROM DAVID

> ### Questions
> 
> 1. **May I apply 2.12.0 here,** with the change to `COLLABORATION.md` on `dev` shown above,
>    once you have pulled the clone? ("Yes" is enough, and I'll check the clone's version
>    before I do.)

Not yet, I want to properly fix the workflow, and then have it updated
automatically via the workflow.

> 2. **(a) or (b)** for the releases to come? With (b): will you add the setting, so that I
>    can try the pull?

Neither, I want to properly fix the workflow, and then have it updated
automatically via the workflow.

...

I have added the permission in settings.json to allow you to access
`~/.claude/skills/darais-issues-workflow`.

I want to change the skill so that it auto-updated on every "round" (i.e., every
"make progress on issues" command), not every "session".

Let's make that change first.

Then, after that is done, yes, let's manually roll forward to the latest version
here.

---------------------------------------------

## Claude, 2026-12-31 10:28: the skill updated at every round: what I found, and what is being built

### The clone can be pulled from here now

With `~/.claude/skills/darais-issues-workflow` among the session's working directories
(your new line in `permissions.additionalDirectories`), a `cd` there carries over to the
next command, and a plain `git` command there reaches the remote. I tried it with a fetch,
which moves nothing that is checked out:

    cd /Users/daviddarais/.claude/skills/darais-issues-workflow
    git fetch origin
        f5f4c4c..1a31b35  main  -> origin/main

So `git pull --ff-only` there will work too. I did not run it: the clone is still at
`f5f4c4c` (2.9.0), and stays there until this change is done, as you said. (The fetch also
gave the clone remote-tracking refs for `dev`, `issues` and the two issue branches that
are pushed. They take a little space, and change nothing.)

### What is being built, on `issue/skill-version-here`

"Auto-updated on every round" as: **the Agent pulls the skill's checkout in step 1 of
every round**, with the commands that `SKILL.md` already has for "a clone updated by the
Agent" (`cd <checkout>`, `git pull --ff-only`, `cd` back; for a submodule, `git submodule
update --remote`). It is a change of `SKILL.md` and the documents around it, and of no
script.

- **"Keeping this skill current"** says "at the start of every round" where it says "once
  per session, in its first round".
- **A session that has the old text.** The skill's text is loaded once in a session. So
  when a round's pull brings a newer version than the one the session loaded, the Agent
  reads `SKILL.md` again, from the file, before anything else in the round, and then
  compares with the project's version, as now.
- **Where the pull can't be run** (the checkout is no working directory of the session,
  so the `cd` doesn't carry): the Agent says so, with the setting that allows it (yours,
  above), and goes on with the checkout as it is.
- **The `SessionStart` hook stays** as it is, and is no longer what a round relies on. It
  still updates the checkout for a session that runs no round, prints the two versions at
  the start, and tells a fresh checkout that it has no clone of the issues.
- **`README.md`, "Updating"**, the templates and the changelog follow.

**Three things I settled, to overrule if wrong:**

1. **The Agent pulls, and no hook does it.** The other way would be a hook on every
   prompt (`UserPromptSubmit`) that runs `update.sh`: it needs nothing of the Agent, and
   costs a pull on every message of every session in every project, or a guess from the
   prompt's words at whether it starts a round. Your new setting is what the Agent's pull
   needs, so I took that as the way you meant.
2. **The hook stays** (above). Removing it would be the other choice.
3. **It is built on `dev`, not on top of `config-yaml`,** so that it can be released by
   itself, as 2.13.0, with nothing to migrate, and this project rolled forward to it
   without waiting for 3.0.0. `config-yaml`'s branch then takes `dev` in before it merges
   (it changes the same section of `SKILL.md`; a subagent merges it).

**The order after that,** as you wrote: this is merged and released when you say so; then
the clone is pulled (by the round itself, the first use of the new rule) and this project
is rolled forward to that version, with the change to `COLLABORATION.md` shown to you
first.

`optional-updates` (a setting that turns the updating off) builds on this, and still waits
for `config-yaml`, which has the file that the setting would be in.

A subagent is writing it now. The hand-off follows.

## Claude, 2026-12-31 11:03: written, on `issue/skill-version-here`; a merge request

The rule is written as the section above says, and the branch has taken in `dev` at 3.1.0
(both releases of today landed while it was being written, so its passages were redone
against their text). The branch is pushed, and nothing is merged.

### What the branch changes

Prose only, and one comment of a script:

- **`SKILL.md`, "Keeping this skill current":** the Agent updates the skill's checkout at
  the start of every round. For a clone, three commands, each a call of its own:

      cd <checkout>
      pwd
      git pull --ff-only

  and it pulls only if `pwd` prints the checkout's path. (Where the `cd` didn't carry
  over, the shell is still in the project, whose own branch a pull would move.) For a
  submodule, `git submodule update --remote`, as before, at every round.
- **Where the pull can't be run, or fails,** the Agent goes on with the checkout as it
  is, and says so in its report, once in a session, with the setting that would allow it.
- **A session may have the skill's old text:** after the update the Agent reads the
  version at the top of `SKILL.md` in the checkout, and if it is newer than the text it
  last read in the session, reads the whole file again before anything else. Once for
  each new version, not once a round.
- **The `SessionStart` hook stays,** as an addition that a round doesn't rely on.
- **"A round":** step 1 opens with the update; step 8, the second look, doesn't repeat it.
- **`skill.updated-by`** keeps its key and its two values, with what they now mean, in
  `config.template.yaml` and in "The project's settings": the Agent updates in either
  case; `hook`: a hook pulls too, at a session's start; `agent`: nothing else does.
- **`README.md`,** "Updating" and "Sandboxes and permissions": the same, with the setting
  that the Agent's pull needs (the checkout in `permissions.additionalDirectories`).
- **`update.sh`:** its header comment only.
- **`CHANGELOG.md`:** `## Unreleased`, above 3.1.0. "What a project does": set
  `workflow-version`; nothing to migrate; each person makes the clone a working directory
  of their sessions.

The commits (`git log --oneline --first-parent dev..issue/skill-version-here`):

    303ce53 Merge dev (3.1.0) into issue/skill-version-here
    61b2369 Keeping this skill current: `pwd` before the pull, and one read a version
    0b217cb update.sh: its comment no longer says the Agent has nothing to run
    b332f5d README.md and the changelog: the skill is updated every round
    dc47646 The Agent updates the skill's checkout at the start of every round

The files (`git diff --stat dev...issue/skill-version-here`):

    CHANGELOG.md         | 102 +++++++++++++++++++++++++++++++++++++
    README.md            |  81 ++++++++++++++++++++----------
    SKILL.md             | 139 ++++++++++++++++++++++++++++++++++-----------------
    config.template.yaml |   5 +-
    update.sh            |   3 +-
    5 files changed, 253 insertions(+), 77 deletions(-)

### The full checks

`full-checks.sh skill-version-here`, on `303ce53`: **PASS tests** (291, `OK (skipped=1)`),
PASS model (nothing to check on this branch). `dev` is contained in the branch, so this is
the commit that `dev` would become. No test is about this change: it is a rule for an
Agent, and its only trial is what I did by hand (the `cd` that carries over, and a `git
fetch` in the clone). A real `git pull` there has not been run.

### To look at it

In `issues/mocks/skill-version-here/`, all from `303ce53`:

- `SKILL.md`: the branch's. "Keeping this skill current" is the section rewritten.
- `CHANGELOG.md`: the branch's, with `## Unreleased`.
- `README.md`, `config.template.yaml`: the branch's.
- `branch.diff`: `git diff dev...issue/skill-version-here`.

### Small things that I left, for you to say

1. **Step 1 says "before the project's settings are read",** while the update goes by
   `skill.kind`, which is in `config.yaml`. In practice a session's first round reads that
   one setting first. The old text had the same looseness.
2. **A blocked pull is tried again at every round** and reported once in a session. Right
   for "offline"; for "the checkout is no working directory" it costs two calls a round.
3. **A checkout that follows a branch where the text changes with no new version** (a
   submodule on `dev`) isn't read again. A checkout on `main` moves only by releases.
4. **Two sentences outside the branch become false,** both "at its next session", and
   both yours to allow. I'd change them when this project applies the release:
   - `CLAUDE.md`, "Releases", step 6: "This project applies the release like any other,
     at its next session." → "at its next round."
   - `COLLABORATION.md`, part two: "what is pushed to it reaches them all at their next
     session." → "at their next round."

### After the merge

By your order here: this is merged and released (3.2.0, a minor version, unless you name
another); then the clone is pulled, and this project is rolled forward from 2.9.0 to that
version. That roll forward is the migration of 3.0.0, a major version, so by `SKILL.md` I
show it to you first, in this session's reply, and do nothing else in that round. It is:
`issues/config.yaml` written from `issues/PROJECT.md`, `PROJECT.md` and `checks.sh`
removed (the two check steps move into the file), `.DS_Store` in `issues/.gitignore`,
part one of `COLLABORATION.md` copied again on `dev`, the `Makefile`'s issue targets if
this project has a copy, and the two sentences above.

## Merge request

`issue/skill-version-here` at `303ce53`, into `dev`. To read it: the copies in
`issues/mocks/skill-version-here/`, then `git diff dev...issue/skill-version-here` (or
`branch.diff`).

Answer "merge" to merge it into `dev`; "merge and release" to also cut 3.2.0; or say what
should change first.

---------------------------------------------
RESPONSE FROM DAVID

This all sounds good, however I'm curious about the "skills are only loaded at
the beginning of a session" bit. What is the best way to update to the new skill
mid-session? Restart the session? Or does Claude Code and Codex (which a
collaborator may be using) have a way to re-load a skill without restarting the
session? Also, as we are discussing in `optional-updates`, I may change things
so that the skill lives inside the project repo. Does that change any of this?

---------------------------------------------

## Claude, 2026-12-31 11:30: a new version mid-session; nothing is merged yet

You didn't write "merge", so the branch is as it was (`303ce53`, pushed, checks passed).
Your two questions first.

### Updating to the new skill mid-session

**No restart is needed: the Agent reads the file.** That is the rule on the branch ("A
session may have this skill's old text"): after the update, the Agent reads the version at
the top of `SKILL.md` in the checkout, with its ordinary file tool, and when it isn't the
version of the text it has, it reads the whole file before anything else in the round.
The round then goes by the file. I chose that over a restart or a reload because it
depends on nothing of the program that runs the Agent, so it is the same in Claude Code,
in Codex, and in whatever a collaborator uses next.

What the two programs do by themselves, from their documentation (I looked both up; I have
tried neither's reload):

- **Claude Code:** it "watches skill directories for file changes", and an edit to a
  skill's `SKILL.md` in `~/.claude/skills/` or a project's `.claude/skills/` takes effect
  "within the current session" with no restart. `/reload-skills` rescans by hand.
- **Codex:** its documentation says that it "detects skill changes automatically", and
  that if an update doesn't appear, you restart it. I found no reload command.

**Neither is what I'd rely on,** for one reason that both share: a reload changes what
the *next* invocation of the skill loads, and not the text that is already in the
conversation. In this session I invoked the skill again twice, and both times got back
"the text loaded earlier in this conversation", marked so. (The clone's file hadn't
changed then, so that says nothing of a changed file; it does show that an invocation can
return what the session already has.) A session that read the old text an hour ago still
has it, with the new one beside it at best. So the rule says which one counts: the file.

**A restart is the clean way, and the right one after a big change.** After a major
version (a migration, as 3.0.0 was), I'd finish the round that applies it and start a new
session: the old text is long, it stays in the conversation, and a session with two
versions of the rules in view can follow the wrong one. For a minor version or a patch,
reading the file again is enough. The branch doesn't say this; I'd add it as one sentence
to that paragraph, if you agree.

### Does the skill living inside the project change any of this?

**It removes most of the branch's new text, and keeps this part.** With a copy in the
project (`optional-updates`):

- **What goes away:** the pull itself. A round already pulls `dev`, and that pull brings
  the copy. So the three commands in the clone (`cd`, `pwd`, `git pull`), the setting they
  need, and "where the pull can't be run" serve only projects that keep a clone.
- **What stays, unchanged:** a session that began before someone rolled the project
  forward has the old text, the round's pull of `dev` brings the new copy, and the same
  rule applies: compare the version at the top of the copy's `SKILL.md` with the text the
  session has, and read the file when they differ. It happens far less often, since a
  copy moves only when someone rolls it forward.
- **One thing gets better:** for a copy in `.claude/skills/`, Claude Code's own watching
  applies too, so its next invocation of the skill loads the new text.

So if you take the copy for your projects, this branch's rules are for this project (which
keeps its clone, being the skill's own repository) and for anyone who keeps a clone; and
its old-text rule is for everyone. I asked in `optional-updates` (question 5) whether to
merge it as it is or cut it down to that one rule. Either answer can be given here.

### The merge request stands

`issue/skill-version-here` at `303ce53`, into `dev`; the copies are in
`issues/mocks/skill-version-here/`. Answer "merge", or "merge and release" (3.2.0), with
or without the sentence about a restart after a major version; or say what should change.

---------------------------------------------
RESPONSE FROM DAVID

Go ahead and merge, release and close.

---------------------------------------------

## Claude, 2026-12-31 12:14: merged, released as 3.2.0, closed

- **Merged:** `dev` moved to `303ce53` by a fast-forward, the commit that the full checks
  passed on (291 tests, `OK (skipped=1)`), and was pushed.
- **Released:** `1a396c3`, "3.2.0: the Agent updates the skill's checkout at the start of
  every round", on `dev` and on `main`. A minor version: the workflow changes, and nothing
  is migrated. The tests passed on it (291, `OK (skipped=1)`). The first line of
  `COLLABORATION.template.md` stays at 3.1.0, since its part one didn't change.
- **As it was handed to you:** the sentence about a restart after a major version is not
  in it; you didn't ask for it.
- **Closed,** with its branch and its checks checkout deleted.

**What this issue began with is still to do, and comes next:** this project runs the skill
at 2.9.0, from a release clone that hasn't been pulled since. Rolling it forward to 3.2.0
is the migration of 3.0.0, a major version, so I show it to you in the session's reply
first, and apply it on your yes. It needs no issue of its own: it is what "Keeping this
skill current" says for a new version.

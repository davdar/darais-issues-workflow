[ ] Ready for Owner
[x] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[ ] Agent Blocked
[ ] Paused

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

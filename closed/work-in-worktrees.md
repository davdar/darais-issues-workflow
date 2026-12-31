Assigned: David
Parent: sharing-mocks

# work-in-worktrees: can an Agent work in one long-lived worktree per issue, in the sandbox?

## Claude, 2026-12-31 10:03: split from `sharing-mocks`; the settings to try

### Where this comes from

`sharing-mocks` asked where an issue's branch is read. One way was "(b): one worktree per
issue that I also work in", `.worktrees/<issue>` with the branch checked out, for as long as
the issue is open. David, there (2026-12-31):

> I want to explore (b), but not commit to it yet. What sandbox and/or permission
> settings should I change so you can explore if (b) would be workable or not?

I split it off, so that the sharing of mocks, which is decided, can be built meanwhile.

### What is known (tried in `sharing-mocks`, 2026-12-31)

- **I can make and remove a worktree,** with a relative path: `git worktree add
  .worktrees/<name> ...` and `git worktree remove .worktrees/<name>`. Your settings take
  `git worktree` out of the sandbox.
- **I can edit files in one.**
- **I can't run git's writes in one:** `git add`, `git commit` and `git switch` each failed
  with `Unable to create '.git/worktrees/<name>/index.lock': Operation not permitted`. The
  sandbox keeps `.git/worktrees/` read-only, except for the worktree that Claude Code made
  for the subagent that is running.

So (b) needs git's writes in `.git/worktrees/` to get through. There are two settings that
might do it. I know of neither that it works: Claude Code's documentation says nothing of
this folder, as a subagent read it.

### Trial 1: let sandboxed commands write there

Git stays in the sandbox, and the sandbox lets it write one more folder. In a new file
`.claude/settings.local.json` of this project (your own, not to be committed), or in the
`sandbox.filesystem.allowWrite` of `~/p/config/claude/settings.json`:

    {
      "sandbox": {
        "filesystem": {
          "allowWrite": ["~/p/darais-issues-workflow/.git/worktrees"]
        }
      }
    }

This is the one to hope for: nothing leaves the sandbox. What I don't know is whether a
path you allow wins over a path that the sandbox protects by itself.

### Trial 2, if that changes nothing: take git out of the sandbox for those worktrees

One more entry in `sandbox.excludedCommands`:

    "git -C .worktrees/*"

Every git command aimed at a worktree there then runs with no sandbox: `git -C
.worktrees/<issue> commit ...`, run from the project's root. The cost: git runs a
repository's hooks on a commit and a merge, and those would run unsandboxed too, as would
anything else such a command starts. Your exclusions for `git push` and `git pull` have that
cost already, for fewer commands.

A new session may be needed for either to take effect.

### What I'll try, once one is set

1. A worktree `.worktrees/wt-experiment` on a throwaway branch made from `dev`.
2. In it, as plain commands: an edit, `git add`, `git commit`, `git merge dev`, `git
   switch`.
3. The same by a subagent that works there with no worktree of its own, and the tests
   (`python3 test_issues.py`) run there.
4. The full checks there, in place of the checks checkout.
5. The worktree removed. The throwaway branch has commits that `dev` lacks, so git deletes
   it only with `git branch -D`, which I'd ask you for.

Then I report what worked, and what the workflow would look like with it: `SKILL.md` has
this variant already, for a project with no sandbox ("Branches and worktrees", its last
item), so the change would be this project's setting, and the brief that a subagent gets.

### What (b) would still cost, if it works

- You and a subagent would be in one folder at once: your uncommitted edits and its work
  would mix, and a build of yours would see its half-done changes.
- One subagent per issue at a time, as now.

---------------------------------------------
RESPONSE FROM DAVID

Ok I added this to `.claude/settings.local.json`:

    {
      "sandbox": {
        "filesystem": {
          "allowWrite": ["~/p/darais-issues-workflow/.git/worktrees"]
        }
      }
    }

Go ahead and try what you need to try.

---------------------------------------------

## Claude, 2026-12-31 10:42: trial 1 tried: the setting is in effect, and it isn't enough

**Your setting reached the sandbox.** The sandbox's list of folders that commands may
write, as this session reports it, now has
`/Users/daviddarais/p/darais-issues-workflow/.git/worktrees`, with no new session needed.

**Git's writes in a worktree of my own making still fail,** each as before. In a worktree
`.worktrees/wt-experiment`, made at `ea32399` with no branch, after an edit to one file:

    git -C .worktrees/wt-experiment add update.sh
        fatal: Unable to create '.../.git/worktrees/wt-experiment/index.lock':
        Operation not permitted
    git -C .worktrees/wt-experiment commit ...
        the same
    git -C .worktrees/wt-experiment merge dev
        fatal: update_ref failed for ref 'ORIG_HEAD': cannot lock ref 'ORIG_HEAD':
        Unable to create '.../.git/worktrees/wt-experiment/ORIG_HEAD.lock':
        Operation not permitted
    git -C .worktrees/wt-experiment switch --detach main
        the same as `add`

**Why, as far as the session shows:** the sandbox has two lists for writing, the folders
that are allowed and, inside them, the folders that are denied all the same. Your path is
in the first. The only paths under `.git/worktrees/` that are let through the second are
the worktrees of this session's running subagents, one entry each, added and removed by
Claude Code as they start and end. So what the sandbox protects by itself wins over what
a setting allows, and trial 1 can't work, here or in the global settings. (The second
list is cut short where the session shows it, so I can't quote its entry for this
folder; the failure and the per-subagent exceptions are what I go by.)

**Not tried, since step 2 failed:** a subagent working there, the tests there, the full
checks there.

**Cleaned up:** I undid my one edit and removed the worktree (`git worktree remove`).
It had no branch, so there is none to delete, and nothing was committed.

**Your setting can go again:** it changes nothing. It does no harm either.

### What is left: trial 2, and what I think of it

One more entry in `sandbox.excludedCommands`, in `.claude/settings.local.json` (beside
what you have there, or in its place):

    {
      "sandbox": {
        "excludedCommands": ["git -C .worktrees/*"]
      }
    }

Then `git -C .worktrees/<issue> commit ...`, run from the project's root as a whole
command, would run with no sandbox, and so could write `.git/worktrees/`. I expect it to
work, since it is how `git worktree add` and `git push` get through today. Two things I
can't know before trying: whether a project's `excludedCommands` add to the global ones or
replace them (if they replace them, the entry belongs in the global list); and whether
the pattern matches with the path in the middle of the command.

What it would cost, beyond what the first section says:

- **Every git command in those worktrees runs unsandboxed,** with the hooks and filters of
  the repository, and whatever a `git -C .worktrees/x ...` can be made to start.
- **Only git gets through.** A subagent working in such a worktree still can't run, say, a
  script of its own that calls git there (the tests of this project do exactly that, in
  temporary folders, which is fine; a project whose build calls `git` in its own checkout
  would fail).
- **It is a setting that each person of a project must add,** like the exclusions for
  `git push`.

**My recommendation: stop here, and keep the worktrees that Claude Code makes.** They work
with no setting, and the one thing that (b) was to give you, a folder where you read an
issue's branch, is now served by the mocks, which you chose to keep and to share. If you
do want to see (b) work, add the entry above and I'll run the rest of the trial.

### Question

1. **Stop here (and I close this issue), or trial 2?**

---------------------------------------------
RESPONSE FROM DAVID

Let's do trial 2. I added this:

    {
      "sandbox": {
        "excludedCommands": ["git -C .worktrees/*"]
      }
    }

---------------------------------------------

## Claude, 2026-12-31 10:57: trial 2 not tested yet: the settings file doesn't parse

I tried, and the first command failed exactly as before:

    git -C .worktrees/wt-experiment add update.sh
        fatal: Unable to create '.../.git/worktrees/wt-experiment/index.lock':
        Operation not permitted

That says nothing about trial 2, though. `.claude/settings.local.json` isn't valid JSON as
it stands, so Claude Code loads none of it (the path of trial 1 is gone again from the
sandbox's list, which fits). It reads:

    {
      "sandbox": {
        "filesystem": {
          "allowWrite": ["~/p/darais-issues-workflow/.git/worktrees"],
        "excludedCommands": ["git -C .worktrees/*"]
      }
    }

The `filesystem` block is never closed, so `excludedCommands` sits inside it and the file
ends one brace short (Python's reader: "Expecting ',' delimiter: line 8"). I can't write
that file, and it is yours. Since trial 1's path changed nothing, the whole file can be:

    {
      "sandbox": {
        "excludedCommands": ["git -C .worktrees/*"]
      }
    }

I removed the throwaway worktree again (no branch, nothing committed).

With the file put right, tick "Ready for Agent" and I run the trial: the same commands,
then a subagent working there, and the tests there. If the first command still fails
then, I'd guess that a project's `excludedCommands` don't add to the global ones, and
would ask you to try the entry in the global list.

---------------------------------------------
RESPONSE FROM DAVID

Ok, I fixed it. Go ahead and try again.

---------------------------------------------

## Claude, 2026-12-31 11:27: trial 2 fails too; I recommend closing this

With `.claude/settings.local.json` valid (I read it: one entry, `"git -C .worktrees/*"`,
in `sandbox.excludedCommands`), the same three steps, from the project's root:

    git worktree add --detach .worktrees/wt-experiment cf9b4d4        (works)
    (one line added to update.sh there)                               (works)
    git -C .worktrees/wt-experiment add update.sh
        fatal: Unable to create '.../.git/worktrees/wt-experiment/index.lock':
        Operation not permitted

That is git's own error, from inside the sandbox: the command was not taken out of it.
(Had the entry matched, the command would have run outside, or been refused by the
permission check with a message of its own.) I undid the edit and removed the worktree
again; no branch was made.

**Why, as far as the documentation goes.** I had it looked up (code.claude.com, the
sandbox and settings pages), and it doesn't explain this:

- An entry has the syntax of a `Bash(...)` permission rule: an exact command, a prefix
  ending in ` *`, or a wildcard pattern. Whether a `*` inside a path (`.worktrees/*`)
  works is not said.
- Entries from every settings file "combine into one list", the local file's too, and a
  change applies to a running session. So the entry was read. (Trial 1's path did reach
  the sandbox's list from the same file.)
- "Some call shapes stay sandboxed even then", and the shapes are not listed. Your global
  `CLAUDE.md` already records one from experience: an option before the subcommand (`git
  -C … push`) stays sandboxed. That is this shape, and the likeliest reason: no entry may
  be able to take a `git -C` command out.
- Nothing documents that `.git/worktrees` stays read-only whatever `allowWrite` says,
  which is what trial 1 found.

**Where that leaves it.** Both ways that a setting could let an Agent commit in a worktree
of its own have failed: a writable path (trial 1), and an excluded command (trial 2). What
is left would be a guess at a third: a plain `git add` after a `cd` into the worktree,
with an entry like `"git add *"` and `"git commit *"`. That would take *every* `git add`
and `git commit` of every session out of the sandbox, in the main checkout too, which is
far more than this is worth.

**I recommend closing this, with no change to the skill.** What `SKILL.md` says today is
right, and is what works: the work on a branch is done by subagents in worktrees that
Claude Code makes, the one kind of worktree its sandbox lets git write in; and the full
checks run in a plain directory (`.worktrees/<issue>-checks`), which needs no worktree at
all. The `per-issue` setting stays for a setup with no such sandbox. The one cost of
today's way is the one this issue started from, and it stays: a subagent can't be handed
an existing worktree, so each starts from a fresh one and switches to the branch.

Your `.claude/settings.local.json` can lose its entry again: it does nothing.

**Close it?** Or say what else you'd like tried.

---------------------------------------------
RESPONSE FROM DAVID

Yes, go ahead and close.

---------------------------------------------

## Claude, 2026-12-31 12:10: closed, with no change to the skill

Closed as you said. What it found, for whoever asks this again:

- **An Agent in Claude Code's sandbox can't commit in a worktree it made itself,** and no
  setting tried here changes that: neither `.git/worktrees` in
  `sandbox.filesystem.allowWrite` (trial 1), nor `git -C .worktrees/*` in
  `sandbox.excludedCommands` (trial 2). Both left `git add` failing on the worktree's
  `index.lock`.
- **So the skill stays as it is:** the work on a branch is done by subagents in worktrees
  that Claude Code makes, and the full checks run in a plain directory.
- **Nothing was built:** this issue had no branch, and both throwaway worktrees were
  removed. `.claude/settings.local.json` still has trial 2's entry, which does nothing and
  can be deleted; it is yours, and I can't write that file.

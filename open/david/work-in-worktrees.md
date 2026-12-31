[ ] Ready for Owner
[x] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[ ] Agent Blocked
[ ] Paused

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

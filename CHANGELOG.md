# Changes to the Darais Issues Workflow

Each version, newest first: what changed in `SKILL.md` and `issues.py`
(`lock.py` before 2.0.0), so that a project on an older version can see
what to do differently after updating, and how to migrate its issues
directory when it must.

## 2.0.0 (2026-12-15)

Several people can work in one repository, each with their own issues
and their own agent, and pass an issue to each other for an answer. Until
now the workflow had one Reviewer and one Worker, and David's
collaborator had to push a plan that needed David's review into
`TODO.md`, where it was nobody's (in David's simulator project, issue
`collaboration`, which has the design and David's decisions). A major
version: every open issue's status block changes, and every open issue
moves to a folder.

What changed:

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
  Owner.
- **An issue can be passed to another person for an answer,** and stays
  its Owner's: "Owner Blocked", with a block for the person asked
  (`issues.py ask`), who writes in it and hands it back (`issues.py
  answer`).
- **`TODO.md` is each person's own,** ignored by git, and made by the
  script when it is missing. What needs doing is shared only as issues.
  An Agent quotes a `TODO.md` item in the issue it makes from it.
- **`lock.py` is `issues.py`.** Its commands keep their names, with the
  new status words (`release <issue> owner|agent|blocked|working`);
  `take` also refuses an issue that isn't its person's. New: `new`,
  `assign`, `ask`, `answer`, `who`, `migrate`. `list` shows who each
  issue is assigned to, in four groups (unassigned; mine; other people's
  that need me; other people's that don't), marks `needs you` and
  `waiting for <Name>`, and has `--mine` for an Agent's triage. It has
  tests, `test_issues.py`.
- **A round starts with a pull** of the branch the issues are in, and its
  triage is `issues.py list --mine`.
- **A section's heading says whose agent wrote it** when the project has
  more than one person: `## Claude (David), 2026-12-15 19:05: the plan`.
- **`Makefile`:** `make watch` follows the folders of `open/`.

Migrating, once per project, by one person's Agent. It shows its person
the plan first (the dry run of step 4), and they make sure that everyone
else has pushed their changes to issues, and has emptied or saved their
`TODO.md`, which stops being a tracked file.

1. Pull. No Agent may be working: release every lock first (`lock.py
   status`, in the old checkout, or look in `locks/`).
2. In `PROJECT.md`: put the table of the people in place of the two
   names (`PROJECT.template.md` has its form); write `issues.py` for
   `lock.py`; name the skill's checkout by a path that everyone has, such
   as `~/.claude/skills/darais-issues-workflow`.
3. Write `ME.md`, asking its person who they are in the table.
4. Run `python3 <checkout>/issues.py migrate --assign <person>
   --dry-run`, with `--assign <person>=<issue>,<issue>` for the issues
   that are someone else's, and `unassigned` as a person for those that
   are nobody's. It prints what it would do to `TODO.md` and to each open
   issue: the new status block, the `Priority:` line dropped, the
   "Blocked On" lines renamed, the `Assigned:` line, and the folder the
   file moves to. Show that to its person; then run it without
   `--dry-run`. It changes nothing below an issue's header: old sections
   keep their words, and old `REVIEWER RESPONSE` blocks are still read.
5. Stop tracking `TODO.md`, keeping the file: `git rm --cached
   <issues>/TODO.md`. In `.gitignore`, add `/<issues>/TODO.md` and
   `/<issues>/ME.md`.
6. Bring the rest in step: the project's copy of `Makefile`'s targets
   (the script's name, and the files `make watch` follows); the issues
   directory's `README.md` (its list of files); and any place in the
   project's `CLAUDE.md` or documents that says `lock.py`, "Reviewer" or
   "Worker" of this workflow.
7. Set `Workflow version: 2.0.0`, commit all of it as one commit, and
   push.
8. Everyone else then pulls, writes their own `ME.md`, and updates the
   skill. Someone who still has an issue of the old form in `open/`
   itself (a file that was never committed) runs `issues.py migrate
   --assign <person>` for it; until then every other command says so.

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

Assigned: David

# sharing-mocks: reviewing an issue's whole branch, and sharing mocks with other people

## Claude, 2026-12-30 17:46: the request, answers to its two questions, and four questions

### The request

David, in `TODO.md` (2026-12-30):

> Right now the skill workflow tells the AI agent to place things in
> `issues/mocks` for the owner to look at and review. This is `.gitignore`d to
> keep all of those mocks out of the repo.
>
> This has 2 issues...
>
> 1. It's not easy to share mocks with other collaborators, because they're
>    purely local and not pushed to the repo
>
> 2. They don't capture everything that I might want to do to review an issue
>    that would be best done by checkout out the branch.
>
> One fix to this would be to always have issue branches checked out as
> worktrees under `.worktrees`. Then I could easily navigate to those branches
> without having to change the main checked out branch, and you could point me
> to files in those branches.
>
> This would create a minor new issue, which is that we don't want mock files
> checked in when an issue is complete, so we'd need to clean up mock files
> as a last commit before merging the issue.
>
> The other issue is that all of these mock files could take up a lot of space
> in the repo.
>
> Is there any lightweight solution for sharing files through the repo to
> collaborators, but in a way where they don't just accumulate space in the
> repo?
>
> One way to do this would be to have a `mocks` branch, that is checked out in a
> local folder (like `issues` is), and we would place mocks there and other
> collaborators could see them... and then we could trim the history for the
> `mocks` branch destructively to "garbage collect" mocks that we don't need
> anymore. Would that work? Are there any better solutions?

Nothing is built or decided here: this is the analysis.

### What is in `mocks/` today: three kinds of file

| Kind                         | Example                          | Is it on the branch?     |
|------------------------------|----------------------------------|--------------------------|
| a copy of a file of the      | `SKILL.md`, `README.md`, as the  | yes: the copy only saves |
| issue's branch               | branch has them                  | a switch of branches     |
| something built from the     | the colored samples of           | no, but anyone can build |
| branch                       | `watch-section-headers`, a page  | it again from the branch |
| a mock made to ask a         | a picture of a screen that       | no, and nowhere else     |
| question                     | doesn't exist yet                |                          |

The two problems fall on different kinds. Problem 2 (a review needs the whole branch) is
about the first kind. Problem 1 (sharing) is only about the other two: a copy of a branch's
file needs no sharing, since the branch itself is pushed.

### Problem 2: the whole branch, in a folder

**The folder you ask for exists already, for every issue whose checks have run:**
`.worktrees/<issue>-checks` is the issue's branch, all of it, at the commit that the full
checks last ran on, with what they built. `checkout.sh` brings it to the branch's last commit
in place, rewriting only the files that changed. It is a plain directory, not a git
worktree. A hand-off could point there ("the branch, at `cbf4ff6`, is in
`.worktrees/<issue>-checks/`") in place of copying files into `mocks/`.

**A real git worktree would add little, and costs more here:**

- **What it adds:** git commands run inside the folder see the branch (`git log`, an
  editor's git marks). From the project's root you have those already: `git log
  issue/<issue>`, `git diff dev...issue/<issue>`.
- **The branch can't be checked out in it.** A branch is checked out in one worktree at a
  time, and the subagents that work on an issue check its branch out in theirs. So yours
  would be at the branch's commit with no branch ("detached"), and would not follow it.
- **An Agent can't move it.** Claude Code's sandbox keeps `.git/worktrees/` read-only for
  worktrees it didn't make itself. Your settings let an Agent run `git worktree add` and
  `remove`, so it could remove the folder and add it again at each hand-off. That loses
  whatever isn't committed in it (what you built there), and pulls the folder from under a
  shell that is in it.

### Your idea of mock files on the issue's branch, removed before the merge

It wouldn't save the space. An issue's branch merges into `dev` by a fast-forward, so every
commit of the branch becomes part of `dev`'s history, the ones that had the mock files
included. Removing the files in a last commit removes them from the checkout, and git keeps
them in the history for good. Of all the ways, this one costs the most space, in the branch
that everyone clones.

### Problem 1: would a `mocks` branch with a trimmed history work?

**Yes, mechanically, with three costs:**

- **Trimming is a forced push.** The workflow never forces a push, and your settings deny
  an Agent one. So either you trim by hand, or the rule gets its first exception.
- **Everyone's clone has to be reset after each trim.** A pull into a clone that has the
  old history would try to merge it with the new one. Each person (or their Agent) would
  run a reset in their `mocks/` folder, and anything of theirs not yet pushed there would
  need care.
- **Every clone of the project gets it until the next trim.** `git clone` fetches every
  branch, so the mocks are downloaded by everyone who clones, as the `issues` branch is.

Also true of any way through the repository: deleting from the remote doesn't free the
space at once. The host removes what nothing refers to when it next collects garbage, and
GitHub doesn't say when.

**A better one, I think: one ref per issue, deleted when the issue closes.**

- **An issue's mocks are published as `refs/mocks/<issue>`,** on the remote that the issues
  are on: a commit whose files are the folder `mocks/<issue>/`, each publication on top of
  the last.
- **It is deleted when the issue closes,** as the issue's branch is (`git push origin
  --delete`). That is the garbage collection: no forced push, no history to rewrite, and
  nothing for anyone to reset.
- **Nobody gets it unasked.** A ref outside `refs/heads/` isn't fetched by `git clone` or
  `git pull`. A person who wants an issue's mocks fetches that one ref, into their own
  `mocks/<issue>/`.
- **Space:** what is on the remote is the mocks of the open issues that someone chose to
  publish, with their history while the issue is open.
- **Not yet checked:** that GitHub accepts a push to `refs/mocks/...`. I believe it accepts
  refs outside its own reserved names, but I haven't pushed one: that is a push to your
  repository that nobody asked for. It would be the first thing to test.
- **What it can't do:** issues with no remote (a kind since 2.10.0) have nowhere to
  publish to, and their mocks stay local.

**Other ways, and why not:** Git LFS needs the host's support and something to install, and
its storage isn't collected either. A shared drive, or a release's attached files, is not
"through the repo". And the present rule (each person's Agent builds the mocks again from
the branch) shares nothing, and can't share a mock made to ask a question.

### What I would build

1. **The hand-off points into `.worktrees/<issue>-checks/`** for the branch's own files, and
   `mocks/<issue>/` keeps only what the branch doesn't have: what was built, and mocks made
   to ask a question. (An Agent runs `checkout.sh` at a hand-off whose branch changed, if
   the full checks didn't just run, so that the folder is at the hand-off's commit.)
2. **Two commands, to publish an issue's mocks and to fetch them,** by `refs/mocks/<issue>`;
   and `issues.py close` says to delete the ref, as it says of the branch.

### Questions

1. **For reviewing the branch: the checks checkout, a real worktree, or both?** I recommend
   the checks checkout alone, for the reasons above. If you want git inside the folder, the
   alternative is a detached worktree at `.worktrees/<issue>`, removed and added again at
   each hand-off.
2. **Do the copies of the branch's files leave `mocks/`,** once a hand-off points at the
   folder? I recommend yes: a copy and the folder would say the same thing twice, and the
   copy is the one that can be stale.
3. **For sharing: one ref per issue, deleted at the close?** Or the one `mocks` branch with
   trims, or nothing shared through the repository (as now)? I recommend the ref per issue,
   if a test push shows that GitHub takes it. May I make that test, a push of a small ref
   `refs/mocks/test` to `origin` here, deleted right after?
4. **When is an issue's mocks published:** at every hand-off, or only when asked (by you, or
   when the issue is passed to another person with `issues.py ask`)? I recommend only when
   asked: most mocks are for their Owner alone, and what isn't published costs nothing.

---------------------------------------------
RESPONSE FROM DAVID

> ### Questions
> 
> 1. **For reviewing the branch: the checks checkout, a real worktree, or both?** I recommend
>    the checks checkout alone, for the reasons above. If you want git inside the folder, the
>    alternative is a detached worktree at `.worktrees/<issue>`, removed and added again at
>    each hand-off.

Walk me through what the difference is between the current checks checkout and
what a worktree would do. Also, if we did a worktree, it wouldn't need to be
removed and added at each hand-off right? Couldn't that be the worktree where
you (the AI) do your work in the first place, and it could exist the whole time
while the issue is open, right?

> 2. **Do the copies of the branch's files leave `mocks/`,** once a hand-off points at the
>    folder? I recommend yes: a copy and the folder would say the same thing twice, and the
>    copy is the one that can be stale.

I'm not sure what you're asking. Can you say a little more, and/or show a tiny
concrete example?

> 3. **For sharing: one ref per issue, deleted at the close?** Or the one `mocks` branch with
>    trims, or nothing shared through the repository (as now)? I recommend the ref per issue,
>    if a test push shows that GitHub takes it. May I make that test, a push of a small ref
>    `refs/mocks/test` to `origin` here, deleted right after?

Yes, I like the "one ref per issue" idea. Go ahead and try things out to test if
it works.

> 4. **When is an issue's mocks published:** at every hand-off, or only when asked (by you, or
>    when the issue is passed to another person with `issues.py ask`)? I recommend only when
>    asked: most mocks are for their Owner alone, and what isn't published costs nothing.

Let's publish at every hand-off.

---------------------------------------------

## Claude, 2026-12-31 09:28: worktrees tried, an example for question 2, the ref tested

Nothing is built yet. I tried a worktree and the ref per issue for real, and both tests
are cleaned up. Three questions are left, at the end.

### Question 1: the checks checkout and a worktree, side by side

Both are a folder under `.worktrees/` that holds an issue's branch, beside the main
checkout, which stays on `dev`. They differ in what git knows about them.

- **What git says inside the folder.**
  - *Checks checkout* (`.worktrees/<issue>-checks`): it has no `.git` of its own, so git
    there finds the main checkout. `git log` shows `dev`, and `git status` says nothing of
    the folder's files. An editor's git marks are off or wrong. (This is how git finds a
    repository; no checks checkout exists today to show it on.)
  - *Worktree:* it has a `.git` file that names the main repository. `git log`, `git diff
    dev...`, `git blame` and an editor's marks all show the issue's branch.
- **How it follows the branch.**
  - *Checks checkout:* `checkout.sh` rewrites the files that changed, to any commit, as
    often as wanted. It writes nothing under `.git`, so an Agent runs it freely.
  - *Worktree with the branch checked out:* it follows only commits made *in it*. Git lets
    a branch be checked out in one worktree at a time, so nobody could commit to the
    branch anywhere else.
  - *Worktree at a commit, with no branch ("detached"):* it stays where it is until someone
    moves it (`git switch --detach issue/<issue>` inside it).
- **An edit made in the folder.**
  - *Checks checkout:* discarded by the next `checkout.sh`.
  - *Worktree:* a change of the branch's files, which git shows, and which can be
    committed. So you could change the work there yourself.

**Your second question: could it be the worktree where I work, for as long as the issue
is open?** Yes, in principle, and then it would never be removed and added again: I was
wrong to present that as the only way. The skill already has it, for a project with no
sandbox ("Branches and worktrees", last item). What stops it here is the sandbox, and I
tried it today, with a worktree `.worktrees/wt-experiment`:

- **An Agent can make one and remove one.** `git worktree add --detach
  .worktrees/wt-experiment dev` worked, and so did `git worktree remove`. Your settings
  take `git worktree` out of the sandbox, but only with a relative path: the same command
  with an absolute path failed (`could not create directory of
  '.git/worktrees/wt-experiment': Operation not permitted`). Claude Code's documentation
  says so, as a subagent read it for me: a `git worktree add` with an absolute path stays
  sandboxed whatever is excluded.
- **An Agent can edit files in it, and can't use git on it.** After an edit there, `git
  add`, `git commit` and `git switch --detach main` each failed the same way:

      fatal: Unable to create '.../.git/worktrees/wt-experiment/index.lock':
      Operation not permitted

  A worktree's index and `HEAD` are in `.git/worktrees/<name>/`, which the sandbox keeps
  read-only except for the worktree that Claude Code made for the running subagent
  (`.claude/worktrees/agent-<id>`), and that one lives as long as the subagent.

So there are three ways, and what each costs:

- **(a) A worktree to read in, at a commit.** I make `.worktrees/<issue>` at the first
  hand-off that has a branch, with no branch checked out. At each later hand-off I bring
  it to the branch's new commit by removing it and adding it again, since I can't run
  `git switch` in it. The work stays where it is done now, in the subagents' own
  worktrees. Costs: what you built or left untracked in the folder goes at each hand-off;
  git refuses the removal when you have changed a tracked file there, and then I leave the
  folder and say which commit it is at; and git there says "HEAD detached at `81fde77`"
  in place of the branch's name.
- **(b) One worktree per issue that I also work in,** as you describe. It needs your
  settings to take `git add`, `git commit`, `git merge` and `git switch` out of the
  sandbox for `.worktrees/`. Git runs a repository's hooks on a commit, so those would
  run with no sandbox too. You and a subagent would also be in one folder at once: your
  uncommitted edits and its work would mix.
- **(c) The checks checkout, as it is,** named in each hand-off. Nothing new, and git
  inside it says nothing useful.

I recommend (a). It gives what you asked for, a folder to go to where git shows the
branch, with what your settings allow today. I recommended (c) before I had tried `git
worktree add`. I don't recommend (b): for reading it gives you only the branch's name
over (a), and it takes git's writes out of the sandbox.

Not tried: (b) itself, which needs a settings change. Claude Code also has a hook that
replaces how it makes a subagent's worktree (`WorktreeCreate`), which might put that
worktree at a fixed place. I know only that it exists, from the documentation.

### Question 2, said again with an example

At a hand-off today I copy files into `issues/mocks/<issue>/`. Some are copies of files
that are on the branch, and some are things that are on no branch. The last hand-off of
`always-headers` had both:

    issues/mocks/always-headers/SKILL.md       a copy of the branch's SKILL.md
    issues/mocks/always-headers/CHANGELOG.md   a copy of the branch's CHANGELOG.md
    issues/mocks/always-headers/branch.diff    made for you: on no branch

With a folder that has the whole branch (question 1), the first two exist twice:
`.worktrees/always-headers/SKILL.md` is the same file, at the same commit. The question
is whether I should stop making those copies. The hand-off would then read:

    To look at it. The branch, at 81fde77, is in .worktrees/always-headers/:
    - SKILL.md: "An issue" has the new block.
    - CHANGELOG.md: the entry is at the top.
    And in issues/mocks/always-headers/:
    - branch.diff: all of the branch's changes.

I recommend yes. Your answer to question 4 adds a reason: what is in `mocks/<issue>/`
is what gets published, and a copy of a branch's file would be pushed a second time,
beside the branch that already has it. So `mocks/` would hold only what no branch has:
something built (a sample of what a program prints, a page), a diff, a picture made to
ask a question.

### Question 3: the ref per issue works

Tried on `origin` (GitHub), from the issues clone, with a folder of two small files in
the scratchpad standing in for `mocks/<issue>/`. Everything is deleted again.

| What I tried                                         | Result                           |
|------------------------------------------------------|----------------------------------|
| a commit of the folder, made without touching the    | worked: its own index file, as   |
| clone's files or its branch                          | `checkout.sh` does               |
| `git push origin refs/mocks/test`                    | accepted: `[new reference]`      |
| `git ls-remote origin`                               | lists `refs/mocks/test`          |
| a plain `git fetch origin`                           | doesn't bring it                 |
| `git fetch origin refs/mocks/test:refs/mocks/test`,  | brings it, and the files are     |
| in a clone without it, then the files written out    | identical (`diff -r`)            |
| a second commit on top (one file changed, one gone,  | pushed as a fast-forward:        |
| one new), pushed                                     | `1117f6c..2a7b4ad`               |
| a commit with no parent, pushed to the same ref      | refused: `non-fast-forward`      |
| `git push origin --delete refs/mocks/test`           | deleted; `ls-remote` lists only  |
|                                                      | `dev`, `issues` and `main`       |

What that settles:

- **GitHub takes the ref,** and nobody gets it who doesn't ask for it by name.
- **It can't be overwritten by accident:** without force, a publication has to be on top
  of the last one. So an issue's ref keeps every publication while the issue is open, and
  all of it goes when the ref is deleted at the close.
- **Not testable from here:** when GitHub frees the space of a deleted ref. It collects
  what nothing refers to at a time of its own choosing.

One side effect of my test, undone: the plain `git fetch origin` in the issues clone
added `origin/dev` and `origin/main` to it, since the clone's settings fetch every
branch. I removed the two refs. Their objects stay in `issues/.git` until git next
collects garbage.

### Question 4, and the plan for sharing

You said: published at every hand-off. With the test's results, what I would build
(the commands' names are placeholders):

1. **`issues.py mocks-commit <issue>`** makes a commit of `mocks/<issue>/` as the local
   ref `refs/mocks/<issue>` of the issues clone, on top of the last one. It makes none
   when the folder hasn't changed, and it never pushes: `issues.py` doesn't, since a
   sandbox lets only a plain `git push` through.
2. **At every hand-off the Agent publishes:** `mocks-commit`, then, in the issues
   directory, `git push origin refs/mocks/<issue>`, beside the push of the `issues`
   branch. `make issues-push` pushes the mocks' refs too, for a person.
3. **`issues.py mocks-checkout <issue>`** writes a fetched ref's files into
   `mocks/<issue>/`. Another person runs `make issue-mocks ISSUE=<issue>`, which fetches
   the one ref and then runs it; their Agent runs the two as plain commands.
4. **`issues.py close`** removes the local ref with the folder, and prints `git push
   origin --delete refs/mocks/<issue>` among what is left to do.
5. **A project whose issues have no remote** has nowhere to publish to: the commands say
   so, and the mocks stay local, as now.
6. **`SKILL.md`, "Copies for review",** says all this, and no longer says that the
   copies are each checkout's own.

It would be a minor version: nothing to migrate. It adds one more push and fetch to
what `workflow-protocol` plans to take over, and can be built before it.

### Questions

1. **The folder to read a branch in: (a), (b) or (c)?** I recommend (a), a worktree at
   the hand-off's commit, removed and added again at each hand-off.
2. **Do the copies of a branch's files leave `mocks/`,** as in the example? I recommend
   yes, if question 1 is (a) or (c).
3. **Fetching mocks: by name when wanted** (step 3 of the plan), **or all of them at
   every pull** of the issues? I recommend by name. At every pull, everyone would
   download every open issue's mocks, megabytes of them in some projects, to look at
   few. Is the rest of the plan right?

---------------------------------------------
RESPONSE FROM DAVID

> ### Questions
> 
> 1. **The folder to read a branch in: (a), (b) or (c)?** I recommend (a), a worktree at
>    the hand-off's commit, removed and added again at each hand-off.

I want to explore (b), but not commit to it yet. What sandbox and/or permission
settings should I change so you can explore if (b) would be workable or not?

> 2. **Do the copies of a branch's files leave `mocks/`,** as in the example? I recommend
>    yes, if question 1 is (a) or (c).

No, lets leave the copies in `mocks/`. It's nice to have a folder that has them
all in one easy to find place, and they will get deleted and garbage collected
eventually.

> 3. **Fetching mocks: by name when wanted** (step 3 of the plan), **or all of them at
>    every pull** of the issues? I recommend by name. At every pull, everyone would
>    download every open issue's mocks, megabytes of them in some projects, to look at
>    few. Is the rest of the plan right?

I want everyone to pull all mocks on every pull.

---------------------------------------------

## Claude, 2026-12-31 10:11: your answers; what is being built

**Question 1, a worktree to work and read in,** is its own issue now,
`work-in-worktrees`, which has the two settings to try and what I would test with each.
It is apart because it changes how branches are worked on, not how mocks are shared, and
this issue doesn't wait for it.

**What is being built here,** from your answers (the copies stay in `mocks/`; everyone
gets all mocks at every pull; one ref an issue; published at every hand-off), on a branch
`issue/sharing-mocks`:

- **Two refs an issue, in the issues' repository:** `refs/mocks/<issue>`, this checkout's
  record of the folder as last published or last updated; and `refs/fetched-mocks/<issue>`,
  what the remote has, as last fetched. A publication is a commit whose tree is the folder,
  on top of the last, so that every push is a fast-forward.
- **Everyone fetches all of them at every pull:** after the pull of the issues, in the
  issues directory, one plain command,

      git fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'

  `--prune` drops the fetched ref of an issue whose mocks were deleted on the remote. The
  fetched refs are in a namespace of their own, so that no pruning of branches touches
  them.
- **One command, `issues.py mocks`,** brings the folders and the refs into step, both
  ways, and touches no remote:
  - *incoming:* a folder with no change of its own becomes what was fetched, when that is
    newer. A folder with changes of its own is left, with a line that says newer mocks are
    published. If two checkouts published apart, nothing is changed, and it says so.
  - *outgoing:* for an open issue of this checkout's person, a folder that differs from
    what was last published is committed to the issue's ref. Another person's issue is
    never committed: only its Owner's side publishes.
  - *a closed issue:* its folder and its ref go.
  - then it prints the plain commands that are left: the push of the refs that are ahead,
    and the deletion on the remote of a closed issue's.
- **`issues.py close`** deletes the issue's ref, and prints the deletion on the remote.
- **`make issues-pull` and `make issues-push`** do the same for a person.
- **`SKILL.md`:** a round's first step and its second look gain the fetch and `issues.py
  mocks`; a hand-off gains `issues.py mocks` and the push of the issue's ref; "Copies for
  review" no longer says that the copies are each checkout's own.
- **Issues with no remote** have nowhere to publish to: the command says so.

**Two things I settled that you didn't answer, to overrule if wrong:**

- **Only the Owner's side publishes an issue's mocks.** A file that another person drops
  in your issue's folder stays on their machine. This follows "who writes in an issue".
- **A folder with changes of its own is never overwritten** by what was fetched. The cost
  is a line to read, and a folder to move away by hand, when both sides changed.

**The branch is stacked on `issue/config-yaml`,** since both change the same files
(`issues.py`, `SKILL.md`, the tests' fixtures). It merges after `config-yaml` has merged.

A subagent is building it now. The hand-off follows, with the checks and the copies.

## Claude, 2026-12-31 10:27: built, on `issue/sharing-mocks`; one question

Built as the section above says. The branch is pushed, the full checks pass, and nothing
is merged: it is stacked on `issue/config-yaml`, and can merge only after that has.

### What the branch changes

On top of `issue/config-yaml` (`git log --oneline issue/config-yaml..issue/sharing-mocks`):

    6db2023 `close`: a clearer comment on the deletion of the mocks
    0a66a04 The changelog: mocks are shared
    25629a7 SKILL.md, the README and the guide's template: mocks are shared
    9d71311 The Makefile's pull and push of the issues take the mocks along
    68d4ae5 `issues.py mocks`: an issue's mocks as a ref of their own

The files (`git diff --stat issue/config-yaml...issue/sharing-mocks`):

    CHANGELOG.md              |  62 ++++++++
    COLLABORATION.template.md |  14 +-
    Makefile                  |  14 +-
    README.md                 |  19 ++-
    SKILL.md                  | 215 +++++++++++++++++--------
    issues.py                 | 257 ++++++++++++++++++++++++++++--
    test_issues.py            | 393 +++++++++++++++++++++++++++++++++++++++++++++-
    7 files changed, 876 insertions(+), 98 deletions(-)

**The full checks:** `full-checks.sh sharing-mocks`, on `6db2023`: PASS tests (286 tests,
`OK (skipped=1)`, the one that needs a terminal).

### A run of it, by me

Beyond the tests, I ran the branch's script on two sample checkouts (David's and Will's)
with a local repository as their remote: `issues/mocks/sharing-mocks/sample-run.txt` has
every command and what it printed. In short:

    david$ issues.py mocks
        cards: committed as b0e6856
        Left to do, in the issues directory (issues):
            git push origin refs/mocks/cards

    will/issues$ git fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'
         * [new ref]         refs/mocks/cards -> refs/fetched-mocks/cards
    will$ issues.py mocks
        cards: updated to b0e6856

A file changed, one removed and one added by David arrive at Will's so. A folder that
Will changed is neither published nor overwritten. After `close`, and the deletion that it
prints, Will's next pull removes his copy, and the remote has no ref left. The issues
branch's own index and files were untouched throughout.

### To look at it

In `issues/mocks/sharing-mocks/`, all from `6db2023`:

- `sample-run.txt`: the run above, whole. Not on the branch.
- `SKILL.md`: the branch's. "Copies for review" is the section rewritten; "A round", steps
  1, 6 and 8, and "The script, and locks" have the new commands.
- `CHANGELOG.md`: the branch's, with "### Mocks are shared" under `## Unreleased`.
- `Makefile`, `README.md`, `COLLABORATION.template.md`: the branch's.
- `branch.diff`: `git diff issue/config-yaml...issue/sharing-mocks`, this issue's changes
  alone.

The branch is `issue/sharing-mocks`, on `origin`.

### What was settled while building, for you to overrule

1. **Every file in the folder is published, one that git ignores elsewhere included.**
   A mock is often something built, which a global ignore file would silently leave out.
   This is what makes the question below.
2. **A step 1 of a round publishes too,** not only a hand-off: `issues.py mocks` commits
   every changed folder of its person's issues whenever it runs. So mocks that exist today
   are published by the first round after the release.
3. **After two checkouts published apart, one command settles it:** the line that says so
   gives a `git update-ref`, to run once the folder is right, and the next publication
   goes on top of the other's. Nothing is forced.
4. **A folder of someone else's issue that you changed or removed doesn't come back by
   itself** while nothing newer is published: the line gives the command that brings the
   published files back.
5. **The push is named again until the next fetch:** the script sees the remote only as
   last fetched, so after `git push origin refs/mocks/<issue>` a second `issues.py mocks`
   still lists that push. Running it twice does no harm, and the next round's fetch ends
   it. (The run above shows it.)
6. **`make issues-push` stops before pushing** when `issues.py mocks --refs` fails, as
   with a `config.yaml` that is wrong.

### Not tested

- **GitHub, through the script.** The refs themselves were tested there yesterday, by
  hand. The script was run against local repositories only: this project's issues
  directory has no `config.yaml` yet, so the branch's script can't run in it.
- **Big folders.** Nothing was measured. Every run hashes every mocks folder.

### Question

1. **`.DS_Store`: left out by name?** Finder writes one in a folder that it shows. As
   built, it is a file like any other: in your issue's folder it is published, and in
   someone else's it is "a change of its own", which keeps that folder from being updated
   until the file is removed (the run above shows that line). I recommend leaving out
   `.DS_Store`, and nothing else, by name: it is never a mock, and you look at these
   folders in Finder. The alternative is a list of names in `config.yaml`, which is more
   than this needs.

"Merge" is yours to say whenever you like, and takes effect once `config-yaml` is merged:
`dev` is then merged into this branch, the checks run again, and it goes in. I'd put both
in one release.

---------------------------------------------
RESPONSE FROM DAVID

Yes, I want `.DS_Store` left out of everything. 

Go ahead and merge, release, and close.

---------------------------------------------

## Claude, 2026-12-31 10:54: `.DS_Store` left out; merged, released as 3.1.0, closed

**`.DS_Store`, "left out of everything",** which I took as two places:

- **The mocks:** a `.DS_Store`, at any depth of `mocks/<issue>/`, is never published and
  is no change to the folder. A folder with nothing else in it counts as empty. When a
  folder is updated, one that is there stays where it is; it goes with the folder when the
  issue closes.
- **The issues' own commits:** `issues.py commit` commits every new file, so one in
  `open/david/` would have been pushed to everyone. The issues directory's `.gitignore`
  now has the line `.DS_Store`: `issues-setup.sh --new` writes it, and the changelog tells
  a project that exists to add it.

Not covered: the code's own `.gitignore`, on `dev`, which is no part of the workflow. Say
so if "everything" meant that too.

**Merged.** The branch took `dev` in (3.0.0), and its changelog part moved out of the
3.0.0 section into one of its own. `dev` moved by a fast-forward to `ab82b90`, the commit
that the full checks passed on (291 tests, `OK (skipped=1)`), and was pushed.

One thing in the history is not as it should be: the merge commit `6ae431b` says that it
moved the changelog part, and the move is in the next commit, `d6b620c` (the subagent
committed the merge before staging that file, and nothing is amended here). The tests
pass at both, and from `d6b620c` on the changelog is right.

**Released, as you asked:** `cf9b4d4`, "3.1.0: an issue's mocks are shared, each in a ref
of its own", a minor version, with nothing to migrate. The tests at that commit: 291, `OK
(skipped=1)`. `dev` is pushed, and `main` moved to it by a fast-forward.

**Still not tested:** the script against GitHub (it ran against local repositories only),
and big folders. The first real use will be this project's, once it has applied 3.1.0.

**Closed.** The branch is deleted here and on `origin`. `work-in-worktrees`, which came
from this issue, stays open with its own question.

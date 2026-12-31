[ ] Ready for Owner
[x] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[ ] Agent Blocked
[ ] Paused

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

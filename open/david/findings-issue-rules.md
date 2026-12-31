[ ] Ready for Owner
[ ] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[x] Agent Blocked
[ ] Paused

Assigned: David
Agent Blocked On: protocol-model
Parent: workflow-protocol

# findings-issue-rules: who may do what to an issue, by five findings

## Claude, 2026-12-31 15:06: what this is; two questions

Five of the 19 findings of `protocol-model`: those about who may do what to an issue,
by hand and through `issues.py`. Each finding is in full in the last section of
`PROTOCOL.md`, on the branch `issue/protocol-model`. David accepted the recommended
answer of every finding, in `protocol-model` (2026-12-31):

> Yes to all.

Each answer is a change to the workflow's rules, and this issue makes it: in `SKILL.md`,
in `issues.py` where the script has a part, and in `PROTOCOL.md` and the model, where a
finding is struck once its rule is in. Two of the answers left a point open, and those
are the questions below.

**The five, each with the answer that is decided:**

- **3. What an Agent may do in another person's issue** when "its person tells it
  otherwise" isn't said. *It may read the issue and its branch, draft an answer in its
  reply, and run `answer` once its person has written in the block. Nothing else.*
- **4. Who may tick which box by hand** is said for three moves only. *The Owner alone,
  to four of the boxes, and never while an Agent holds the lock; a table in "An issue".*
- **5. "Agent Blocked" and waiting for a person at once:** one sentence excludes it, and
  `unblock` handles it; `answer` then makes a blocked issue ready. *Both at once is
  allowed; `answer` leaves the box alone while a blocker is open.*
- **8. Only a release to the Owner is committed and pushed:** a release as "Ready for
  Agent" or "Agent Blocked", and an `unblock`, are left for the next `issues.py commit`,
  as if they were the person's. And nothing says what `release <issue> working` is for.
  *Every one of them is committed and pushed.* What becomes of `working` is question 1.
- **13. Closing:** "only when the Owner asks", but a split closes without it; there is
  no way to close without merging; reopening is in `issues.py log` and nowhere else. *A
  split's close needs the Owner's word; "close, don't merge" exists.* Whether reopening
  exists is question 2.

**"Close, don't merge", as I'd write it:** the Owner says so in the issue. The issue
closes as any other, and its final notes name the branch and say that it isn't merged.
The branch stays, here and on the remote: deleting work that nothing else has is the
Owner's own command, not an Agent's.

**The plan:** one branch, `issue/findings-issue-rules`, made from `dev` once
`protocol-model` is merged there (the findings and the model are on its branch, and a
change here must strike its finding there). It changes "An issue", "Assignment",
"Passing an issue between people", "A round" (step 6) and "Closing an issue"; `answer`
in `issues.py`, with its tests; then `PROTOCOL.md` and the model; and a changelog
entry. A minor version.

**Not here:** findings 2, 6, 7, 9, 12 and 14 are checks for a script to make, and belong
to `protocol-cli`. The other findings are in `findings-merging` and `findings-variants`.

### Questions

1. **`issues.py release <issue> working`: remove it?** It ticks "Agent Working" and
   removes the lock, which leaves an issue that `SKILL.md` calls stale work: the box says
   that an Agent has it, and no Agent does. I can find no use for it, and no place in
   `SKILL.md` that tells an Agent to run it. I recommend removing it: `release` then
   takes `owner`, `agent` or `blocked`. (`new --status working` stays: that one takes
   the lock.)
2. **Reopening a closed issue: does it exist?** Today `issues.py log` prints "opened"
   again for a file that someone moved back from `closed/` by hand, and nothing else
   knows of it. I recommend that it doesn't exist: a closed issue stays closed, and
   further work on it is a new issue whose `Parent:` names it. That keeps an issue's name
   to one branch and one life, and the log's line stays, as a record of what someone did
   by hand. The other way is a command, `issues.py reopen <issue>`, which puts the boxes
   back and moves the file to its Owner's folder.

---------------------------------------------
RESPONSE FROM DAVID

> ### Questions
> 
> 1. **`issues.py release <issue> working`: remove it?** It ticks "Agent Working" and
>    removes the lock, which leaves an issue that `SKILL.md` calls stale work: the box says
>    that an Agent has it, and no Agent does. I can find no use for it, and no place in
>    `SKILL.md` that tells an Agent to run it. I recommend removing it: `release` then
>    takes `owner`, `agent` or `blocked`. (`new --status working` stays: that one takes
>    the lock.)

Yes, go ahead and remove it.

> 2. **Reopening a closed issue: does it exist?** Today `issues.py log` prints "opened"
>    again for a file that someone moved back from `closed/` by hand, and nothing else
>    knows of it. I recommend that it doesn't exist: a closed issue stays closed, and
>    further work on it is a new issue whose `Parent:` names it. That keeps an issue's name
>    to one branch and one life, and the log's line stays, as a record of what someone did
>    by hand. The other way is a command, `issues.py reopen <issue>`, which puts the boxes
>    back and moves the file to its Owner's folder.

Yes, agreed... we don't ever re-open issues, and instead always create new ones
that reference closed ones if needed.

---------------------------------------------

## Claude, 2026-12-31 15:53: both decided; it waits for `protocol-model`'s merge

Your two answers, as I've taken them:

- **`issues.py release <issue> working` is removed.** `release` takes `owner`, `agent`
  or `blocked`; `new --status working` stays.
- **A closed issue is never reopened.** Further work is a new issue whose `Parent:`
  names the closed one. `SKILL.md` says so in "Closing an issue", and `issues.py log`
  keeps its line for a file that someone moved back by hand.

So nothing here is left to decide. The work starts when `protocol-model` is merged
(its merge request is with you): the branch is made from `dev` then, as the plan above
says, since each change strikes its finding from the model. Until then this is "Agent
Blocked" on it.

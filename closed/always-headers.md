Assigned: David

# always-headers: an issue's header lines are always there, with or without a value

## Claude, 2026-12-30 17:33: the request, what is there now, a plan and two questions

### The request

David, in `TODO.md` (2026-12-30):

> I want to change the "headers" for issues to always be there, instead of
> optional, although their fields may be optional.
>
> E.g., an issue should always have "Blocked On:", although it's optional to put
> something there after it.

### What is there now

An open issue has up to four header lines, after its status boxes:

    Assigned: David
    Owner Blocked On: a name from Will
    Agent Blocked On: parser, printer
    Parent: review-api

Only `Assigned:` is in every issue (empty when the issue is unassigned). The other three are
there only when they have something to say: `issues.py ask` adds `Owner Blocked On:` and
`answer` removes it, an Agent adds `Agent Blocked On:` by hand and `unblock` removes it, and
`new --parent` adds `Parent:`. In `issues.py` that is one function, `compose`, which writes
the lines that have a value, in that order.

### The plan, unless the answers change it

- **Every open issue has all four lines, in that order,** each with its value or with
  nothing after the colon. `issues.py new` writes all four. `ask`, `answer` and `unblock`
  fill in a line or empty it, and never add or remove one.
- **`list` shows a line's value only when it has one,** as now, and whatever reads a line
  (`close`'s "what still blocks each", `unblock`) takes an empty one for none.
- **`release <issue> blocked` refuses an issue whose `Agent Blocked On:` is empty:** with the
  line always there, the mistake to catch is no longer a missing line, it is an empty one.
- **`TODO.md` keeps its six boxes and nothing else.**
- **A closed issue is as now:** `close` drops both `... Blocked On:` lines, keeps
  `Assigned:`, and keeps `Parent:` only when it has a value. The point of the empty lines is
  that a person editing an issue sees what can be filled in, and nobody edits a closed one.
- **Where it changes:** `issues.py` (`compose`, `set_status`, `list`, `close`, `release`,
  its usage text) and `test_issues.py`; `SKILL.md`, "An issue" (the status block) and "The
  script, and locks"; and an entry under "Unreleased" in `CHANGELOG.md`. Part one of the
  collaboration guide doesn't describe the header lines, so it doesn't change.

### Questions

1. **Which lines, and is "Blocked On:" one line or two?** Your example has one line,
   "Blocked On:", and an issue has two today. Two readings:
   - **(a) The four lines as they are, all always there** (the plan above).
   - **(b) One `Blocked On:` line,** in place of `Owner Blocked On:` and `Agent Blocked On:`,
     with the ticked box saying who is blocked.

   I recommend (a). The two lines hold different things: `Agent Blocked On:` is a list of
   issues' names, which the scripts read (`unblock`, and `close`, which says what each
   closing unblocks), and `Owner Blocked On:` is free text for a person ("a name from
   Will", "the delivery"). With one line, the scripts would have to tell from the box which
   of the two they are reading. An issue can also need both at once: `unblock` already
   handles an "Agent Blocked" issue that waits for a person too.
2. **The open issues that exist, here and in your other projects: rewritten at once, or as
   they are next touched?**
   - **(a) As they are touched:** the scripts read an issue with or without the lines, and
     write all four whenever they change an issue's status or header. An issue gets its
     lines the next time an Agent takes it, or a person runs `answer`, `ask` or `assign` on
     it. Nothing to migrate, so this is a minor version.
   - **(b) At once:** as (a), and the Agent that applies the version to a project also
     rewrites every open issue in one commit, with a new command (`issues.py headers`, say).

   I recommend (a): the scripts have to read both forms for a while either way (an issue
   that someone made by hand, or pulled from a checkout not yet updated), and (b) adds a
   command that is used once. The cost of (a) is that an issue nobody touches keeps its old
   header until someone does.

---------------------------------------------
RESPONSE FROM DAVID

> ### Questions
> 
> 1. **Which lines, and is "Blocked On:" one line or two?** Your example has one line,
>    "Blocked On:", and an issue has two today. Two readings:
>    - **(a) The four lines as they are, all always there** (the plan above).
>    - **(b) One `Blocked On:` line,** in place of `Owner Blocked On:` and `Agent Blocked On:`,
>      with the ticked box saying who is blocked.
> 
>    I recommend (a). The two lines hold different things: `Agent Blocked On:` is a list of
>    issues' names, which the scripts read (`unblock`, and `close`, which says what each
>    closing unblocks), and `Owner Blocked On:` is free text for a person ("a name from
>    Will", "the delivery"). With one line, the scripts would have to tell from the box which
>    of the two they are reading. An issue can also need both at once: `unblock` already
>    handles an "Agent Blocked" issue that waits for a person too.

Yes, let's do (a). And I want the order to be this:

    Assigned: David
    Parent: review-api
    Owner Blocked On: a name from Will
    Agent Blocked On: parser, printer

> 2. **The open issues that exist, here and in your other projects: rewritten at once, or as
>    they are next touched?**
>    - **(a) As they are touched:** the scripts read an issue with or without the lines, and
>      write all four whenever they change an issue's status or header. An issue gets its
>      lines the next time an Agent takes it, or a person runs `answer`, `ask` or `assign` on
>      it. Nothing to migrate, so this is a minor version.
>    - **(b) At once:** as (a), and the Agent that applies the version to a project also
>      rewrites every open issue in one commit, with a new command (`issues.py headers`, say).
> 
>    I recommend (a): the scripts have to read both forms for a while either way (an issue
>    that someone made by hand, or pulled from a checkout not yet updated), and (b) adds a
>    command that is used once. The cost of (a) is that an issue nobody touches keeps its old
>    header until someone does.

Yes, (a) is fine.

---------------------------------------------

## Claude, 2026-12-30 17:56: built to your answers, with a merge request

Built on the branch `issue/always-headers`, by a subagent, to your two answers: the four
lines as they are, in your order, and existing issues get them as they are next touched.
I read the whole diff, ran the full checks, and tried the script on a sample directory.

### What an issue looks like now

What `issues.py new sample` makes (run by me, with the branch's script at `81fde77`):

    [x] Ready for Owner
    [ ] Ready for Agent
    [ ] Agent Working
    [ ] Owner Blocked
    [ ] Agent Blocked
    [ ] Paused

    Assigned: David
    Parent:
    Owner Blocked On:
    Agent Blocked On:

    # sample: 

An issue written before this, with `Assigned: David`, `Agent Blocked On: x` and `Parent: y`
in the old order, has this header after `take` and `release ... owner`:

    Assigned: David
    Parent: y
    Owner Blocked On:
    Agent Blocked On: x

And `issues.py list` of the two, which shows no empty line:

    == My Issues ==
    TODO    -      Ready for Owner
    old     David  Ready for Owner  Agent Blocked On: x  Parent: y
    sample  David  Ready for Owner

### What changed

- **The four lines, always, in your order,** each with its value or with nothing after the
  colon. `TODO.md` is as it was: its six boxes and no header line.
- **Whatever writes an issue's status or header writes all four:** `new`, `assign`, `ask`,
  `answer`, `unblock`, `take` and `release` (and `migrate`). `ask` and `new --parent` fill a
  line in, `answer` and `unblock` empty one, and none adds or removes a line.
- **An existing issue is read as before,** with any of the lines in any order, and gets the
  four when a command next writes it. There is no command that rewrites them all, and
  nothing to migrate.
- **`list` shows only the lines that have a value.**
- **`close` is as it was** for what it leaves: `Assigned:`, and `Parent:` only when it has a
  value. So a closed issue looks as closed issues do today.

### Four things I decided, which you may want otherwise

1. **`list` keeps its own order: the two "Blocked On" lines, then `Parent:`.** Your order is
   the file's. In the list a line is cut to the window's width, and what blocks an issue
   says more there than its parent, so I left the list as it was. Say so if the list should
   follow the file.
2. **`release <issue> blocked` refuses an issue whose `Agent Blocked On:` is empty.** The
   line is now there to be left empty by mistake, and then nothing says what the issue waits
   for: `close` would never name it, and nobody would run `unblock`. It changes nothing,
   keeps the lock, and says to fill the line in first. `TODO.md`, which has no such line, is
   exempt.
3. **`take` and `release` now also tidy the blank lines around the header** (several
   between the header and the title become one), since they write the header. `assign`,
   `ask`, `answer` and `unblock` did so already.
4. **`README.md` and `COLLABORATION.template.md` are unchanged:** no sentence of theirs
   became false. So a project has nothing to copy again for this.

### Two edges, left as they are

- **A header written by hand with a line the script doesn't know** (`Note: x` above
  `Parent: p`): the unknown line ends the header, as it does today. New with this change:
  the next write then puts an empty `Parent:` above it, and `Parent: p` stays below as
  text. It could be an issue of its own if it matters to you.
- **Two people on different versions in one project:** 2.11.0's `list` shows an empty line
  of a new-form issue (`Parent:` with nothing after it), and its `close` keeps an empty
  `Parent:`. Both are cosmetic and end when the other person updates. The changelog doesn't
  mention it.

### Not tested

- The one skipped test (`Log.test_to_a_terminal_cut_to_its_width_and_paged`) can't run in
  the sandbox ("out of pty devices"). It is about `issues.py log`, which this doesn't touch.
- This project's own open issues: none was run through the branch's script. They get their
  lines when the released skill has this, and a command next writes them.

### To look at it

In `issues/mocks/always-headers/`, each a copy from the branch at `81fde77`:

- `SKILL.md`: the branch's `SKILL.md`. "An issue" has the new block; "The script, and locks"
  has `release`, `unblock`, `new`, `close` and `list`.
- `CHANGELOG.md`: the branch's `CHANGELOG.md`. The entry is under "Unreleased", at the top.
- `branch.diff`: `git diff dev...issue/always-headers`, whole.

### Merge request

- **What the branch changes:** as above. It sets no version number: the entry is under
  "Unreleased", and a release would make it 2.12.0 (a minor version: nothing to migrate).
- **Its commits** (`git log --oneline dev..issue/always-headers`):

      81fde77 SKILL.md and the changelog: the four header lines, always there
      412ba3a `release <issue> blocked` refuses an empty `Agent Blocked On:` line
      f4de3a5 Every open issue has all four header lines, always

- **Its files** (`git diff --stat dev...issue/always-headers`):

      CHANGELOG.md   |  48 +++++++++++
      SKILL.md       | 122 +++++++++++++++-----------
      issues.py      | 178 ++++++++++++++++++++++----------------
      test_issues.py | 266 ++++++++++++++++++++++++++++++++++++++++++++++++++-------
      4 files changed, 455 insertions(+), 159 deletions(-)

- **The full checks,** on `81fde77`, which has `dev` (`8fd75ea`) in it: `PASS tests` (`Ran
  226 tests`, `OK (skipped=1)`; 215 before, so 11 new). The subagent reports that the whole
  file also passed at each of the three commits.
- **How to read it:** the copies above, then the branch `issue/always-headers` (pushed),
  with `git diff dev...issue/always-headers`.

"Merge" merges it into `dev`. As with the last two, say so if you also want it released to
`main` and the issue closed.

---------------------------------------------
RESPONSE FROM DAVID

Merge, and then release to `main`, and then close.

---------------------------------------------

## Claude, 2026-12-30 23:18: merged, released as 2.12.0, and closed

- **Merged into `dev`:** `dev` moved to `81fde77` by a fast-forward, and was pushed. That is
  the commit the full checks ran on (`PASS tests`, `Ran 226 tests`, `OK (skipped=1)`):
  `dev` hadn't moved since, so nothing was merged into the branch first.
- **Released as 2.12.0,** as `CLAUDE.md`, "Releases", says: a minor version, since the
  workflow changes and nothing is to migrate. The release commit, on `dev`, is `1a31b35`
  ("2.12.0: an issue's four header lines, always there"): the changelog's "Unreleased" is
  "2.12.0 (2026-12-30)", and the version is set in `SKILL.md` and `PROJECT.template.md`.
  Part one of `COLLABORATION.template.md` didn't change, so its first line keeps 2.10.0.
  The tests pass at that commit (`Ran 226 tests`, `OK (skipped=1)`, the skipped one the old
  pty test). `main` moved to `1a31b35` by a fast-forward, on `origin` and here.
- **When this project's issues get their lines:** the skill in `~/.claude/skills/` is pulled
  by the hook when a session starts. From then on, each open issue here gets the four lines
  the next time a command writes it. This one is closed by the skill as it is in that
  folder now, so it closes as issues did before.
- **Closed,** as asked: the branch `issue/always-headers` is deleted here and on `origin`,
  with its checks checkout and its copies in `mocks/`.

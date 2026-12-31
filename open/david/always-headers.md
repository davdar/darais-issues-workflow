[ ] Ready for Owner
[x] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[ ] Agent Blocked
[ ] Paused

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

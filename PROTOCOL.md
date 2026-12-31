# The protocol of the Darais Issues Workflow

The workflow of `SKILL.md`, written down as a protocol: its state
machines, who may make each of their transitions, in which states, what a
transition changes, and what carries it out today. It is the workflow as
it is, and decides nothing: `SKILL.md` stays the specification, and where
this file and `SKILL.md` differ, `SKILL.md` is right and this file has a
mistake. Where `SKILL.md` is silent, or disagrees with itself or with
`issues.py`, this file says what it assumed, and its last section lists
every such place as a question.

The same protocol is in `protocol/`, as a Rust crate that is read and
never run: an enum of states and an enum of transitions for each machine,
and a function from a state, a transition and the project's settings to
the next state, or to a refusal that says why. Its `match`es are
exhaustive, so a state or a transition that is forgotten there doesn't
compile. "How the names correspond", below, says how this file and the
crate are kept in step.

## How to read this

**There are five machines.** Four are things that have a state: an issue,
an issue's branch, a checkout against its remotes, and a release. The
fifth is a round, "make progress on issues": it has the order in which an
Agent makes the other four's transitions. It is a machine of its own for
two reasons. The order of a round (`SKILL.md`, "A round") is a rule about
no single issue, branch or checkout: the skill is updated before anything
is pulled, an issue is locked before it is read, the round looks again
before it reports. And one of the settings, `skill.kind`, changes nothing
but a round's first step. `TODO.md` and the skill itself need no machine:
`TODO.md` is an issue with fewer transitions (in "1. An issue"), and the
skill's checkout and its version are two transitions of a round
(`UpdateSkill` and `CheckSkill`).

**Who acts.** A *person* of the project; a person's *Agent*, which is the
main session of an AI agent in that person's checkout; and a *subagent*
that an Agent started, in a worktree of its own. What each of them is to
one issue depends on whom the issue is assigned to:

| Role                   | Who it is                              |
|------------------------|----------------------------------------|
| the Owner              | the person the issue is assigned to    |
| the Owner's Agent      | the Agent of that person               |
| another person         | a person the issue is not assigned to  |
| another person's Agent | the Agent of such a person             |
| a subagent             | a subagent, whoever's Agent started it |

An unassigned issue has no Owner: everyone is another person to it.

**What an entry says.** Each transition has an entry with these parts:

- *Who* may make it, as a role.
- *When:* the states it is made in.
- *Guard:* what else must hold. Each condition is marked **(script)**
  when `issues.py`, or git itself, refuses the transition today if it
  doesn't hold, and **(rule)** when only `SKILL.md` says so and nothing
  checks it. A guard on *who* is a rule unless it is marked.
- *Changes:* what is different afterwards: a status box, a header line, a
  lock, a commit in the issues directory, a branch, a push.
- *Today:* what carries it out: an `issues.py` command, a plain git
  command, a script, or a person or an Agent by hand. `issues.py` stands
  for `python3 <checkout>/issues.py`, run from the project's root, and
  `workflow.py` for `python3 <checkout>/workflow.py`, whose `commit` and
  `mocks` are `issues.py`'s.
- *Settings:* which of the project's settings turns a part of it off, or
  changes it. An entry without this part is the same in every project.
- *From:* the sections of `SKILL.md` that it comes from.

**There are four diagrams, one for each thing that the protocol is
about:** an issue (machine 1), an issue's branch (machine 2), the
project's repository (machines 3 and 4: a checkout against its remotes,
and a release) and a round (machine 5). Each is a Mermaid
`stateDiagram-v2`, drawn as boxes inside boxes:

- **A box with states in it is a part:** something that is in one of
  those states at a time. An issue's status box is a part, with six
  states; its lock is another, with three.
- **A box with parts in it has all of them at once,** each in a state of
  its own: an open issue has a status box, a lock, a last response block
  and an assignment. Their combinations are over a hundred, and say less
  than four parts side by side and the list of what goes together ("How
  the parts go together").
- **An arrow joins two states of one part,** or two states of which one
  is itself a box ("no issue" to "open", "open" to "closed"). No arrow
  goes from one part into another. A transition that changes two parts
  has an arrow in each: `Take` ticks "Agent Working" in the status box,
  and takes the lock.
- **`[*]` in a part** points at the states that it can start in.

A transition has an arrow where it changes a part. Where it may be made
from more states than are drawn, its entry says so.

### How the names correspond

A machine is a module of the crate (`protocol/src/issue.rs` is `issue`).
Above each diagram, after the sentence that names it, a line names the
enums that it is a picture of, as "States: `issue::Issue`,
`issue::Status`. Transitions: `issue::Transition`."

- **A state in a diagram is a variant of a states' enum.** Its name
  there is the enum's, an underscore and the variant's:
  `Status_ReadyForOwner` is `issue::Status::ReadyForOwner`. (So a name
  that two enums have, such as the `InStep` of the issues directory and
  of the development branch, is two states.) A line
  `Status_ReadyForOwner : Ready for Owner` gives a state the name that
  the picture shows, in the workflow's words.
- **A box is something of the model too, under its name there.** A part
  is an enum of states: `state Status { ... }` holds the states of
  `issue::Status`, all of them and nothing else. A box of parts is a
  struct with a field for each part (`Branch` is `branch::Branch`, which
  has a `Phase` and an `OnRemote`), or a state that carries such a
  struct (`Issue_Open` is `issue::Issue::Open`, which carries an
  `OpenIssue`). No box is in a picture only. (An enum whose states are
  not inside another box has none drawn: a round's states are the whole
  of its diagram.)
- **An arrow's label starts with a variant of the transitions' enum** of
  the module that its two states are in. What follows it, if anything,
  says which of the transition's outcomes the arrow is, or how it is
  made: `Release owner`, `PullIssues conflict`, `Tick by hand`. An arrow
  that stands for several transitions has them all, with commas between.
  The transitions that leave a state where it is share one arrow so,
  since Mermaid draws only one arrow from a state to itself: `Append,
  LeaveBlock`.
- **An entry in this file is headed by the same variant,** and the
  function that decides it in the crate has its name in snake case
  (`Take` is `take`; `Open`, `Shut` and `Drop`, which are words of Rust's
  or of its library, are `open_file`, `shut_file` and `drop_lock`; and a
  pull, a fetch or a push of machine 3, whose plain name is its
  command's in `effects.rs`, has a word more: `PullIssues` is
  `pull_issues_clone`, and `FetchMocks` is `fetch_mocks_refs`).

`test_issues.py` checks it (its class `Protocol`): every diagram names
its enums; a diagram has only the kinds of line that these have (a name
for a state or a box, `A : its name`; a box's opening, `state A {`, and
its closing; and the three arrows, `[*] --> A`, `A --> B: label` and
`A --> [*]`); every box is an enum, a struct or a state of the model,
and holds what that has; an arrow joins two states of one enum, and a
state has one arrow to itself; the states that the diagrams have of an
enum are exactly its variants; the labels of a machine's arrows are
exactly the variants of its transitions' enum; every module with a
transitions' enum is in a diagram; and the findings that the crate's
comments mark are the ones that this file's last section lists. It
checks names, not arrows: that an arrow agrees with the function is
checked by reading both.

## The settings

The protocol's parameters are the project's settings: the keys of
`config.yaml`, in the project's issues directory (`SKILL.md`, "The
project's settings"; `config.template.yaml` has a comment on each). In
the crate they are `config::Config`.

**`issues.py` reads the file, and stops on one that it doesn't know**
**(script)**: a `config.yaml` that is missing (a project from before
version 3.0.0), a key that is unknown or missing, a value that isn't one
of a setting's alternatives, a placeholder of the template that is still
there. Every command of `issues.py` reads it first, so a mistake in the
settings refuses every transition that `issues.py` carries out, and the
entries below don't repeat it. `issues.py config` checks the file, and
prints the settings.

- **`people`:** who works in the project, a record for each: their
  `name`, their `folder` and their `agent`'s name. With one person, no
  transition between people can be made: `Ask` has no one to ask, and no
  issue is another person's.
- **`issues.repository`** (`project` | `own`): whose branch `issues` is.
  It changes how the issues directory is made (`issues-setup.sh`, or
  `issues-setup.sh --from <url>`), and no transition here: in the issues
  directory, `origin` is the directory's own either way.
- **`issues.remote`** (`origin` | `none`): with `none`, every pull and
  every push of the `issues` branch is skipped, "and so are the fetch
  and the push of the mocks, and `issues.py mocks`, since there is
  nowhere to publish them to". Of a round's commands in the issues
  directory, `issues.py commit` alone is left; a hand-off is committed
  and not pushed; and assigning is `issues.py assign` alone. Never
  `none` with `issues.repository: project` **(script)**.
- **`issues.ignored-by`** (`gitignore` | `exclude`): where the line
  `/issues/` is. It changes no transition.
- **`development.branch`:** the branch that an issue's branch is made
  from and merged into. Its name changes no transition.
- **`development.remote`** (a remote's name | `none`): with `none`,
  every command with `<remote>` in it is skipped: the pull of the
  development branch (in a round's first step, and before a merge), its
  push after a merge, and an issue's branch's push and its deletion on
  the remote. All else holds: a merge waits for a person's "merge" and
  for the full checks.
- **`release.branch`, `release.remote`:** where they are the development
  branch's again, the project has no release branch apart, and machine 4
  has no transitions. With `release.remote: none`, a release is not
  pushed.
- **`skill.kind`** (`clone` | `link` | `submodule`): which commands a
  round's `UpdateSkill` updates the skill's checkout with (its entry, in
  "5. A round", has them). Nothing else.
- **`skill.updated-by`** (`hook` | `agent`): what updates the skill's
  checkout besides the Agent: with `hook`, a `SessionStart` hook too, at
  a session's start, outside every round. It changes no transition:
  `UpdateSkill` is made at the start of every round, whichever this is.
- **`worktrees`** (`temporary` | `per-issue`): who changes an issue's
  branch, and where (`Create`, `Commit`, `MergeDevelopmentIn`), and what
  `Delete` removes.
- **`checks`:** the steps that `RunFullChecks` runs, a record for each:
  its `name`, its `directory` and the command line to `run`. With none,
  it runs nothing and passes (finding 7).

`workflow-version`, `issues.directory`, `issues.url` and
`skill.checkout` name things, and change no transition: they are not in
the model. (A round's `CheckSkill` is given how `workflow-version`
compares with the skill's own version, as a fact.)

**Where a remote's setting turns a command off.** In the crate, every
pull and every push is made by one of the functions at the end of
`effects.rs`, from `issues.remote`, `development.remote` or
`release.remote`. Each returns the command to run, or the same command
as skipped, with the setting that skipped it. So "no remote: nothing is
pushed" is a value that a transition returns, `Skipped(GitPushIssues,
IssuesHaveNoRemote)`, and finding 10 has the whole list. (The machines
read the same settings for their states: with no remote, a clone is
never ahead of one, a branch is never on one, and an issue has no
published mocks.)

## 1. An issue

An issue is a file, found by its bare name: `open/<folder>/<issue>.md`
while it is open, `closed/<issue>.md` afterwards. In the crate:
`issue.rs`.

### Its state

An issue is one of three things (`issue::Issue`): *no issue* (no file
has the name, open or closed), *open*, or *closed*. An open issue has
four parts, which change on their own:

- **Its status box** (`issue::Status`), the one that is ticked of the
  six: "Ready for Owner", "Ready for Agent", "Agent Working", "Owner
  Blocked", "Agent Blocked", "Paused".
- **Its assignment** (`issue::Assignment`): unassigned, or assigned to a
  person, who is its Owner. It is the file's folder, and its `Assigned:`
  line.
- **Its last response block** (`issue::Response`): none; empty, naming a
  person; or written in, by the person it names.
- **Its lock** (`issue::Lock`), with whether its file can be written:
  free (and writable); held, the file read-only; held, the file made
  writable. A lock is `locks/<issue>.lock`, which git ignores: it is in
  one checkout, and keeps one person's Agents apart there.

Its two `... Blocked On:` lines and its `Parent:` line are not parts of
the state: they are read by a guard (`Release` as `blocked` needs `Agent
Blocked On:` filled) or written by a transition, and move nothing.

### Diagram

**An issue.**
States: `issue::Issue`, `issue::Status`, `issue::Lock`, `issue::Response`,
`issue::Assignment`. Transitions: `issue::Transition`.
All of machine 1 is in it. `New` makes the issue, and each part's `[*]`
points at what a new issue can be: one of three boxes ticked; its lock
free, or held (an issue made with `--status working`); no response
block; assigned or not. `Close` is drawn from "open" as a whole: it is
made whatever the parts are, and removes them all, the lock included. In
the status box, `Tick by hand` is its Owner's own move, drawn where the
text names it, and every other arrow is a command's; the entry of `Tick`
has the rest.

```mermaid
stateDiagram-v2
    Issue_NoIssue : no issue
    Issue_Open : open
    Issue_Closed : closed
    [*] --> Issue_NoIssue
    Issue_NoIssue --> Issue_Open: New
    Issue_Open --> Issue_Closed: Close
    Issue_Closed --> [*]
    state Issue_Open {
        Status : its status box
        state Status {
            Status_ReadyForOwner : Ready for Owner
            Status_ReadyForAgent : Ready for Agent
            Status_AgentWorking : Agent Working
            Status_OwnerBlocked : Owner Blocked
            Status_AgentBlocked : Agent Blocked
            Status_Paused : Paused
            [*] --> Status_ReadyForOwner
            [*] --> Status_ReadyForAgent
            [*] --> Status_AgentWorking
            Status_ReadyForOwner --> Status_ReadyForAgent: Tick by hand
            Status_ReadyForOwner --> Status_Paused: Tick by hand
            Status_ReadyForAgent --> Status_Paused: Tick by hand
            Status_Paused --> Status_ReadyForOwner: Tick by hand
            Status_Paused --> Status_ReadyForAgent: Tick by hand
            Status_ReadyForOwner --> Status_OwnerBlocked: Tick by hand
            Status_OwnerBlocked --> Status_ReadyForOwner: Tick by hand
            Status_ReadyForAgent --> Status_AgentWorking: Take
            Status_AgentWorking --> Status_ReadyForOwner: Release owner
            Status_AgentWorking --> Status_ReadyForAgent: Release agent
            Status_AgentWorking --> Status_AgentBlocked: Release blocked
            Status_AgentWorking --> Status_AgentWorking: Release working
            Status_AgentBlocked --> Status_ReadyForAgent: Unblock
            Status_AgentBlocked --> Status_ReadyForOwner: Unblock awaiting its Owner
            Status_AgentBlocked --> Status_OwnerBlocked: Unblock awaiting someone else
            Status_ReadyForOwner --> Status_OwnerBlocked: Ask
            Status_OwnerBlocked --> Status_ReadyForOwner: Answer
            Status_ReadyForOwner --> Status_ReadyForAgent: Answer
        }
        Lock : its lock
        state Lock {
            Lock_Free : free
            Lock_HeldReadOnly : held, file read-only
            Lock_HeldWritable : held, file writable
            [*] --> Lock_Free
            [*] --> Lock_HeldReadOnly
            Lock_Free --> Lock_HeldReadOnly: Take
            Lock_HeldReadOnly --> Lock_HeldWritable: Open
            Lock_HeldWritable --> Lock_HeldReadOnly: Shut
            Lock_HeldWritable --> Lock_HeldWritable: Append, LeaveBlock
            Lock_HeldReadOnly --> Lock_Free: Release
            Lock_HeldWritable --> Lock_Free: Release
            Lock_HeldReadOnly --> Lock_Free: Drop
            Lock_HeldWritable --> Lock_Free: Drop
        }
        Response : its last response block
        state Response {
            Response_NoBlock : no block
            Response_Empty : empty, naming a person
            Response_Written : written in
            [*] --> Response_NoBlock
            Response_NoBlock --> Response_Empty: LeaveBlock
            Response_Written --> Response_Empty: LeaveBlock
            Response_NoBlock --> Response_Empty: Ask
            Response_Written --> Response_Empty: Ask
            Response_Empty --> Response_Written: WriteAnswer
            Response_Empty --> Response_NoBlock: DeleteBlock
        }
        Assignment : whom it is assigned to
        state Assignment {
            Assignment_Unassigned : unassigned
            Assignment_Assigned : assigned to a person
            [*] --> Assignment_Unassigned
            [*] --> Assignment_Assigned
            Assignment_Unassigned --> Assignment_Assigned: Assign
            Assignment_Assigned --> Assignment_Unassigned: Assign to no one
            Assignment_Assigned --> Assignment_Assigned: Assign to someone else
        }
    }
```

### How the parts go together

- **"Agent Working" goes with a held lock.** `Take` makes both, and
  every `Release` ends both. "Agent Working" with no lock is *stale
  work*: it was left by a session that ended mid-issue, and means "Ready
  for Agent" (`SKILL.md`, "The script, and locks").
- **An empty response block wins over the box.** "an issue whose last
  response block is empty is waiting for the person the block names,
  whatever its status box says" (`SKILL.md`, "An issue"). So whose turn
  it is, is read from both (`issue::waits_for`):

  | Last block | Status box      | It waits for                         |
  |------------|-----------------|--------------------------------------|
  | empty      | any             | the person the block names           |
  | not empty  | Ready for Owner | its Owner                            |
  | not empty  | Ready for Agent | its Owner's Agent, at its next round |
  | not empty  | Agent Working   | the Agent that holds its lock        |
  | not empty  | Owner Blocked   | what `Owner Blocked On:` describes   |
  | not empty  | Agent Blocked   | the issues in `Agent Blocked On:`    |
  | not empty  | Paused          | nothing: its Owner ticks another box |

  ("Agent Working" with no lock waits for its Owner's Agent, as "Ready
  for Agent" does; "Agent Blocked" waits for its issues to close.)

- **An unassigned issue is nobody's to work on.** No box makes an Agent
  take it: `Take` needs an Owner.
- **A held issue's file is left out of its person's commit.** `issues.py
  commit` skips it, so "Agent Working" is seen in one checkout only, and
  the others see the box that was last committed.

### Who may do what to an issue

"told" is: when its person says so. "named" is: when the last response
block names them. "free" is: an issue that is unassigned. The entries
have the states and the guards.

| Transition     | Owner | Owner's Agent | Another person | Their Agent |
|----------------|-------|---------------|----------------|-------------|
| `Tick`         | yes   | no            | no             | no          |
| `Append`       | yes   | holding it    | no             | no          |
| `LeaveBlock`   | no    | holding it    | no             | no          |
| `WriteAnswer`  | named | no            | named          | no          |
| `DeleteBlock`  | yes   | no            | no             | no          |
| `Take`         | no    | yes           | no             | no          |
| `Open`, `Shut` | no    | holding it    | no             | no          |
| `Release`      | no    | holding it    | no             | no          |
| `Unblock`      | no    | yes           | no             | no          |
| `Drop`         | no    | a stale lock  | no             | no          |
| `Assign`       | yes   | told          | free           | told, free  |
| `Ask`          | yes   | told          | no             | no          |
| `Answer`       | named | told, named   | named          | told, named |
| `Close`        | yes   | Owner asked   | no             | no          |

A subagent makes none of them: it has no issue files (`SKILL.md`,
"Branches and worktrees"). `New` is not in the table, since a new issue
has no Owner yet: its entry says who makes one for whom.

### Transitions

- **`New`: an issue is made.**
  - *Who:* a person, for themselves, for someone else or for no one. An
    Agent, for its person; for someone else or for no one, the text
    doesn't say (finding 3), and the model lets it.
  - *When:* no issue has the name.
  - *Guard:* the name is unique, open and closed **(script)**. An issue
    for someone else starts "Ready for Owner" **(script)**: `--status
    agent` and `--status working` are refused with `--for`. One for no
    one is never "Agent Working" **(script)**, and never "Ready for
    Agent" **(rule)**, which `issues.py` accepts (finding 12). An
    Agent's new issue for its person starts "Agent Working" **(rule)**;
    a person's doesn't **(rule)**.
  - *Changes:* the file exists, with its status block, its four header
    lines and its title line: "Ready for Owner" by default, "Ready for
    Agent", or "Agent Working" with its lock held and its file
    read-only, "as if `take` had been run on it in the same instant".
    Nothing is committed: a person's new issue is published by the next
    round's commit or by `make issues-push`, an Agent's by its release.
  - *Today:* `issues.py new <issue> [--unassigned | --for <person>]
    [--parent <issue>] [--status owner|agent|working]`; or a file
    written by hand, which nothing checks.
  - *From:* "The script, and locks"; "Assignment"; "A round", steps 3
    and 7.
- **`Tick`: the Owner ticks another box, by hand.**
  - *Who:* the Owner.
  - *When:* any box, while no Agent holds the lock. (The text names the
    moves out of "Ready for Owner" and "Paused": finding 4.)
  - *Guard:* to "Ready for Owner", "Ready for Agent", "Owner Blocked" or
    "Paused" only **(rule)**: "Agent Working" is `Take`'s, and of
    "Agent Blocked" the text says "Only the Agent sets this". Ticking
    "Ready for Agent" over an empty response block hands nothing over:
    `Take` refuses it.
  - *Changes:* the box. With "Owner Blocked" by hand (the Owner waits
    for something that isn't a person), the Owner writes the `Owner
    Blocked On:` line too. It is published by the next round's commit,
    or by `make issues-push`.
  - *Today:* by hand, in an editor. Nothing checks it: a box "can be set
    by anyone at any time".
  - *From:* "An issue"; "Assignment"; "A round", step 2.
- **`Append`: a section is written at the end.**
  - *Who:* the Owner's Agent, or the Owner (a section "of their own",
    headed with their name).
  - *When:* the Agent: while it holds the lock and the file is writable
    (after `Open`). The Owner: while no Agent holds it.
  - *Guard:* an issue is append only **(rule)**. A read-only file
    refuses the Agent's edit **(script)**, by its mode.
  - *Changes:* the file's text, and no part of the state.
  - *Today:* by hand.
  - *From:* "An issue"; "Assignment" ("Who writes in an issue"); "A
    round", step 5.
- **`LeaveBlock`: the Agent leaves a response block for its person.**
  - *Who:* the Owner's Agent.
  - *When:* it holds the lock, and the file is writable.
  - *Guard:* "The Agent leaves that block, naming its person, only when
    it hands the issue to them" **(rule)**. A block for another person
    is `Ask`'s. `TODO.md` has none.
  - *Changes:* the last response block is empty, and names the Owner.
  - *Today:* by hand.
  - *From:* "An issue".
- **`WriteAnswer`: the person a block names writes in it.**
  - *Who:* the person the last response block names: the Owner, or
    another person who was asked. Not their Agent (finding 3).
  - *When:* the block is empty, or already has their text; no Agent
    holds the lock.
  - *Guard:* "only the person it names fills it" **(rule)**.
  - *Changes:* the block has text. The box stays: writing hands nothing
    over. It is published at the person's Agent's next round, "half
    written or not", or by `make issues-push`.
  - *Today:* by hand.
  - *From:* "An issue"; "Passing an issue between people", step 2; "A
    round", step 2.
- **`DeleteBlock`: the Owner deletes the block left for them.**
  - *Who:* the Owner.
  - *When:* the last block is empty and names the Owner; no Agent holds
    the lock. (A block that names someone else: finding 4.)
  - *Changes:* the issue has no empty block: nobody is waited for. It is
    how an Owner lets the Agent go on without an answer (or by writing
    "go ahead" in it, which is `WriteAnswer`).
  - *Today:* by hand.
  - *From:* "An issue".
- **`Take`: an Agent takes the issue.**
  - *Who:* the Owner's Agent.
  - *When:* "Ready for Agent", or "Agent Working" with no lock (stale
    work).
  - *Guard:* the issue is assigned to the Agent's person **(script)**
    (`TODO.md` is exempt: it is its checkout's); no Agent holds its lock
    **(script)**, which is made atomically; its last response block
    isn't empty **(script)**. And it is the first thing an Agent does
    with an issue, before it thinks about its Owner's answer or starts
    a subagent **(rule)**.
  - *Changes:* the lock is held, "Agent Working" is ticked, the file is
    read-only. Nothing is committed.
  - *Today:* `issues.py take <issue>`.
  - *From:* "The script, and locks"; "A round", step 5; "Assignment".
- **`Open` and `Shut`: the holder makes the file writable, and read-only
  again.**
  - *Who:* the Owner's Agent.
  - *When:* it holds the lock.
  - *Guard:* both **(rule)**: `issues.py` changes any issue's file, held
    or not (finding 2).
  - *Changes:* the file's mode.
  - *Today:* `issues.py open <issue>`, `issues.py shut <issue>`.
  - *From:* "The script, and locks".
- **`Release`: the Agent lets go of the issue.**
  - *Who:* the Owner's Agent.
  - *When:* it holds the lock **(rule)**. `issues.py release` sets the
    status of an issue that isn't locked all the same, and says so
    (finding 2).
  - *Guard:* by the status it leaves:
    - `owner`, "Ready for Owner": no line of what the Agent wrote is
      over 100 characters **(script)**, unless with `--long-lines`. It
      is "the last thing the Agent does with an issue" **(rule)**.
    - `agent`, "Ready for Agent": the last response block isn't empty
      **(script)**; and only "when work is left that an Agent can do
      without the Owner", as when a session ends mid-issue **(rule)**.
    - `blocked`, "Agent Blocked": the `Agent Blocked On:` line has a
      value **(script)**. An empty response block doesn't refuse it
      (finding 5).
    - `working`, "Agent Working": nothing. It leaves stale work, and the
      text doesn't say what it is for (finding 8).
  - *Changes:* the box; the lock is removed; the file is writable. A
    release to the Owner is a *hand-off*: the file is committed in the
    issues directory, by name; the issue's copies for review are
    committed by `issues.py mocks`; "and both are pushed, the `issues`
    branch and the issue's mocks". `TODO.md` is never committed: git
    ignores it. For the other three releases the text has no commit and
    no push (finding 8).
  - *Today:* `issues.py release <issue> owner|agent|blocked|working`;
    then, for a hand-off, `git -C issues add <file>`, `git -C issues
    commit`, `workflow.py mocks`, and the pushes of `PushIssues` and
    `PushMocks` as one command, `git push origin issues
    refs/mocks/<issue>` (the branch alone, when the issue has no new
    mocks).
  - *Settings:* `issues.remote: none`: the hand-off is committed, and
    not pushed, and its copies stay in their folder.
  - *From:* "The script, and locks"; "A round", steps 5 and 6; "An
    issue".
- **`Unblock`: an "Agent Blocked" issue becomes ready.**
  - *Who:* the Owner's Agent. ("Closing an issue", step 4, has the Agent
    that closed a blocker do it, whoever's the issue is: finding 6.)
  - *When:* "Agent Blocked" **(script)**. No lock is needed.
  - *Guard:* every issue named in its `Agent Blocked On:` line is closed
    **(rule)**: `issues.py unblock` doesn't look (finding 6).
  - *Changes:* the `Agent Blocked On:` line is emptied, and the box is
    "Ready for Agent"; or, when the last response block is empty, the
    issue still waits for a person, and the box says for whom: "Ready
    for Owner" when the block names the Owner, "Owner Blocked" when it
    names someone else (with `Owner Blocked On: an answer from <Name>`,
    if that line is empty). No commit or push is said (finding 8).
  - *Today:* `issues.py unblock <issue>`.
  - *From:* "The script, and locks"; "An issue"; "Closing an issue",
    step 4.
- **`Drop`: a lock left behind is removed.**
  - *Who:* the Owner's Agent (finding 9: the text doesn't say who).
  - *When:* the lock is held, and stale: the box is "Agent Working", the
    lock is older than a day, and the issue's branch has no recent
    commits **(rule)**: `issues.py drop` checks nothing. Or the issue is
    closed, and its lock was left by a close made by hand.
  - *Changes:* the lock is removed, and the file is writable. The box
    stays: "Agent Working" with no lock, which `Take` takes. The Agent
    that takes it says in the issue that the lock was broken.
  - *Today:* `issues.py drop <issue>`.
  - *From:* "The script, and locks" (`drop`, and "Stale work").
- **`Assign`: the issue changes hands.**
  - *Who:* a person; or an Agent, only when its person says so: "An
    Agent doesn't assign on its own initiative". Anyone may take an
    unassigned issue; the Owner gives their own up (`unassigned`), or
    passes it on. A move of someone else's issue is refused in the model
    **(rule)**: the text is silent, and `issues.py assign` moves any
    issue to anyone (finding 12).
  - *When:* any box; no Agent holds the lock **(script)**.
  - *Guard:* not `TODO.md` **(script)**; the file has no uncommitted
    changes **(script)**, "so that nobody's text is committed under the
    move's name".
  - *Changes:* the file is in the person's folder (or
    `open/unassigned/`), and its `Assigned:` line says the same, as one
    commit of just that. The box travels with it (finding 12). Assigning
    is "pull, assign, push, and only then work"; a push that shows that
    someone else took the issue first undoes this checkout's assignment
    (`SkipRebase` and `TakeBackAssignment`, in machine 3).
  - *Today:* a person: `issues.py assign <issue> [<person>] --sync`. An
    Agent: the pull of `PullIssues`, `issues.py assign <issue>
    [<person>]`, the push of `PushIssues`.
  - *Settings:* `issues.remote: none`: `issues.py assign` alone: "with
    one copy, no two people can take one issue at once".
  - *From:* "Assignment"; "The script, and locks".
- **`Ask`: the Owner asks another person.**
  - *Who:* the Owner, "or their Agent, when told to".
  - *When:* any box; no Agent holds the lock **(script)**: an Agent that
    holds it releases it first, as `owner` (finding 14).
  - *Guard:* the issue is the asker's person's **(script)**; the person
    asked is someone else, and in `people` **(script)**; the last
    response block isn't empty already **(script)**; not `TODO.md`
    **(script)**.
  - *Changes:* "Owner Blocked" is ticked, `Owner Blocked On:` is `<what
    for> from <Name>`, and an empty response block that names the person
    is appended. "Then the file is committed and pushed."
  - *Today:* `issues.py ask <issue> <person> <what for>`; then a person
    runs `make issues-push`, and an Agent commits the file by name and
    pushes.
  - *Settings:* `people`: with one person, there is no one to ask.
    `issues.remote: none`: committed, and not pushed.
  - *From:* "Passing an issue between people", step 1.
- **`Answer`: the person asked hands the issue back.**
  - *Who:* the person the last response block names; their Agent only
    when they say so (finding 3).
  - *When:* any box; the block has text **(script)**; no Agent holds the
    lock **(script)**.
  - *Guard:* the block names the one who runs it **(script)**, by the
    checkout's `ME.md`; not `TODO.md` **(script)**.
  - *Changes:* in someone else's issue: "Ready for Owner". In the
    person's own (a block that their Agent left for them): "Ready for
    Agent", which ticking the box by hand does too. Either way `Owner
    Blocked On:` is emptied. "Then the file is committed and pushed: by
    them (`make issues-push`), or by their Agent when they ask, or at
    the start of its next round".
  - *Today:* `issues.py answer <issue>`.
  - *Settings:* `issues.remote: none`: committed, and not pushed.
  - *From:* "Passing an issue between people", steps 3 and 4.
- **`Close`: the issue is closed.**
  - *Who:* the Owner's Agent, "Only when the Owner asks (to close it, or
    in a response saying it's ready)". The Owner themselves, in the
    model: the text knows "an issue closed by hand" and has no rule for
    it (finding 13).
  - *When:* any box: the text doesn't say (finding 13). An Agent that
    closes an issue has taken it, to read its Owner's word and append
    the final notes.
  - *Guard:* the Owner asked **(rule)**; the issue's branch has no work
    that the development branch lacks **(rule)**: "merge it first",
    which "close" asks for too. So the branch is merged, or there is
    none. Not `TODO.md` **(script)**. `issues.py close` looks at neither
    the box, nor who runs it, nor the branch.
  - *Changes:* the final notes are appended; the status boxes and the
    `... Blocked On:` lines are removed, `Assigned:` stays; the file
    moves to `closed/<issue>.md`, as one commit of just that file,
    `<issue>: closed`; the issue's lock, its `mocks/<issue>/` and its
    `refs/mocks/<issue>` are removed; the `issues` branch is pushed;
    then the published mocks are deleted, if it had any (`DeleteMocks`,
    in machine 3). Then the branch is deleted (`Delete`, in machine 2),
    and the issues that were blocked on this one are unblocked
    (`Unblock`).
  - *Today:* `issues.py close <issue>`, then the push of `PushIssues`,
    then `git push origin --delete refs/mocks/<issue>`. `issues.py
    close` prints what is left to do, outside the issues directory and
    in it.
  - *Settings:* `issues.remote: none`: not pushed, and there are no
    published mocks to delete.
  - *From:* "Closing an issue"; "The script, and locks".

### `TODO.md`

`TODO.md` is a person's new requests, and "is handled like any issue"
(`SKILL.md`, "An issue"). It runs this machine with what follows left
out, and in the crate it is an open issue of `Kind::Todo`:

- **It is its checkout's person's, always.** git ignores it, so nothing
  in it is shared, and none of its transitions commits or pushes.
- **It has the six boxes and nothing else:** no header line, and no
  response block. `LeaveBlock`, `Assign`, `Ask`, `Answer` and `Close`
  are refused for it, and so is `New` (the name can't be an issue's).
  `issues.py` makes it whenever it is missing, "Ready for Owner".
- **Its life is a loop:** its Owner writes requests in it and ticks
  "Ready for Agent" (`Tick`); the Agent takes it first in a round
  (`Take`), turns each item into an issue (`New`, as "Agent Working"),
  deletes the item, and releases it, empty, as `owner` (`Release`).
  `release <issue> owner` doesn't check its lines' length: its text is
  its Owner's.

## 2. An issue's branch

An issue's work is on its branch, `issue/<issue>`, made from the
development branch. In the crate: `branch.rs`.

### Its state

A branch has two parts:

- **Its phase** (`branch::Phase`): *no branch*; *in progress* (its last
  commit is one that the full checks haven't passed on); *checked* (they
  passed on its last commit); *merge requested* (checked, and the
  Agent's hand-off ended with a "Merge request"); *merged* (the
  development branch has moved to it); *deleted*.
- **What the remote has of it** (`branch::OnRemote`): *absent*,
  *behind* (without its newest commits) or *current*. An issue's branch
  goes to the development branch's remote, and with `development.remote:
  none` it is always absent.

It also has what it was made from (`branch::Base`), which never changes:
the development branch, or another issue's branch (a *stacked* branch).

**What a merge needs is in three places,** and only one is the branch's
own state: a person's "merge" is in the issue's file; whether the branch
contains the development branch depends on where that branch is now;
and the checks having passed on the branch's last commit is its phase.
The first two are facts that the transitions `RequestMerge` and `Merge`
are given (`person_wrote_merge`, `contains_development`).

### Diagram

**An issue's branch.**
States: `branch::Phase`, `branch::OnRemote`. Transitions:
`branch::Transition`.
All of machine 2 is in it: a branch's two parts. A transition that makes
a new commit (`Commit`, `MergeDevelopmentIn`) has an arrow in both: the
branch is in progress again, and the remote is behind. With
`development.remote: none`, what the remote has stays absent.

```mermaid
stateDiagram-v2
    Branch : the branch of an issue
    state Branch {
        Phase : its phase
        state Phase {
            Phase_NoBranch : no branch
            Phase_InProgress : in progress
            Phase_Checked : checked
            Phase_MergeRequested : merge requested
            Phase_Merged : merged
            Phase_Deleted : deleted
            [*] --> Phase_NoBranch
            Phase_NoBranch --> Phase_InProgress: Create
            Phase_InProgress --> Phase_InProgress: Commit, MergeDevelopmentIn, RunFullChecks failed
            Phase_InProgress --> Phase_Checked: RunFullChecks passed
            Phase_Checked --> Phase_InProgress: Commit
            Phase_Checked --> Phase_InProgress: MergeDevelopmentIn
            Phase_Checked --> Phase_MergeRequested: RequestMerge
            Phase_MergeRequested --> Phase_InProgress: Commit
            Phase_MergeRequested --> Phase_InProgress: MergeDevelopmentIn
            Phase_Checked --> Phase_Merged: Merge
            Phase_MergeRequested --> Phase_Merged: Merge
            Phase_Merged --> Phase_InProgress: Commit
            Phase_Merged --> Phase_Deleted: Delete
            Phase_Deleted --> [*]
        }
        OnRemote : what the remote has of it
        state OnRemote {
            OnRemote_Absent : absent
            OnRemote_Behind : behind
            OnRemote_Current : current
            [*] --> OnRemote_Absent
            OnRemote_Absent --> OnRemote_Current: Push
            OnRemote_Behind --> OnRemote_Current: Push
            OnRemote_Current --> OnRemote_Behind: Commit
            OnRemote_Current --> OnRemote_Behind: MergeDevelopmentIn
            OnRemote_Behind --> OnRemote_Current: Merge
            OnRemote_Current --> OnRemote_Absent: Delete
            OnRemote_Behind --> OnRemote_Absent: Delete
        }
    }
```

### Who may do what to a branch

- **A subagent of the Owner's Agent, in a temporary worktree:**
  `Create`, `Commit`, `MergeDevelopmentIn`.
- **The Owner's Agent's main session, in the main checkout:**
  `RunFullChecks`, `Push`, `RequestMerge`, `Merge`, `Delete`.

The Owner and everyone else read the branch: on the remote, with `git
diff <development branch>...issue/<issue>`, and through the copies in
`mocks/<issue>/`, which every checkout gets (machine 3). "Nobody works
on an issue that isn't assigned to them." None of it is checked.

### Transitions

- **`Create`: the branch is made.**
  - *Who:* a subagent of the Owner's Agent.
  - *When:* no branch.
  - *Guard:* from the development branch; or from another issue's
    branch, when it needs that issue's unmerged work, "and its issue
    says so" **(rule)**. Never from the release branch **(rule)**.
  - *Changes:* the branch exists, in progress, absent on the remote.
  - *Today:* in the subagent's worktree, `git switch -c issue/<issue>
    <development branch>`.
  - *Settings:* `worktrees: per-issue`: `git worktree add
    <folder>/<issue> -b issue/<issue> <development branch>`, by the
    Agent (finding 19).
  - *From:* "Branches and worktrees".
- **`Commit`: work is committed.**
  - *Who:* a subagent of the Owner's Agent: "Every change to the branch
    goes this way, small ones included." One subagent per issue at a
    time.
  - *When:* the branch exists and isn't deleted. After a merge too: the
    issue may go on.
  - *Guard:* never an amended commit, and never a rebase **(rule)**:
    "the branch is pushed, and a pushed commit is not rewritten" (nor
    where there is no remote to push it to).
  - *Changes:* the branch is in progress again: the checks haven't run
    on its last commit, and a "Merge request" was for the commit before
    it. The remote, if it has the branch, is behind.
  - *Today:* `git commit` in the subagent's worktree, which ends with
    `git switch -`, so that Claude Code removes the worktree.
  - *Settings:* `worktrees: per-issue`: in the issue's long-lived
    worktree, with no `git switch -`; the text doesn't say by whom
    (finding 19).
  - *From:* "Branches and worktrees".
- **`MergeDevelopmentIn`: the development branch is merged into the
  issue's branch.**
  - *Who:* a subagent of the Owner's Agent.
  - *When:* as `Commit`: "when the round calls for it, to take in other
    issues' work", before a merge request, and before a merge when the
    development branch has moved.
  - *Guard:* a conflict "is resolved by the subagent when it is
    mechanical". One that needs a decision "is not resolved by
    guessing" **(rule)**.
  - *Changes:* a merge commit on the branch, so it is in progress again:
    "the full checks run again". With a conflict that needs a decision:
    nothing (`git merge --abort`), and the Agent writes it up in the
    issue, with both sides shown, for the Owner, or for the other person
    in a block for them (`Ask`).
  - *Today:* `git merge <development branch>`, in the subagent's
    worktree.
  - *Settings:* `worktrees`, as `Commit`.
  - *From:* "Branches and worktrees"; "Merging into the development
    branch".
- **`RunFullChecks`: the project's full checks run on the branch.**
  - *Who:* the Owner's Agent's main session.
  - *When:* the branch exists.
  - *Guard:* none is said (finding 7: whether a subagent may be
    committing meanwhile).
  - *Changes:* passed: the branch is checked (a merge request stays
    one). Failed: in progress. Nothing records which commit passed but
    the Agent's words in the issue: a hand-off has "the full checks'
    result in a line (and the commit they ran on)".
  - *Today:* `sh <checkout>/full-checks.sh <issue>`, from the main
    checkout: it brings `.worktrees/<issue>-checks` to the branch
    (`checkout.sh`), and runs the project's steps there, which are the
    `checks` of its `config.yaml`.
  - *Settings:* `checks`: with no steps, the script checks the branch
    out, runs nothing, and passes (finding 7). `worktrees: per-issue`:
    "run the full checks there", in the issue's worktree.
  - *From:* "Branches and worktrees"; "Merging into the development
    branch".
- **`Push`: the branch is pushed.**
  - *Who:* the Owner's Agent's main session.
  - *When:* the branch exists: "at each hand-off that has new commits on
    it", and after a merge.
  - *Guard:* never with force **(rule)**; the README's settings have
    `deny` rules for it.
  - *Changes:* the remote has the branch's last commit.
  - *Today:* `git push <remote> issue/<issue>`.
  - *Settings:* `development.remote: none`: skipped. The branch is
    local.
  - *From:* "Branches and worktrees"; "A round", step 6.
- **`RequestMerge`: the Agent asks for the merge.**
  - *Who:* the Owner's Agent.
  - *When:* checked.
  - *Guard:* the issue's work looks finished: "the Agent has nothing
    left to build and nothing left to ask but the merge itself"
    **(rule)**; the branch contains the development branch **(rule)**;
    the checks passed on the result **(rule)**; the branch is pushed
    **(rule)**.
  - *Changes:* the issue gets a section headed "Merge request" (what the
    branch changes, the checks' results and the commit they ran on, how
    to read it), and the response block for the person who approves: the
    Owner, or another person when the Owner wants their review (`Ask`,
    with `merge review`). The branch's phase is merge requested.
  - *Today:* by hand, in the issue, as part of a hand-off.
  - *Settings:* `development.remote: none`: the branch isn't pushed, and
    the Owner reads it in the checkout.
  - *From:* "Merging into the development branch".
- **`Merge`: the development branch moves to the issue's branch.**
  - *Who:* the Owner's Agent's main session, in the main checkout.
  - *When:* checked, or merge requested. (A person can ask "at any
    time": the round then does what a merge request would have, and
    comes here.)
  - *Guard:* **a person has asked for this merge, in the issue**
    **(rule)**: "merge", or "close" when the branch has work that the
    development branch lacks. The branch contains the development
    branch **(script)**: `git merge --ff-only` fails otherwise, and then
    `MergeDevelopmentIn` and `RunFullChecks` come first. The checks
    passed on the branch's last commit **(rule)**: "the checks have
    always run on exactly the commit that the development branch
    becomes". A stacked branch merges after the issue it was made from
    **(rule)**. A project "may add to this" (a review by a second
    person), "and never takes the person's "merge" away".
  - *Changes:* in order: the development branch is pulled; it moves to
    the issue's branch, by a fast-forward; it is pushed; the issue's
    branch is pushed; a section in the issue says what was merged, by
    its commit. A refused push of the development branch means that
    someone merged first (machine 3, `PushDevelopment`, and finding 1).
  - *Today:* `git pull --ff-only <remote> <development branch>`, `git
    merge --ff-only issue/<issue>`, `git push <remote> <development
    branch>`, `git push <remote> issue/<issue>`.
  - *Settings:* `development.remote: none`: the pull and the two pushes
    are skipped; the fast-forward is the whole of it.
  - *From:* "Merging into the development branch".
- **`Delete`: the branch is deleted.**
  - *Who:* the Owner's Agent's main session.
  - *When:* merged, and its issue is closed.
  - *Guard:* `git branch -d` refuses a branch that isn't merged
    **(script)**.
  - *Changes:* the branch is gone from the checkout and from the remote,
    "so that the remote lists only work in progress", and its checks
    checkout is removed.
  - *Today:* `git branch -d issue/<issue>`; `git push <remote> --delete
    issue/<issue>`, if it was pushed there; `rm -rf` on each of
    `.worktrees/<issue>-checks`, `.worktrees/<issue>-checks.index` and
    `.worktrees/<issue>-checks.logs`. `issues.py close` prints them, and
    doesn't run them.
  - *Settings:* `development.remote: none`: no deletion on a remote.
    `worktrees: per-issue`: `git worktree remove <folder>/<issue>`
    first, and there is no checks checkout.
  - *From:* "Closing an issue", step 3.

## 3. A checkout against its remotes

A person's checkout has two clones that are pulled and pushed: the
issues directory, on the branch `issues`, and the project's own
checkout, on the development branch. And the issues directory has each
issue's mocks, the copies for its Owner to look at, which are fetched
and pushed as a ref of their own. In the crate: `checkout.rs`. (What a
remote has of an issue's branch is machine 2's.)

### Its state

- **The issues directory** (`checkout::IssuesClone`): *in step* (it has
  no commit that its remote lacks), *ahead* (it has), or *rebase
  stopped* (a pull stopped on a conflict). What others have pushed is
  not in the state: only a pull shows it.
- **An issue's mocks** (`checkout::Mocks`): the folder `mocks/<issue>/`
  and its ref in this checkout, `refs/mocks/<issue>`, against the ref of
  the same name on the issues' remote. *No mocks* (neither has a ref:
  the issue has no mocks, or none that were published, or it is closed);
  *ahead* (the folder is committed as this checkout's ref, and the push
  is left); *in step*; *behind* (a fetch brought newer mocks, which the
  folder doesn't have yet); or *diverged* (two checkouts published,
  neither with the other's in it). A checkout has this part once for
  each issue. The branch `issues` never has the files: its `.gitignore`
  has `/mocks/`.
- **The development branch** (`checkout::DevelopmentBranch`): *in step*,
  *ahead* (it has moved, and isn't pushed), or *diverged* (its push was
  refused: each side has commits that the other lacks).

"The remote's `issues` branch is the one master copy of the issues", and
nothing is ever pushed with force: not the issues, not their mocks, not
the code.

### Diagram

**The project's repository.**
States: `checkout::IssuesClone`, `checkout::Mocks`,
`checkout::DevelopmentBranch`, `release::Release`. Transitions:
`checkout::Transition`, `release::Transition`.
Machines 3 and 4 are in it. The box "a checkout, against its remotes" is
machine 3, with its three parts. The other box is machine 4, a release,
which takes what the development branch has to the release branch ("4. A
release" has its states and its transitions). With `issues.remote:
none`, the issues directory stays in step, and an issue's mocks stay at
"no mocks"; with `development.remote: none`, the development branch
stays in step. No arrow leaves the development branch's "diverged":
finding 1.

```mermaid
stateDiagram-v2
    Checkout : a checkout, against its remotes
    state Checkout {
        IssuesClone : the issues directory, on the branch issues
        state IssuesClone {
            IssuesClone_InStep : in step
            IssuesClone_Ahead : ahead
            IssuesClone_RebaseStopped : rebase stopped
            [*] --> IssuesClone_InStep
            IssuesClone_InStep --> IssuesClone_Ahead: CommitPersonsChanges
            IssuesClone_InStep --> IssuesClone_Ahead: CommitIssueFile
            IssuesClone_InStep --> IssuesClone_InStep: PullIssues done
            IssuesClone_Ahead --> IssuesClone_RebaseStopped: PullIssues conflict
            IssuesClone_RebaseStopped --> IssuesClone_Ahead: AbortRebase
            IssuesClone_RebaseStopped --> IssuesClone_InStep: SkipRebase
            IssuesClone_Ahead --> IssuesClone_InStep: TakeBackAssignment
            IssuesClone_Ahead --> IssuesClone_InStep: PushIssues accepted
            IssuesClone_Ahead --> IssuesClone_Ahead: PullIssues done, PushIssues refused
        }
        Mocks : the mocks of one issue
        state Mocks {
            Mocks_NoMocks : no mocks
            Mocks_Ahead : ahead
            Mocks_InStep : in step
            Mocks_Behind : behind
            Mocks_Diverged : diverged
            [*] --> Mocks_NoMocks
            Mocks_NoMocks --> Mocks_Ahead: ReconcileMocks committed
            Mocks_InStep --> Mocks_Ahead: ReconcileMocks committed
            Mocks_Ahead --> Mocks_InStep: PushMocks accepted
            Mocks_Ahead --> Mocks_Ahead: PushMocks refused
            Mocks_NoMocks --> Mocks_Behind: FetchMocks newer
            Mocks_InStep --> Mocks_Behind: FetchMocks newer
            Mocks_Behind --> Mocks_InStep: ReconcileMocks updated
            Mocks_Ahead --> Mocks_Diverged: FetchMocks newer
            Mocks_Diverged --> Mocks_InStep: SettleMocks
            Mocks_InStep --> Mocks_NoMocks: DeleteMocks
            Mocks_InStep --> Mocks_NoMocks: ReconcileMocks removed
        }
        DevelopmentBranch : the development branch
        state DevelopmentBranch {
            DevelopmentBranch_InStep : in step
            DevelopmentBranch_Ahead : ahead
            DevelopmentBranch_Diverged : diverged
            [*] --> DevelopmentBranch_InStep
            DevelopmentBranch_InStep --> DevelopmentBranch_InStep: PullDevelopment
            DevelopmentBranch_InStep --> DevelopmentBranch_Ahead: MergeIssueBranch
            DevelopmentBranch_InStep --> DevelopmentBranch_Ahead: CommitWorkflowFiles
            DevelopmentBranch_Ahead --> DevelopmentBranch_InStep: PushDevelopment accepted
            DevelopmentBranch_Ahead --> DevelopmentBranch_Diverged: PushDevelopment refused
        }
    }
    Release : a release, from the development branch to the release branch
    state Release {
        Release_Idle : idle
        Release_Asked : asked
        Release_Cut : cut
        [*] --> Release_Idle
        Release_Idle --> Release_Asked: Ask
        Release_Asked --> Release_Cut: Cut
        Release_Cut --> Release_Idle: Push
    }
```

### Who may do what in a checkout

In the issues directory: the checkout's person (`make issues-pull`,
`make issues-push`, `issues.py assign --sync`), and their Agent, each
command plain and on its own, since a sandbox lets only that through.
Never a subagent, which has no issue files. Everyone fetches every
issue's mocks, and only the side of an issue's Owner publishes them. On
the development branch: the Agent's main session, which "stays in the
main checkout" and never leaves the development branch. `issues.py
list`, `make watch` and `issues.py log` read local files only: nothing
else pulls or pushes.

### Transitions

- **`CommitPersonsChanges`: everything its person changed is
  committed.**
  - *Who:* the person's Agent, first in a round and at every look; or
    the person, with `make issues-push`.
  - *When:* in step, or ahead. Not while a rebase is stopped
    **(script)**.
  - *Changes:* one commit of every changed, new and deleted file of the
    issues directory, "whatever each file's status", named for whose
    changes and which files. It leaves out the file of a locked issue,
    which its Agent commits at its hand-off. With nothing to commit, it
    says so. So "Everything its person wrote is published at the start
    of every round, half written or not".
  - *Today:* `workflow.py commit`.
  - *From:* "A round", steps 1 and 2; "The script, and locks".
- **`CommitIssueFile`: one issue's file is committed.**
  - *Who:* an Agent, for the file of an issue that it released, asked
    about or answered; and `issues.py assign` and `issues.py close`,
    which make this commit themselves.
  - *When:* in step, or ahead. Not while a rebase is stopped **(rule)**.
  - *Guard:* staged by name, "never all of `open/` at once" **(rule)**:
    its person may be writing in another issue, and that is theirs to
    publish.
  - *Changes:* a commit of just that file; the directory is ahead.
  - *Today:* `git -C issues add <file>`, then `git -C issues commit`.
  - *From:* "Where the issues live"; "A round", step 2.
- **`PullIssues`: the issues are pulled.**
  - *Who:* an Agent, as three plain commands (`cd issues`, the pull, `cd
    ..`); or the person, with `make issues-pull`, which goes on to
    `FetchMocks` and `ReconcileMocks`.
  - *When:* in step, or ahead. A round commits its person's changes
    first, so that a conflict stops on a commit (finding 17: `make
    issues-pull` doesn't).
  - *Changes:* what others pushed is in the directory, and this
    checkout's own unpushed commits are moved on top of it. What isn't
    committed (a held issue's file) is set aside and put back. On a
    conflict between two commits, the rebase stops. For want of a
    network: nothing, "the Agent says so and goes on".
  - *Today:* `git pull --rebase --autostash origin issues`.
  - *Settings:* `issues.remote: none`: skipped.
  - *From:* "Where the issues live"; "A round", step 1.
- **`AbortRebase`: a stopped pull is undone.**
  - *Who:* the Agent.
  - *When:* rebase stopped.
  - *Changes:* the directory is as it was before the pull, ahead, with
    its person's text whole in its commit. The Agent "changes nothing
    more, and tells its person which file it is" (finding 11: what
    then).
  - *Today:* `git -C issues rebase --abort`.
  - *From:* "Where the issues live".
- **`SkipRebase` and `TakeBackAssignment`: an assignment that lost a
  race is dropped.**
  - *Who:* the Agent that assigned (`issues.py assign --sync` does the
    same for a person).
  - *When:* `SkipRebase`: the pull after a refused push stopped on a
    conflict in the assigned issue's own file. `TakeBackAssignment`: the
    pull ended with the issue in two folders (`issues.py list` marks it
    `duplicate name`).
  - *Changes:* this checkout's assignment is gone: "they took the same
    issue, and it is theirs". The Agent tells its person who has the
    issue.
  - *Today:* `git -C issues rebase --skip`; `git -C issues reset --keep
    HEAD~1`.
  - *From:* "Assignment".
- **`PushIssues`: the issues are pushed.**
  - *Who:* an Agent, as plain commands; or the person, with `make
    issues-push`, which pushes their issues' mocks with it (`PushMocks`).
  - *When:* ahead: "it is run when `commit` made one, or when the folder
    is ahead of the remote for another reason, such as an earlier push
    that failed". After a round's commit, and after every hand-off,
    `Assign`, `Ask`, `Answer` and `Close`.
  - *Changes:* accepted: in step. Refused: "someone else pushed first:
    pull, and push again". For want of a network: still ahead, and the
    next round's push publishes it.
  - *Today:* `git push origin issues`.
  - *Settings:* `issues.remote: none`: skipped.
  - *From:* "Where the issues live"; "A round", steps 1 and 6.
- **`FetchMocks`: every issue's mocks are fetched.**
  - *Who:* an Agent, as a plain command in the issues directory, after
    the pull; or the person, with `make issues-pull`.
  - *When:* any state: in a round's first step, and at every look.
  - *Changes:* `refs/fetched-mocks/<issue>` says what the remote has, for
    every issue, and those that were deleted there are forgotten. An
    issue whose mocks someone published is behind; one that this
    checkout has published too, without the other's, is diverged. Only
    this brings the mocks: their ref "is no branch: an ordinary clone or
    pull doesn't bring it". For want of a network: nothing, "the Agent
    says so and goes on".
  - *Today:* `git fetch --prune origin
    '+refs/mocks/*:refs/fetched-mocks/*'`.
  - *Settings:* `issues.remote: none`: skipped.
  - *From:* "Copies for review"; "A round", step 1.
- **`ReconcileMocks`: the folders and the refs are brought into step.**
  - *Who:* as `FetchMocks`. An Agent runs it after the fetch, and at a
    hand-off, before the push.
  - *When:* any state.
  - *Guard:* it commits the folder of its person's issue, and of no one
    else's **(script)**, by the checkout's `ME.md`: "Only the side of an
    issue's Owner publishes". It writes over no folder that has changes
    of its own **(script)**.
  - *Changes:* for every issue at once, one of:
    - closed: its folder is removed, "unless it has something that was
      never published", and its ref here; the deletion of the published
      ref is printed, if the remote still has it;
    - open, and behind: the folder is updated to the mocks that were
      fetched, and is in step. A folder that "has changes of its own" is
      left, and stays behind until its person removes it, or moves it
      elsewhere;
    - open and its person's, with nothing newer fetched: a folder that
      has changed is committed, "on top of the last publication", and is
      ahead; the push is printed;
    - open and someone else's, with a folder that has changed: nothing,
      and the changes "stay on this machine";
    - diverged: nothing. It says so, and gives the command that settles
      it (`SettleMocks`).

    It "neither fetches nor pushes, and never touches the issues
    directory's index or branch".
  - *Today:* `workflow.py mocks`, from the project's root. (`issues.py
    mocks --refs` does the same, and prints only the refs to push, for
    `make issues-push`.)
  - *Settings:* `issues.remote: none`: "it says so and does nothing".
  - *From:* "The script, and locks"; "Copies for review".
- **`PushMocks`: an issue's mocks are published.**
  - *Who:* the side of the issue's Owner: their Agent, at every hand-off,
    and in a round's first step for a push that is still left; or the
    Owner, with `make issues-push`.
  - *When:* ahead.
  - *Guard:* the issue is the checkout's person's **(rule)**: `issues.py
    mocks` names only their issues' refs, and nothing checks the push
    itself. Never with force **(rule)**.
  - *Changes:* accepted: in step. Refused: another checkout of the
    Owner's published first; it stays ahead, and the next fetch shows
    that the two have diverged. For want of a network: still ahead, and
    the next round's `issues.py mocks` prints the push again.
  - *Today:* `git push origin refs/mocks/<issue>`; at a hand-off, as one
    command with the branch: `git push origin issues refs/mocks/<issue>`.
  - *Settings:* `issues.remote: none`: skipped.
  - *From:* "A round", steps 1 and 6; "Copies for review".
- **`SettleMocks`: two publications are put in order, by hand.**
  - *Who:* the checkout's person, or their Agent when told: `issues.py
    mocks` changes nothing, and leaves it to its person.
  - *When:* diverged.
  - *Changes:* "the folder is put right by hand, and the command that it
    is given makes the next publication go on top of the first". This
    checkout's ref is then the remote's, and the next `ReconcileMocks`
    commits the folder on top of it.
  - *Today:* by hand; then `git -C issues update-ref refs/mocks/<issue>
    refs/fetched-mocks/<issue>`, which `issues.py mocks` prints.
  - *From:* "Copies for review".
- **`DeleteMocks`: machine 1's `Close`, as the issue's mocks see it.**
  - *Who:* whoever closes the issue: the Owner's Agent, or the Owner.
  - *When:* any state, at the issue's `Close`.
  - *Guard:* `Close`'s. And the published ref is deleted after the push
    of the `issues` branch **(rule)**: "The branch goes first, so that
    whoever pulls in between finds the issue closed, and doesn't publish
    its mocks again."
  - *Changes:* the folder and the ref here are removed, by `issues.py
    close`; the published ref is deleted, if the issue had mocks; and
    "nothing else has those commits, so git gives their space back in
    time". Everyone else's folder goes at their next `ReconcileMocks`.
  - *Today:* `issues.py close <issue>` (machine 1's `Close`), then `git
    push origin --delete refs/mocks/<issue>`, in the issues directory.
  - *Settings:* `issues.remote: none`: nothing is deleted on a remote.
  - *From:* "Closing an issue", step 2; "Copies for review".
- **`PullDevelopment`: the code is pulled.**
  - *Who:* the Agent's main session.
  - *When:* in step, or ahead: last in a round's first step, and first
    in a merge. It "is always a fast-forward: the main checkout has no
    commits of its own". From *diverged* it fails **(script)**: finding
    1.
  - *Changes:* the development branch has what others merged.
  - *Today:* `git pull --ff-only <remote> <development branch>`.
  - *Settings:* `development.remote: none`: skipped.
  - *From:* "A round", step 1; "Merging into the development branch".
- **`MergeIssueBranch`: machine 2's `Merge`, as the development branch
  sees it.**
  - *Who:* the Agent's main session.
  - *When:* in step; or ahead, when an earlier merge isn't pushed yet
    (nothing says that a merge waits for it). Not while diverged
    **(rule)**.
  - *Guard:* `Merge`'s.
  - *Changes:* the development branch is ahead, by the issue's commits.
  - *Today:* `git merge --ff-only issue/<issue>`.
  - *Settings:* `development.remote: none`: it stays in step, with
    nothing to be ahead of.
  - *From:* "Merging into the development branch", step 3.
- **`CommitWorkflowFiles`: a new version of the skill changes files on
  the development branch.**
  - *Who:* the Agent's main session.
  - *Guard:* its person has said yes to those changes, shown in the
    Agent's reply **(rule)**: "the development branch is everyone's, and
    this is the one change to it that has no issue to ask for a merge
    in".
  - *Changes:* a commit on the development branch, in the main checkout,
    of `COLLABORATION.md`'s part one or the `Makefile`'s targets; then
    `PushDevelopment` (finding 15).
  - *Today:* by hand, with `git commit`.
  - *From:* "Keeping this skill current".
- **`PushDevelopment`: the development branch is pushed.**
  - *Who:* the Agent's main session.
  - *When:* ahead: after `MergeIssueBranch`, or `CommitWorkflowFiles`.
    "Nothing else is pushed: the development branch only by a merge that
    a person asked for".
  - *Changes:* accepted: in step. Refused: diverged, "someone merged
    first: back to 1", which can't be done as written (finding 1). For
    want of a network: still ahead (finding 11).
  - *Today:* `git push <remote> <development branch>`.
  - *Settings:* `development.remote: none`: skipped.
  - *From:* "Merging into the development branch", step 3; "A round",
    step 6.

## 4. A release

Where a project has a release branch apart from its development branch,
work reaches it only with a release. "How a release is cut is the
project's own", and the workflow has three rules for it, so this machine
is small. In the crate: `release.rs`.

### Its state

`release::Release`: *idle* (no release is asked for: the release branch
has the latest one, and the development branch gathers what the next
will have); *asked* (a person has asked for one); *cut* (the project's
steps are done in the checkout, and nothing is pushed yet).

### Transitions

- **`Ask`: a person asks for a release.**
  - *Who:* a person. Which person is the project's own. Never an Agent
    on its own.
  - *When:* idle.
  - *Guard:* "A release is cut only when a person asks for that
    release. "Merge" in an issue asks for the merge into the
    development branch, and never for more" **(rule)**.
  - *Changes:* a release is asked for.
  - *Today:* in words, to the Agent.
- **`Cut`: the project's release procedure is carried out.**
  - *Who:* the Agent; what changes on the release branch is done "by a
    subagent in a temporary worktree".
  - *When:* asked.
  - *Guard:* "The main checkout doesn't leave the development branch for
    it" **(rule)**. "No issue's branch is made from the release branch,
    nor merged into it" **(rule)**.
  - *Changes:* what the project's steps say: the issues directory's
    `README.md` has them, or says where they are written. In this
    repository (`CLAUDE.md`, "Releases"): a release commit on `dev` that
    gives the changelog's "Unreleased" entries a version, then the tests
    at that commit.
  - *Today:* the project's steps.
- **`Push`: the release is pushed.**
  - *Who:* the Agent's main session.
  - *When:* cut.
  - *Guard:* "a release branch only by a release that a person asked
    for" **(rule)**.
  - *Changes:* what the project's steps push: the release branch, a tag.
    In this repository: `git push origin dev`, then `git push origin
    dev:main`, a fast-forward of `main`, and no tag. The release is
    idle again.
  - *Today:* the project's steps.
  - *Settings:* `release.remote: none`: skipped.

*Settings,* for all three: where `release.branch` is `development.branch`
again, the project has no release branch apart, and none of the three is
made: "nothing here about a release branch applies". *From,* for all
three: "The development branch and the release branch"; "A round", step
6; "Merging into the development branch" (""Merge" stops at the
development branch").

### Diagram

A release is in the picture of the project's repository, under "3. A
checkout against its remotes": the box "a release, from the development
branch to the release branch".

## 5. A round

A round is what an Agent does when its person says "make progress on
issues". Every transition here is the Agent's main session's, and
nothing checks their order: it is the Agent's to keep. In the crate:
`round.rs`.

### Its state

`round::Round`: *start*; *skill updated* (the skill's checkout is
current, or the Agent goes on with it as it is); *skill checked* (the
settings are read, the round goes by the skill's text as the checkout
has it, and the project has applied its version); *synced* (its person's
changes committed, the issues pulled and pushed, the mocks brought in,
the code pulled); *triaged* (the Agent knows what is ready, and holds
nothing); *working* (it holds an issue, or `TODO.md`, or several);
*nothing ready* (a look found nothing); *reported*; and *stopped* (the
round ended before its work, because its person must do something
first).

### Diagram

**A round.**
States: `round::Round`. Transitions: `round::Transition`.
All of machine 5 is in it. A round is one thing in one state, so the
picture has no boxes inside boxes. `CheckSkill stops` is its outcome for
a new major version, or a project whose version is newer than the
skill's; the two `conflict` arrows are a pull of the issues that stops
on a conflict (finding 11).

```mermaid
stateDiagram-v2
    Round_Start : start
    Round_SkillUpdated : skill updated
    Round_SkillChecked : skill checked
    Round_Synced : synced
    Round_Triaged : triaged
    Round_Working : working
    Round_NothingReady : nothing ready
    Round_Reported : reported
    Round_Stopped : stopped
    [*] --> Round_Start
    Round_Start --> Round_SkillUpdated: UpdateSkill
    Round_Start --> Round_Stopped: FindNoIssuesDirectory
    Round_SkillUpdated --> Round_Stopped: FindNoIssuesDirectory
    Round_SkillUpdated --> Round_SkillChecked: CheckSkill
    Round_SkillUpdated --> Round_Stopped: CheckSkill stops
    Round_SkillChecked --> Round_Synced: Synchronize
    Round_SkillChecked --> Round_Stopped: Synchronize conflict
    Round_Synced --> Round_Triaged: Triage
    Round_Synced --> Round_NothingReady: Triage
    Round_Triaged --> Round_Working: TakeNext
    Round_Working --> Round_Working: TakeNext, HandOff, LookAgain
    Round_Working --> Round_Triaged: HandOff
    Round_Triaged --> Round_Synced: LookAgain
    Round_Triaged --> Round_Stopped: LookAgain conflict
    Round_NothingReady --> Round_Reported: Report
    Round_Reported --> [*]
    Round_Stopped --> [*]
```

### Transitions

- **`FindNoIssuesDirectory`: there is nothing to work in.**
  - *When:* start, or skill updated (before the settings are read: they
    are in the issues directory), and the checkout has no issues
    directory, or one with no `.git` of its own.
  - *Changes:* the Agent asks its person to run `sh
    <checkout>/issues-setup.sh` in their own terminal, "and does nothing
    else": the round is stopped.
  - *From:* "Where the issues live".
- **`UpdateSkill`: the skill's checkout is updated.** This entry is the
  one place where this file says how the skill's checkout is made
  current: every other mention of it points here.
  - *When:* start: first in every round, and once in a round. A look
    doesn't repeat it (`LookAgain`).
  - *Guard:* for a clone: "The Agent pulls only if `pwd` prints the
    checkout's path" **(rule)**, since "where the `cd` didn't carry
    over, the shell is still in the project, whose own branch the pull
    would move".
  - *Changes:* the checkout is at the latest commit of the branch that
    it tracks. "That the clone is up to date already is the usual
    result". Where the update can't be run (the `cd` didn't carry over,
    or the command is blocked), or fails (offline, say), "the Agent goes
    on with the checkout as it is, and says so in its report, once in a
    session, with the setting that would allow it", and "doesn't try
    another form". The round is at skill updated either way. A submodule
    that moved is committed on the development branch (finding 15).
  - *Today:* by `skill.kind`, below.
  - *Settings:* `skill.kind: clone` or `link`: `cd <checkout>`, `pwd`,
    `git pull --ff-only`, then `cd` back to the project, "each a call of
    its own". `skill.kind: submodule`: `git submodule update --remote
    <checkout>`, from the project's root; and if the checkout moved,
    `git add <checkout>` and a commit. `skill.updated-by` changes
    nothing: "The Agent pulls at the start of a round whether or not the
    hook's line is in context." These settings are in `config.yaml`, and
    step 1 has the update "before the project's settings are read":
    finding 20.
  - *From:* "Keeping this skill current"; "A round", step 1.
- **`CheckSkill`: the round goes by the skill's text as the checkout has
  it, and the project has applied its version.**
  - *When:* skill updated. Once in a round.
  - *Changes:* three things, in order.
    1. **The text.** "A session may have this skill's old text." The
       Agent reads the version at the top of `SKILL.md` in the checkout,
       "the file, not the text that the session loaded", and compares it
       with the version of the text that it last read in the session.
       "If the file's version is the newer," it "reads the whole of
       `SKILL.md` again, from the file, before it does anything else in
       the round". "The round then goes by the file. So the file is read
       again once for each new version, and not once a round."
    2. **The settings.** It reads the project's `config.yaml` "and, if
       there is one, the issues directory's `README.md`".
    3. **The versions.** It compares the file's version with the
       project's `workflow-version`:
       - the same: nothing;
       - the skill's is newer, and changes nothing on the development
         branch: the Agent applies `CHANGELOG.md`, sets the project's
         version, commits and pushes that in the issues directory, and
         tells its person;
       - the skill's is newer, and changes files on the development
         branch: the Agent shows its person those changes, and applies
         the version once they say yes (`CommitWorkflowFiles` and
         `PushDevelopment`, in machine 3); "until then the round goes on
         with the project as it is";
       - a new major version: the Agent shows its person the migration
         before applying it, "and does nothing else in that round":
         stopped;
       - the project's is newer: "the Agent updates the skill before
         doing anything else, and stops if it can't". The round has
         updated it already, or found that it can't (`UpdateSkill`), so
         in the model the round is stopped, and the Agent tells its
         person that this checkout of the skill is behind the project.
  - *Today:* by hand. `issues.py config` checks the project's settings,
    and prints them.
  - *From:* "Keeping this skill current"; "A round", step 1.
- **`Synchronize`: step 1's commands.**
  - *When:* skill checked.
  - *Changes:* in order, each a plain command of its own:
    `CommitPersonsChanges`, `PullIssues`, `PushIssues`, `FetchMocks`,
    `ReconcileMocks`, the `PushMocks` and the deletions that it printed
    as still to do, and `PullDevelopment` (machine 3). A failure for
    want of a network: "the Agent says so and goes on". A pull that
    stops on a conflict: `AbortRebase`, and in the model the round is
    stopped (finding 11).
  - *Today:* `workflow.py commit`; `cd issues`; `git pull --rebase
    --autostash origin issues`; `git push origin issues`; `git fetch
    --prune origin '+refs/mocks/*:refs/fetched-mocks/*'`; `cd ..`;
    `workflow.py mocks`; `git pull --ff-only <remote> <development
    branch>`.
  - *Settings:* `issues.remote: none`: `workflow.py commit` alone, of
    all but the last. `development.remote: none`: the last is skipped.
  - *From:* "A round", step 1.
- **`Triage`: what is ready.**
  - *When:* synced.
  - *Changes:* nothing. The Agent reads the list, "before reading any
    issue": this round's work is `TODO.md` and its person's issues that
    are "Ready for Agent" (or an "Agent Working" that may be stale), and
    not marked "awaiting response". "The rest [...] aren't opened,
    beyond checking a blocked issue's blockers" (and `Unblock`, for one
    whose blockers have all closed). "Issues assigned to other people,
    and unassigned ones, are no part of a round." With something ready,
    the round is triaged; with nothing, nothing ready.
  - *Today:* `issues.py list --mine`.
  - *From:* "A round", step 2.
- **`TakeNext`: the Agent takes what it works on next.**
  - *When:* triaged, or working: "An issue is taken when its work
    starts, not all of a round's issues at once", but an Agent may hold
    several (`TODO.md` and the new issue it is writing; issues whose
    subagents work side by side).
  - *Guard:* `TODO.md` first, if it is ready; then "one whose response
    asks for a merge comes first"; then "blockers first, then by how
    much each unblocks, unless the Owner has said otherwise". A new
    issue (from an item of `TODO.md`, or from work found along the way)
    is made while the Agent holds what it came from.
  - *Changes:* machine 1's `Take`, or its `New` as "Agent Working". The
    round is working: from here the Agent reads the issue's last
    response, does what is ready (through subagents, on the issue's
    branch: machine 2), and appends what was done.
  - *Today:* `issues.py take <issue>`; `issues.py new <issue> --status
    working [--parent <issue>]`.
  - *From:* "A round", steps 3, 4, 5 and 7.
- **`HandOff`: the Agent lets go of an issue, and publishes it.**
  - *When:* working.
  - *Guard:* "Ready for Owner" whenever the Agent is done with it for
    now; an issue with questions "isn't worked on in the round that
    asked them", but the Agent keeps working "on everything it doesn't
    affect" before it hands the issue over.
  - *Changes:* in order: the copies for review are put in
    `mocks/<issue>/`, from the branch's commits; machine 1's `Release`;
    machine 3's `CommitIssueFile` and `ReconcileMocks`, then its
    `PushIssues` and `PushMocks` as one push; and machine 2's `Push`:
    "If the issue's branch has new commits, that branch is pushed too".
    `TODO.md` is released, and nothing else. The round is triaged again
    when the Agent holds nothing more.
  - *Today:* `git show issue/<issue>:<path> >
    issues/mocks/<issue>/<name>`; `issues.py release <issue> owner`;
    `git -C issues add <file>`; `git -C issues commit`; `workflow.py
    mocks`; `git push origin issues refs/mocks/<issue>`; `git push
    <remote> issue/<issue>`.
  - *Settings:* `issues.remote: none`: committed, not pushed, and the
    copies stay in their folder. `development.remote: none`: the branch
    isn't pushed.
  - *From:* "A round", steps 5 and 6; "Copies for review".
- **`LookAgain`: step 1's commands again, and the triage.**
  - *When:* triaged, with nothing left of the last triage and no
    subagent still working; or working, when the Agent "has nothing to
    do but wait for a subagent".
  - *Guard:* "The Agent doesn't wait for its person: it looks once when
    its work is done, and doesn't poll."
  - *Changes:* as `Synchronize`, and the round is synced again: `Triage`
    follows. (While it waits for a subagent, the look has the triage in
    it, and the round stays working.) It is step 1's commands "of the
    issues, the mocks and the code, and not the update of this skill's
    checkout, which is done once in a round": no `UpdateSkill`, and no
    `CheckSkill`. "If `TODO.md` or an issue of its person's is ready,
    the round goes on with it".
  - *From:* "A round", step 8.
- **`Report`: the round ends.**
  - *When:* nothing ready: "The round ends when a look finds nothing
    ready."
  - *Changes:* "The Agent reports once, at the end, on all that the
    round did, and says in a line what it picked up along the way."
  - *From:* "A round", step 8.

## How the machines constrain each other

- **Work on a branch needs its issue held.** A subagent is started, and
  so `Create`, `Commit` and `MergeDevelopmentIn` are made, only after
  the issue's `Take`: "Taking an issue is the first thing an Agent does
  when it starts on it: before it [...] starts a subagent". A subagent
  has no issue files: its brief carries what it needs from the issue,
  and the main session writes what it reports.
- **A hand-off is three machines' transitions, in order:** the issue's
  `Release` to its Owner; the checkout's `CommitIssueFile`,
  `ReconcileMocks`, `PushIssues` and `PushMocks`; and the branch's
  `Push`, if it has new commits. A round has them as `HandOff`. "Nothing
  else is pushed."
- **An issue's mocks go by the issue.** `ReconcileMocks` reads what
  machine 1 says of every issue, after the pull, "which says which
  issues are open and whose they are": it publishes for its person's
  issues only, and removes a closed issue's folder. So the mocks are
  published at a hand-off (`PushMocks`), by the Owner's side, and are
  gone once the issue is closed (`DeleteMocks`).
- **Whoever commits what in the issues directory is decided by the
  lock.** `CommitPersonsChanges` takes every changed file but those of
  held issues; a held issue's file is committed by its Agent, by name,
  when it lets go. So an Agent's change is never in its person's commit,
  nor its person's half-written text in an Agent's.
- **A merge needs three things, from three machines:**
  1. a person's "merge" (or "close"), written in the issue's response
     block (`WriteAnswer`), and the issue handed to the Agent (`Tick`,
     or `Answer`) and taken (`Take`);
  2. the branch containing the development branch as it is after the
     pull (`PullDevelopment`, then `MergeDevelopmentIn` if it moved);
  3. the full checks passed on exactly that commit (`RunFullChecks`).

  Then the branch's `Merge` is the checkout's `MergeIssueBranch` and
  `PushDevelopment`. "Merge" stops at the development branch: it never
  makes a release's `Ask`.
- **A close needs the branch merged, or no branch.** `Close` is refused
  while the branch is in progress, checked or merge requested: "close"
  asks for the merge too, and the merge comes first. After `Close`: the
  checkout's `PushIssues`, and only then its `DeleteMocks`; the branch's
  `Delete`; and the `Unblock` of every issue whose `Agent Blocked On:`
  line named this one and names no other open issue.
- **Assigning is the checkout's sync around the issue's `Assign`:**
  `PullIssues`, `Assign` (which is a `CommitIssueFile`), `PushIssues`,
  "and only then work". A lost race is settled in the checkout
  (`SkipRebase`, `TakeBackAssignment`), and the issue is the other
  person's.
- **A round's order:** `UpdateSkill`; `CheckSkill`; `Synchronize`;
  `Triage`; then, one at a time, `TakeNext`, the work, `HandOff`
  (`TODO.md` first, then an issue that asks for a merge, then the rest);
  `LookAgain` until a triage finds nothing; `Report`. An Agent never
  works on an issue that it hasn't taken, and never changes one that it
  has released.
- **A release is outside every round's order.** It is asked for by
  itself, and takes whatever the development branch has when it is cut.

## Where the prose is silent, or disagrees with itself

Each finding has the place, what it says or leaves out, how the model
treats it for now, and a question for David with the answer I would
recommend. In the crate, a comment `FINDING <n>` marks each spot.

**David has answered findings 1 to 19: "Yes to all" (2026-12-31).** The
recommended answers are accepted. Each becomes a change of the workflow,
made by an issue of its own; and a finding is struck from this file, and
its marks from the model, when its change is merged. Until then the
model treats each as it says here. Finding 20 came after the answer, and
is still a question.

1. **A refused push of the development branch has no way back.**
   - *Place:* "Merging into the development branch", step 3: "If the
     push is refused, someone merged first: back to 1."
   - *What it says:* by then the local development branch has moved to
     the issue's branch (`git merge --ff-only`). After a refused push,
     it and the remote's branch have each commits that the other lacks,
     and step 1, `git pull --ff-only`, fails: "Not possible to
     fast-forward" (tried in a scratch repository). No command of the
     text leaves this state. The two that would are not in it: a merge
     commit made on the development branch, which would be a commit
     that the checks never ran on, and a `git reset` of the branch to
     where it was.
   - *The model:* `checkout::DevelopmentBranch::Diverged`, which
     `PushDevelopment` enters when refused, and nothing leaves.
   - *Question:* what does an Agent do after a refused push of the
     development branch? Recommended: never get there. Push before
     moving the local branch: `git push <remote>
     issue/<issue>:<development branch>`, which the remote takes as a
     fast-forward or refuses; only once it is taken, `git merge
     --ff-only issue/<issue>`. A refusal then leaves nothing to undo:
     pull, merge the development branch into the issue's, run the
     checks, and try again.
2. **`issues.py` doesn't check who runs a command, nor who holds a
   lock.**
   - *Place:* `issues.py`'s `release`, `open` and `shut`
     (`set_writable`), `drop`, `unblock`, `close` and `assign`, against
     "The script, and locks" and "Assignment".
   - *What it says:* `take`, `ask` and `answer` check that the issue is
     the checkout's person's (or that the block names them). The others
     check nothing of the kind. `release` sets the status of any issue,
     locked or not ("wasn't locked; its status is set"), so it is a way
     to tick any box in any issue, one that is "Ready for Owner" or
     someone else's included. `open` and `shut` change any file, `drop`
     removes any lock, `unblock` and `close` work on anyone's issue, and
     `assign` moves anyone's. A lock records who took it (a job's name,
     or a process id), and nothing compares it: a second session of the
     same person can release what the first holds.
   - *The model:* the guards as `SKILL.md` has them (the Owner's Agent,
     holding the lock), marked as rules that nothing enforces.
   - *Question:* should the script enforce them? Recommended: yes for
     whose the issue is, as `take` does, in `release`, `open`, `shut`,
     `unblock`, `drop` and `close`; and `release` refuses an issue that
     isn't locked. Not for which session holds the lock: a session
     can't prove who it is, and one that is resumed has another process
     id.
3. **What an Agent may do in an issue that isn't its person's.**
   - *Place:* "Passing an issue between people", step 2: "An Agent
     leaves another person's issue alone unless its person tells it
     otherwise"; "Assignment" ("Who writes in an issue").
   - *What it leaves out:* what "tells it otherwise" may cover. Writing
     its person's answer in the block that names them? Running
     `issues.py answer` for them (the script goes by `ME.md`, so it
     can)? Reading the issue at all? Its text is "instructions to an
     Agent", written by someone else, and the rule that guards against
     that (an issue from someone else reaches an Agent only once its
     Owner has ticked "Ready for Agent") doesn't cover a question put to
     its person in someone else's issue. Making an issue for someone
     else, or for no one, which the text allows without saying whether
     an Agent may? Reading another person's branch, for a merge review?
   - *The model:* when its person says so, an Agent may run `answer`,
     `ask` and `assign`, and make an issue for someone else. It never
     writes in a response block (`WriteAnswer` is the person's), and
     never takes, releases, unblocks, drops or closes another person's
     issue.
   - *Question:* what may a person tell their Agent to do in someone
     else's issue? Recommended: read it, and its branch; draft an
     answer in its reply, not in the file; and once its person has
     written in the block, run `answer` and publish it. Nothing else.
4. **Who may tick which box by hand.**
   - *Place:* "An issue": "the box can be set by anyone at any time",
     and the six statuses.
   - *What it leaves out:* the text gives the Owner three moves by
     hand: "Ready for Agent", "Paused" and back ("by ticking another
     box"), and, by implication, "Owner Blocked" for what isn't a person
     (a delivery), which `ask` doesn't do. It doesn't say from which
     boxes. May the Owner pause, or take back, an issue that is "Agent
     Blocked" (its `Agent Blocked On:` line stays), or a stale "Agent
     Working"? May an Agent ever tick by hand? May the Owner delete an
     empty block that names another person, to take a question back?
     (Only the block left for the Owner is mentioned.)
   - *The model:* `Tick` is the Owner's alone, never while an Agent
     holds the lock, from any box, to "Ready for Owner", "Ready for
     Agent", "Owner Blocked" or "Paused". `DeleteBlock` is for the block
     that names the Owner.
   - *Question:* is that the rule? Recommended: yes, said in "An issue"
     as a table of who sets each box; and the Owner may take a question
     back by deleting the other person's empty block.
5. **"Agent Blocked" and waiting for a person, at once.**
   - *Place:* "An issue" ("Only the Agent sets this; waiting for the
     Owner is "Ready for Owner" instead") against "The script, and
     locks" (`unblock`: "the issue was waiting for a person too").
   - *What it says:* the first reads as either one or the other. The
     second allows both, and so does `issues.py release <issue>
     blocked`, which doesn't refuse an empty response block. While an
     issue is both, `issues.py answer` on it ticks "Ready for Agent"
     whatever the box was, so an answered question makes a blocked
     issue ready with its blockers still open.
   - *The model:* both at once is allowed; `Unblock` then goes to
     "Ready for Owner" or "Owner Blocked", as the script does; `Answer`
     goes to "Ready for Agent" whatever the box was.
   - *Question:* may an issue be both? Recommended: yes (a question and
     a blocker are independent), and `answer` leaves the box of an
     "Agent Blocked" issue alone while its `Agent Blocked On:` line
     names an open issue.
6. **Unblocking: nothing looks at the blockers, and closing reaches
   into other people's issues.**
   - *Place:* `issues.py`'s `unblock` and `close` (`blocked_on`);
     "Closing an issue", step 4.
   - *What it says:* `unblock` is "for an "Agent Blocked" issue whose
     blockers have all closed", and doesn't check that they have. And
     after a close, step 4 has the issues blocked on it "become ready
     (`issues.py unblock`)": `close` prints the command for every open
     issue that names the closed one, other people's included. So
     Will's Agent, closing Will's issue, is told to tick "Ready for
     Agent" in David's, against "Who writes in an issue".
   - *The model:* `Unblock` is the Owner's Agent's, and needs the
     blockers closed, both as rules.
   - *Question:* who unblocks another person's issue? Recommended: its
     Owner's Agent only, at its next triage, which already checks
     blockers; `close` names other people's issues as news, not as a
     command; and `unblock` refuses while a blocker is open.
7. **When a branch is "checked".**
   - *Place:* "The project's settings" ("the full checks, which must
     pass before an issue closes"); "Merging into the development
     branch"; `full-checks.sh`.
   - *What it says:* three moments: before an issue closes; before a
     merge request and before the merge ("the checks have always run on
     exactly the commit that the development branch becomes"); and at
     every hand-off whose branch changed ("with the full checks' result
     in a line"). It doesn't say whether a hand-off may report checks
     that fail (work in progress must be able to), nor whether an issue
     with no branch needs them. "Passed on this commit" is recorded
     nowhere but in the Agent's sentence in the issue: `full-checks.sh`
     prints the commit and keeps logs, and writes no result. It checks
     out the branch as it is when it starts, so a subagent that is
     still committing moves the branch under it. And where a project has
     no steps (a `config.yaml` with no `checks`), a branch is checked
     without anything running.
   - *The model:* `Phase::Checked` is "`full-checks.sh` passed on the
     branch's last commit"; any new commit goes back to in progress;
     `RequestMerge` and `Merge` need it, and a hand-off doesn't.
   - *Question:* should the workflow record which commit passed?
     Recommended: yes. `full-checks.sh` writes the commit it passed on
     beside its logs, a merge compares it with the branch's head, and
     the rule is: the full checks pass on the commit that is merged, and
     a hand-off reports their result, pass or fail.
8. **Which releases are published, and what `release <issue> working`
   is for.**
   - *Place:* "A round", steps 5 and 6; "The script, and locks"
     (`release`, `unblock`).
   - *What it leaves out:* "Once an issue is released to its Owner, its
     file is committed [...] and both are pushed, the `issues` branch
     and the issue's mocks", and the file
     likewise after `assign`, `ask` and `answer`. Nothing is said for a
     release as "Ready for Agent" (a session that ends mid-issue), a
     release as "Agent Blocked", or `unblock`. Left uncommitted, such a
     change is taken by the next `issues.py commit` as its person's,
     which step 2 means to avoid, and until then nobody else sees it.
     (That a hand-off with no new commits on the branch pushes the
     issues alone *is* said.) And `release <issue> working` leaves
     "Agent Working" with no lock, which is what "Stale work" says a
     crash leaves: the text lists `working` and never says when it is
     used.
   - *The model:* only a release to the Owner has the commit and the
     push. `Release` as `working` is allowed, and gives stale work.
   - *Question:* is every change an Agent makes to an issue's file
     committed by name, and pushed, when it lets go? Recommended: yes,
     for every `release` and for `unblock`; and say what `release
     <issue> working` is for, or remove it.
9. **A lock at a session's end, and who may break one.**
   - *Place:* "The script, and locks" ("Stale work", `drop`); "A
     round", step 5.
   - *What it leaves out:* a session that ends in order releases what it
     holds as "Ready for Agent"; one that crashes leaves the lock, which
     "may be broken" when it is "older than a day" and its "branch has
     no recent commits". Who may break it isn't said (an Agent, at its
     triage? the Owner, with `drop`?), nor what "recent" is, nor what
     holds for an issue with no branch, nor what an Agent does with a
     younger lock that its person knows to be dead. `drop` checks
     neither age nor who. And a lock is "local to one machine": it
     doesn't keep apart one person's Agents in two checkouts, and
     "`ask`, `answer` and `assign` refuse a locked issue" holds only in
     the checkout that has the lock.
   - *The model:* `Drop` is the Owner's Agent's, for a lock that is
     stale by the text's two conditions. The lock is one checkout's.
   - *Question:* who may break a lock, and when? Recommended: the
     Owner's word always makes one stale ("drop it"); without it, an
     Agent breaks only a lock older than a day whose branch has no
     commit since the lock was made; `drop` checks the age unless
     forced.
10. **The no-remote variants, step by step.**
    - *Place:* "Where the issues live" ("Issues with no remote"); "The
      development branch and the release branch" (the remote: none).
    - *What it says:* with `issues.remote: none`, "wherever this file
      pulls or pushes the `issues` branch, that is skipped". The model
      skips: the pull and the push of a round's first step and of every
      look; the push of a hand-off, of an `ask`, an `answer` and a
      `close`; the pull and the push around an `assign`; the push of
      a new version's change to the issues directory; and, of an issue's
      mocks, the fetch, `issues.py mocks`, the push and the deletion on
      the remote. With
      `development.remote: none`, "Each command with `<remote>` in it
      is then skipped", and the text lists them: the pull of the
      development branch (step 1, and before a merge), its push after a
      merge, an issue's branch's push (at a hand-off, and after a
      merge) and its deletion on the remote. One push has no command
      with `<remote>` in the text, and so isn't in that list: that of a
      new version's changes to the development branch ("commits and
      pushes that"). The model skips it too.
    - *What it leaves out:* the two settings are independent, and one
      combination is odd: issues with a remote, so several people, and
      a development branch with none, so each person's code is their
      own. A "Merge request" then names a branch that nobody else can
      read, and `ask <person> merge review` asks for a review of
      nothing they have.
    - *The model:* the skips above, each as an `Effect::Skipped` with
      its setting.
    - *Question:* is `development.remote: none` meant for a project of
      more than one person? Recommended: say that it is for one person,
      or one machine, and otherwise leave the skips as they are.
11. **The order of the pulls and pushes when one fails.**
    - *Place:* "A round", steps 1 and 6; "Where the issues live";
      "Merging into the development branch".
    - *What it leaves out:* for want of a network, the Agent "says so
      and goes on", with what it has. Four cases have no rule. After a
      pull that stops on a conflict, the Agent "changes nothing more,
      and tells its person which file it is": whether the round stops
      isn't said, nor who settles the conflict, and until it is
      settled no hand-off can be pushed. At a hand-off, step 6 has the
      issue's file pushed first and the branch second, while a merge
      request has "the branch is pushed, and the hand-off ends with
      [...]": if the first push succeeds and the second fails, the
      others read a hand-off that names commits the remote lacks. A
      merge whose own pull or push fails for want of a network: is the
      merge made locally, to be pushed later (and perhaps refused:
      finding 1)? And a refused push of the issues is "pull, and push
      again", with no word on a pull that then conflicts.
    - *The model:* a conflict stops the round; a failure of the network
      changes nothing, and the round goes on; a merge's failed push
      leaves the development branch ahead.
    - *Question:* what is the order under failure? Recommended: a
      conflict in the issues stops the round, and the report says which
      file, and that its person merges it by hand; a hand-off pushes
      the branch first and the issue second; and no merge is made
      without its pull and its push, where the development branch has
      a remote.
12. **Assignment: who may move what, and what moves with it.**
    - *Place:* "Assignment"; `issues.py`'s `assign` and `new`.
    - *What it says:* the text has two moves: taking an unassigned
      issue, and giving one's own up. `issues.py assign <issue>
      <person>` moves any issue to anyone: an Owner passing theirs on,
      a person taking someone else's, a person handing an unassigned
      issue to a third. And the status box travels: an issue that is
      "Ready for Agent" is so for its new Owner's Agent, against "an
      issue that comes from someone else reaches an Agent only once its
      Owner has read it and ticked "Ready for Agent" themselves". And
      `issues.py new <issue> --unassigned --status agent` is accepted,
      where "Assignment" says an issue made in `open/unassigned/` is
      "never "Ready for Agent"" (the script refuses `--status agent`
      only with `--for`).
    - *The model:* anyone takes an unassigned issue; an Owner gives
      their own up, or passes it on; nobody moves someone else's. The
      box travels. `New` for no one as "Ready for Agent" is refused, as
      a rule.
    - *Question:* how does an issue change hands? Recommended: only
      from unassigned, or by its Owner; an issue assigned to someone
      other than the one who runs `assign` becomes "Ready for Owner";
      and `new --unassigned --status agent` is refused.
13. **Closing: who asks, from which box, and the ways the text doesn't
    have.**
    - *Place:* "Closing an issue"; "Splitting"; "The script, and locks"
      (`drop`, `log`).
    - *What it says:* "Only when the Owner asks", but "Splitting" has
      the Agent close an issue that it split, and a parent of
      sub-issues "when they have all closed", with no word of the
      Owner's. Nothing says which box a closing issue has, and
      `issues.py close` takes any. `drop` is "for a lock left behind,
      as by an issue closed by hand": closing by hand exists, with no
      rule. "Close" always asks for the merge of the branch's work, so
      an issue whose branch is not to be merged (an experiment that
      failed) can't be closed, and `git branch -d` refuses its branch.
      And `issues.py log` shows an issue "opened again if it goes back
      to `open/`": reopening is in the log, and nowhere else.
    - *The model:* `Close` is the Owner's Agent's when the Owner asked,
      or the Owner's own, from any box, and refused while the branch
      has unmerged work. Nothing reopens an issue.
    - *Question:* which of these does the workflow have? Recommended: a
      split's close needs the Owner's word like any other (the Agent
      proposes the split); the Owner can say "close, don't merge", and
      the branch then stays where it is; and reopening is the Owner's,
      by hand, or isn't done: say which.
14. **`ask`, by an Agent, changes an issue that is "Ready for Owner".**
    - *Place:* "An issue" ("The Agent never changes an issue in this
      state. So it is the last thing the Agent does with an issue")
      against "Passing an issue between people", step 1 ("An Agent that
      holds the issue's lock releases it first, as `owner`").
    - *What it says:* to ask another person, an Agent releases the
      issue to its Owner and then runs `ask`, which ticks "Owner
      Blocked" and appends a block: a change to an issue that is "Ready
      for Owner". Between the two commands the issue is its Owner's,
      who may be writing in it.
    - *The model:* `Ask` needs the lock free, and the Owner's Agent
      makes it when told.
    - *Question:* should `ask` take a held issue? Recommended: yes: it
      ticks "Owner Blocked", appends the block and removes the lock in
      one, so that the release stays the last thing.
15. **Pushes of the development branch that no merge asked for.**
    - *Place:* "A round", step 6 ("Nothing else is pushed: the
      development branch only by a merge that a person asked for"), and
      step 1 ("the main checkout has no commits of its own"), against
      "Keeping this skill current", and this repository's `CLAUDE.md`,
      "Releases".
    - *What it says:* two more things commit on the development branch,
      in the main checkout, and push it. A new version of the skill
      does, after its person's yes ("commits and pushes that"). So does
      a submodule's new commit ("the Agent commits it on the
      development branch"), for which no yes is asked and no push is
      mentioned. And a project's release procedure may: this
      repository's commits the release on `dev` and pushes `dev`.
    - *The model:* `CommitWorkflowFiles`, with its person's yes, then
      `PushDevelopment`; a release's steps are the project's.
    - *Question:* what may push the development branch? Recommended:
      say in step 6 that a version of the skill does (with a yes), and
      a release's own commit, where the project's procedure has one;
      and make a submodule's move wait for the same yes.
16. **A person's "merge": whose word, and for which commit.**
    - *Place:* "Merging into the development branch".
    - *What it leaves out:* "only when a person has asked for that
      merge, in the issue". When the Owner asked someone for a merge
      review, the reviewer writes "merge" in their block, the issue
      comes back "Ready for Owner", and the Owner ticks "Ready for
      Agent": is the reviewer's word enough, or must the Owner write
      "merge" too? And the word is given before step 2 merges the
      development branch in and runs the checks again, so it covers a
      commit that its writer hasn't seen. That is meant, for a
      mechanical merge. But if the checks then fail, or the merge
      conflicts, and a subagent fixes it with new commits, does the
      "merge" still stand?
    - *The model:* `Merge` takes one fact, `person_wrote_merge`,
      whoever wrote it and however the branch has moved since.
    - *Question:* whose word, and how long does it hold? Recommended:
      the Owner's "merge", or their tick after a reviewer's; it holds
      through merging the development branch in when the checks pass
      with no change of the Agent's, and any other new commit goes back
      to the Owner with a new merge request.
17. **`make issues-pull` pulls without committing first.**
    - *Place:* "A round", step 1, on why the commit comes before the
      pull; `Makefile`, `issues-pull`.
    - *What it says:* text that isn't committed is set aside by
      `--autostash`, and a conflict with it "would leave conflict
      markers in their file, with no rebase to abort and a pull that
      reports success". That is why a round commits first. `make
      issues-pull`, a person's own pull, is the pull with no commit
      before it (and then the mocks: `FetchMocks`, `ReconcileMocks`).
    - *The model:* `PullIssues` has no guard on what is uncommitted,
      for a person or for an Agent.
    - *Question:* should a person's pull commit first? Recommended:
      yes: `make issues-pull` runs `issues.py commit` before it pulls,
      as `make issues-push` does before it pushes.
18. **Stacked branches.**
    - *Place:* "Branches and worktrees" ("A branch that needs another
      issue's unmerged work"); "Closing an issue", step 4.
    - *What it leaves out:* two sentences. A stacked branch "merges
      after that issue has merged, with the development branch merged
      into it then"; and when the other issue *closes*, "the development
      branch is merged into the branches stacked on it". How the
      stacked issue waits isn't said (as "Agent Blocked" on the other?
      that ends at the other's close, not at its merge), nor whether it
      may ask for its merge before its base has merged (its diff
      against the development branch has the base's work in it), nor
      what happens when the base changes after a review, or is given
      up.
    - *The model:* `Base::AnotherIssuesBranch`, and `Merge` refused
      until the base has merged. Nothing else.
    - *Question:* how much of stacking does the workflow have?
      Recommended: a stacked issue asks for its merge only once its
      base has merged and the development branch is merged in; until
      then its hand-offs say what it is stacked on.
19. **`worktrees: per-issue`.**
    - *Place:* "Branches and worktrees", its last item.
    - *What it leaves out:* one sentence: "a project may keep one
      long-lived worktree per issue instead [...], and run the full
      checks there". Who commits there isn't said (the main session
      "never enters a worktree itself"), nor which of a subagent's
      rules hold (`git switch -` at the end can't), nor whether
      `full-checks.sh` is used, which builds its own checkout.
    - *The model:* the Owner's Agent and a subagent may both change the
      branch; `Create` is `git worktree add`; `Delete` removes the
      worktree, and no checks checkout.
    - *Question:* is this variant still wanted? Recommended: keep it
      only if a project uses it, and then give it what the temporary
      variant has: who works there, how the checks run, and what a
      close removes.
20. **A round's first step: the settings, the versions and the pull.**
    - *Place:* "A round", step 1; "Keeping this skill current".
    - *What it says:* step 1 updates the skill's checkout "before the
      project's settings are read", and the update goes "as the
      project's `skill.kind` and `skill.updated-by` say": by settings,
      which are in `config.yaml`, as is the checkout's path
      (`skill.checkout`). So the Agent has read them before the update
      after all. (And `skill.updated-by` says nothing of the update any
      more: a clone is pulled "whether or not a hook pulls it too".)
      Then the settings are read, and the skill's version is compared
      with the project's `workflow-version`, before the pull of the
      issues, which is what brings another person's change to
      `config.yaml`. So an Agent whose colleague's Agent applied a new
      version an hour ago finds the old `workflow-version` in its own
      checkout, and applies the version again: its commit then meets
      theirs at the pull, as the same change twice, or as a conflict.
      And "The project's version is newer" is seen a round late.
    - *The model:* `UpdateSkill` is given the settings as the checkout
      has them. `CheckSkill` comes before `Synchronize`, as the text
      orders them, and is given how the versions compare, as a fact.
    - *Question:* in what order does a round's first step read, update
      and pull? Recommended: the Agent reads `config.yaml` as the
      checkout has it, for `skill.kind` and `skill.checkout` alone;
      updates the skill; commits its person's changes and pulls the
      issues; and only then reads the settings and compares the
      versions.

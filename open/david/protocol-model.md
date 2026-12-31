[x] Ready for Owner
[ ] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[ ] Agent Blocked
[ ] Paused

Assigned: David
Parent: workflow-protocol

# protocol-model: the workflow as state machines, in `PROTOCOL.md` and a Rust model

## Claude, 2026-12-31 10:04: what this is, and what is decided; work starts

The first part of `workflow-protocol`, by the split that David agreed to there
(2026-12-31, "Sounds good."). From the request:

> I want to establish a somewhat formal "protocol" for how the workflow works,
> and what scripts are called when, who has permission to do what based on the
> protocol state, etc.
>
> I want this "protocol" to be parameterized by the various "options" we have
> for instantiating this skill, e.g., when there is no remote for the issues or
> development branch, we don't push, but if we do then we do. And things like
> locking issues should definitely show up in the protocol as well.
>
> I want this visualized with a protocol diagram, and then also encoded in some
> kind of formal protocol model, e.g., a Rust program that moves between
> "states" represented as an enum. This isn't a program that needs to be able to
> be executed, instead it's just for a human to read, but that is precise about
> state and transitions.

**What is made:** a document `PROTOCOL.md` (the prose and the diagrams) and a Rust model,
of the workflow *as it is* on `dev`. It changes no behavior. The gaps and contradictions
that it finds in today's prose come back here, each as a question for David.

**Decided, in `workflow-protocol` (David, 2026-12-31):**

- **The scope:** three state machines (an issue; an issue's branch; a checkout against its
  remotes), and releases too: "Yes, and include releases, even if it is just the one simple
  transition in the protocol."
- **The model compiles:** the full checks type-check it with `cargo check`, and run
  nothing. "Yes, (b) for now." Rust is thereby a dependency of this project's full checks,
  and of nothing that a user of the skill runs.
- **The diagrams are Mermaid,** in `PROTOCOL.md`, one per machine. "Yes, let's do Mermaid."
  A PDF of each goes in the mocks at a hand-off (how is asked in `workflow-protocol`).
- **The model's parameters are the settings of `config.yaml`,** as `config-yaml` has them
  (built, on its branch, not yet merged).

A subagent starts on the branch `issue/protocol-model` now.

## Claude, 2026-12-31 10:57: a first version, 19 findings, three questions

A document and a Rust model of the workflow **as it was at 2.12.0**, where the branch was
made. It changes no behavior. The branch is pushed; nothing is merged, and this is no
merge request yet (the questions below come first).

### What was made

- **`PROTOCOL.md`** (1,700 lines): for each machine, its states; each transition with who
  may make it, when, its guard, what it changes, what carries it out today, which setting
  changes it, and the section of `SKILL.md` it comes from; then its diagrams. Every guard
  is marked **(script)** when `issues.py` or git refuses the transition today, and
  **(rule)** when only `SKILL.md` says so and nothing checks it. Its last section is the
  findings.
- **`protocol/`**, a Rust crate with no dependency, 3,400 lines in a module for each
  machine: enums of states and of transitions, and for each machine a function `step(state,
  transition, config)` that gives the next state with its effects, or a refusal with its
  reason. Every `match` is exhaustive, with no catch-all arm. An effect is a value: "no
  remote: nothing is pushed" is `Skipped(GitPushIssues, IssuesHaveNoRemote)`.
- **A test that the two agree** (8 tests in `test_issues.py`): every state and every
  transition of the diagrams is in the model's enums and the other way round, and the
  findings marked in the model are the ones the document lists. It checks names, not
  arrows: that an arrow agrees with the function was checked by reading both, once.
- **`README.md`** and **`CHANGELOG.md`** (under `## Unreleased`: "What a project does:
  nothing").

**Five machines, not four.** Your four (an issue; an issue's branch; a checkout against its
remotes; a release), and a fifth, **a round**: the order of "make progress on issues" is a
rule about no single issue, branch or checkout, and two settings (`skill.kind`,
`skill.updated-by`) change nothing but a round's first step. An issue's state is four
parts that change on their own (the box, the assignment, the last response block, the
lock), each with a diagram of its own: 12 diagrams in all.

**The full checks,** on `2279a6d`: PASS tests (234, `OK (skipped=1)`), PASS model (`cargo
check`, with warnings made errors). The second step is new: I added it to
`issues/checks.sh`, as you allowed in `workflow-protocol` ("Yes, (b) for now"). It runs
only on a branch that has `protocol/`, so the other branches' checks are as they were.

### To look at it

In `issues/mocks/protocol-model/`, all from `2279a6d`:

- `PROTOCOL.md`: the branch's. GitHub draws its diagrams on the branch's page.
- `diagrams/`: each diagram as a PDF, named by the sentence that introduces it
  (`2-the-status-box-as-the-commands-move-it.pdf`), with its Mermaid source (`.mmd`), and
  the Graphviz source that the PDF is drawn from (`.dot`). They are drawn by Graphviz, so
  they are laid out differently from GitHub's. `mermaid_to_pdf.py`, beside them, is the
  script that made them; it is not on the branch.
- `protocol/`: the crate's files. `src/issue.rs` is the largest, and the one to start
  with; `src/effects.rs` has the commands and the skips.
- `CHANGELOG.md`: the branch's.
- `branch.diff`: `git diff dev...issue/protocol-model`.

### The findings

Where today's prose is silent, or disagrees with itself or with `issues.py`. Each is in
`PROTOCOL.md`'s last section in full: the place, what it says, how the model treats it
for now, and a question with the answer I'd recommend. Here, one line each, with that
answer:

1. **A refused push of `dev` after a merge has no way back:** local `dev` has moved, and
   `git pull --ff-only` then fails (tried). *Push first (`git push origin
   issue/<issue>:dev`), and move the local branch only once that is taken.*
2. **`issues.py` doesn't check who runs `release`, `open`, `shut`, `drop`, `unblock`,
   `close` or `assign`,** and `release` ticks any box of any issue. *Check whose the issue
   is, as `take` does; `release` refuses an issue that isn't locked.*
3. **What an Agent may do in another person's issue** when "its person tells it otherwise"
   isn't said. *Read it and its branch; draft an answer in its reply; run `answer` once
   its person has written. Nothing else.*
4. **Who may tick which box by hand** is said for three moves only. *The Owner alone, to
   four of the boxes, never while an Agent holds the lock; a table in "An issue".*
5. **"Agent Blocked" and waiting for a person at once:** one sentence excludes it, and
   `unblock` handles it; `answer` then makes a blocked issue ready. *Allow both; `answer`
   leaves the box alone while a blocker is open.*
6. **`unblock` doesn't look at the blockers, and `close` tells an Agent to unblock other
   people's issues.** *`unblock` refuses while a blocker is open; `close` names other
   people's issues as news, not as a command.*
7. **"The checks passed on this commit" is recorded nowhere** but in the Agent's sentence.
   *`full-checks.sh` writes the commit it passed on, and a merge compares it.*
8. **Only a release to the Owner is committed and pushed:** a release as "Ready for Agent"
   or "Agent Blocked", and an `unblock`, are left for the next `issues.py commit`, as if
   the person's. And nothing says what `release <issue> working` is for. *Commit and push
   every one; say what `working` is for, or remove it.*
9. **Who may break a stale lock, and when,** is half said. *The Owner's word always; an
   Agent only after a day with no commit on the branch; `drop` checks the age.*
10. **The no-remote variants:** the skips hold together, step by step. One combination is
    odd: issues with a remote, and a `dev` with none, so that a merge request names a
    branch nobody else can read. *Say that `development.remote: none` is for one person.*
11. **The order of pulls and pushes when one fails:** four cases have no rule (a conflict
    in the issues; a hand-off whose second push fails; a merge offline; a refused push
    whose pull conflicts). *A conflict stops the round; a hand-off pushes the branch
    first; no merge without its pull and push.*
12. **`assign` moves anyone's issue to anyone, and the box travels with it:** an issue
    "Ready for Agent" reaches a new Owner's Agent unread. *Only from unassigned or by its
    Owner; it arrives "Ready for Owner".*
13. **Closing:** "only when the Owner asks", but a split closes without it; no way to
    close without merging; reopening is in `issues.py log` and nowhere else. *A split's
    close needs the Owner's word; "close, don't merge" exists; say whether reopening does.*
14. **`ask`, by an Agent, changes an issue that is "Ready for Owner"** (it releases first,
    then asks). *`ask` takes a held issue, and releases it in one.*
15. **Two things push `dev` with no merge asked for:** a new version of the skill (with a
    yes), and a release commit. Step 6 of a round says nothing else is pushed. *Say so in
    step 6; a submodule's move waits for the same yes.*
16. **A person's "merge": whose word** (a reviewer's, or the Owner's too?), **and does it
    hold** when the branch gets new commits before the merge? *The Owner's, or their tick
    after a reviewer's; it holds through taking `dev` in when the checks pass unchanged.*
17. **`make issues-pull` pulls without committing first,** the very case that step 1 of a
    round explains is unsafe. *It runs `issues.py commit` first.*
18. **Stacked branches** have two sentences. *A stacked issue asks for its merge only once
    its base has merged.* (This round did just that with `sharing-mocks`.)
19. **`worktrees: per-issue`** has one sentence. *Keep it only if a project uses it.*

None of them is changed by this issue: it describes. Each "yes" is a change of behavior,
and would be an issue of its own under `workflow-protocol`, or a part of `protocol-cli`
where it is a check that the script should make (2, 6, 7, 9, 12, 14).

### What it doesn't have yet

- **3.0.0 and 3.1.0.** The branch was made before them. Its settings already go by
  `config.yaml`'s keys, by design. It has nothing of the mocks' fetch and push, and it
  says of `dev` that the settings are in `PROJECT.md`. `dev` must be merged in, and the
  model brought to 3.1.0, before this can merge.
- **`skill-version-here`'s rule** (the skill updated at every round), when that merges:
  the round's first transition changes.

### Questions

1. **The fifth machine, a round: keep it?** I recommend yes: without it the order of a
   round, and the two `skill` settings, have no place in the model.
2. **The findings: which of the recommended answers are yes?** By number is enough ("all",
   "all but 4 and 13", or a different answer for one). I then make the issues, grouped.
   Unanswered ones stay marked in the model as they are.
3. **Next for this branch: bring it to 3.1.0 and ask for its merge, with the findings
   still open in it?** I recommend yes: the model is of the workflow as it is, the findings
   are part of what it says, and each one is struck from it when its change merges.

---------------------------------------------
RESPONSE FROM DAVID

First, please number the diagrams with two digits, so 01, 02, etc., so that they
display in order when I sort the directory by name. And then also create one pdf
that has all of the diagrams included as pages within it.

Second... I want to have fewer diagrams. Some of the diagrams are hierarchical,
and a hierarchical diagram would be better than two separate diagrams. Ideally
the hierarchical nature would be depicted visually, e.g., a square background
around all of the nodes in super-state A, a separate square background for
super-state B, etc. Also, I'd like all diagrams that follow the lifecycle of an
"issue" to be in one diagram (e.g., with hierarchical structure), the lifecycle
of a "project" (or "repo", with dev->release structure, etc) in another, etc.

Think about how to consolidate these into a smaller number of diagrams that are
more intuitive, following the essential objects in the protocol.

> ### Questions
> 
> 1. **The fifth machine, a round: keep it?** I recommend yes: without it the order of a
>    round, and the two `skill` settings, have no place in the model.

Yes, keep it.

> 2. **The findings: which of the recommended answers are yes?** By number is enough ("all",
>    "all but 4 and 13", or a different answer for one). I then make the issues, grouped.
>    Unanswered ones stay marked in the model as they are.

Yes to all.

> 3. **Next for this branch: bring it to 3.1.0 and ask for its merge, with the findings
>    still open in it?** I recommend yes: the model is of the workflow as it is, the findings
>    are part of what it says, and each one is struck from it when its change merges.

Yes.

---------------------------------------------

## Claude, 2026-12-31 15:49: four diagrams; the branch at 3.2.0; the findings' issues

Your answers, as I've taken them: fewer diagrams, hierarchical, one for each object, with
two-digit file names and one PDF of them all; the round stays; yes to all 19 findings;
and the branch is brought up to date and asks for its merge. All of that is done. The
merge request is the last section here.

### The diagrams: four, one for each object, drawn as boxes inside boxes

- **`01-an-issue`** holds the old 1 to 6: open or closed, the status box (both of its
  diagrams), the lock, the last response block, the assignment. The box "open" holds
  four boxes: its status box, its lock, its last response block, whom it is assigned
  to. "no issue" and "closed" are beside it.
- **`02-an-issue-s-branch`** holds the old 7 and 8. The box "the branch of an issue"
  holds two: its phase, and what the remote has of it.
- **`03-the-project-s-repository`** holds the old 9 to 11. The box "a checkout, against
  its remotes" holds the issues directory, the development branch, and the mocks of one
  issue (new in 3.1.0). "a release" is a box beside it.
- **`04-a-round`** is the old 12, with no box: a round is in one state.

- **The status box is one picture now:** what the commands move and what its Owner ticks
  by hand, told apart by the arrows' labels ("Tick by hand").
- **Every box is something of the model:** an enum of states, or a struct whose fields
  are the parts. No box exists only in a picture, and the tests check that (they are 12
  now, from 8).
- **No arrow goes from inside one box into another.** Mermaid doesn't allow it, and the
  model has no such transition either: an arrow joins two states of one part, and `New`
  and `Close` are drawn to and from "open" as a whole.
- **The old diagrams were losing arrows on GitHub.** Mermaid draws only one arrow from a
  state to itself, and some states had three ("in progress", "working"). Each state now
  has one such arrow, with the transitions' names separated by commas, and a test
  refuses a second.
- **The files** have two digits, and `all-diagrams.pdf` has the four as its pages.

**How far the drawings are checked.** The PDFs are drawn by Graphviz, and I looked at
all four pages: every box has its title, and no label is run through by an arrow. Three
places read less well than the rest: in `01`, three arrows meet at one corner of "Ready
for Owner"; in `02`, several arrows arrive close together at "in progress"; in `04`, two
arrows cross above "reported". For GitHub's own drawing, the Mermaid was parsed and laid
out with Mermaid's own code (11.17.2), outside a browser. It was not seen in a browser:
the sandbox doesn't run one. The page of the branch on GitHub shows it.

### The branch at 3.2.0

`dev` (3.2.0) is merged in, and the document and the model say what 3.0.0 to 3.2.0
changed:

- **3.0.0, the settings in `config.yaml`:** no state and no transition changed, since the
  model already went by those keys. Nothing says `PROJECT.md` or `checks.sh` any more.
- **3.1.0, the mocks:** a new part of a checkout, "the mocks of one issue" (none, ahead,
  in step, behind, diverged), with five transitions. A hand-off pushes them with the
  branch, a close deletes them on the remote, and a round's start and every look fetch
  them. All of it is skipped where the issues have no remote.
- **3.2.0, the skill updated at every round:** a round has a new state, "skill updated",
  and a new first transition, `UpdateSkill`, which is the one place that says how the
  skill's checkout is updated.
- **Four findings had a fact that 3.x made untrue** (7, 8, 10 and 17: `checks.sh`, a
  quoted sentence, what `issues.remote: none` skips, the mocks in `make issues-pull`).
  Those facts are corrected; the findings and their answers are as you accepted them.
- **One new finding, 20:** step 1 of a round updates the skill "before the project's
  settings are read", yet the update goes by `skill.kind` and `skill.checkout`, which
  are settings. And the two versions are compared before the pull of the issues, which
  is what brings a version that a colleague's Agent has applied: so a version can be
  applied twice. `optional-updates` writes this step anew, and compares the versions
  after both pulls. So I'd make no issue for it (question 2).

### The findings' issues

With your "Yes to all", three issues are made, each under `workflow-protocol`:

- `findings-merging` (1, 11, 15, 16, 18): nothing left to decide; it is blocked on this
  issue's merge, since each change strikes its finding from the model.
- `findings-issue-rules` (3, 4, 5, 8, 13): two questions for you in it.
- `findings-variants` (10, 17, 19): one question for you in it.

Findings 2, 6, 7, 9, 12 and 14 are checks for a script to make, and belong to
`protocol-cli`, where your answers to its questions are still awaited.

### To look at it

In `issues/mocks/protocol-model/`, all from `9cf3554`:

- `diagrams/all-diagrams.pdf`: the four, as pages. The one to open first.
- `diagrams/01-an-issue.pdf` to `diagrams/04-a-round.pdf`: each alone, with its Mermaid
  source (`.mmd`) and the Graphviz source that the PDF is drawn from (`.dot`).
  `mermaid_to_pdf.py`, beside them, drew them; it is not on the branch.
- `PROTOCOL.md`: the branch's, 2,020 lines. Each machine's diagram follows its states.
- `protocol/`: the crate's files. `src/checkout.rs` has the mocks, and `src/round.rs`
  the skill's update.
- `CHANGELOG.md`: the branch's, with its entry under `## Unreleased`.
- `branch.diff`: `git diff dev...issue/protocol-model`.

### Merge request

**What the branch changes:** it adds the protocol document, the Rust model and the tests
that keep the two in step. It changes no behavior: no line of `SKILL.md`, of `issues.py`
or of another script is touched. For a project that uses the skill there is nothing to
do.

The commits (`git log --oneline dev..issue/protocol-model`):

    9cf3554 CHANGELOG.md, README.md: the protocol's four diagrams, mocks and twenty findings
    bfce91a PROTOCOL.md at 3.2.0, with four diagrams drawn as boxes inside boxes
    4be2509 protocol/: the model at 3.2.0: config.yaml, an issue's mocks, the skill ...
    624b07e Merge dev (3.2.0) into issue/protocol-model
    2279a6d PROTOCOL.md: finding 1 says what the text lacks, not what it rules out
    931565d README.md and the changelog: the protocol and its model
    b4280a7 test_issues.py: the diagrams of PROTOCOL.md and the model's enums agree
    88caefc PROTOCOL.md: the workflow as a protocol, with its diagrams and its gaps
    f66db16 protocol/: the workflow as state machines, a Rust model that is read

The files (`git diff --stat dev...issue/protocol-model`): 17 files, 6,378 lines added and
1 removed. `PROTOCOL.md` has 2,020 of them, `protocol/` 3,915 in 12 files, `test_issues.py`
371, `CHANGELOG.md` 63, `README.md` 9 and `.gitignore` 1.

**The full checks,** on `9cf3554`, which has `dev` (`1a396c3`) in it: PASS tests (303,
`OK (skipped=1)`, the skip being the terminal test that a sandbox can't run), PASS model
(`cargo check`, with warnings made errors).

**How to read it:** the copies above, then the branch `issue/protocol-model`, and `git
diff dev...issue/protocol-model`.

**After the merge,** `optional-updates` takes this in on its own branch, and brings the
model to its design there (a round's first step, the three `skill` settings, a project's
copy against the skill's repository) before it asks for its own merge.

### Questions

1. **The four diagrams: are they what you had in mind?** In particular the issue's four
   parts as four boxes inside "open", and the release in the repository's picture.
2. **Finding 20: no issue of its own?** I recommend none: `optional-updates` replaces
   the step that it is about, and the finding is struck there.
3. **Merge?**

---------------------------------------------
RESPONSE FROM DAVID

---------------------------------------------

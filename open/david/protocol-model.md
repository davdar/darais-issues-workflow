[ ] Ready for Owner
[x] Ready for Agent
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

[ ] Ready for Owner
[x] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[ ] Agent Blocked
[ ] Paused

Assigned: David
Parent: workflow-protocol

# protocol-cli: the script that carries out the protocol's transitions

## Claude, 2026-12-31 10:04: what this is; blocked on `protocol-model` and `config-yaml`

The third part of `workflow-protocol`, by the split that David agreed to there
(2026-12-31, "Sounds good."): the script that carries out the model's transitions, reading
`config.yaml`, with human-friendly commands ("mark this issue as blocked", "assign this
issue to me"); and `SKILL.md` rewritten to point at the protocol. From the request:

> I also want the scripts for automating as many of the steps in the protocol as
> possible, and I want these scripts to take as input the config file that
> configures the repo, e.g., when the config says there is no remote, then the
> script doesn't push for that step of the protocol. And I want the script to
> match the protocol descriptions (both the natural language and the Rust
> "model").

It waits for `protocol-model` (what the transitions are) and `config-yaml` (what the script
reads). Nothing is designed here yet. Decided already, in `workflow-protocol`:

- **The script prints the commands that touch a remote, and doesn't run them.** David
  (2026-12-31): "Let's start with a version of (a), where the script doesn't execute
  commands, rather it just outputs the commands to run. [...] I like that this would be
  easy for a human to use as well, by auditing all of the commands that would be run."
- **The model and the script are compared by a test,** when that costs the model no
  readability. David: "If you think you could do (c) without making it any less human
  readable, we could go for (c) now as well. And I agree we should grow this into (c)
  eventually." There is no script to compare with before this issue, so it is done here.

## Claude, 2026-12-31 11:24: a design, for your review; twelve questions

Unblocked by your word in `workflow-protocol` ("Go ahead and keep working on this issue.
Without worrying too much about sequencing"), and started from the model's first version
without waiting for its review. **Nothing is built:** this is a document, and there is no
branch yet.

### To look at it

`issues/mocks/protocol-cli/DESIGN.md` (1,330 lines; it is on no branch, since it is a
proposal and not a file of the skill). Its summary and section 1 are the design; half of
section 2 is examples of what the script would print, which can be skimmed after the
first; the questions are at its end, each with its alternatives.

### What it proposes, in short

- **A new script, `workflow.py`, with a command for each step of the protocol:** `round`,
  `look`, `sync`, `take`, `hand-off`, `block`, `merge`, `close`, `assign`, `mark`, `ask`,
  `answer`, and a few more. It is what a person or an Agent types.
- **Each command is a list of plain commands:** git's, and `issues.py`'s, which stays
  underneath with every command it has today, so nothing that names it breaks.
- **`--dry-run` prints the list and runs none of it; without it the script runs the list,**
  stops at the first command that fails, and prints what is left. It knows of no sandbox.
  A printed list is a shell script: `cd <absolute directory>` lines, whole commands, and
  comments (`# skipped, issues.remote: none:` with the commands that the setting turns
  off). Your "mark this issue as blocked" is `block <issue> on <issue>`, and "assign this
  issue to me" is `assign <issue>`.
- **The list is made from `config.yaml` and from the state that the script finds.** No
  file of the script's own; asked again, it goes on from where things are.
- **One table in the script names the model's transitions and commands,** and a test
  compares it with the Rust enums and with `PROTOCOL.md`.
- **A merge pushes the checked commit first, and moves the local branch after** (the
  model's finding 1). The subagent tried both orders in scratch repositories: this one
  leaves nothing to undo after a refused push.
- **Built in seven steps, each a minor version,** `sync` and `publish` first. No project's
  `Makefile`, hook or issues directory has to change.

The round's first step, printed for a project with every remote:

    $ python3 /w/skill/workflow.py look --dry-run
    # look: David's changes are committed, the issues pulled and pushed, the mocks
    # fetched, the code pulled, his issues listed (round::Synchronize, round::Triage)
    python3 /w/skill/issues.py --dir /w/app/issues commit
    cd /w/app/issues
    git pull --rebase --autostash origin issues
    git push origin issues
    git fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'
    python3 /w/skill/issues.py --dir /w/app/issues mocks
    cd /w/app
    git pull --ff-only origin dev
    python3 /w/skill/issues.py --dir /w/app/issues list --mine
    # then: python3 /w/skill/workflow.py publish --dry-run

### Three things to know before the questions

- **In your sandbox, a round's first step takes a call or two more than today, not fewer:**
  13 calls today, 15 line by line from a dry run, 14 with "run, and take over what is
  left". Only no sandbox, or a new exclusion for the script (untried), makes it one call.
  A hand-off does get shorter (8 calls today, 5). What the script buys there is not speed:
  the Agent composes no command, the settings are applied by the script, and every line is
  shown before it runs.
- **The model would change to fit.** For the test to compare command lines, the model's
  list of commands becomes the list of this script's small commands. The model is then
  "what the script does", and no longer only "the workflow as the prose has it".
- **None of the script's output in the document is from a running script.** The git facts
  in it were tried; the rest is modelled on `issues.py`'s source.

### Questions

Each has its alternatives in the document's last section. Here, the question and the
recommended answer; "yes to all", or the numbers you'd answer otherwise, is enough.

1. **One script, or two?** *Two: a new `workflow.py` for the steps, and `issues.py` kept as
   the small commands.* The other ways: `issues.py` has both, and six of its commands
   change meaning for every project at once; or a new script replaces it, and everything
   that names `issues.py` breaks. You said this "may supercede the lock script": with two,
   `issues.py` is no longer what anyone types, and is not gone.
2. **A dry run's lines: `cd` and a plain command, or `git -C <directory>`?** *`cd` and
   plain:* it is what any sandbox's rule for `git push` matches. `git -C` lines are safer
   (a `cd` that doesn't hold runs the next line in the wrong repository), and your
   sandbox doesn't let them through.
3. **Where a dry run must stop early, what does it say to ask next?** *A smaller command*
   (`look` ends with `# then: ... publish --dry-run`), not a flag that says where it was,
   nor a file of notes. It happens in two places: after the skill's pull, and after the
   mocks are fetched.
4. **The merge's order** (finding 1). *Push the checked commit to the remote's `dev`, then
   move the local branch.*
5. **How do `merge` and `close` know that a person asked?** *They check what they can:* the
   issue's last response block is written by a person and has the word "merge" or "close";
   otherwise they refuse, and `--asked-by <person>` is the Agent saying whose words it
   acts on. It is a check of a word: it can't tell "merge" from "don't merge yet".
6. **Do the full checks record the commit they passed on** (finding 7)? *Yes:*
   `full-checks.sh` writes it beside its logs, and `merge` compares.
7. **Do the build's steps wait for the findings' answers,** in `protocol-model`? *They
   wait for findings 1, 2, 12 and 14,* which change what a command does to an issue; the
   rest are built on the recommended answers. The first two steps wait for none.
8. **Is there a command for a release?** *Not yet:* how a release is cut is each project's
   own, and one project's three pushes are not yet a pattern.
9. **The verbs.** *As proposed:* `hand-off`, `leave` and `block` for the three kinds of
   `release` (so the bare word "release" is never a command, and can't be mistaken for a
   release of the project); `mark <issue> ready | mine | paused | waiting <for what>` for
   the Owner's tick; `round`, `look`, `sync`, `publish`, each a part of the one before.
   `leave` is the least sure.
10. **Do `make issues-pull` and `make issues-push` become one,** `issues-sync`? *Yes:*
    `sync` commits, pulls and pushes, as a round's start does. A person's pull then
    publishes what they have half written, which a round does anyway.
11. **How deep does the test go?** *Names, lines, skips and facts, read from the Rust
    source as text.* Running the model to compare each transition's lines in order comes
    the first time a disagreement gets past that.
12. **For your own sandbox: the two ways above, or a new exclusion for the script?** *The
    two ways first,* which need nothing; the exclusion is tried once `sync` exists.

**My own view,** where it differs from a plain "yes": the recommendations are the ones I'd
make, and 1 and 12 are where I'd expect you to weigh things differently. On 1, two scripts
with some commands of the same name (`workflow.py assign` pulls and pushes, `issues.py
assign` doesn't) is a real cost, and the reason for it is only that it can be built a
step at a time; a later version could fold them into one. On 12, more calls for a round's
start in your own sandbox is a poor trade unless the exclusion works, so I'd try the
exclusion early, in step 1, and not after.

**Next,** once you've answered: step 1 of the build (`sync` and `publish`, with the dry
run, the run, the stop and what is left), on `issue/protocol-cli`.

---------------------------------------------
RESPONSE FROM DAVID

> ### Questions
> 
> Each has its alternatives in the document's last section. Here, the question and the
> recommended answer; "yes to all", or the numbers you'd answer otherwise, is enough.
> 
> 1. **One script, or two?** *Two: a new `workflow.py` for the steps, and `issues.py` kept as
>    the small commands.* The other ways: `issues.py` has both, and six of its commands
>    change meaning for every project at once; or a new script replaces it, and everything
>    that names `issues.py` breaks. You said this "may supercede the lock script": with two,
>    `issues.py` is no longer what anyone types, and is not gone.

I want one script: `workflow.py`. We will deprecate and remove `issues.py`.

> 2. **A dry run's lines: `cd` and a plain command, or `git -C <directory>`?** *`cd` and
>    plain:* it is what any sandbox's rule for `git push` matches. `git -C` lines are safer
>    (a `cd` that doesn't hold runs the next line in the wrong repository), and your
>    sandbox doesn't let them through.

Is it possible to change my sandbox permissions to support `git -C *` style
commands? If so, let's use the `git -C *` style of things.

> 3. **Where a dry run must stop early, what does it say to ask next?** *A smaller command*
>    (`look` ends with `# then: ... publish --dry-run`), not a flag that says where it was,
>    nor a file of notes. It happens in two places: after the skill's pull, and after the
>    mocks are fetched.

Can you say more about this, and/or show me tiny examples?

> 4. **The merge's order** (finding 1). *Push the checked commit to the remote's `dev`, then
>    move the local branch.*

Yes.

> 5. **How do `merge` and `close` know that a person asked?** *They check what they can:* the
>    issue's last response block is written by a person and has the word "merge" or "close";
>    otherwise they refuse, and `--asked-by <person>` is the Agent saying whose words it
>    acts on. It is a check of a word: it can't tell "merge" from "don't merge yet".

I'm ok with the AI just reading the text and deciding if merging or closing is
ok or not.

> 6. **Do the full checks record the commit they passed on** (finding 7)? *Yes:*
>    `full-checks.sh` writes it beside its logs, and `merge` compares.

Yes.

> 7. **Do the build's steps wait for the findings' answers,** in `protocol-model`? *They
>    wait for findings 1, 2, 12 and 14,* which change what a command does to an issue; the
>    rest are built on the recommended answers. The first two steps wait for none.

Yes.

> 8. **Is there a command for a release?** *Not yet:* how a release is cut is each project's
>    own, and one project's three pushes are not yet a pattern.

Yes, I want a command for a release.

> 9. **The verbs.** *As proposed:* `hand-off`, `leave` and `block` for the three kinds of
>    `release` (so the bare word "release" is never a command, and can't be mistaken for a
>    release of the project); `mark <issue> ready | mine | paused | waiting <for what>` for
>    the Owner's tick; `round`, `look`, `sync`, `publish`, each a part of the one before.
>    `leave` is the least sure.

I'm not sure what those three kinds of `release` would be (`hand-off`, `leave`
and `block`). Can you say more and/or show tiny examples?

> 10. **Do `make issues-pull` and `make issues-push` become one,** `issues-sync`? *Yes:*
>     `sync` commits, pulls and pushes, as a round's start does. A person's pull then
>     publishes what they have half written, which a round does anyway.

We can just get rid of all `make` hooks that aren't `make watch`.

> 11. **How deep does the test go?** *Names, lines, skips and facts, read from the Rust
>     source as text.* Running the model to compare each transition's lines in order comes
>     the first time a disagreement gets past that.

Sure.

> 12. **For your own sandbox: the two ways above, or a new exclusion for the script?** *The
>     two ways first,* which need nothing; the exclusion is tried once `sync` exists.

I'm not sure what you're asking here. Please say more.

> **My own view,** where it differs from a plain "yes": the recommendations are the ones I'd
> make, and 1 and 12 are where I'd expect you to weigh things differently. On 1, two scripts
> with some commands of the same name (`workflow.py assign` pulls and pushes, `issues.py
> assign` doesn't) is a real cost, and the reason for it is only that it can be built a
> step at a time; a later version could fold them into one. On 12, more calls for a round's
> start in your own sandbox is a poor trade unless the exclusion works, so I'd try the
> exclusion early, in step 1, and not after.
> 
> **Next,** once you've answered: step 1 of the build (`sync` and `publish`, with the dry
> run, the run, the stop and what is left), on `issue/protocol-cli`.

Go ahead with next steps, although I think there is more discussion to be had.

Also... did you touch this file while I was editing it? If so... why?

---------------------------------------------

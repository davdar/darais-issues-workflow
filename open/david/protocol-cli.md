[x] Ready for Owner
[ ] Ready for Agent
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

## Claude, 2026-12-31 16:11: your answers; your questions answered; step 1 built

### Did I touch this file while you were editing it?

Not its text, but yes, the file, several times, and it was my doing.

- **Its text:** my last change to it was at 11:24 (the design), and the next commit of it
  is yours, at 15:49 (`git -C issues log -- open/david/protocol-cli.md`).
- **The file:** at each hand-off of this round I pulled the issues before I pushed them,
  with `git pull --rebase --autostash`. When I have a commit that isn't pushed and you
  have text that isn't committed, git sets your text aside, writes the file as it was
  committed, and puts your text back. The text is the same, and the file is a new one.
  I tried it in a scratch repository: after such a pull the file has another inode and
  another time. An editor sees the file replaced under it. I did that several times
  while you wrote here (the hand-off of `optional-updates`, the three findings' issues).
- **What it risks:** what you save in the instant between the two is lost, or comes back
  as a conflict.
- **What I do from now:** at a hand-off I push, and pull only when the push is refused.
  `SKILL.md` asks only for the push there; the pull was my habit. The design's `hand-off`
  has no pull either.
- **What is left:** a round's look, which commits your changes and then pulls. That
  touches a file only if you typed between the two, and only when there is something to
  rebase. `workflow.py sync` has that order. And `take` makes the file read-only, by
  design, once you have ticked "Ready for Agent".

### Your answers, as I've taken them

1. **One script, `workflow.py`; `issues.py` is deprecated and removed.** Step 1 follows
   it already: no line that it prints names `issues.py`. Question 1 below is what this
   leaves open.
2. **`git -C` lines, if your sandbox can let them through.** Built as the default, with
   the other style as `--cd`. Whether your sandbox can: next section.
4. **The merge pushes the checked commit, then moves the local branch.**
5. **The Agent reads the response and decides whether a merge or a close was asked for.**
   So `merge` and `close` check no word, and have no `--asked-by`.
6. **The full checks record the commit they passed on,** and `merge` compares.
7. **The steps wait for the findings they depend on.** All are accepted now.
8. **There is a command for a release.** Question 2 below.
10. **The `Makefile` keeps `watch` and nothing else.** Question 4 below is when.
11. **The test reads names, lines, skips and facts from the Rust source.**

### 2. `git -C` in your sandbox: not documented either way; a trial settles it

From Claude Code's documentation (a subagent read it; the quotes are the pages'):

- An entry of `sandbox.excludedCommands` "uses the same syntax as the content of a
  `Bash(...)` permission rule", and there "a `*` in a Bash rule matches any text,
  including spaces". So by its text, `git -C * push *` matches `git -C /w/app/issues
  push origin issues`.
- But the page on git over SSH says, of the entries you have: "Have Claude omit `cd` and
  `git -C` from these commands, because either one can keep them sandboxed." It doesn't
  say whether an entry that names `-C` changes that.

So I can't tell you yes from the documentation. **The trial:** in
`~/.claude/settings.json`, four more entries in `sandbox.excludedCommands`:

    "git -C * push *", "git -C * pull *", "git -C * fetch *", "git -C * ls-remote *"

Your `deny` rules for a forced push (`Bash(git * push * -f*)` and the like) cover the
`-C` form already. Then I run `git -C <the issues directory> fetch origin issues`, one
call, and we know.

**The other way** is to let sandboxed commands reach GitHub over SSH: the host in
`sandbox.network.allowedDomains`, and your key file in `sandbox.filesystem.allowRead` or
the agent's socket in `sandbox.network.allowUnixSockets`. Then every form of git works,
the script's own git too, and a round's start is one call. I don't recommend it: every
sandboxed command (a project's tests, a build) could then push wherever your key
reaches.

Until one of them holds, I run the lists with `--cd`.

### 3. Where a dry run stops early

A dry run prints the commands and runs none. Nearly always it can print the whole list at
once. In two places it can't: a later line's *text* depends on what an earlier line
brings, and that line hasn't run.

    $ workflow.py round --dry-run
    git -C /w/skill pull --ff-only
    # then: workflow.py look --dry-run

The pull may bring another `workflow.py`, with other lines for the rest, so the rest
isn't printed. (The other place: after the mocks are fetched, which decides the refs
that are left to push.) The question was how the list says what to ask next. Three ways:

- **(a) A smaller command,** as above: `look` is `round` without the skill's update. A
  command always prints the same thing, and nothing is remembered.
- **(b) The same command with a flag:** `# then: workflow.py round --dry-run --after
  skill-update`. One command fewer, and a flag that only a list ever uses.
- **(c) A note that the script keeps:** `round --dry-run`, asked again, reads that the
  pull has run and prints the rest. Nothing to type differently, and a file that can go
  stale (a pull leaves no trace of its own: the note would be the only record).

I recommended (a), and step 1 is built so: `sync` ends with `# then: ... publish
--dry-run`. **Only a dry run stops this way.** A run goes on by itself.

### 9. The three kinds of `release`

Today one command, `issues.py release <issue> <status>`, puts down an issue that an Agent
holds, in three ways. The design gives each its own verb:

    workflow.py hand-off check-speed            # today: issues.py release check-speed owner
    workflow.py leave check-speed               # today: issues.py release check-speed agent
    workflow.py block check-speed on new-cache  # today: edit the `Agent Blocked On:` line
                                                #        by hand, then
                                                #        issues.py release check-speed blocked

- **`hand-off`:** to its Owner, "Ready for Owner": the Agent is done for now, or has a
  question. It also commits the file and pushes the issues, the mocks and the branch.
- **`leave`:** for a later session of the Agent, "Ready for Agent": a session that ends
  in the middle of the work.
- **`block ... on ...`:** "Agent Blocked", until the issues named are closed.

The reason for three verbs: the word "release" then means one thing, a release of the
project, which you now want a command for (`workflow.py release`). `leave` is the one
I'm least sure of; `set-down` and `park` are the others I considered.

### 12. What I was asking

A step can be **run** (the script runs each command itself) or **printed** (`--dry-run`,
and whoever asked runs the lines). In your sandbox the script's own git can't reach the
remote, so a run stops at the first pull. I was asking which of these you want for your
own sessions:

- **Nothing changes in your settings:** I ask for the list and run each line as a call
  of its own. By the design's count, a round's start is 13 calls today, 15 with `--cd`
  lines, and 11 with `git -C` lines, if the trial above works.
- **The script is excluded from the sandbox,** as `git push` is: an entry such as
  `python3 <checkout>/workflow.py sync*`. If the git that an excluded command starts is
  outside the sandbox too, a round's start is one call. The documentation doesn't say
  whether it is ("Programs that Bash ... commands start run in the sandbox too" is all
  it has), so this too is a trial. Its cost: the script runs with no sandbox around it.

My recommendation now: the `git -C` trial first. If it works, the lists cost fewer calls
than today with no new trust in the script, and the second can wait.

### What is built: step 1, `sync` and `publish`

On `issue/protocol-cli`, made from `issue/protocol-model` (it needs the model), four
commits, at `23955d3`, pushed. **Full checks on `23955d3`:** PASS tests (329, `OK
(skipped=1)`), PASS model.

- **`workflow.py`,** beside `issues.py`, 556 lines: the table in the model's names
  first, then the engine (a plan, printed or run; the stop; what is left), then `sync`
  and `publish`, and `help`.
- **`commit` and `mocks`** are `issues.py`'s, reached as `workflow.py commit` and
  `workflow.py mocks`, so that a list names one script.
- **The test** holds the table to the model: every command of the table is a variant of
  `effects::Command` with the same line, and every skip a variant of `effects::Because`
  with the same setting and the same commands. The model's comments for `commit` and
  `mocks` now say `workflow.py`, and `PROTOCOL.md` with them.
- **Nothing uses it yet:** `SKILL.md`, the `Makefile` and `issues.py` are unchanged.

A dry run, and a run that stops, as the script printed them (only the paths shortened):

    $ python3 /w/skill/workflow.py sync --dry-run
    # sync: David's changes are committed, the issues pulled and pushed, and everyone's mocks
    # fetched (checkout::CommitPersonsChanges, checkout::PullIssues, checkout::PushIssues,
    # checkout::FetchMocks, checkout::ReconcileMocks)
    python3 /w/skill/workflow.py --dir /w/a/issues commit
    git -C /w/a/issues pull --rebase --autostash origin issues
    git -C /w/a/issues push origin issues
    git -C /w/a/issues fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'
    python3 /w/skill/workflow.py --dir /w/a/issues mocks
    # then: python3 /w/skill/workflow.py --dir /w/a/issues publish --dry-run

    $ python3 /w/skill/workflow.py sync
    --- standard output:
    python3 /w/skill/workflow.py --dir /w/a/issues commit
        y: changed
        committed: David's changes: y
    git -C /w/a/issues pull --rebase --autostash origin issues
        From /w/remote
         * branch            issues     -> FETCH_HEAD
        Current branch issues is up to date.
    git -C /w/a/issues push origin issues
        To /w/remote.git
         ! [rejected]        issues -> issues (fetch first)
        error: failed to push some refs to '/w/remote.git'
        error: failed to push some refs to '/w/remote.git'
    Left:
    git -C /w/a/issues push origin issues
    git -C /w/a/issues fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'
    python3 /w/skill/workflow.py --dir /w/a/issues mocks
    # then: python3 /w/skill/workflow.py --dir /w/a/issues publish --dry-run
    --- standard error:
    sync stopped: `git -C /w/a/issues push origin issues` failed (status 1).
    Nothing after it was run.
    Nothing is left half done: what is committed here stays committed. If origin refused the push,
    someone else pushed first: this pulls what they pushed, then pushes again:
        python3 /w/skill/workflow.py --dir /w/a/issues sync
    --- status: 1

Four things the subagent chose that the design didn't say, which I'd keep:

- **`publish` fetches the mocks' refs again after it pushes or deletes any.** Without
  it nothing here records that the remote took them, and `publish` asked again would
  delete a ref that is gone, and fail.
- **Every `# then:` line has `--dir`,** so that it can be run from anywhere.
- **`sync` commits and `publish` doesn't.** `publish` pushes what is committed.
- **It refuses more than the design listed:** an issues directory with no `.git` of its
  own, one that isn't on the branch `issues`, a file left in conflict with no rebase
  stopped, and a stopped rebase whose conflict is resolved (it says to finish it or to
  abort it, since an abort would lose the resolution).

**Not tried:** a remote over SSH (every remote in the tests is a local repository), and
this project itself, whose issues directory is still 2.9.0's and has no `config.yaml`.

### To look at it

In `issues/mocks/protocol-cli/`, from `23955d3`:

- `step1-output.txt`: six real outputs (both styles of line, a run, `publish`, a project
  with `issues.remote: none`, a run that stops). The one to open first.
- `workflow.py`: the script. Its first 100 lines are the usage and the table.
- `CHANGELOG.md`: the branch's, with its entry under `## Unreleased`.
- `branch.diff`: `git diff issue/protocol-model...issue/protocol-cli` (6 files, 1,226
  lines added: `test_issues.py` 621, `workflow.py` 556).
- `DESIGN.md`: the design, as it was. It isn't brought up to your answers yet.

### Questions

1. **One script: how is the part of a step that only changes files typed?** A list is
   made of small commands that reach no remote, and five of them would have a step's
   name: `assign`, `ask`, `answer`, `close`, `unblock`. I recommend a flag, `--local`:
   `workflow.py assign check-speed` pulls, assigns and pushes, and its list has the line
   `workflow.py assign check-speed --local`, which only moves the file. The other ways:
   a second name for each (`assign-file`), or steps that change the files themselves and
   print only the git lines, so that a printed list is no longer the whole step.
2. **`workflow.py release`: how much of a release is the script's?** I recommend: the
   release commit (the version, the changelog) stays the project's own, by hand or by a
   command that the project names in `config.yaml` (`release.prepare`). The script does
   what every project with a release branch shares: it refuses unless the main checkout
   is on the development branch, clean, and at a commit that the full checks passed on;
   then it pushes the development branch, moves the release branch to it by a
   fast-forward, and tags it if `release.tag` says so. For this project that is the
   three pushes of `CLAUDE.md`. It would be built last, after `merge` and `close`.
3. **The `git -C` trial: will you add the four entries?** Tell me when they are in, and
   I try one fetch.
4. **Where does step 1 go?** I recommend: it asks for its merge once `protocol-model` is
   merged, `optional-updates` then takes both in, and all of it is released as 4.0.0.
   The `Makefile`'s targets but `watch` are removed there, on that branch, since 4.0.0
   asks every project for changes anyway, and a person then has `workflow.py sync` for
   what `make issues-pull` and `make issues-push` did.
5. **The verbs, now that 9 is explained:** `hand-off`, `leave`, `block`?
6. **3, now that it is explained:** a smaller command, as built?

You wrote that there is more discussion to be had. Write it here in whatever form: the
next steps of the build wait for these answers and for `optional-updates` (how the skill
is updated decides `round`), so nothing runs ahead of it.

---------------------------------------------
RESPONSE FROM DAVID

---------------------------------------------

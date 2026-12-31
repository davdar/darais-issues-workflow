[ ] Ready for Owner
[ ] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[x] Agent Blocked
[ ] Paused

Assigned: David
Agent Blocked On: protocol-model, protocol-cli

# workflow-protocol: the workflow as a formal protocol, with a diagram, a model and scripts

## Claude, 2026-12-30 17:40: the request, a shape for it, and five questions

### The request

David, in `TODO.md` (2026-12-30):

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
>
> I also want the scripts for automating as many of the steps in the protocol as
> possible, and I want these scripts to take as input the config file that
> configures the repo, e.g., when the config says there is no remote, then the
> script doesn't push for that step of the protocol. And I want the script to
> match the protocol descriptions (both the natural language and the Rust
> "model"). This may supercede the lock script that we have now. Are there any
> other scripts this will supercede? I also want this script to have commands
> like "mark this issue as blocked", "assign this issue to me", etc., via a well
> defined and human-friendly command-line interface. The goals are to allow a
> human to use this if they want, and for an AI to use it as the main way it
> works through the workflow protocol.

Nothing is built or decided here yet: this section proposes a shape, so that the questions
have something to be about.

### What is there now

- **The protocol is prose,** in `SKILL.md`, and only there. An Agent reads it and carries it
  out by hand: which commands, in which order, and what is skipped in which kind of project.
- **`issues.py` enforces a part of it:** `take` refuses an issue that isn't its person's,
  isn't ready, or waits for an answer; `release` refuses to hand over long lines; `assign`,
  `ask` and `answer` refuse a locked issue. The rest is not enforced by anything: the order
  of commit, pull and push, when a branch is pushed, that a merge follows a person's
  "merge" and the full checks.
- **The options are scattered** through the prose as exceptions ("in a project with no
  remote, the pull of the code is skipped"). `own-repos-and-remotes` gathers them into two
  settings, and `config-yaml` is to put them in a file that a script can read.

### Your question: which scripts would this supersede?

| Script                        | What becomes of it                                            |
|-------------------------------|---------------------------------------------------------------|
| `issues.py`                   | superseded: its commands become the protocol's commands       |
| `Makefile`: `issues-pull`,    | superseded: the pull and the push are steps of the protocol,  |
| `issues-push`                 | and the targets call the new commands                         |
| `full-checks.sh`,             | absorbed or called: "run the full checks" is a step of the    |
| `checkout.sh`                 | protocol, with a result that a merge depends on               |
| `update.sh`                   | stays (a hook), reading the version from the config file      |
| `issues-setup.sh`             | stays: it makes the folder, before there is any state         |
| `watch.sh`, `make status`,    | stay: they show the state, and change nothing                 |
| `make watch`, `issues-log`    |                                                               |

### A shape for the protocol

**Three state machines, not one,** since they change at different times and by different
hands:

1. **An issue:** its box (the six statuses), whose it is (a person, or unassigned), whether
   its last response block is empty and whom it names, and whether an Agent holds its lock.
   Today's rules are transitions of this machine: `take`, `release`, `ask`, `answer`,
   `assign`, `unblock`, `close`, and what a person does by hand (ticking a box, writing an
   answer).
2. **An issue's branch:** no branch; work in progress; checked (the full checks passed on
   its last commit); merge requested; merged; deleted. A merge is the transition that needs
   the most: a person's "merge", the development branch contained in the branch, and the
   checks passed on exactly that commit.
3. **A checkout against its remotes:** what a round's first step and every hand-off do
   (commit, pull, push), for the issues and for the code.

**Each transition says** who may make it (an Owner, their Agent, another person), in which
states, what it changes (a file, a commit, a push), and which option turns a part of it off.

**The options are the model's parameters,** and the config file's fields: whether the issues
have a remote; the development branch's remote (`origin`, another, none); whether the
release branch is apart.

### How I would split it

One issue can't carry all of this. With your yes, this issue stays open as the parent of:

1. **`protocol-model`:** a document `PROTOCOL.md` (the prose and the diagrams) and the Rust
   model, of the workflow *as it is* once `own-repos-and-remotes` is merged. It changes no
   behavior. This is where the gaps and contradictions of today's prose come out, each as a
   question for you.
2. **`config-yaml`** (which exists): its fields are the model's parameters, so its design
   comes after 1.
3. **`protocol-cli`:** the script that carries out the model's transitions, reading the
   config file, with the human-friendly commands; and `SKILL.md` rewritten to point at the
   protocol. It waits for 1 and 2.

`always-headers` is apart from all three, and small: it can go first.

### Questions

1. **The scope of the model: the three machines above?** I recommend yes, and leaving
   releases out: how a release is cut is each project's own (`SKILL.md` has only three rules
   for it), so it would be a transition "a person asks for a release" with nothing inside.
2. **How strictly is the Rust model kept true?** You wrote that it needn't run. Three levels:
   - **(a) Text only:** nothing checks it. It can drift into pseudo-code that no compiler
     would take.
   - **(b) It compiles:** the full checks type-check it (`cargo check`, nothing is run). The
     compiler then enforces what Rust is good for here: a `match` over the states that
     misses a case is an error. The cost is a Rust toolchain for whoever runs this
     project's full checks. The skill's users need none: they never build it.
   - **(c) It compiles, and a test compares it with the script:** the names of the model's
     states and transitions are checked against the script's own table of them.

   I recommend (b) now, and deciding (c) with `protocol-cli`. (b) is a new dependency of
   this project's checks, so it is yours to allow.
3. **The diagrams: Mermaid, in `PROTOCOL.md`?** GitHub renders it on the branch's page, and
   its source is text that reads acceptably raw and diffs line by line. The alternatives are
   Graphviz (better layout, but a picture has to be made and committed) and plain ASCII
   (readable anywhere, tedious to keep right). I recommend Mermaid, one diagram per machine.
   I can't render one here, so you would look at it on GitHub.
4. **The pulls and pushes, and the sandbox.** This decides how much one command can do. In
   your setup an Agent's script can't reach a remote: the sandbox lets only a plain `git
   pull` or `git push` through, which is why `issues.py` never pulls or pushes and a round's
   first step is six commands. Three ways:
   - **(a) As now:** the script does what is local, and prints the plain git command that
     comes next, for the Agent to run. Nothing to change in your settings, and a step stays
     several commands.
   - **(b) The whole script outside the sandbox:** one setting excludes it, and a step is
     one command. But then all of it runs unsandboxed, the full checks included, which run
     the project's own code.
   - **(c) Two scripts:** the main one stays in the sandbox, and a small second one does
     nothing but the pulls and pushes that the protocol calls for, as the config says. Only
     that one is excluded from the sandbox. It can't force a push, and it refuses a push
     that the protocol's state doesn't allow.

   I recommend (c). It needs one change to your settings, which I'd give you as exact JSON
   when it is built.
5. **The split above, and its order:** `protocol-model`, then `config-yaml`, then
   `protocol-cli`, with this issue as their parent?

---------------------------------------------
RESPONSE FROM DAVID

> ### Questions
> 
> 1. **The scope of the model: the three machines above?** I recommend yes, and leaving
>    releases out: how a release is cut is each project's own (`SKILL.md` has only three rules
>    for it), so it would be a transition "a person asks for a release" with nothing inside.

Yes, and include releases, even if it is just the one simple transition in the
protocol.

> 2. **How strictly is the Rust model kept true?** You wrote that it needn't run. Three levels:
>    - **(a) Text only:** nothing checks it. It can drift into pseudo-code that no compiler
>      would take.
>    - **(b) It compiles:** the full checks type-check it (`cargo check`, nothing is run). The
>      compiler then enforces what Rust is good for here: a `match` over the states that
>      misses a case is an error. The cost is a Rust toolchain for whoever runs this
>      project's full checks. The skill's users need none: they never build it.
>    - **(c) It compiles, and a test compares it with the script:** the names of the model's
>      states and transitions are checked against the script's own table of them.
> 
>    I recommend (b) now, and deciding (c) with `protocol-cli`. (b) is a new dependency of
>    this project's checks, so it is yours to allow.

Yes, (b) for now. If you think you could do (c) without making it any less human
readable, we could go for (c) now as well. And I agree we should grow this into
(c) eventually.

> 3. **The diagrams: Mermaid, in `PROTOCOL.md`?** GitHub renders it on the branch's page, and
>    its source is text that reads acceptably raw and diffs line by line. The alternatives are
>    Graphviz (better layout, but a picture has to be made and committed) and plain ASCII
>    (readable anywhere, tedious to keep right). I recommend Mermaid, one diagram per machine.
>    I can't render one here, so you would look at it on GitHub.

Yes, let's do Mermaid. Do you have any way of converting Mermaid to pdf? I'd
like you to do that as you create mocks of things (in addition to the raw
Mermaid format).

> 4. **The pulls and pushes, and the sandbox.** This decides how much one command can do. In
>    your setup an Agent's script can't reach a remote: the sandbox lets only a plain `git
>    pull` or `git push` through, which is why `issues.py` never pulls or pushes and a round's
>    first step is six commands. Three ways:
>    - **(a) As now:** the script does what is local, and prints the plain git command that
>      comes next, for the Agent to run. Nothing to change in your settings, and a step stays
>      several commands.
>    - **(b) The whole script outside the sandbox:** one setting excludes it, and a step is
>      one command. But then all of it runs unsandboxed, the full checks included, which run
>      the project's own code.
>    - **(c) Two scripts:** the main one stays in the sandbox, and a small second one does
>      nothing but the pulls and pushes that the protocol calls for, as the config says. Only
>      that one is excluded from the sandbox. It can't force a push, and it refuses a push
>      that the protocol's state doesn't allow.
> 
>    I recommend (c). It needs one change to your settings, which I'd give you as exact JSON
>    when it is built.

Let's start with a version of (a), where the script doesn't execute commands,
rather it just outputs the commands to run. Is this something that would be easy
for an agent to run, by just piping those commands to be executed directly? I
like that this would be easy for a human to use as well, by auditing all of the
commands that would be run.

> 5. **The split above, and its order:** `protocol-model`, then `config-yaml`, then
>    `protocol-cli`, with this issue as their parent?

Sounds good.

---------------------------------------------

## Claude, 2026-12-31 10:04: your answers recorded, two questions of yours answered

### What is decided

- **The scope:** the three machines, and releases as a transition of their own.
- **The model compiles** (`cargo check` in this project's full checks), and is compared
  with the script by a test once there is a script, in `protocol-cli`, if that costs the
  model no readability.
- **The diagrams are Mermaid,** with a PDF in the mocks.
- **The script prints the commands that touch a remote, and doesn't run them.**
- **The split:** this issue is the parent of `protocol-model` (started today), `config-yaml`
  and `protocol-cli` (made today, blocked on the other two).

### Your question: can I convert Mermaid to PDF?

Not with what is installed. Mermaid's own converter (`mmdc`, the package
`@mermaid-js/mermaid-cli`) isn't here. Node is, so it could be installed, and it brings a
headless browser of about 150 MB that it draws with. I don't know that this browser runs in
the sandbox. Graphviz (`dot`) is installed, and makes a PDF from a graph directly. So:

- **(a) Through Graphviz, now:** a few lines of script turn a state diagram's Mermaid (its
  lines `A --> B: label`) into Graphviz's format, and `dot -Tpdf` draws it. No new
  dependency. The PDF has Graphviz's layout, so it won't look as GitHub's rendering of the
  same diagram does: the same states and arrows, placed differently.
- **(b) Through Mermaid's converter:** you install it (`npm install -g
  @mermaid-js/mermaid-cli`), and I try it. The PDF then looks as GitHub's does, if the
  browser runs in the sandbox.

I'll do (a) for the first hand-off of `protocol-model`, since it needs nothing, and the
script stays with the mocks, outside the repository. Say so if you want (b), or if the
converter should be a tool of the repository.

### Your question: could an Agent pipe the printed commands to be executed?

A person can: `... | sh` in their terminal runs them all. An Agent in your sandbox can't,
for the commands that matter most. The sandbox lets a pull or a push reach the remote only
when it is the whole command: `git push origin dev`, alone. Piped into `sh`, the same line
runs inside the sandbox, where there is no SSH, and fails. So an Agent reads the printed
commands and runs each as a command of its own, which is what I do today with the commands
that `SKILL.md` lists; it is easy, and each one shows in the session. What follows for the
script, in `protocol-cli`:

- **One command per line, each complete,** so that a person can pipe the lot and an Agent
  can run them one by one.
- **Only what the sandbox can't run is printed.** The local steps (a commit of the
  issues, a lock, a status) the script does itself, as `issues.py` does today.
- **The script is asked again after the commands ran,** and says what comes next from the
  state it finds, since it can't see whether a printed command was run.

### One thing that doesn't fit: the order, and `config-yaml`

You agreed here to the order `protocol-model`, then `config-yaml`, then `protocol-cli`. In
`config-yaml` itself you had answered "Go ahead with next steps", which I took as a
go-ahead to build, and it is built: its merge request is being prepared. The order's
reason was that the file's keys are the model's parameters. The question of what to do
about that is in `config-yaml`'s merge request, where you act on it: whether it is merged
now, and whether its release (a major version) waits until the model has used its keys.

### Question

1. **The PDFs: (a), through Graphviz, or (b), through Mermaid's converter, which you would
   install?** I recommend (a) to start with.

---------------------------------------------
RESPONSE FROM DAVID

> ### Question
> 
> 1. **The PDFs: (a), through Graphviz, or (b), through Mermaid's converter, which you would
>    install?** I recommend (a) to start with.

Yes, (a) to start sounds good.

> ### Your question: could an Agent pipe the printed commands to be executed?
> 
> A person can: `... | sh` in their terminal runs them all. An Agent in your sandbox can't,
> for the commands that matter most. The sandbox lets a pull or a push reach the remote only
> when it is the whole command: `git push origin dev`, alone. Piped into `sh`, the same line
> runs inside the sandbox, where there is no SSH, and fails. So an Agent reads the printed
> commands and runs each as a command of its own, which is what I do today with the commands
> that `SKILL.md` lists; it is easy, and each one shows in the session. What follows for the
> script, in `protocol-cli`:
> 
> - **One command per line, each complete,** so that a person can pipe the lot and an Agent
>   can run them one by one.
> - **Only what the sandbox can't run is printed.** The local steps (a commit of the
>   issues, a lock, a status) the script does itself, as `issues.py` does today.
> - **The script is asked again after the commands ran,** and says what comes next from the
>   state it finds, since it can't see whether a printed command was run.

Ok, I want a flag for the script that is `--dry-run` that makes all of the
commands printed, so a human can audit them all before running them if they
want, or an agent can run them line-by-line.

I'm worried about the "only what the sandbox can't run is printed" because this
is overly specific to my personal sandbox setup. What could we do that is a bit
more flexible to other human collaborators, who may have stronger or weaker
sandbox rules? Should we just have a "everything prints" mode and an "everything
runs" mode, and then leave it to each individual user of the skill to navigate
how to handle sandbox rules?

> ### One thing that doesn't fit: the order, and `config-yaml`
> 
> You agreed here to the order `protocol-model`, then `config-yaml`, then `protocol-cli`. In
> `config-yaml` itself you had answered "Go ahead with next steps", which I took as a
> go-ahead to build, and it is built: its merge request is being prepared. The order's
> reason was that the file's keys are the model's parameters. The question of what to do
> about that is in `config-yaml`'s merge request, where you act on it: whether it is merged
> now, and whether its release (a major version) waits until the model has used its keys.

This is fine. Go ahead and keep working on this issue. Without worrying too much
about sequencing with other issues. (Although do keep those new features in
flight in mind...)

---------------------------------------------

## Claude, 2026-12-31 10:58: your answers; the two modes; this issue waits for its two parts

**The PDFs are drawn through Graphviz,** as you said. `protocol-model`'s first hand-off
has them: 12 diagrams, in `issues/mocks/protocol-model/diagrams/`, each with its Mermaid
source beside it.

**The script's modes: yes to your two, and nothing about any sandbox in the script.** You
asked whether "everything prints" and "everything runs" would do, with each person left to
handle their own sandbox. I think that is right, and that "only what the sandbox can't run
is printed" was wrong for the reason you give: it built my setup into the script. What I'd
build, in `protocol-cli`:

- **`--dry-run` prints every command and runs none.** A person audits them, or pipes them
  to a shell; an Agent in any sandbox runs them line by line, in whatever form its own
  rules need.
- **Without it, the script runs them all,** pulls and pushes too. That is for a person in
  a terminal, and for an Agent whose sandbox lets the script reach the remote.
- **One thing makes the two fit together: the script goes by the state it finds, not by
  what it remembers.** So when a command fails in the middle of a run (a push that a
  sandbox stops, say), the script stops there, names the command, and prints what is left;
  and after those were run by hand, the same script command, asked again, goes on from
  where things are. An Agent in a strict sandbox then needs no mode of its own: it uses
  `--dry-run`, or it runs, and takes over at the first command that its sandbox stops.
- **"Every command" needs every step to be a command.** What `issues.py` does inside
  itself today (ticking a box, making a lock) has to be a small command of its own that a
  person could type, so that a step is a list of such commands and git's. `--dry-run`
  prints that list.
- **A list can't always be printed to its end.** What comes after a pull depends on
  whether it conflicted; what comes after a push, on whether it was refused. So a dry run
  prints up to the next point where a result decides, and says to ask again after it.

That goes into `protocol-cli`'s design, which I start now, as you said, without waiting for
your review of `protocol-model`: it builds on the transitions that the model's first
version lists, and takes in what is in flight (the mocks' fetch and push of 3.1.0, the
update of the skill at every round, the setting that turns it off).

**This issue is "Agent Blocked" on its two parts from here on,** which is what a parent
that waits for its children is. Your answers about either go in its own issue.

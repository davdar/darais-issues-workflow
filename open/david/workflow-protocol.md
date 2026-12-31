[ ] Ready for Owner
[x] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[ ] Agent Blocked
[ ] Paused

Assigned: David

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

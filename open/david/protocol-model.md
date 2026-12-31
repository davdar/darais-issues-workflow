[ ] Ready for Owner
[ ] Ready for Agent
[x] Agent Working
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

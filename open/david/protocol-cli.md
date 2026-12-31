[ ] Ready for Owner
[ ] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[x] Agent Blocked
[ ] Paused

Assigned: David
Agent Blocked On: protocol-model, config-yaml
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

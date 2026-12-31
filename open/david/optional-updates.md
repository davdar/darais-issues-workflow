[ ] Ready for Owner
[ ] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[x] Agent Blocked
[ ] Paused

Assigned: David
Agent Blocked On: config-yaml

# optional-updates: updating the skill is a setting of the project, not automatic

## Claude, 2026-12-30 23:19: the request, and what it will touch; blocked on `config-yaml`

### The request

David, in `TODO.md` (2026-12-30):

> Right now when someone is using this skill, it automatically pulls in updates
> to the skill. I want this to be optional, and for there to be a configuration
> flag for it in the config yaml (that will exist after we finish the
> `config-yaml` issue). So let's block starting on this until `config-yaml` is
> done.

Blocked on `config-yaml`, as you say: nothing is built or decided here. What follows is
what I found, so that the work can start from it.

### What updates the skill today

Three places, all in "Keeping this skill current" (`SKILL.md`):

- **The hook.** `update.sh`, run by the `SessionStart` hook, pulls the skill's clone at the
  start of every session. It pulls before it looks at the directory it runs in, so the
  clone is pulled in every session on the machine, in projects that use the skill and in
  those that don't.
- **The Agent, where there is no hook:** in a session's first round it pulls the clone
  itself (`git pull --ff-only` in the clone).
- **The Agent, for a submodule:** `git submodule update --remote`, and a commit of the new
  pointer on the development branch.

Apart from the pull, the Agent **applies** a newer version to the project (the changelog's
steps, part one of `COLLABORATION.md`, the project's workflow version). That already waits
for its person's yes when it changes the development branch.

### Questions for when this starts

They need no answer now, and a response block would say otherwise, so there is none.

1. **A clone that several projects share has one state.** The usual setup is one clone in
   `~/.claude/skills/`, used by every project. A flag in one project's `config.yaml` can
   stop that project's sessions from pulling it, and the next session of another project,
   whose flag says to update, pulls it all the same. So a project's flag can mean "my
   sessions don't pull", and can't mean "the skill I run stays at this version", unless the
   project has a checkout of its own (a submodule, or its own clone). Which of the two do
   you want it to mean?
2. **What the flag turns off:** the pull only, or also the applying of a newer version that
   someone else pulled? I'd expect the pull only: a project whose `workflow-version` is
   behind the skill that runs it should still be told.
3. **When updates are off, how does a project update?** By its person asking ("update the
   skill"), I'd expect, and the hook's line then says that a newer version exists without
   pulling it. Finding that out needs a `git fetch`, which is itself a network call at each
   session's start.
4. **The default,** for a project whose `config.yaml` doesn't say: on, as today, I'd
   expect.

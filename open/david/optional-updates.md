[ ] Ready for Owner
[x] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[ ] Agent Blocked
[ ] Paused

Assigned: David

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

## Claude, 2026-12-31 10:43: unblocked; a proposal, and five questions

`config-yaml` is closed (3.0.0), so this can start. Two things changed since the section
above, and the proposal takes them in:

- **`config.yaml` has a key near this already,** `skill.updated-by: hook | agent`: what
  keeps the checkout current.
- **The updating itself is being changed,** in `skill-version-here`, by your answer there:
  the Agent pulls the checkout at the start of every round, and the `SessionStart` hook
  becomes an addition to that. That is written, on its branch, and not merged.

### The proposal

**One setting says whether the skill is updated by itself:**

    skill:
      update: every-round      # or: on-request

- **`every-round`:** as `skill-version-here` has it. The Agent pulls at the start of every
  round.
- **`on-request`:** nothing pulls in this project's sessions: not the Agent, and not the
  hook. The skill is updated when its person asks for it ("update the skill"), with the
  same commands.

Either way, after a round's first step the Agent still compares the skill's version with
the project's `workflow-version`, and applies a newer one as now, with its person's yes
where `SKILL.md` asks for it.

**`skill.updated-by` goes.** Under the new rule its two values no longer say anything
about the project: the Agent updates in both, and whether a hook is set up is each
person's own setting, which `config.yaml` isn't for.

**No project has to change its file:** `update` may be left out, and means `every-round`;
`updated-by` is still accepted where a file has it, and ignored. So this is a minor
version, with nothing to migrate.

**The hook goes by the project it starts in.** `update.sh` pulls only where the current
directory is a project whose setting is `every-round`. Today it pulls first and looks
after, so it pulls in every session on the machine, in projects that don't use the skill
too. It would still print its line with the two versions, pull or no pull.

It would be built on top of `skill-version-here`'s branch (the same section of
`SKILL.md`), and merged after it.

### Questions

1. **A clone that several projects share has one state.** With `on-request` in project A
   and `every-round` in project B, B's next round pulls the clone that A runs too. So the
   setting can mean "this project's sessions don't pull", and can't mean "the skill this
   project runs stays where it is", unless the project has a checkout of its own
   (`skill.checkout` naming a clone of its own, or a submodule). I recommend the first
   meaning, said plainly in `SKILL.md`, with the second way named for whoever needs a pin.
   Is that the "optional" you want?
2. **`on-request` turns off the pull only?** A newer version that got there another way (a
   shared clone, your own pull) is still noticed and applied as now. I recommend yes: a
   project that is behind the skill that runs it should be told.
3. **With `on-request`, nothing looks for new versions.** Telling you that one exists
   would need a fetch at every round or session, which is the network call that the
   setting turns off. I recommend none: you ask when you want one.
4. **The key:** `skill.update: every-round | on-request`, optional, with `updated-by`
   dropped but still accepted, as above? The alternative is to keep `updated-by` and give
   it a third value (`person`), which adds no key and keeps two values that mean nothing
   any more.
5. **The hook stops pulling outside projects that use the skill,** and in `on-request`
   projects, as above?

---------------------------------------------
RESPONSE FROM DAVID

Ok, let's think about this at a higher level...

Right now, each human has a checkout of the skill on their own machine. I forget
if there is anything that automatically updates that checkout or not. Then,
projects automatically check the version of the skill the project is using, and
migrates things as appropriate.

I wonder if instead each project should include a copy of this skill local to
the project, e.g., under `<project>/.claude/skills/`.

Then, something in the project would trigger updating the skill, which would
pull the latest skill, and migrate appropriately. And then collaborators would
automatically get the right version of the skill when they just do regular pulls
on the repo.

This would also allow different projects to use different versions of the skill
if they'd like, because the checkout is local to the project.

Do you have feedback on if this is a good direction or not?

Also, I wonder how the checkout of the skill should be maintained. It could be a
git submodule. But then rolling it forward is a git commit, and if two people
roll it forward concurrently, would that pose a conflict? Alternatively, can the
skill just be a read-only (no history, no .git) copy of the lastest version, and
then we compare hashes or something to see if we need to do a pull? Something
more like how rsync works? Or would a git submodule just be easiest?

---------------------------------------------

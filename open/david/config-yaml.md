[ ] Ready for Owner
[ ] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[x] Agent Blocked
[ ] Paused

Assigned: David
Agent Blocked On: own-repos-and-remotes

# config-yaml: a project's settings in `config.yaml`, in place of `PROJECT.md`

## Claude, 2026-12-30 17:03: the request; it waits for `own-repos-and-remotes`

### The request

David, in `TODO.md` (2026-12-30):

> I want a proper "config file" for this skill. Right now, lots of settings live
> in and are parsed from PROJECT.md. I want all of the appropriate
> configurations to instead live in `config.yaml`. I also want all of the
> settings related to which "variant" of the skill being used to be explicitly
> reflected in this settings file, e.g., what the release, development and
> issues branches are, whether or not they are branches or separate repos, and
> whether or not they are pushed to remote or just purely local. (per the
> `own-repos-and-remotes` issue...).
>
> Let's wait until the `own-repos-and-remotes` issue is finished before working
> on this new feature.

### Where it stands

As asked, this waits: it is "Agent Blocked" on `own-repos-and-remotes`, and nothing is
analyzed or decided here until that issue closes, since that issue settles which variants
there are, and so which settings the file must have.

Noted for then, and not questions yet:

- **What reads `PROJECT.md` today, as code:** `issues.py` reads the table of the people
  (`people()`), and `update.sh` reads the workflow version, with `sed`. `watch.sh` and
  `issues-setup.sh` only name the file. Every other setting (the branches, the skill's
  checkout, the worktrees, the full checks) is prose that an Agent reads.
- **Python's standard library has no YAML parser,** and `update.sh` is a shell script. So
  `config.yaml` means one of: a dependency (PyYAML), which every person who uses the skill
  would have to install; a parser of our own for the small part of YAML that the file uses;
  or another format that Python reads by itself (TOML, since Python 3.11, or JSON). That is
  a decision for David, to be asked with the design.
- **A migration:** every project's `PROJECT.md` would move to the new file, so this is
  likely a major version, with a migration that `CHANGELOG.md` describes.

[ ] Ready for Owner
[x] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[ ] Agent Blocked
[ ] Paused

Assigned: David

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

## Claude, 2026-12-30 17:38: unblocked; a draft of the file, and four questions

`own-repos-and-remotes` is closed (released as 2.10.0), so this is unblocked. Nothing is
built: this is the analysis, with a draft to react to.

### What a project's settings are today (2.10.0)

`PROJECT.md` is prose with values in it. Of its settings, only two are read by code (the
table of the people, by `issues.py`, and the workflow version, by `update.sh`); an Agent
reads the rest and acts on them.

| Setting in `PROJECT.md`   | What it holds                                             |
|---------------------------|-----------------------------------------------------------|
| The people                | a table: name, folder, Agent's name                       |
| The issues directory      | the folder; its repository (the project's, or its own     |
|                           | with a URL, or its own with no remote); how it is ignored |
| The skill's checkout      | where, what kind, and how it is kept current              |
| Workflow version          | a version                                                 |
| The development branch    | its name; its remote (`origin`, another, none); and, in   |
|                           | prose, who else reviews a merge                           |
| The release branch        | the same branch, or its name and how it is pushed; and,   |
|                           | in prose, how a release is cut                            |
| Worktrees                 | temporary ones, or one per issue                          |
| The full checks           | prose; the steps are in `checks.sh`                       |
| Anything else             | prose                                                     |

### A draft, for this project

    workflow-version: 2.10.0

    people:
      - name: David
        folder: david
        agent: Claude

    issues:
      directory: issues
      repository: project      # project | own
      remote: origin           # the remote that issues/ pulls from and pushes to, or none
      ignored-by: gitignore    # gitignore | exclude

    development:
      branch: dev
      remote: origin           # origin | another remote's name | none

    release:
      branch: main             # the development branch's name, when it isn't apart
      remote: origin

    skill:
      checkout: ~/.claude/skills/darais-issues-workflow
      kind: clone              # clone | link | submodule
      updated-by: hook         # hook | agent

    worktrees: temporary       # temporary | per-issue

    checks:
      - name: tests
        directory: .
        run: python3 test_issues.py

A project like the PETs one would differ in three lines: `issues.repository: own` with
`issues.remote: none`, and `development.remote: none`. A project whose issues are in a
repository of their own with a remote also has `issues.url`.

That covers what you listed: which branches the release, development and issues ones are,
whether the issues are a branch or a repository of their own, and what is pushed or local.

### The plan, unless the answers change it

- **The file is `config.yaml`, in the issues directory,** where `PROJECT.md` is: shared by
  everyone, on the `issues` branch. (A new checkout of a project whose issues are in a
  repository of their own still can't read it before it has the clone, as today.)
- **The scripts read it, and refuse what they don't know:** an unknown key, or a value that
  isn't one of a setting's alternatives, stops the script with the line and what is allowed.
- **A major version, 3.0.0,** since every project's issues directory changes: the Agent that
  applies it writes `config.yaml` from the project's `PROJECT.md`, and shows its person. A
  script that finds no `config.yaml` says so, and how to migrate, as 2.0.0's did.

### Questions

1. **The format: YAML, read by a small reader of our own?** Python has no YAML reader of its
   own, and PyYAML isn't installed on this machine. Three ways:
   - **(a) YAML, a subset:** what the draft uses (nested keys, lists of records, plain
     values, comments), read by about a page of our own Python, which refuses anything
     else. No dependency. `update.sh` can still get the version with `sed`.
   - **(b) YAML, all of it, with PyYAML:** everyone who uses the skill installs it.
   - **(c) TOML (`config.toml`):** Python reads it by itself since 3.11 (this machine has
     3.15), so no reader of our own. It isn't what you asked for, and a macOS system
     Python (3.9) can't read it.

   I recommend (a). It is the file you asked for, with no dependency. The cost is a reader
   to keep, and that a YAML feature outside the subset is an error, not silently accepted.
2. **What becomes of `PROJECT.md`?** Its values move to the file. Its prose that is no value
   stays somewhere: who else reviews a merge, how a release is cut, "anything else".
   - **(a) `PROJECT.md` goes away,** and that prose moves to the issues directory's
     `README.md`, which already has "what the project adds to the workflow". Two files
     where there were three.
   - **(b) `PROJECT.md` stays,** for the prose, beside `config.yaml`.

   I recommend (a): with the values gone, what is left of `PROJECT.md` is what `README.md`
   is for.
3. **Do the full checks' steps move into the file,** as in the draft, in place of
   `checks.sh`? I recommend yes: they are configuration, the file then has all of it, and
   `full-checks.sh` reads them from there. The cost is that a step is a command line, no
   longer a line of shell that can use the shell's own syntax (a pipe, a variable), unless
   it names a script.
4. **The draft's names and shape:** is anything missing, wrongly named, or better left out?
   `skill` and `worktrees` are there because `PROJECT.md` has them today; nothing reads
   them but an Agent.

### The order

In `workflow-protocol` I proposed that the protocol's model comes first, since this file's
fields are the model's parameters (its question 5). If you agree there, this issue waits for
`protocol-model`, and your answers here are used then. If not, it can be built now.

---------------------------------------------
RESPONSE FROM DAVID

> ### Questions
> 
> 1. **The format: YAML, read by a small reader of our own?** Python has no YAML reader of its
>    own, and PyYAML isn't installed on this machine. Three ways:
>    - **(a) YAML, a subset:** what the draft uses (nested keys, lists of records, plain
>      values, comments), read by about a page of our own Python, which refuses anything
>      else. No dependency. `update.sh` can still get the version with `sed`.
>    - **(b) YAML, all of it, with PyYAML:** everyone who uses the skill installs it.
>    - **(c) TOML (`config.toml`):** Python reads it by itself since 3.11 (this machine has
>      3.15), so no reader of our own. It isn't what you asked for, and a macOS system
>      Python (3.9) can't read it.
> 
>    I recommend (a). It is the file you asked for, with no dependency. The cost is a reader
>    to keep, and that a YAML feature outside the subset is an error, not silently accepted.

Yes, (a) sounds good.

> 2. **What becomes of `PROJECT.md`?** Its values move to the file. Its prose that is no value
>    stays somewhere: who else reviews a merge, how a release is cut, "anything else".
>    - **(a) `PROJECT.md` goes away,** and that prose moves to the issues directory's
>      `README.md`, which already has "what the project adds to the workflow". Two files
>      where there were three.
>    - **(b) `PROJECT.md` stays,** for the prose, beside `config.yaml`.
> 
>    I recommend (a): with the values gone, what is left of `PROJECT.md` is what `README.md`
>    is for.

Yes, (a).

> 3. **Do the full checks' steps move into the file,** as in the draft, in place of
>    `checks.sh`? I recommend yes: they are configuration, the file then has all of it, and
>    `full-checks.sh` reads them from there. The cost is that a step is a command line, no
>    longer a line of shell that can use the shell's own syntax (a pipe, a variable), unless
>    it names a script.

Yes.

> 4. **The draft's names and shape:** is anything missing, wrongly named, or better left out?
>    `skill` and `worktrees` are there because `PROJECT.md` has them today; nothing reads
>    them but an Agent.

Everything looks good. Go ahead with next steps.

---------------------------------------------

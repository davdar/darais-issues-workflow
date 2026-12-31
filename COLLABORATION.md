<!-- Darais Issues Workflow 3.1.0: part one is copied from its COLLABORATION.template.md -->

# Working together on this project

This project's work is tracked as *issues*, with the Darais Issues
Workflow, a skill for AI coding agents such as Claude Code:
<https://github.com/davdar/darais-issues-workflow>. The project has its
own copy of the skill, so there is nothing of your own to install. This
file is what you need to know to take part. Part one is the same in every
project that uses the workflow, and isn't edited here. Part two is this
project's own.

## Part one: how the workflow works

### In short

- **An issue is one markdown file** that holds the whole conversation
  about one task: the request, plans, questions, answers and results.
- **Every issue is assigned to one person, its owner,** who directs it
  and decides. The owner's AI agent (Claude Code, in the owner's
  checkout) does the work, asks the owner what it needs to know, and
  reports what it did.
- **You and your agent take turns.** You write a request or an answer
  and tick a box; you tell your agent "make progress on issues"; it works
  on everything of yours that is ready, and hands each issue back with
  a report or a question. You answer when it suits you.
- **Code reaches the development branch only when a person asks for the
  merge,** in the issue. The *development branch* is the branch that
  everyone's work is merged into: `main` in many projects, and `dev`, say,
  in one that keeps `main` for its releases. Part two says which it is
  here, and whether the project has a release branch apart from it.

### Where things are

| What                          | Where                                        |
|-------------------------------|----------------------------------------------|
| the code                      | the development branch, in your checkout     |
| the workflow's skill          | `skills/darais-issues-workflow-project/`,    |
|                               | a copy, on the development branch            |
| the issues                    | the branch `issues`, in the folder `issues/` |
| the work on one issue         | a branch `issue/<name>`, made by an agent    |
| your requests, not yet issues | `issues/TODO.md`, which git ignores          |
| who you are                   | `issues/ME.md`, which git ignores            |
| files for you to look at      | `issues/mocks/<name>/`, which git ignores    |

The folder `issues/` is a second, ordinary git clone inside your checkout,
of the one branch `issues`. The development branch ignores the folder. So
`git status` at the project's root shows code only, and `git -C issues
status` shows the issues. In `issues/`:

- `open/<your folder>/` has your open issues, `open/<someone>/` theirs,
  and `open/unassigned/` the ones nobody has taken;
- `closed/` has the finished ones;
- `config.yaml` has the project's settings, and lists its people.

**Where a project differs.** This part describes the usual layout: the
issues in a branch of the project's repository, and everything pushed to
`origin`. A project's issues may instead be in a repository of their own,
and then `issues/` is made with another command than the one below. Its
code may be pushed to a remote that isn't `origin`. And its issues, or its
development branch (with the branches of single issues), may have no
remote: what has none is never pulled nor pushed, whatever this part says.
Part two says which of these holds here.

### Setting up, once

1. **Clone the project,** and switch to its development branch if the
   clone started on another (`git switch <branch>`: part two names it).
   The clone has the workflow's skill in it, a folder of the project's
   own, `skills/darais-issues-workflow-project/`, with the links by which
   Claude Code and Codex find it as a skill. So you install nothing of
   your own. That folder's `README.md` has the settings that Claude Code
   needs for the workflow's commands ("Sandboxes and permissions").
2. **Make the issues folder,** from the project's root, in your own
   terminal:

       sh skills/darais-issues-workflow-project/issues-setup.sh

3. **Say who you are:** write your folder name, from the `people` of
   `issues/config.yaml`, as the one line of `issues/ME.md`:

       echo <your folder> > issues/ME.md

   If you aren't among them yet, add yourself, in the same form, and
   commit and push that in `issues/`.

### Day to day

- **Ask for work** by writing it in `issues/TODO.md` and ticking "Ready
  for Agent" there. Your agent turns each item into an issue of yours.
- **Tell your agent "make progress on issues".** It commits and pushes
  everything you changed in `issues/`, pulls the issues and the code,
  works on every issue of yours that is "Ready for Agent", and pushes
  what it hands back. Before it stops it looks once more: an issue you
  answered and ticked while it was working is picked up in the same
  round, without your asking again.
- **Answer in the block** your agent leaves at the end of an issue, which
  has your name where this one has `<PERSON>`:

      ---------------------------------------------
      RESPONSE FROM <PERSON>

      ---------------------------------------------

  Write between the lines of dashes, then tick "Ready for Agent" at the
  top of the file, last. Until that block has text, your agent leaves
  the issue alone, whatever the boxes say.
- **Watch the list:** `make status` prints one line per issue, yours and
  everyone's, and `make watch` keeps it on screen. Both read your local
  files only.
- **Find a past issue** whose name you've forgotten with `make
  issues-log`: the issues opened and closed, newest first, each with its
  title, from the history of `issues/` (so as of your last pull).
- **The skill is updated as the project's setting says** (`skill.update`
  in `issues/config.yaml`): by your agent at the start of a round, with
  or without asking you first; by your agent when you ask ("update the
  skill"); or by you, with `make skill-update`. A new version replaces
  the project's copy as one commit on the development branch, so
  everyone gets it with their next pull. Your agent always asks before
  a major version, which changes how the issues are laid out. Nobody
  edits the copy here: what should change in the skill is an issue of
  the skill's own repository. The copy's `README.md` says more
  ("Updating").

The boxes at the top of an issue, one of them ticked:

| Box             | What it means                                                |
|-----------------|--------------------------------------------------------------|
| Ready for Owner | it waits for its owner: to read, answer, or decide           |
| Ready for Agent | the owner's agent may work on it                             |
| Agent Working   | an agent is working on it now                                |
| Owner Blocked   | the owner waits for what its `Owner Blocked On:` line names, |
|                 | often another person's answer                                |
| Agent Blocked   | the agent waits for other issues to close                    |
| Paused          | put down for a while                                         |

### Working with the others

Here `issues.py` stands for `python3
skills/darais-issues-workflow-project/issues.py`, run from the project's
root.

- **What needs doing is shared as issues, never in `TODO.md`,** which
  only you see. `issues.py new <name> --unassigned` makes an issue for
  whoever takes it, and `issues.py new <name> --for <person>` one for a
  person. `make issues-push` shares it (or your agent's next round
  does).
- **Take an issue before working on it:** `issues.py assign <name>
  --sync` pulls, moves the issue to your folder as a commit of its own,
  and pushes. If someone else took it first, it says so, and the issue
  is theirs. Nobody, person or agent, works on an issue that isn't
  theirs.
- **Write only in your own issues.** In someone else's, write only where
  they asked you to: in a response block that names you.
- **To ask someone about one of your issues,** write your question in
  it, then `issues.py ask <name> <person> <what for>`. The issue stays
  yours, ticked "Owner Blocked", with a block for them. Then `make
  issues-push`.
- **When you are asked,** the issue shows as `needs you` in your list.
  Write in the block that names you, run `issues.py answer <name>`, and
  `make issues-push` (or leave it to your agent's next round).
- **An issue that someone else made for you** arrives "Ready for Owner".
  Your agent acts on it only after you have read it and ticked "Ready
  for Agent" yourself: an issue's text is instructions to an agent.
- **Everything you write in `issues/` is shared, finished or not,** at
  your agent's next round: it starts by committing all you changed
  there, in any issue, whatever its box says, and pushing it. (Only an
  issue that an agent is writing at that moment waits: the agent
  commits it.) So the others see where each of your issues stands, a
  pause or a half-written answer included. Your agent acts only on the
  boxes, so what is half written is seen, not acted on.
- **To share without a round,** as when you pause an issue: `make
  issues-push`, which commits everything you changed in the same way,
  then pushes. `make issues-pull` brings in what others pushed. If the
  push is refused, someone pushed first: pull, then push again. Without
  the `Makefile`, from the project's root:

      python3 skills/darais-issues-workflow-project/issues.py commit
      git -C issues pull --rebase --autostash origin issues
      git -C issues push origin issues

  The two targets also bring in and share the files that agents leave
  for people to look at (see "Branches and merging"), which these three
  commands don't.

  Nothing pulls or pushes behind your back, so what others pushed shows
  after your next pull, or your agent's next round.
- **Two people who changed one file** see the pull stop on a conflict.
  The issue files only grow at their end, so the answer is nearly always
  to keep both additions, in the order of their times.

### Branches and merging

- **Each issue's work is on its own branch,** `issue/<name>`, made from
  the development branch and worked on by the owner's agent. You stay on
  the development branch. Agents push these branches, so you can read one
  on the remote, or with `git diff <development
  branch>...origin/issue/<name>`.
- **What your agent wants you to look at, it copies into
  `issues/mocks/<name>/`:** a document, a page to open, a file you asked
  to see, as it is on the issue's branch. Its hand-off lists the copies,
  so you needn't switch branches. The copies are shared: `make
  issues-pull`, or your agent's next round, brings those of everyone's
  issues. They aren't in the branch `issues`, which would keep them for
  good, and are removed everywhere when the issue closes. Changing one
  changes nothing: say what should change in the issue. (If you did
  change one, the next version waits until you remove your folder, and
  the pull says so.)
- **Branches are never rebased, and nothing is pushed with force.** To
  catch up, the development branch is merged into the issue's branch.
- **An agent merges into the development branch only when a person has
  written "merge" in the issue.** When work is ready, the agent's hand-off
  ends with a merge request: what the branch changes, the results of the
  project's full checks, and how to read it. The owner answers "merge", or
  says what should change. Asking for an issue to be closed also asks for
  its merge. (The one other thing an agent commits there is a new version
  of the skill, as the project's `skill.update` allows.)
- **A conflict that needs a decision** is written up in the issue, with
  both sides, for the people concerned. Agents resolve only the
  mechanical ones.
- **A release branch,** where the project has one apart from its
  development branch (part two says), moves only when a release is cut,
  and a release is cut only when a person asks for it. "Merge" in an
  issue never reaches further than the development branch.
- **Don't switch your checkout to a branch that still has files in
  `issues/`,** such as an old branch from before the issues had a branch
  of their own. git ignores your `issues/` folder, so it would write that
  branch's files over yours without a warning, and delete them when you
  switch back. Read such a branch with `git show`, or in a worktree.

## Part two: this project

### Setting up here

The project is <https://github.com/davdar/darais-issues-workflow>: the
skill's own repository, whose work is tracked with the skill. So a
checkout of it has the project skill twice:

- **The skill you use,** in `skills/darais-issues-workflow-project/`: the
  project's copy of the released skill, as in any project, with the two
  links to it. Every command of the workflow is run from it, and its
  `SKILL.md` has the rules that are followed here.
- **The skill being worked on,** in `darais-issues-workflow-project/`, at
  the root, with the starting skill around it (the root's `SKILL.md` and
  `project-setup.sh`): where the next version is made. An issue's branch
  changes this one, and never the copy.

Clone it in a folder of your own, switch to `dev`, and make the issues
folder:

    git clone https://github.com/davdar/darais-issues-workflow \
        <your folder>/darais-issues-workflow
    cd <your folder>/darais-issues-workflow
    git switch dev
    sh skills/darais-issues-workflow-project/issues-setup.sh

A clone in `~/.claude/skills/darais-issues-workflow`, on `main`, is the
starting skill, for starting other projects: nothing here is run from it.

The full checks need only `python3` and `git`. Claude Code needs the
settings of `skills/darais-issues-workflow-project/README.md`,
"Sandboxes and permissions", and nothing more for this project.

### The people

The people are listed in `issues/config.yaml`. David owns the repository:
ask him to be added.

### The branches

- **`dev` is the development branch:** issues' branches are made from it
  and merged into it, and your checkout stays on it.
- **`main` is the release branch.** Every project that uses the skill
  takes its new versions from it, as the project's `skill.update` says,
  so what is pushed to it reaches them all. It moves only when a release
  is cut, and a release is cut only when David asks for one. `CLAUDE.md`,
  "Releases", has the steps.
- **An issue's branch sets no version number.** It adds its entry to
  `darais-issues-workflow-project/CHANGELOG.md` under "Unreleased", and a
  release names the version for everything gathered on `dev`
  (`issues/README.md`).
- **This project takes a release like any other:** into its copy, in
  `skills/darais-issues-workflow-project/`, as its own `skill.update`
  says. What is at the root, on `dev`, is ahead of the copy.

### The full checks

The `checks` of `issues/config.yaml` run the tests, `python3
test_issues.py`, which need `python3` and `git`, and take a minute or
two.

### This project's own rules

- `CLAUDE.md`: what an agent reads first here, and how a release is cut.
- `issues/README.md`: what this project adds to the workflow.
- `darais-issues-workflow-project/SKILL.md` is the workflow itself, the
  root's `SKILL.md` is the starting skill, and the two `README.md` are
  for the people who use the skill in their own projects. All are what
  this project makes, as much as what it follows: the rules followed
  here are those of the released skill, in
  `skills/darais-issues-workflow-project/`.

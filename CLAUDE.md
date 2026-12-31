# The Darais Issues Workflow: its own repository

This repository is the Darais Issues Workflow skill, and tracks its own
work with it, in `issues/`. Read
`skills/darais-issues-workflow-project/SKILL.md`, `issues/config.yaml`
and `issues/README.md` before working on an issue.

The skill that tracks this project is the released one, in
`skills/darais-issues-workflow-project/` (the project's own copy, as in
any project): the workflow's commands are run from there. The root of
this checkout, on `dev`, is the skill being worked on: the starting
skill, and the project skill in `darais-issues-workflow-project/`.

## Releases

`main` is the release branch: every project that uses the skill takes
its new versions from it. A release is cut only when David asks for one,
and gives one version number to everything merged into `dev` since the
last one.

1. **What is released:** the entries under `## Unreleased` in
   `darais-issues-workflow-project/CHANGELOG.md`, on `dev`, pulled. With
   none, there is nothing to release.
2. **The number,** unless David named it: a major version when a
   project's issues directory must be migrated, a minor one when the
   workflow changes (`SKILL.md`, what a script does, a template), a patch
   for a fix that asks nothing of a project. A major release is shown to
   David before it is cut.
3. **The release commit,** on `dev`, in the main checkout, named
   `X.Y.Z: <what it is>`, in `darais-issues-workflow-project/`:
   - in `CHANGELOG.md`, `## Unreleased` becomes `## X.Y.Z (<date>)`, with
     a first paragraph that says what the release is;
   - the version in `SKILL.md` (its line `Version X.Y.Z.`) and in
     `config.template.yaml`;
   - the first line of `COLLABORATION.template.md`, only if its part one
     changed since the last release.
4. **The tests,** at that commit: `python3 test_issues.py`. A failure
   stops the release.
5. **The pushes,** each a plain command: `git push origin dev`, then
   `git push origin dev:main`, which moves `main` to the release by a
   fast-forward, then `git fetch origin main:main` for the local `main`.
   Nothing is committed on `main` itself. No tag.
6. **This project takes the release** like any other, into its own
   copy, at its next round, as its `skill.update` says.

#!/usr/bin/env python3
"""The Darais Issues Workflow, a step at a time (see SKILL.md, PROTOCOL.md).

    workflow.py [--dir DIR] <command> [--dry-run] [--cd]

The steps. Each runs the plain commands that it is made of, git's and the
small commands below, as the project's config.yaml and the state of the issues
directory call for, and prints each with what it printed. At the first that
fails it stops, and prints what is left. Every step can be asked again: it goes
on from where things are.

    sync
        The issues directory against its remote: commit my changes to the
        issues, pull them, push them, fetch everyone's mocks and put them in
        mocks/; then `publish`. With `issues.remote: none`, the commit alone.
    publish
        Push what is committed in the issues directory and its remote lacks:
        the branch `issues`, and the mocks of my issues; and delete the closed
        issues' mocks on the remote. It commits nothing: `sync` does.

    --dry-run, -n
        Print the step's commands, and run none. The list is a shell script:
        a line that isn't a command is a comment.
    --cd
        Write a git command as `cd <directory>` and the plain command, in
        place of `git -C <directory> <command>`.

The small commands: they change files in the issues directory and reach no
remote. Each is issues.py's of the same name, with its options.

    commit
        Commit everything that changed in the issues directory, but for the
        files of locked issues.
    mocks [--refs]
        Bring the folders mocks/<issue>/ and the refs they are published as
        into step, and print the push and the deletion that are left to run.

    help [<command>]
        Print this; or a command's lines, its transitions in PROTOCOL.md, and
        the setting that skips each line.

The issues directory is --dir DIR, or the ISSUES_DIR environment variable, or
else issues/ in the working directory. "My" is of the person in its ME.md.
"""

import collections
import os
import re
import shlex
import subprocess
import sys
import textwrap

import issues

# ---------------------------------------------------------------- the table
#
# What the steps are made of, in the names of the model (protocol/src/*.rs), to be read beside
# PROTOCOL.md. test_issues.py, `Protocol`, holds the two to each other.

# Where a command runs: anywhere, as one of this script's own small commands; or in the issues
# directory, as git's.
SMALL, IN_ISSUES = "workflow.py", "the issues directory"

COMMANDS = {    # effects::Command: where it runs, and its line
    "IssuesCommit":           (SMALL,     "commit"),
    "IssuesMocks":            (SMALL,     "mocks"),
    "GitPullIssues":          (IN_ISSUES, "git pull --rebase --autostash origin issues"),
    "GitPushIssues":          (IN_ISSUES, "git push origin issues"),
    "GitFetchMocks":          (IN_ISSUES,
                               "git fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'"),
    "GitPushMocks":           (IN_ISSUES, "git push origin refs/mocks/{issue}"),
    "GitDeleteMocksOnRemote": (IN_ISSUES, "git push origin --delete refs/mocks/{issue}"),
    # In no step's lines: the ways out of a pull that stopped.
    "GitRebaseAbort":         (IN_ISSUES, "git rebase --abort"),
    "GitRebaseSkip":          (IN_ISSUES, "git rebase --skip"),
}

SKIPPED = {     # effects::Because: its setting, and the commands it turns off
    "IssuesHaveNoRemote": ("issues.remote: none",
                           ["GitPullIssues", "GitPushIssues", "GitFetchMocks", "IssuesMocks",
                            "GitPushMocks", "GitDeleteMocksOnRemote"]),
}

# A line of a step that is needed only when the state has something for it (READINGS, by name).
# When it has not, the line is shown as not needed, `otherwise` saying why, or left out if that
# is None.
When = collections.namedtuple("When", "command reading otherwise", defaults=[None])
# A step's last line: the step that goes on from here. A dry run ends there, since the text of
# what follows depends on what the lines above it find.
Then = collections.namedtuple("Then", "step")

# How a step knows a fact that a transition's guard asks for.
READ, NOT_KNOWN = "read from the state", "not known until it is tried"

# `says` is what the step does, for a dry run's first line; `skipped`, the same with no remote;
# `nothing`, when it has no line.
Step = collections.namedtuple("Step", "says skipped nothing does lines facts")

STEPS = {       # a command: the transitions it is, its lines, and its facts
    "sync": Step(
        says="{whose} changes are committed, the issues pulled and pushed, and everyone's mocks "
             "fetched",
        skipped="{whose} changes are committed",
        nothing=None,
        does=["checkout::CommitPersonsChanges", "checkout::PullIssues", "checkout::PushIssues",
              "checkout::FetchMocks", "checkout::ReconcileMocks"],
        lines=["IssuesCommit", "GitPullIssues",
               When("GitPushIssues", "commits_to_push_by_then",
                    "origin has every commit of the issues"),
               "GitFetchMocks", "IssuesMocks", Then("publish")],
        facts={"anything_changed": READ, "result": NOT_KNOWN, "brought": NOT_KNOWN,
               "issue": READ, "folder": READ}),
    "publish": Step(
        says="what is committed here, and origin lacks, is pushed",
        skipped="the issues have no remote to push to",
        nothing="nothing that is committed here is left to push, of the issues or of the mocks "
                "of {whose} issues",
        does=["checkout::PushIssues", "checkout::PushMocks", "checkout::DeleteMocks"],
        # The first two are one command when both are needed. The branch goes before the
        # deletion, so that whoever pulls in between finds the issue closed. The fetch is what
        # records that origin has the mocks, or no longer has them, so that the step asked again
        # doesn't push them, or delete them, twice.
        lines=[When("GitPushIssues", "commits_to_push"), When("GitPushMocks", "mocks_to_push"),
               When("GitDeleteMocksOnRemote", "mocks_to_delete"),
               When("GitFetchMocks", "mocks_to_push_or_delete")],
        facts={"result": NOT_KNOWN, "issue_is_its_persons": READ}),
}


# ---------------------------------------------------------------- the state

def will_commit():
    """Whether `commit` has something to commit."""
    return any(code != "AD" and not (issues.is_locked(path) or issues.is_locked(old))
               for code, path, old in issues.changes())


def is_ahead():
    """Whether the branch has a commit that origin lacks, as of the last fetch or push."""
    origin = "refs/remotes/origin/issues"
    is_known = issues.git("rev-parse", "--verify", "--quiet", origin).returncode == 0
    count = issues.git_or_exit("what is left to push can't be read", "rev-list", "--count",
                               "refs/heads/issues", *(["^" + origin] if is_known else []))
    return count.stdout.strip() != "0"


def mocks_left():
    """The issues whose mocks are left to push, and those whose mocks are left to delete on the
    remote: what `mocks` prints, read from the refs, with nothing changed."""
    mine, _ = issues.me_or_why(issues.people())
    refs, fetched_refs = issues.mock_refs(issues.MOCKS), issues.mock_refs(issues.FETCHED_MOCKS)
    to_push, to_delete = [], []
    for issue in sorted({*refs, *fetched_refs}):
        local, fetched = refs.get(issue), fetched_refs.get(issue)
        closed = os.path.exists(issues.in_issues("closed", issue + ".md"))
        paths = issues.issue_paths(issue)
        if closed + len(paths) != 1:
            continue
        if closed:
            if fetched:
                to_delete.append(issue)
        elif mine is not None and issues.folder_of(paths[0]) == mine.folder and local \
                and local != fetched and (fetched is None or issues.is_ancestor(fetched, local)):
            to_push.append(issue)
    return to_push, to_delete


# What a line may depend on (`When`), by name: whether there is any, or the issues that have it.
READINGS = {
    "commits_to_push": is_ahead,
    "commits_to_push_by_then": lambda: will_commit() or is_ahead(),
    "mocks_to_push": lambda: mocks_left()[0],
    "mocks_to_delete": lambda: mocks_left()[1],
    "mocks_to_push_or_delete": lambda: any(mocks_left()),
}


def is_rebase_stopped():
    git_dir = issues.git("rev-parse", "--absolute-git-dir").stdout.strip()
    return any(os.path.isdir(os.path.join(git_dir, name))
               for name in ("rebase-merge", "rebase-apply"))


def unmerged():
    """The files that are in conflict."""
    out = issues.git_or_exit("the issues directory can't be read", "diff", "--name-only",
                             "--diff-filter=U", "-z").stdout
    return [path for path in out.split("\0") if path]


# ---------------------------------------------------------------- the plan

# The lines of a plan, beside Then. `words` is a command, as a list; `name` is its name in
# COMMANDS.
Run = collections.namedtuple("Run", "name words")
Cd = collections.namedtuple("Cd", "directory")
Off = collections.namedtuple("Off", "why commands")  # Not run: skipped, or not needed.
ByHand = collections.namedtuple("ByHand", "what")


def this_script(*words):
    return ["python3", os.path.abspath(__file__), "--dir", issues.ISSUES, *words]


def command_words(name, uses_cd, on=("<issue>",)):
    """A command of the table, as it is run: its {issue} is each of the issues that it is `on`,
    and its directory is in it, unless a `cd` goes before it."""
    where, line = COMMANDS[name]
    words = [word.replace("{issue}", issue) for word in shlex.split(line)
             for issue in (on if "{issue}" in word else [""])]
    if where == SMALL:
        return this_script(*words)
    return words if uses_cd else [words[0], "-C", issues.ISSUES, *words[1:]]


def skipped_by(name, settings):
    """The setting that turns a command off in this project, or None."""
    for setting, names in SKIPPED.values():
        key, _, value = setting.partition(": ")
        if name in names and settings[key] == value:
            return setting
    return None


def make_plan(step, settings, uses_cd):
    """The step's lines, from the settings and the state as it is now."""
    plan = []

    def turn_off(why, name):
        words = command_words(name, uses_cd)
        if plan and isinstance(plan[-1], Off) and plan[-1].why == why:
            plan[-1].commands.append(words)
        else:
            plan.append(Off(why, [words]))

    for line in STEPS[step].lines:
        if isinstance(line, Then):
            # Where all that it does is skipped, there is nothing to go on with.
            if not all(skipped_by(when.command, settings) for when in STEPS[line.step].lines):
                plan.append(line)
            continue
        name = line.command if isinstance(line, When) else line
        setting = skipped_by(name, settings)
        if setting:
            turn_off(f"skipped, {setting}", name)
            continue
        found = READINGS[line.reading]() if isinstance(line, When) else True
        if not found:
            if line.otherwise:
                turn_off(f"not needed, {line.otherwise}", name)
            continue
        words = command_words(name, uses_cd, *([found] if isinstance(found, list) else []))
        if name == "GitPushMocks" and plan and isinstance(plan[-1], Run) \
                and plan[-1].name == "GitPushIssues":
            # One push for the two: the refs, after the branch.
            plan[-1].words.extend(word for word in words if word.startswith(issues.MOCKS))
        else:
            plan.append(Run(name, words))
    return add_cds(plan) if uses_cd else plan


def add_cds(plan):
    """A plan of plain git commands, with a `cd` before those that need one, and one back to the
    project's root at its end."""
    root = os.path.dirname(issues.ISSUES)
    found, here = [], root
    for item in plan:
        if isinstance(item, Run) and COMMANDS[item.name][0] == IN_ISSUES and here == root:
            here = issues.ISSUES
            found.append(Cd(here))
        if isinstance(item, (Then, ByHand)) and here != root:
            here = root
            found.append(Cd(here))
        found.append(item)
    return found + ([Cd(root)] if here != root else [])


# ---------------------------------------------------------------- the plan, printed and run

def quoted(words):
    """A command as a person types it. (A placeholder, in a command that isn't run, is left as
    it is.)"""
    return " ".join(word if "<issue>" in word else shlex.quote(word) for word in words)


def asked(step, uses_cd, *options):
    """The command line that asks for a step, in the same style of lines."""
    return quoted(this_script(step, *options, *(["--cd"] if uses_cd else [])))


def comment(text):
    return textwrap.wrap(text, 90, initial_indent="# ", subsequent_indent="# ",
                         break_long_words=False, break_on_hyphens=False)


def item_lines(item, uses_cd):
    """The lines that print an item of a plan."""
    if isinstance(item, Run):
        return [quoted(item.words)]
    if isinstance(item, Cd):
        return [quoted(["cd", item.directory])]
    if isinstance(item, Off):
        return [f"# {item.why}:", *(f"#     {quoted(words)}" for words in item.commands)]
    if isinstance(item, ByHand):
        return comment(f"by hand: {item.what}")
    return [f"# then: {asked(item.step, uses_cd, '--dry-run')}"]


def whose():
    name = issues.whose()
    return f"{name}'s" if name else "its person's"


def show(step, plan, uses_cd):
    """What a dry run prints: what the step does, with the model's names, and its lines."""
    row = STEPS[step]
    if not plan:
        says = row.nothing
    elif any(isinstance(item, Off) and item.why.startswith("skipped") for item in plan):
        says = row.skipped
    else:
        says = row.says
    names = f" ({', '.join(row.does)})" if plan else ""
    for line in comment(f"{step}: {says.format(whose=whose())}{names}"):
        print(line)
    for item in plan:
        for line in item_lines(item, uses_cd):
            print(line)


def execute(words, directory):
    """Run a command, printing what it prints as it comes, indented; its status."""
    try:
        process = subprocess.Popen(words, cwd=directory, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   encoding="utf-8", errors="replace")
    except OSError as error:
        print(f"    {error}", flush=True)
        return 127
    with process:
        for line in process.stdout:
            print("    " + line.rstrip("\n"), flush=True)
    return process.returncode


def run_plan(step, plan, uses_cd):
    """Run a plan's commands, in order; the step that goes on from there, or None. `step` is
    what was asked for, which a stop names."""
    here = None
    for i, item in enumerate(plan):
        if isinstance(item, Then):
            return item.step
        for line in item_lines(item, uses_cd):
            print(line, flush=True)
        if isinstance(item, Cd):
            here = item.directory
        if isinstance(item, Run):
            status = execute(item.words, here)
            if status != 0:
                stop(step, item, status, here, plan[i:], uses_cd)
    return None


def stop(step, item, status, here, left, uses_cd):
    """A command failed: say which, and what is known of why, print what is left, and exit."""
    where = f", in {here}" if here and COMMANDS[item.name][0] == IN_ISSUES else ""
    lines = [f"{step} stopped: `{quoted(item.words)}` failed (status {status}){where}.",
             "Nothing after it was run."]
    if is_rebase_stopped():
        lines += way_out(step, uses_cd)
    elif item.name in ("GitPushIssues", "GitPushMocks"):
        lines += ["Nothing is left half done: what is committed here stays committed. If origin "
                  "refused the push,", "someone else pushed first: this pulls what they pushed, "
                  "then pushes again:", "    " + asked("sync", uses_cd)]
    elif item.name == "GitDeleteMocksOnRemote":
        lines += ["If origin no longer has them, someone else deleted them first: this fetches, "
                  "and goes on from there:", "    " + asked("sync", uses_cd)]
    else:
        lines += ["Once what it says above is settled, ask again:",
                  "    " + asked(step, uses_cd)]
    print("\n".join(lines), file=sys.stderr, flush=True)
    print("Left:")
    for item in ([Cd(here)] if here else []) + left:
        for line in item_lines(item, uses_cd):
            print(line)
    sys.stdout.flush()
    sys.exit(1)


def carry_out(step, settings, uses_cd):
    """A run: the step's plan, then, from the state that it leaves, that of the step that goes
    on from there; and a last line that says what was done."""
    ran, part = [], step
    while part is not None:
        plan = make_plan(part, settings, uses_cd)
        ran += plan
        part = run_plan(step, plan, uses_cd)
    skipped = [item.why for item in ran
               if isinstance(item, Off) and item.why.startswith("skipped")]
    if skipped:
        print(f"{step}: done. Nothing is pulled or pushed ({skipped[0].partition(', ')[2]}).")
    elif ran:
        print(f"{step}: done. Nothing is left to push.")
    else:
        print(f"{step}: {STEPS[step].nothing.format(whose=whose())}")


# ---------------------------------------------------------------- refusals

def way_out(step, uses_cd):
    """A pull stopped on a conflict: in which file, and the commands that lead out of it."""
    files = unmerged()
    subject = issues.git("log", "-1", "--format=%s", "REBASE_HEAD").stdout.strip()
    assignment = re.fullmatch(r"(\S+): (?:assigned to .+|unassigned)", subject)
    person = issues.whose() or "its person"
    if not files:
        why = ["A rebase is stopped there, with no file left in conflict:"]
        plan = [ByHand(f"{person} finishes it, in {issues.ISSUES}: `git rebase --continue`, or "
                       f"`git rebase --abort` to undo it")]
    elif assignment and {issues.issue_name(path) for path in files} == {assignment.group(1)}:
        why = [f"A pull stopped on a conflict in {', '.join(files)}, at this checkout's own",
               f"commit \"{subject}\". Someone else moved the issue first, and it is",
               "theirs. To drop that commit:"]
        plan = [Run("GitRebaseSkip", command_words("GitRebaseSkip", uses_cd))]
    else:
        why = [f"A pull stopped on a conflict in {', '.join(files)}, at this checkout's own",
               f"commit \"{subject}\". To put the directory back as it was before",
               "the pull, with that commit whole:"]
        plan = [Run("GitRebaseAbort", command_words("GitRebaseAbort", uses_cd)),
                ByHand(f"{person} settles {', '.join(files)}, which someone else changed too, "
                       f"and pushed first")]
    lines = [line for item in (add_cds(plan) if uses_cd else plan)
             for line in item_lines(item, uses_cd)]
    return [*why, *("    " + line for line in lines),
            "Then ask again:", "    " + asked(step, uses_cd)]


def refuse(step, *lines):
    sys.exit("\n".join([f"{step} is refused. {lines[0]}", *lines[1:]]))


def check(step, uses_cd):
    """Refuse the step where the state already shows that it can't go through. The project's
    settings, by their dotted keys, when it can. (`issues.prepare` would make a missing TODO.md,
    and a dry run changes nothing.)"""
    directory = issues.ISSUES
    setup = quoted(["sh", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                       "issues-setup.sh")])
    if not os.path.isdir(directory):
        refuse(step, f"There is no issues directory {directory}. A person makes it, from",
               "the project's root:", f"    {setup}")
    # Without one, git there would work on the project's own branch.
    if not os.path.exists(os.path.join(directory, ".git")):
        refuse(step, f"{directory} has no .git of its own. A person makes it a clone of the",
               "issues, from the project's root:", f"    {setup}")
    # Before the settings, which may be what the conflict is in.
    if is_rebase_stopped():
        refuse(step, *way_out(step, uses_cd))
    files = unmerged()
    if files:
        refuse(step, f"{', '.join(files)} in {directory} is in conflict, and no rebase is",
               "stopped: put it right by hand, then ask again.")
    issues.need_config()
    if issues.old_issues() or issues.todo_is_old():
        refuse(step, f"{directory} is laid out for version 1.x of the workflow: `issues.py",
               "migrate` comes first (CHANGELOG.md, 2.0.0, says how).")
    settings = issues.dotted("", issues.settings())
    branch = issues.git("symbolic-ref", "--short", "HEAD").stdout.strip()
    if settings["issues.remote"] != "none" and branch != "issues":
        refuse(step, f"{directory} is on {branch or 'no branch'}, and not on its branch `issues`.")
    return settings


# ---------------------------------------------------------------- the command line

# The small commands of this script, by what is typed: their names in COMMANDS.
SMALL_COMMANDS = {line: name for name, (where, line) in COMMANDS.items() if where == SMALL}


def general_line(name):
    """A command's line for any project."""
    where, line = COMMANDS[name]
    if where == SMALL:
        return f"python3 <checkout>/workflow.py --dir <issues> {line}"
    return line.replace("git ", "git -C <issues> ", 1).replace("{issue}", "<issue>")


def show_help(command):
    """A command's row of the table."""
    if command in SMALL_COMMANDS:
        name = SMALL_COMMANDS[command]
        print(f"{command}: a small command, `issues.py {command}`, whose help says what it does.\n"
              f"It is effects::Command::{name} in the model.")
        for setting, names in SKIPPED.values():
            if name in names:
                print(f"A step skips it with {setting}.")
        return
    row = STEPS[command]
    print(f"usage: workflow.py [--dir DIR] {command} [--dry-run] [--cd]\n")
    print("Its transitions, in PROTOCOL.md:")
    for name in row.does:
        print(f"    {name}")
    print("\nIts lines (<checkout> is the skill's, <issues> the issues directory):")
    for line in row.lines:
        if isinstance(line, Then):
            print(f"    then `{line.step}`, from the state that the lines above leave")
            continue
        name = line.command if isinstance(line, When) else line
        print(f"    {general_line(name)}")
        if isinstance(line, When):
            print(f"        only if there are {line.reading.replace('_', ' ')}")
        for setting, names in SKIPPED.values():
            if name in names:
                print(f"        skipped with {setting}")
    print("\nWhat its transitions go by, and how it is known:")
    for fact, how in row.facts.items():
        print(f"    {fact}: {how}")


def main(args):
    directory, words, options = issues.ISSUES, [], set()
    args = list(args)
    while args:
        arg = args.pop(0)
        if arg == "--dir" and args:
            directory = args.pop(0)
        elif arg in SMALL_COMMANDS and not words and not options:
            # issues.py's own command, with whatever options it has.
            issues.main(["--dir", directory, arg, *args])
            return
        elif arg in ("--dry-run", "-n", "--cd"):
            options.add("--dry-run" if arg == "-n" else arg)
        elif arg.startswith("-"):
            sys.exit(f"no option {arg}, or its value is missing\n\n{__doc__}")
        else:
            words.append(arg)
    if words in ([], ["help"]):
        print(__doc__, end="")
    elif len(words) == 2 and words[0] == "help" and (words[1] in STEPS
                                                     or words[1] in SMALL_COMMANDS):
        show_help(words[1])
    elif len(words) != 1 or words[0] not in STEPS:
        sys.exit(f"no command `{' '.join(words)}`\n\n{__doc__}")
    else:
        step, uses_cd = words[0], "--cd" in options
        issues.ISSUES = os.path.abspath(directory)
        settings = check(step, uses_cd)
        if "--dry-run" in options:
            show(step, make_plan(step, settings, uses_cd), uses_cd)
        else:
            carry_out(step, settings, uses_cd)


if __name__ == "__main__":
    main(sys.argv[1:])

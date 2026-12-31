#!/usr/bin/env python3
"""Issue files, for the Darais Issues Workflow (see SKILL.md): their status,
their locks, and whose they are.

    issues.py [--dir DIR] <command>

Locks, for an agent:

    take <issue>
        Take an issue: create its lock atomically, tick "Agent Working",
        make the file read-only. Refused unless the issue is assigned to
        me (TODO is exempt) and "Ready for Agent" (or a stale "Agent
        Working"), and when its last response block is empty.
    open <issue>
        Make a held issue's file writable (to append to it).
    shut <issue>
        Make it read-only again.
    release <issue> owner|agent|blocked|working [--long-lines]
        Set the status ("Ready for Owner", "Ready for Agent", "Agent
        Blocked" or "Agent Working"), make the file writable, remove the
        lock. `agent` is refused when the last response block is empty.
        `blocked` is refused while the issue's `Agent Blocked On:` line
        is empty: the issues it waits for are written there first.
        `owner` is refused while a line of what the agent wrote (the text
        after the last response block that was answered) is over 100
        characters: it lists them. --long-lines releases all the same.
    unblock <issue>
        For an "Agent Blocked" issue whose blockers have all closed:
        "Ready for Agent", and its `Agent Blocked On:` line emptied. If
        its last response block is empty, it still waits for the person
        the block names: "Ready for Owner", or "Owner Blocked" when that
        is someone else.
    drop <issue>
        Remove the lock, if any, and make the file writable, leaving the
        status: for a lock left behind. (`close` removes an issue's lock
        itself.)
    status
        List the locks, with their age.

Issues and people:

    new <issue> [--unassigned | --for <person>] [--parent <issue>]
            [--status owner|agent|working]
        Make an issue's file, with its status block, its four header
        lines (`Parent:` filled in with --parent) and its title line, in
        my folder (or unassigned/, or the person's), and print its path.
        It starts "Ready for Owner"; `--status agent` starts it "Ready
        for Agent", which is refused with --for. `--status working` is
        for an agent, which writes the issue next: it starts "Agent
        Working", locked and read-only, as if taken in the same instant,
        and is refused with --for and --unassigned. Refused when the name
        exists, open or closed.
    assign <issue> [<person>] [--sync]
        Move the issue to the person's folder (mine by default;
        `unassigned` gives it up) and set its `Assigned:` line. A file
        tracked by git is moved with git, and just that change is
        committed; one with uncommitted changes is refused. It neither
        pulls nor pushes, unless with --sync (for a person): pull first,
        push after, and when the push shows that someone else moved the
        issue first, undo the commit and say where the issue is. In an
        issues directory whose repository has no `origin`, --sync has
        nothing to pull or push: it says so, and assigns.
    ask <issue> <person> <what for ...>
        Ask someone about one of my issues: tick "Owner Blocked", fill in
        `Owner Blocked On: <what for> from <Name>`, and append a response
        block for them. Refused when the last response block is empty.
    answer <issue>
        Run by the person the last response block names, once they have
        written in it. On someone else's issue: "Ready for Owner", and
        its `Owner Blocked On:` line emptied. On my own: "Ready for
        Agent".
    close <issue>
        Close an issue, once its closing notes are appended: remove its
        status boxes and its Blocked On lines (keeping `Assigned:`, and
        `Parent:` when it has a value), move it to closed/<issue>.md,
        with git when it is tracked, and commit just that file, as
        `<issue>: closed`, with whatever was uncommitted in it; then
        remove its lock, its mocks/<issue>/ and its refs/mocks/<issue>.
        It prints what it did, then what is left to do outside the issues
        directory (the issue's branch, here and on each remote of the
        project's repository that has it, and its checks checkout), the
        deletion of its published mocks, to run in the issues directory,
        and the open issues whose `Agent Blocked On:` line names it: what
        still blocks each, or `issues.py unblock <name>`. It neither pulls
        nor pushes. Refused, changing nothing, for TODO, when
        closed/<issue>.md exists, and outside a git repository.
    commit
        Commit every change in the issues directory, whatever each file's
        status: changed, new and deleted files, as `git status` shows them
        (what .gitignore leaves out, such as TODO.md, ME.md, locks/,
        mocks/ and Finder's .DS_Store, stays out). The file of a locked
        issue is left out, even when it is staged: an agent is writing
        it, and commits it itself. One commit, its message naming whose
        changes and which files (an issue by its name, another file by
        its path). It prints a line per file committed, with what changed
        in it: `new`, `deleted`, `moved from <path>`, its status as
        `Ready for Owner → Paused`, or `changed`; then one per file left
        out, `locked, not committed`.
        With nothing to commit, it says so. It neither pulls nor pushes.
        An agent runs it first in a round, and `make issues-push` runs it
        before the push.
    mocks [--refs]
        Bring the folders mocks/<issue>/ and the refs they are published
        as into step, both ways. refs/mocks/<issue> is what the folder
        was last published as here, or last updated to, and
        refs/fetched-mocks/<issue> what the remote had when this was last
        run, in the issues directory:

            git fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'

        An open issue's folder is updated to newer mocks that were
        fetched, unless it has changes of its own or two checkouts have
        published: it is then left, and it says what to do. The folder of
        an issue of mine that has changed is committed, on top of what was
        published; someone else's never is. A closed issue's folder and
        refs/mocks/<issue> are removed (the folder is left if it has
        something never published). It prints a line for each of these,
        then the commands that are left, to run in the issues directory:
        the push of my issues' refs, and the deletion of the closed ones'
        on the remote. It neither fetches nor pushes. With --refs, it does
        the same and prints only the refs to push, one per line
        (`make issues-push`). With no `origin`, it says so, and does
        nothing. Every file in a folder counts but .DS_Store, which
        macOS's Finder writes in every folder that it shows.
    who
        Print who I am, and the people.
    config [<key>]
        Read and check the project's settings, config.yaml, and print
        them, one per line, by their dotted keys, in the file's order:
        `development.branch: dev`, `people.1.name: David`. With a key,
        print that one value alone (`config development.branch` prints
        `dev`). `config checks` prints the steps of the full checks, for
        a shell to read: a line per step, its name, its directory and its
        command, with a tab between them; nothing when there are none.
    list [--color] [--mine] [--reverse]
        One line per file (TODO.md and the open issues): its name, who it
        is assigned to, its status, its Blocked On and Parent lines that
        have a value, and its marks: "response written" (its last
        response block has text), "awaiting response" (it is "Ready for
        Agent" but that block is empty), "needs you" (someone else's,
        whose empty block names me), "waiting for <Name>" (mine, whose
        empty block names someone else), "locked"; and its problems:
        "folder <x> but Assigned: <y>", "unknown folder <x>", "duplicate
        name", "no status block". In four sections, each under its header
        (`== My Issues ==`), with no blank lines: Blocked on Me (someone
        else's that need me); My Issues (TODO first); Unassigned; Other
        People's Issues (the rest). A section with no lines has no
        header. Within a section, by status in the status block's order,
        then by name. --mine prints My Issues only, with no header.
        Without ME.md: Unassigned, then all the others, as Everyone's
        Issues. --color prints each status in bold, in its color; a
        header as a bar across the terminal, in the terminal's own colors
        swapped; and the lines of Blocked on Me in black on light yellow.
        Each line is cut to the terminal's width, with … where it was cut
        (gray with --color). --reverse prints the sections last first,
        and the lines of each, its header still above them: a terminal
        shows the end of what is printed, so of a list longer than the
        terminal it then shows the top, and scrolling up shows the rest
        (`make watch`).
    log [--color]
        The issues opened and closed, newest first, one line each: the
        time, `opened` or `closed`, the issue's name, and its title (from
        its file as it is now). Made from the git history of open/ and
        closed/: an issue is opened when its file is first committed in
        open/ (an issue not yet committed isn't in it), closed when it is
        committed in closed/, and opened again if it goes back to open/;
        a move between folders of open/ is nothing. Times are the
        commits', in the local time zone, as `2026-12-18 10:41pm`. To a
        terminal, each line is cut to its width, and the whole is shown
        in $PAGER, or `less -R`; piped, the lines are printed whole.
        --color prints `opened` and `closed` in bold, each in its color
        (`make issues-log`).
    migrate --assign <person> [--assign <person>=<issue>,...] [--dry-run]
        Turn a 1.x issues directory into this layout: the new status
        labels, no `Priority:` lines, the renamed Blocked On lines, all
        four header lines, and each open issue moved to its owner's
        folder (with git when it is tracked, and staged; nothing is
        committed). An issue goes to whoever an `--assign
        <person>=<issue>,...` names for it; else to the person its own
        `Assigned:` line names, if it has one that names one of the
        people; else to the plain `--assign <person>`. It prints a line
        per file; --dry-run prints them and changes nothing.

The project's copy of the skill, a folder that the project commits like any
other (these two are run from the project's root, and need neither an issues
directory nor a config.yaml):

    skill [--checkout PATH]
        Print the copy's folder, its version, the commit and the URL it
        was taken from, config.yaml's `skill.url` where that is another
        URL, the project's `skill.update`, and whether the copy was
        edited here, with the files: `changed`, `missing` or `added`. The
        folder is PATH, else config.yaml's `skill.checkout`, else
        skills/darais-issues-workflow-project.
    skill take <commit> [--checkout PATH] [--url URL] [--discard-edits]
        Make the copy, or replace it, with the skill of that commit, a
        release that this repository has already, fetched by a command of
        its own:

            git fetch <the skill's URL> main
            issues.py skill take FETCH_HEAD

        It writes the copy's file SOURCE too, which says what the copy is
        of: the URL (--url, else config.yaml's `skill.url`, else the old
        copy's), the commit, the version, and each file's SHA-256.
        It prints the versions, the files added, changed and removed, and
        the commit that is left to make. It commits nothing, and neither
        fetches nor pushes. Refused, changing nothing: for a commit that
        is no release, or an older one than the copy's; in a folder with
        files and no SOURCE; and when the copy was edited here, unless
        with --discard-edits, which drops the edits. The commit that the
        copy is of already changes nothing.
    skill take --fetch [--checkout PATH] [--url URL] [--discard-edits]
        For a person (`make skill-update`): the fetch, then the take.

The issues directory is --dir DIR, or the ISSUES_DIR environment variable,
or else issues/ in the working directory. <issue> is an open issue's file
name without ".md", whichever folder of open/ it is in
(open/<folder>/<issue>.md: a folder per person, and unassigned/), or "TODO"
for TODO.md. A name in two folders is an error, which `list` shows. A lock
is locks/<issue>.lock, created with O_EXCL, so two agents can't both take
an issue; it holds who took it and when.

The project's settings are in config.yaml, which is a small part of YAML
(SKILL.md, "The project's settings"). A directory without one, as before
version 3.0.0, stops every command but `skill`; one that isn't right stops
the commands that read it, which say what is wrong (`skill` does without).

The people are its `people`. <person> is one of them, by folder or by name,
in upper or lower case, or `unassigned` for no one. "Me" is the person
whose folder name is the first line of ME.md, which git ignores. TODO.md,
also ignored, is made when it is missing, with "Ready for Owner" ticked.

A response block is two lines of dashes around what someone is asked to
write, under a line that names them: RESPONSE FROM <NAME>, the name in
capitals, or the older REVIEWER RESPONSE, which names the issue's owner.
An issue whose last response block is empty is waiting for that person,
whatever its status says (SKILL.md, "An issue"). So `take` and `release
<issue> agent` refuse such an issue.

A status block is read in any order of its lines; whenever issues.py sets
a status, it writes the whole block in LABELS' order. Under it, an open
issue has four header lines, each with a value or with nothing after its
colon: `Assigned:`, `Parent:`, `Owner Blocked On:` and `Agent Blocked
On:`. They too are read in any order, and a missing one as an empty one;
whenever issues.py writes an issue's status or header, it writes all four,
in that order. TODO.md has none. A directory still in the 1.x layout (a
.md file directly in open/, or the old labels in TODO.md) stops every
command but `migrate`.
"""

import collections
import datetime
import hashlib
import os
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile

ISSUES = os.environ.get("ISSUES_DIR", "issues")
# The status block's lines, in order, in every issue and in TODO.md. `list`
# sorts by this order too.
LABELS = [
    "Ready for Owner",
    "Ready for Agent",
    "Agent Working",
    "Owner Blocked",
    "Agent Blocked",
    "Paused",
]
# The statuses `release` may set: the agent's. "Owner Blocked" is set by `ask`,
# and "Paused" by the owner, by hand.
STATUSES = {
    "owner": "Ready for Owner",
    "agent": "Ready for Agent",
    "blocked": "Agent Blocked",
    "working": "Agent Working",
}
# The lines between the status block and the title, in the order they are
# written. An open issue has all four, always, each with nothing after its colon
# when it has no value (an unassigned issue's `Assigned:`, say). An older issue,
# or one written by hand, may lack some, or have them in another order: it is
# read all the same (a missing line is an empty one), and gets the four when a
# command next writes it.
HEADER_KEYS = ["Assigned", "Parent", "Owner Blocked On", "Agent Blocked On"]
# The header lines that `list` shows after an issue's status, those that have a
# value, in the order it shows them: what blocks an issue first.
LISTED_KEYS = ["Owner Blocked On", "Agent Blocked On", "Parent"]
# The folder of open/ for the issues that are no one's, and its name on the
# command line.
UNASSIGNED = "unassigned"
# A response block's two lines of dashes.
RULE = "-" * 45
# The line above a response block: the name of who is to write in it.
MARKER = re.compile(r"RESPONSE FROM (\S.*)")
# What an issue may be named: nothing that is a path, or reads as an option.
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
# What an issue's mocks are published as, before its name: this checkout's own refs (the remote's
# have the same names), and the remote's as last fetched.
MOCKS = "refs/mocks/"
FETCHED_MOCKS = "refs/fetched-mocks/"
# A file that is no part of an issue's mocks, at any depth: macOS's Finder writes one in every
# folder that it shows, so it is nobody's change, and nothing to share.
FINDER_FILE = ".DS_Store"

# Version 1.x's labels, in LABELS' order, for `migrate`; its files from before
# 1.4.0 lack the last. And its header lines: what each became (None: dropped).
OLD_LABELS = [
    "Ready for Reviewer",
    "Ready for Worker",
    "Worker Working",
    "Blocked for Reviewer",
    "Blocked for Worker",
    "Paused by Reviewer",
]
OLD_OPTIONAL = {"Paused by Reviewer"}
OLD_KEYS = {
    "Priority": None,
    "Worker Blocked On": "Agent Blocked On",
    "Reviewer Blocked On": "Owner Blocked On",
}

# One of the people. NOBODY is who an unassigned issue belongs to: no
# name, and the reserved folder.
Person = collections.namedtuple("Person", "name folder")
NOBODY = Person("", UNASSIGNED)


# ---------------------------------------------------------------- files

def in_issues(*parts):
    return os.path.join(ISSUES, *parts)


def relative(path):
    """A path as git wants it (git runs in the issues directory), and as
    `migrate` prints it."""
    return os.path.relpath(path, ISSUES)


def lock_file(issue):
    return in_issues("locks", issue + ".lock")


def issue_paths(issue):
    """Every open file of that name: TODO.md for "TODO", else one per folder
    of open/ that has it. More than one is a mistake (two people filed the
    same name), which `list` shows and the other commands refuse."""
    if issue == "TODO":
        return [in_issues("TODO.md")]
    if not NAME.fullmatch(issue) or not os.path.isdir(in_issues("open")):
        return []
    paths = [in_issues("open", folder, issue + ".md")
             for folder in sorted(os.listdir(in_issues("open")))]
    return [path for path in paths if os.path.isfile(path)]


def issue_file(issue):
    paths = issue_paths(issue)
    if not paths:
        sys.exit(f"no issue {issue}: no open/*/{issue}.md in {ISSUES}")
    if len(paths) > 1:
        sys.exit(f"{issue} is in more than one folder: {', '.join(paths)}")
    return paths[0]


def folder_of(path):
    return os.path.basename(os.path.dirname(path))


def read_lines(path):
    """A file's lines. Files are read and written with their line ends as they
    are, and with bytes that aren't UTF-8 kept, so that whatever a command
    doesn't change stays byte for byte what it was."""
    with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
        return f.read().split("\n")


def write_lines(path, lines):
    with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write("\n".join(lines))


def set_writable(path, writable):
    mode = os.stat(path).st_mode
    if writable:
        os.chmod(path, mode | stat.S_IWUSR)
    else:
        os.chmod(path, mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))


def refuse_todo(issue, why):
    if issue == "TODO":
        sys.exit(f"TODO.md {why}")


def refuse_locked(issue, command):
    """`assign`, `ask` and `answer` leave a held issue alone: its file is
    read-only, an agent is writing in it, and `release` would set its status
    over theirs."""
    if os.path.exists(lock_file(issue)):
        with open(lock_file(issue)) as f:
            sys.exit(f"{issue} is locked ({f.read().strip()}): `{command}` waits until it "
                     f"is released")


# ---------------------------------------------------------------- the settings

# What config.yaml has at a key, and the number of the line it is on: a string; a mapping, {key:
# Entry}; or a list of records, [Entry, ...], each of them such a mapping.
Entry = collections.namedtuple("Entry", "value line")

# `key: value`, or `key:` alone. A key is lower-case words with dashes.
PAIR = re.compile(r"([a-z]+(?:-[a-z]+)*):(?: (.*))?")

# Characters that end a line for some YAML readers, or that none of them takes.
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")

# What a plain value can't start with, since YAML reads something else there.
INDICATORS = {
    "[": "flow syntax ([...])",
    "{": "flow syntax ({...})",
    "|": "a block scalar (|)",
    ">": "a block scalar (>)",
    "&": "an anchor (&)",
    "*": "an alias (*)",
}
RESERVED = re.compile(r"[\]},!%@`]|[-?:](?= |$)")

# What the reader accepts, said with whatever it refuses.
ACCEPTED = """\
What is allowed is a small part of YAML: blank lines; comments (`# ...`); `key: value`, on one
line; and `key:` with, under it, either `key: value` lines indented by two spaces, or a list of
records, each started by `  - key: value` and continued by `key: value` lines indented by four.
A key is lower-case words with dashes. A value with ` #` or `: ` in it goes in "..." or '...'."""


def refuse_line(path, number, line, why):
    sys.exit(f"{path}, line {number}: {why}:\n    {line}\n{ACCEPTED}")


def scalar(text, refuse):
    """A value, from the text after its `key: `: without the comment after it, and without its
    quotes, if it is in quotes. Empty when there is none. What a real YAML reader would take
    for something else than this one does is refused: an escape, a `: `, a character with a
    meaning of its own at the start."""
    text = text.strip(" ")
    quote = text[:1]
    if quote in ("'", '"'):
        end = text.find(quote, 1)
        if end < 0:
            refuse(f"a value that starts with {quote} and doesn't end with it")
        value, rest = text[1:end], text[end + 1:]
        if quote == '"' and "\\" in value:
            refuse("a backslash in \"...\", where YAML has escapes and this has none (use '...')")
        if rest.strip(" ") and not re.match(" +#", rest):
            refuse(f"more text after the {quote} that ends the value")
        if not value:
            refuse("an empty value")
        return value
    value = re.split(r"(?:^| )#", text, maxsplit=1)[0].strip(" ")
    if value[:1] in INDICATORS:
        refuse(INDICATORS[value[:1]])
    if RESERVED.match(value):
        refuse(f"a value that starts with {value[0]}, which YAML reserves (put it in quotes)")
    if re.search(r":(?: |$)", value):
        refuse("a value with a `:` before a space or at its end (put it in quotes)")
    return value


def read_config(path):
    """The settings file, as {key: Entry}: a subset of YAML, read here so that the skill needs
    nothing but Python. Whatever this accepts means the same to a real YAML reader (whose
    numbers and booleans are strings here); anything else stops the script, with the line."""
    try:
        with open(path, encoding="utf-8", newline="") as f:
            lines = f.read().split("\n")
    except UnicodeDecodeError:
        sys.exit(f"{path}: it isn't text in UTF-8")
    empty = "a key with no value, and nothing under it"
    found = {}
    opened = None  # A top-level `key:` with nothing under it yet: (key, line's number, line).
    under = None   # What the last `key:` has under it so far: a mapping, or a list of records.
    for number, line in enumerate(lines, 1):
        line = line[:-1] if line.endswith("\r") else line

        def refuse(why):
            refuse_line(path, number, line, why)

        if CONTROL.search(line):
            refuse("a tab" if "\t" in line else "a control character")
        text = line.lstrip(" ")
        if not text or text.startswith("#"):
            continue
        if re.match(r"(?:---|\.\.\.)(?: |$)", line):
            refuse("a document marker")
        indent = len(line) - len(text)
        is_item = text == "-" or text.startswith("- ")
        if indent not in (0, 2, 4) or is_item and indent != 2:
            refuse(f"an indentation of {indent} space{'' if indent == 1 else 's'}"
                   + (" before a `-`" if is_item else ""))
        pair = PAIR.fullmatch(text[2:] if is_item else text)
        if pair is None:
            refuse("a list item that isn't `- key: value`" if is_item else
                   "a line that isn't `key: value`")
        # The mapping that the line is a part of.
        if indent == 0:
            if opened:
                refuse_line(path, *opened[1:], empty)
            under, mapping = None, found
        else:
            if opened and indent == 2:
                under = [] if is_item else {}
                found[opened[0]] = Entry(under, opened[1])
                opened = None
            if under is None:
                refuse("an indentation of 4 spaces, with no `  - key: value` above it" if opened
                       else "an indented line that is under no `key:`")
            if isinstance(under, dict) and indent == 4:
                refuse("deeper nesting")
            if isinstance(under, list) != (is_item or indent == 4):
                refuse("a list and a mapping under one key")
            if is_item:
                under.append(Entry({}, number))
            mapping = under[-1].value if isinstance(under, list) else under
        key, value = pair.group(1), scalar(pair.group(2) or "", refuse)
        if key in mapping:
            refuse(f"the key `{key}` a second time")
        if value:
            mapping[key] = Entry(value, number)
        elif indent == 0:
            opened = (key, number, line)
        else:
            refuse("a key with no value (and nothing nests under it)")
    if opened:
        refuse_line(path, *opened[1:], empty)
    return found


# What a value may be: in words, and as a function that is true of one that is right; and whether
# it is for a shell, where a `<` and a `>` are ordinary, and so no placeholder of the template.
Kind = collections.namedtuple("Kind", "words accepts for_shell", defaults=[False])


def one_of(*values):
    names = [f"`{value}`" for value in values]
    return Kind(f"{', '.join(names[:-1])} or {names[-1]}", lambda value: value in values)


def matching(pattern, words):
    return Kind(words, re.compile(pattern).fullmatch)


def is_relative(path):
    return not path.startswith("/") and ".." not in path.split("/")


TEXT = Kind("some text", str.strip)
BRANCH = matching("[^ ]+", "a branch's name, with no spaces")
REMOTE = matching("[^ ]+", "a remote's name, such as `origin`, or `none`")
FOLDER = Kind("a relative path, with no `..` in it", is_relative)

# Every setting there is, in the shape and the order that the file has them: a Kind for a value,
# a mapping, or a list with what each of its records has. SKILL.md, "The project's settings",
# says what each one means.
SETTINGS = {
    "workflow-version": matching(r"[0-9]+\.[0-9]+\.[0-9]+", "a version, `X.Y.Z`"),
    "people": [{
        "name": TEXT,
        "folder": Kind("a folder's name, in lower case with no spaces",
                       lambda value: value == value.lower() and " " not in value),
        "agent": TEXT,
    }],
    "issues": {
        "directory": FOLDER,
        "repository": one_of("project", "own"),
        "remote": one_of("origin", "none"),
        "url": TEXT,
        "ignored-by": one_of("gitignore", "exclude"),
    },
    "development": {"branch": BRANCH, "remote": REMOTE},
    "release": {"branch": BRANCH, "remote": REMOTE},
    "skill": {
        "checkout": FOLDER,
        "url": TEXT,
        "update": one_of("every-round-auto", "every-round-confirm", "on-request", "manual"),
    },
    "worktrees": one_of("temporary", "per-issue"),
    "checks": [{
        "name": matching("[A-Za-z0-9._-]+", "a name of letters, digits, `.`, `_` and `-`"),
        "directory": FOLDER,
        "run": Kind("a command line", str.strip, for_shell=True),
    }],
}
# The settings that a file may lack. (Which files have `issues.url` is for check_rules.)
OPTIONAL = {"issues.url", "checks"}


def words(shape):
    """What a setting takes, for a message."""
    if isinstance(shape, Kind):
        return shape.words
    if isinstance(shape, dict):
        return f"these keys, under it: {', '.join(shape)}"
    return f"a list of records, under it, each with these keys: {', '.join(shape[0])}"


def refuse_setting(path, line, name, why):
    sys.exit(f"{path}{f', line {line}' if line else ''}: {name}: {why}")


def check_mapping(path, prefix, line, mapping, known):
    """That a mapping (the whole file, a setting, or a record of a list), on that line, has the
    keys it should have, and no other, each with what it takes. `prefix` is what its keys have
    before them in their dotted form (`people.1.`)."""
    for key, entry in mapping.items():
        name = prefix + key
        if key not in known:
            refuse_setting(path, entry.line, name, f"there is no such setting. The keys allowed "
                           f"here: {', '.join(known)}")
        shape = known[key]
        if not isinstance(entry.value, str if isinstance(shape, Kind) else type(shape)):
            refuse_setting(path, entry.line, name, f"it takes {words(shape)}")
        if isinstance(shape, dict):
            check_mapping(path, name + ".", entry.line, entry.value, shape)
        elif isinstance(shape, list):
            for i, record in enumerate(entry.value, 1):
                check_mapping(path, f"{name}.{i}.", record.line, record.value, shape[0])
        elif not shape.for_shell and "<" in entry.value and ">" in entry.value:
            refuse_setting(path, entry.line, name, f"not filled in: `{entry.value}`. It takes "
                           f"{words(shape)} (and no value but a command line has both a `<` and "
                           f"a `>`, as the template's placeholders do)")
        elif not shape.accepts(entry.value):
            refuse_setting(path, entry.line, name, f"`{entry.value}` isn't allowed. It takes "
                           f"{words(shape)}")
    for key, shape in known.items():
        if key not in mapping and prefix + key not in OPTIONAL:
            refuse_setting(path, line, prefix + key, f"missing. It takes {words(shape)}")


def check_unique(path, records, name, key, value):
    """That no two records of a list have the same `key`, going by what `value` makes of it."""
    seen = {}
    for i, record in enumerate(records, 1):
        entry = record.value[key]
        if value(entry.value) in seen:
            refuse_setting(path, entry.line, f"{name}.{i}.{key}", f"`{entry.value}` is there "
                           f"twice: line {seen[value(entry.value)]} has it too")
        seen[value(entry.value)] = entry.line


def check_rules(path, found):
    """What the settings must be together, once each is right by itself."""
    # So that a folder or a name on the command line can mean only one person, and none has the
    # reserved folder.
    people = found["people"].value
    for i, person in enumerate(people, 1):
        if person.value["folder"].value == UNASSIGNED:
            refuse_setting(path, person.value["folder"].line, f"people.{i}.folder",
                           f"the folder `{UNASSIGNED}` is for the issues that are no one's: "
                           f"{person.value['name'].value} needs another")
    check_unique(path, people, "people", "folder", str.lower)
    check_unique(path, people, "people", "name", str.lower)
    # A clone of the project's own branch always has an `origin`: the project's remote, or the
    # project's repository itself.
    issues = found["issues"].value
    if issues["repository"].value == "project" and issues["remote"].value == "none":
        refuse_setting(path, issues["remote"].line, "issues.remote", "`none` isn't allowed with "
                       "`repository: project`: the issues directory is then a clone, whose "
                       "`origin` is the project's remote, or the project's repository itself if "
                       "it has none. Issues with no remote are `repository: own`")
    # Only issues in a repository of their own, with a remote, are somewhere that nothing else
    # says.
    has_url = issues["repository"].value == "own" and issues["remote"].value != "none"
    if has_url and "url" not in issues:
        refuse_setting(path, found["issues"].line, "issues.url", "missing. It takes the URL of "
                       "the issues' own repository, which `repository: own` with a remote has")
    if not has_url and "url" in issues:
        refuse_setting(path, issues["url"].line, "issues.url", "not allowed here: it is only "
                       "for `repository: own` with a `remote` that isn't `none`")
    # Each names a log file.
    if "checks" in found:
        check_unique(path, found["checks"].value, "checks", "name", str)


def need_config():
    """Stop in an issues directory with no config.yaml: one from before version 3.0.0, or a
    checkout that hasn't pulled its project's migration."""
    if not os.path.exists(in_issues("config.yaml")):
        sys.exit(f"{in_issues('config.yaml')} is missing: the project's settings moved from "
                 f"PROJECT.md to config.yaml in version 3.0.0 of the workflow. If someone has "
                 f"migrated the project already, pull the issues; else CHANGELOG.md, 3.0.0, says "
                 f"how to migrate it")


def settings():
    """The project's settings, from config.yaml in the issues directory, read and checked, in
    read_config's form."""
    path = in_issues("config.yaml")
    found = read_config(path)
    check_mapping(path, "", None, found, SETTINGS)
    check_rules(path, found)
    return found


def dotted(prefix, value):
    """The settings as {dotted key: value}, in the file's order: `development.branch`, and a
    list's records by their number, from 1: `people.1.name`."""
    if isinstance(value, str):
        return {prefix: value}
    inner = value.items() if isinstance(value, dict) else enumerate(value, 1)
    flat = {}
    for key, entry in inner:
        flat.update(dotted(f"{prefix}.{key}" if prefix else key, entry.value))
    return flat


def show_config(key):
    """`config`: every setting; or with `checks` the steps of the full checks, for
    full-checks.sh (tabs can part them, since the reader takes no tab); or one setting."""
    found = settings()
    flat = dotted("", found)
    if key is None:
        for name, value in flat.items():
            print(f"{name}: {value}")
        for old in ("PROJECT.md", "checks.sh"):
            if os.path.exists(in_issues(old)):
                print(f"{in_issues(old)} is no longer read: remove it, once what it says is in "
                      f"config.yaml, or in README.md beside it", file=sys.stderr)
    elif key == "checks":
        for step in found["checks"].value if "checks" in found else []:
            print("\t".join(step.value[part].value for part in ("name", "directory", "run")))
    elif key in flat:
        print(flat[key])
    else:
        under = [name for name in flat if name.startswith(key + ".")]
        sys.exit(f"{key} isn't one setting: it has {', '.join(under)}" if under else
                 f"{key} isn't set in {in_issues('config.yaml')}")


# ---------------------------------------------------------------- the status block and header

def boxes(lines, labels):
    """How many of the leading lines are status boxes with these labels (in
    any order, each at most once), the label ticked (None if none is), and the
    labels seen."""
    n = 0
    checked = None
    seen = set()
    while n < len(lines) and lines[n][4:] in labels and lines[n][4:] not in seen \
            and lines[n][:4] in ("[ ] ", "[x] "):
        seen.add(lines[n][4:])
        if lines[n][1] == "x":
            checked = lines[n][4:]
        n += 1
    return n, checked, seen


def read_status(path):
    """The file's lines, how many of them are its status block, and the label
    ticked in it (None if none is)."""
    lines = read_lines(path)
    n, checked, seen = boxes(lines, LABELS)
    if seen != set(LABELS):
        sys.exit(f"{path}: no status block at the top")
    return lines, n, checked


def block(label):
    return [("[x] " if l == label else "[ ] ") + l for l in LABELS]


def read_header(lines, n, keys=HEADER_KEYS):
    """The header lines after a status block of n lines, as {key: value}, and
    the line the rest of the file starts at: the first that is neither blank
    nor a header line (an issue's title). Stopping there, and not only at a
    line with a `#`, keeps a file with no title whole when its header is
    rewritten: nothing but blank lines and header lines is ever replaced."""
    fields = {}
    h = n
    while h < len(lines):
        key, colon, value = lines[h].partition(":")
        if colon and key in keys:
            fields[key] = value.strip()
        elif lines[h].strip():
            break
        h += 1
    return fields, h


def compose(label, fields, rest):
    """An issue's lines: the status block, a blank line, the four header lines
    in HEADER_KEYS' order (with nothing after the colon of one that has no
    value), a blank line, and the rest as it was."""
    header = [f"{key}: {fields.get(key, '')}".rstrip() for key in HEADER_KEYS]
    return block(label) + [""] + header + [""] + rest


def set_status(path, label):
    """Tick `label`, writing the whole block, in LABELS' order, and an issue's
    four header lines with it. TODO.md has no header, and gets none."""
    lines, n, _ = read_status(path)
    if path == in_issues("TODO.md"):
        write_lines(path, block(label) + lines[n:])
    else:
        fields, h = read_header(lines, n)
        write_lines(path, compose(label, fields, lines[h:]))


def last_response(lines):
    """The last response block in the lines: who it names (the name as
    written, in capitals; None for a REVIEWER RESPONSE, which names the
    issue's owner) and whether it has text. None when there is no such block
    (as in TODO.md, or a new issue whose analysis asked nothing). After the
    marker, the first line that isn't blank decides: a line of dashes is the
    block's end, so it is empty. A marker starts its line: an indented or
    quoted one is an example in someone's text, not a block."""
    last = None
    for i, line in enumerate(lines):
        match = MARKER.fullmatch(line.rstrip())
        if match or line.rstrip() == "REVIEWER RESPONSE":
            last = (i, match.group(1) if match else None)
    if last is None:
        return None
    for line in lines[last[0] + 1:]:
        if line.strip():
            return last[1], set(line.strip()) != {"-"}
    return last[1], False


def is_empty(response):
    return response is not None and not response[1]


def awaiting(response):
    """Why `take` and `release ... agent` refuse an issue whose last block is
    empty."""
    return (f"its last response block is empty, so it is waiting for "
            f"{response[0] or 'its owner'}, whatever its status says (SKILL.md, \"An issue\")")


# ---------------------------------------------------------------- the people

def people():
    """The people of config.yaml, in its order: the `table` of the functions here."""
    return [Person(person.value["name"].value, person.value["folder"].value)
            for person in settings()["people"].value]


def find_person(word, table, unassigned_ok):
    """The person a command line names, by folder or by readable name, in any
    case."""
    if word.lower() == UNASSIGNED:
        if unassigned_ok:
            return NOBODY
        sys.exit(f"`{UNASSIGNED}` is no one: name a person")
    for person in table:
        if word.lower() in (person.folder.lower(), person.name.lower()):
            return person
    sys.exit(f"no person {word} among the people of {in_issues('config.yaml')}: it has "
             f"{', '.join(p.folder for p in table)}")


def folder_person(folder, table):
    """Whose folder of open/ this is: NOBODY's, a person's, or None when none
    of the people has that folder."""
    if folder == UNASSIGNED:
        return NOBODY
    return next((person for person in table if person.folder == folder), None)


def me_or_why(table):
    """Who I am: the person whose folder name is ME.md's first line that isn't
    empty. Or None, and why not, in words that say how to fix it."""
    path = in_issues("ME.md")
    how = (f"write your folder name in it, one of config.yaml's "
           f"({', '.join(p.folder for p in table)}): "
           f"`echo <folder> > {path}`")
    if not os.path.exists(path):
        return None, f"{path} is missing: {how}"
    first = next((line.strip() for line in read_lines(path) if line.strip()), "")
    for person in table:
        if person.folder == first:
            return person, None
    return None, f"{path} says \"{first}\", which is no folder of the people in config.yaml: {how}"


def me(table):
    person, why = me_or_why(table)
    if person is None:
        sys.exit(why)
    return person


def disagreement(folder, assigned, table):
    """What is wrong between an issue's folder and its `Assigned:` line, or
    None. The folder is where the issue is, and the line says so to whoever
    reads the file; `assign` writes both, and by hand one can be forgotten."""
    person = folder_person(folder, table)
    if person is None:
        return f"unknown folder {folder}"
    if assigned != person.name:
        return f"folder {folder} but Assigned: {assigned or '(no one)'}"
    return None


def owner_of(issue, path, fields, table):
    """Who an issue is assigned to (NOBODY when unassigned). A command that
    depends on it stops when the folder and the line disagree."""
    problem = disagreement(folder_of(path), fields.get("Assigned", ""), table)
    if problem:
        sys.exit(f"{path}: {problem}: `issues.py assign {issue} <person>` sets both")
    return folder_person(folder_of(path), table)


def named(who, owner, table):
    """The person a response block names: the issue's owner for a REVIEWER
    RESPONSE (who is None), else the person with that name, in any case. A
    name that none of the people has is someone with no folder."""
    if who is None:
        return owner
    return next((p for p in table if p.name.upper() == who.upper()), Person(who, None))


# ---------------------------------------------------------------- git

def git_in(directory, *args, index=None):
    """Run git in a directory, with an index file other than the repository's
    if one is given, and return what it did: the caller decides what a
    failure means."""
    env = dict(os.environ, GIT_INDEX_FILE=index) if index else None
    try:
        return subprocess.run(["git", "-C", directory, *args], capture_output=True, text=True,
                              env=env)
    except FileNotFoundError:
        return subprocess.CompletedProcess(args, 127, "", "git isn't installed")


def git(*args, index=None):
    """Run git in the issues directory, as git_in."""
    return git_in(ISSUES, *args, index=index)


def git_or_exit(what, *args, index=None):
    result = git(*args, index=index)
    if result.returncode != 0:
        sys.exit(f"{what}: `git {' '.join(args)}` failed:\n{result.stderr.strip()}")
    return result


def remotes(directory):
    """The names of the remotes of the repository that a directory is in, or
    None when it is in none."""
    result = git_in(directory, "remote")
    return result.stdout.splitlines() if result.returncode == 0 else None


def remotes_with(branch):
    """The remotes of the project's repository, the one that the folder
    holding the issues directory is in, that have a branch, as far as that
    repository knows (a push or a fetch of the branch tells it). The issues
    directory's own remote says nothing of it: the issues may be in another
    repository, or have no remote."""
    project = os.path.dirname(os.path.abspath(ISSUES))
    return [remote for remote in remotes(project) or []
            if git_in(project, "show-ref", "--verify", "--quiet",
                      f"refs/remotes/{remote}/{branch}").returncode == 0]


def is_tracked(path):
    return git("ls-files", "--error-unmatch", "--", relative(path)).returncode == 0


def move(old, new):
    """Move a file, with git when git tracks it, so that the move is staged."""
    os.makedirs(os.path.dirname(new), exist_ok=True)
    if is_tracked(old):
        git_or_exit(f"{old} is not moved", "mv", relative(old), relative(new))
    else:
        os.rename(old, new)


# ---------------------------------------------------------------- the directory's version

def old_issues():
    """The names of the .md files directly in open/: 1.x's open issues."""
    if not os.path.isdir(in_issues("open")):
        return []
    return sorted(f[:-3] for f in os.listdir(in_issues("open"))
                  if f.endswith(".md") and os.path.isfile(in_issues("open", f)))


def todo_is_old():
    path = in_issues("TODO.md")
    return os.path.exists(path) and bool(boxes(read_lines(path), OLD_LABELS)[2])


def prepare(name):
    """What every command but `skill` starts with, by its name: stop in a directory
    with no config.yaml. Then, for all but `migrate`: stop in one still laid out for
    1.x, whose files it would misread, and make TODO.md when it is missing (git
    ignores it, so a new clone has none)."""
    if not os.path.isdir(ISSUES):
        sys.exit(f"no issues directory {ISSUES}")
    need_config()
    if name == "migrate":
        return
    if old_issues() or todo_is_old():
        sys.exit(f"{ISSUES} is laid out for version 1.x of the workflow: run `issues.py "
                 f"migrate` first (CHANGELOG.md, 2.0.0, says how)")
    if not os.path.exists(in_issues("TODO.md")):
        write_lines(in_issues("TODO.md"), block(STATUSES["owner"]) + ["", ""])


# ---------------------------------------------------------------- locks

# Who holds a lock: a Claude Code background job's name, when it runs as one
# (its CLAUDE_JOB_DIR), else the parent process, with the time.
def holder():
    job = os.environ.get("CLAUDE_JOB_DIR", "")
    who = os.path.basename(job) if job else f"pid {os.getppid()}"
    return f"{who} {datetime.datetime.now().isoformat(timespec='seconds')}"


def take(issue):
    # TODO.md is no one's: whoever's agent runs the round takes it.
    table = None if issue == "TODO" else people()
    mine = None if issue == "TODO" else me(table)
    path = issue_file(issue)
    os.makedirs(in_issues("locks"), exist_ok=True)
    try:
        fd = os.open(lock_file(issue), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        with open(lock_file(issue)) as f:
            sys.exit(f"{issue} is locked: {f.read().strip()}")
    with os.fdopen(fd, "w") as f:
        f.write(holder() + "\n")
    # Checked once the lock is held, so that no other agent changes it
    # in between. "Agent Working" with no lock is a crashed session's.
    try:
        lines, n, checked = read_status(path)
        if mine is not None:
            owner = owner_of(issue, path, read_header(lines, n)[0], table)
            if owner == NOBODY:
                sys.exit(f"{issue} is unassigned: `issues.py assign {issue}` makes it yours")
            if owner != mine:
                sys.exit(f"{issue} is assigned to {owner.name}, not to you ({mine.name})")
        if checked not in (STATUSES["agent"], STATUSES["working"]):
            sys.exit(f"{issue} is not ready for the agent: {checked or 'nothing checked'}")
        response = last_response(lines)
        if is_empty(response):
            sys.exit(f"{issue}: {awaiting(response)}. If the agent left it so, hand it to "
                     f"its owner: `issues.py release {issue} owner`")
    except SystemExit:
        os.remove(lock_file(issue))
        raise
    set_writable(path, True)
    set_status(path, STATUSES["working"])
    set_writable(path, False)
    print(f"{issue} locked; its file is read-only: `issues.py open {issue}` before editing it")


# The most characters a line of an issue has (SKILL.md, "Markdown style").
WIDTH = 100


def long_lines(lines):
    """The numbers, from 1, of the lines over WIDTH characters in what the
    agent wrote last: the text after the last response block that has text
    in it, or the whole file when no block was answered. That block ends at
    the first rule after its marker. What comes before it was handed over in
    an earlier round, and isn't the agent's to change now."""
    start = 0
    for i, line in enumerate(lines):
        if MARKER.fullmatch(line.rstrip()) or line.rstrip() == "REVIEWER RESPONSE":
            rest = lines[i + 1:]
            text = next((j for j, after in enumerate(rest) if after.strip()), None)
            if text is not None and set(rest[text].strip()) != {"-"}:
                end = next((j for j, after in enumerate(rest) if after.rstrip() == RULE),
                           len(rest))
                start = i + 1 + end
    return [i + 1 for i, line in enumerate(lines)
            if i >= start and len(line.rstrip("\r")) > WIDTH]


def release(issue, status, allow_long_lines=False):
    path = issue_file(issue)
    lines, n, _ = read_status(path)
    response = last_response(lines)
    # What `close` and `unblock` go by. (TODO.md has no such line.)
    if status == "blocked" and issue != "TODO" \
            and not read_header(lines, n)[0].get("Agent Blocked On"):
        sys.exit(f"{issue}: its `Agent Blocked On:` line is empty. Write the issues it waits "
                 f"for in that line first (`issues.py open {issue}` makes the file writable), "
                 f"then release it")
    if status == "agent" and is_empty(response):
        sys.exit(f"{issue}: {awaiting(response)}. Release it as `owner`; or, if the agent "
                 f"has nothing to ask, remove the empty block first")
    # "Ready for Owner" is the last thing an agent does with an issue: once
    # it is the owner's, the agent no longer changes it, so its text is
    # checked here, before. TODO.md's text is its owner's.
    if status == "owner" and issue != "TODO" and not allow_long_lines:
        long = long_lines(lines)
        if long:
            sys.exit(f"{issue}: {len(long)} of its new lines "
                     f"{'is' if len(long) == 1 else 'are'} over {WIDTH} characters "
                     f"({'line' if len(long) == 1 else 'lines'} "
                     f"{', '.join(map(str, long[:10]))}{', ...' if len(long) > 10 else ''}). "
                     f"Rewrap, then release; or `issues.py release {issue} owner "
                     f"--long-lines` for a line that can't be shorter")
    set_writable(path, True)
    set_status(path, STATUSES[status])
    if os.path.exists(lock_file(issue)):
        os.remove(lock_file(issue))
    else:
        print(f"{issue} wasn't locked; its status is set", file=sys.stderr)


def unblock(issue):
    path = issue_file(issue)
    lines, n, checked = read_status(path)
    if checked != STATUSES["blocked"]:
        sys.exit(f"{issue} isn't blocked for the agent: {checked or 'nothing checked'}")
    # An issue that was also waiting for someone (its last block empty) is
    # still waiting, and its box says for whom: "Ready for Owner" when the
    # block is its owner's, "Owner Blocked" when it names someone else.
    response = last_response(lines)
    label = STATUSES["owner" if is_empty(response) else "agent"]
    fields, h = read_header(lines, n)
    fields["Agent Blocked On"] = ""
    if is_empty(response) and response[0] is not None:
        table = people()
        asked = named(response[0], folder_person(folder_of(path), table) or NOBODY, table)
        if asked.folder != folder_of(path):
            label = "Owner Blocked"
            fields["Owner Blocked On"] = (fields.get("Owner Blocked On")
                                          or f"an answer from {asked.name}")
    set_writable(path, True)
    write_lines(path, compose(label, fields, lines[h:]))
    if is_empty(response):
        print(f"{issue} is unblocked, and \"{label}\": {awaiting(response)}", file=sys.stderr)


def drop(issue):
    # A closed issue's file is no longer under open/: only its lock is left.
    for path in issue_paths(issue):
        set_writable(path, True)
    if os.path.exists(lock_file(issue)):
        os.remove(lock_file(issue))
    else:
        print(f"{issue} wasn't locked", file=sys.stderr)


def show_status():
    if not os.path.isdir(in_issues("locks")):
        return
    now = datetime.datetime.now()
    for name in sorted(os.listdir(in_issues("locks"))):
        if name.endswith(".lock"):
            path = in_issues("locks", name)
            with open(path) as f:
                text = f.read().strip()
            age = now - datetime.datetime.fromtimestamp(os.stat(path).st_mtime)
            print(f"{name[:-5]}: {text} (age {str(age).split('.')[0]})")


# ---------------------------------------------------------------- new, assign, ask, answer, close

def new(issue, options):
    table = people()
    status = options.get("--status", ["owner"])[0]
    if "--for" in options and status in ("agent", "working"):
        sys.exit(f"`--status {status}` is for an issue of your own: someone else decides "
                 f"when theirs is ready for their agent")
    if "--unassigned" in options and status == "working":
        sys.exit("`--status working` is for an issue of your own: nobody's agent works on "
                 "an unassigned issue")
    if "--unassigned" in options:
        owner = NOBODY
    elif "--for" in options:
        owner = find_person(options["--for"][0], table, False)
    else:
        owner = me(table)
    if issue == "TODO" or not NAME.fullmatch(issue):
        sys.exit(f"{issue} can't name an issue: letters, digits, `-`, `.` and `_` only, "
                 f"and not TODO")
    # A name is unique across every folder of open/ and closed/, since locks,
    # branches and `Parent:` lines go by the bare name.
    closed = in_issues("closed", issue + ".md")
    exists = issue_paths(issue) + ([closed] if os.path.exists(closed) else [])
    if exists:
        sys.exit(f"{issue} exists already: {exists[0]}")
    fields = {"Assigned": owner.name}
    if "--parent" in options:
        fields["Parent"] = options["--parent"][0]
    path = in_issues("open", owner.folder, issue + ".md")
    # An agent's new issue is born taken: locked before its file exists, so
    # that it is never in the list as ready for anyone while it is written.
    if status == "working":
        os.makedirs(in_issues("locks"), exist_ok=True)
        try:
            fd = os.open(lock_file(issue), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        except FileExistsError:
            with open(lock_file(issue)) as f:
                sys.exit(f"{issue} is locked, though no such issue exists: "
                         f"{f.read().strip()}. `issues.py drop {issue}` removes the lock")
        with os.fdopen(fd, "w") as f:
            f.write(holder() + "\n")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_lines(path, compose(STATUSES[status], fields, [f"# {issue}: ", ""]))
    if status == "working":
        set_writable(path, False)
        print(f"{issue} locked; its file is read-only: `issues.py open {issue}` before "
              f"editing it", file=sys.stderr)
    print(path)


def current_branch():
    result = git("symbolic-ref", "--short", "HEAD")
    if result.returncode != 0:
        sys.exit(f"--sync needs {ISSUES} in a git repository, on a branch:\n"
                 f"{result.stderr.strip()}")
    return result.stdout.strip()


def pull(branch):
    return git("pull", "--rebase", "--autostash", "origin", branch)


def where(issue, table):
    """Where an issue is now, in words, looked up again: after a pull, it may
    be anywhere."""
    paths = issue_paths(issue)
    if not paths:
        return f"{issue} is no longer open"
    owner = folder_person(folder_of(paths[0]), table)
    whose = "unassigned" if owner == NOBODY else f"assigned to {owner.name}" if owner \
        else f"in the folder {folder_of(paths[0])}"
    return f"{issue} is {whose}: {', '.join(paths)}"


def push_or_undo(issue, branch, table):
    """`assign --sync`'s last step: push the commit just made. A push that
    fails means the remote moved on: rebase onto it and push again. If that
    rebase conflicts, someone else moved the same file first, and they keep
    it: this command's commit is undone, and the pull done again, clean. The
    same when the rebase leaves the issue in two folders (git took the two
    moves for different files)."""
    if git("push", "origin", branch).returncode == 0:
        return
    if pull(branch).returncode == 0 and len(issue_paths(issue)) == 1:
        git_or_exit(f"{issue}'s move is committed, but not pushed", "push", "origin", branch)
        return
    git("rebase", "--abort")
    git_or_exit(f"{issue}: the push failed, and its commit couldn't be undone",
                "reset", "--keep", "HEAD~1")
    again = pull(branch)
    if again.returncode != 0:
        sys.exit(f"{issue}: the push failed, and so did the pull (the commit is undone):\n"
                 f"{again.stderr.strip()}")
    sys.exit(f"{issue} was moved by someone else first; the commit is undone. "
             f"{where(issue, table)}")


def assign(issue, word, sync):
    table = people()
    owner = find_person(word, table, True) if word else me(table)
    refuse_todo(issue, "is no one's: it can't be assigned")
    # The one copy of the issues, in a repository with no origin (SKILL.md, "Where the issues
    # live"): --sync has nothing to do. (Outside a repository, current_branch says so.)
    names = remotes(ISSUES) if sync else None
    if names is not None and "origin" not in names:
        print(f"{ISSUES} has no `origin`: nothing to pull or push")
        sync = False
    branch = current_branch() if sync else None
    if sync:
        git_or_exit(f"{issue} is not assigned", "pull", "--rebase", "--autostash", "origin",
                    branch)
    path = issue_file(issue)
    refuse_locked(issue, "assign")
    lines, n, checked = read_status(path)
    fields, h = read_header(lines, n)
    whose = f"assigned to {owner.name}" if owner != NOBODY else "unassigned"
    new_path = in_issues("open", owner.folder, issue + ".md")
    if path == new_path and fields.get("Assigned") == owner.name:
        print(f"{issue} is already {whose}: nothing to do")
        return
    tracked = is_tracked(path)
    # So that nobody's half-written text is committed with the move. A file staged but never
    # committed is refused too, its whole text being uncommitted: so the last commit has the
    # old path, and the commit below can name it.
    if tracked and git_or_exit(issue, "status", "--porcelain", "--", relative(path)).stdout:
        if git("cat-file", "-e", f"HEAD:./{relative(path)}").returncode != 0:
            sys.exit(f"{path} has never been committed: commit it first (`issues.py commit`)")
        sys.exit(f"{path} has uncommitted changes: commit them (or put them aside) first")
    if path != new_path:
        move(path, new_path)
    fields["Assigned"] = owner.name
    write_lines(new_path, compose(checked, fields, lines[h:]))
    if not tracked:
        print(f"{issue} is {whose}: {new_path}")
        print(f"{new_path} isn't tracked by git: nothing was committed", file=sys.stderr)
        return
    # Just this change: paths named, so that anything else staged stays out.
    paths = sorted({relative(path), relative(new_path)})
    git_or_exit(f"{issue} is moved, but not committed", "add", "--", relative(new_path))
    git_or_exit(f"{issue} is moved and staged, but not committed",
                "commit", "-m", f"{issue}: {whose}", "--", *paths)
    if sync:
        push_or_undo(issue, branch, table)
    print(f"{issue} is {whose}: {new_path}")


def ask(issue, word, what_for):
    table = people()
    mine = me(table)
    asked = find_person(word, table, False)
    refuse_todo(issue, "is no one's: ask in an issue")
    path = issue_file(issue)
    refuse_locked(issue, "ask")
    lines, n, _ = read_status(path)
    fields, h = read_header(lines, n)
    owner = owner_of(issue, path, fields, table)
    if owner != mine:
        sys.exit(f"{issue} is {'assigned to ' + owner.name if owner.name else 'unassigned'}, "
                 f"not yours ({mine.name}): its owner asks")
    if asked == mine:
        sys.exit(f"{asked.name} is you: ask someone else")
    response = last_response(lines)
    if is_empty(response):
        sys.exit(f"{issue}: its last response block is empty already: it is waiting for "
                 f"{named(response[0], owner, table).name}")
    fields["Owner Blocked On"] = f"{what_for} from {asked.name}"
    text = "\n".join(compose("Owner Blocked", fields, lines[h:]))
    # The block after a blank line, whatever the file ended with.
    text += "" if text.endswith("\n") else "\n"
    text += "" if text.endswith("\n\n") else "\n"
    text += "\n".join([RULE, f"RESPONSE FROM {asked.name.upper()}", "", RULE, ""])
    write_lines(path, text.split("\n"))
    print(f"{issue} is \"Owner Blocked\": waiting for {asked.name}")


def answer(issue):
    table = people()
    mine = me(table)
    refuse_todo(issue, "has no response blocks")
    path = issue_file(issue)
    refuse_locked(issue, "answer")
    lines, n, _ = read_status(path)
    fields, h = read_header(lines, n)
    owner = owner_of(issue, path, fields, table)
    response = last_response(lines)
    if response is None:
        sys.exit(f"{issue} has no response block: nobody was asked")
    asked = named(response[0], owner, table)
    if asked.folder != mine.folder:
        sys.exit(f"{issue}: its last response block is for {asked.name or 'its owner'}, "
                 f"not for you ({mine.name})")
    if is_empty(response):
        sys.exit(f"{issue}: its last response block is empty: write in it first")
    # My own issue goes on to my agent. Someone else's goes back to them.
    # Either way nobody is waited for any more.
    label = STATUSES["agent" if owner == mine else "owner"]
    fields["Owner Blocked On"] = ""
    write_lines(path, compose(label, fields, lines[h:]))
    print(f"{issue} is \"{label}\"")


def closed_lines(lines):
    """A closing issue's lines: its status boxes gone, with the blank lines after them, its
    `... Blocked On:` lines, and a `Parent:` with no value, so that it starts with `Assigned:`
    (and `Parent:`, if it has one), as the record of whose it was. The rest, and a file with no
    status block, are as they were."""
    n, _, seen = boxes(lines, LABELS)
    n = n if seen == set(LABELS) else 0
    h = read_header(lines, n)[1]
    header = [line for line in lines[n:h]
              if line.partition(":")[0] not in ("Owner Blocked On", "Agent Blocked On")
              and line.strip() != "Parent:"]
    while header and not header[0].strip():
        header.pop(0)
    return header + lines[h:]


def blocked_on(issue):
    """The open issues whose `Agent Blocked On:` line names this one, each with the other
    issues it names that haven't closed, as (name, [blocker, ...])."""
    found = []
    for name, folder, path in listed_files():
        if folder is None:
            continue
        lines = read_lines(path)
        fields = read_header(lines, boxes(lines, LABELS)[0])[0]
        blockers = [word.strip() for word in fields.get("Agent Blocked On", "").split(",")]
        if issue in blockers:
            found.append((name, [word for word in blockers if word and word != issue and
                                 not os.path.exists(in_issues("closed", word + ".md"))]))
    return found


def close(issue):
    refuse_todo(issue, "is no one's issue: it is never closed")
    path = issue_file(issue)
    closed = in_issues("closed", issue + ".md")
    if os.path.exists(closed):
        sys.exit(f"{closed} exists already: nothing was changed")
    if git("rev-parse", "--show-prefix").returncode != 0:
        sys.exit(f"{ISSUES} isn't in a git repository, and `close` commits the move: "
                 f"nothing was changed")
    # Its old path goes in the commit only if the last commit has it: git refuses a path it
    # doesn't know, such as that of an issue staged but never committed.
    committed = git("cat-file", "-e", f"HEAD:./{relative(path)}").returncode == 0
    lines = read_lines(path)
    # A held issue is read-only: its lock goes below, once the move is committed.
    set_writable(path, True)
    move(path, closed)
    write_lines(closed, closed_lines(lines))
    # Just this file, with whatever was uncommitted in it (the closing notes): paths named,
    # so that anything else staged or changed stays as it was.
    message = f"{issue}: closed"
    paths = [relative(closed)] + ([relative(path)] if committed else [])
    git_or_exit(f"{issue} is moved to {closed}, but not committed", "add", "--",
                relative(closed))
    git_or_exit(f"{issue} is moved to {closed} and staged, but not committed",
                "commit", "-q", "-m", message, "--", *paths)
    print(f"{issue} is closed: {closed}, committed as \"{message}\""
          + ("" if committed else " (its first commit)"))
    if os.path.exists(lock_file(issue)):
        os.remove(lock_file(issue))
        print(f"{issue}: its lock is removed")
    # Copies for review (SKILL.md): the development branch has the files now.
    if os.path.isdir(in_issues("mocks", issue)):
        shutil.rmtree(in_issues("mocks", issue))
        print(f"{issue}: {in_issues('mocks', issue)} is removed")
    had_mocks = issue in mock_refs(MOCKS)
    if had_mocks:
        git_or_exit(f"{issue}: its mocks' ref is left", "update-ref", "-d", MOCKS + issue)
        print(f"{issue}: {MOCKS}{issue} is deleted")
    # Outside the issues directory, and so not this script's: hints, each where it exists. The
    # branch's deletion on each remote that has it: often one, and none where the development
    # branch has no remote, since an issue's branch goes where that goes.
    print("Left to do, from the project's root, for what exists of it:")
    for hint in [f"git branch -d issue/{issue}"] \
            + [f"git push {remote} --delete issue/{issue}"
               for remote in remotes_with(f"issue/{issue}")] \
            + [f"rm -rf .worktrees/{issue}-checks{end}" for end in ("", ".index", ".logs")]:
        print(f"    {hint}")
    # Its own ref is enough, since a push of it isn't seen in the fetched ones until a fetch.
    if "origin" in remotes(ISSUES) and (had_mocks or issue in mock_refs(FETCHED_MOCKS)):
        print_left_in_issues([delete_mocks([issue])])
    blocked = blocked_on(issue)
    if blocked:
        print(f"Blocked on {issue}:")
    for name, still in blocked:
        print(f"    {name}: still blocked on {', '.join(still)}" if still else
              f"    {name}: nothing else blocks it: issues.py unblock {name}")


def who():
    table = people()
    mine, why = me_or_why(table)
    print(f"I am {mine.folder} ({mine.name})" if mine else why)
    width = max((len(person.folder) for person in table), default=0)
    for person in table:
        print(f"{person.folder:<{width}}  {person.name}")


# ---------------------------------------------------------------- commit

# How many names a commit's message lists before it counts the rest.
MESSAGE_NAMES = 6
# `git status`'s codes for a file that a merge or a rebase left unmerged.
UNMERGED = {"DD", "AU", "UD", "UA", "DU", "AA", "UU"}


def issue_name(path):
    """The issue a file is, by its bare name, from its path in the issues
    directory (open/<folder>/<issue>.md, or closed/<issue>.md); None for any
    other file."""
    parts = path.split("/")
    if (len(parts) == 3 and parts[0] == "open" or len(parts) == 2 and parts[0] == "closed") \
            and parts[-1].endswith(".md") and NAME.fullmatch(parts[-1][:-3]):
        return parts[-1][:-3]
    return None


def is_locked(path):
    return path is not None and issue_name(path) is not None \
        and os.path.exists(lock_file(issue_name(path)))


def changes():
    """What `git status` shows in the issues directory, as (code, path, old):
    git's two letters, the path from the directory, and for a file that the
    index has as renamed or copied, the path it came from. The untracked
    files one by one, not their folder."""
    what = "nothing is committed"
    # The directory may be below the repository's root (git's paths are from
    # the root), and nothing outside it is looked at.
    prefix = git_or_exit(what, "rev-parse", "--show-prefix").stdout.strip()
    out = git_or_exit(what, "status", "--porcelain", "-z", "--untracked-files=all",
                      "--", ".").stdout
    fields = out.split("\0")
    found = []
    i = 0
    while i < len(fields) and fields[i]:
        code, path = fields[i][:2], fields[i][3:]
        # A rename or a copy: its new path, then the old one.
        old = fields[i + 1] if code[0] in "RC" else None
        i += 2 if old is not None else 1
        found.append((code, path[len(prefix):],
                      old[len(prefix):] if old is not None else None))
    return found


def status_at(lines):
    """The label ticked in these lines' status block; None when there is no
    block, or nothing is ticked."""
    _, checked, seen = boxes(lines, LABELS)
    return checked if seen == set(LABELS) else None


def what_changed(code, path, old):
    """How `commit` names a file's change: new, deleted, moved, an issue's
    status that changed, or else just changed."""
    if code == "??" or code[0] in "AC":
        return "new"
    if code[0] == "R":
        return f"moved from {old}"
    if "D" in code:
        return "deleted"
    if issue_name(path) is not None:
        try:
            before = git("show", f"HEAD:./{path}")
        except UnicodeDecodeError:
            return "changed"
        was = status_at(before.stdout.split("\n")) if before.returncode == 0 else None
        now = status_at(read_lines(in_issues(path)))
        if was and now and was != now:
            return f"{was} → {now}"
    return "changed"


def whose():
    """My name, for a commit's message; None when ME.md or config.yaml
    can't say (a commit doesn't need it)."""
    try:
        mine, _ = me_or_why(people())
    except SystemExit:
        return None
    return mine.name if mine else None


def commit():
    found = changes()
    unmerged = [path for code, path, _ in found if code in UNMERGED]
    if unmerged:
        sys.exit(f"{in_issues(unmerged[0])} is unmerged: a pull stopped on a conflict. "
                 f"`git -C {ISSUES} rebase --abort` puts the directory back; nothing is "
                 f"committed")
    # A file staged as new and then deleted was never committed, and is gone:
    # nothing to commit for it.
    found = [(code, path, old) for code, path, old in found if code != "AD"]
    # A locked issue's file is an agent's, which commits it at its hand-off.
    left_out = sorted(path for code, path, old in found if is_locked(path) or is_locked(old))
    files = sorted(((issue_name(path) or path, path, old, what_changed(code, path, old), code)
                    for code, path, old in found if not (is_locked(path) or is_locked(old))))
    names = list(dict.fromkeys(shown for shown, _, _, _, _ in files))
    if not files:
        for path in left_out:
            print(f"{issue_name(path) or path}: locked, not committed")
        print("nothing to commit")
        return
    name = whose()
    message = (f"{name}'s changes: " if name else "Changes: ") \
        + ", ".join(names[:MESSAGE_NAMES]) \
        + (f" and {len(names) - MESSAGE_NAMES} more" if len(names) > MESSAGE_NAMES else "")
    # By path, so that what is left out stays as it was, staged or not: the
    # untracked files are added (git commits a path only once it knows it),
    # and the commit takes the named paths as they are on the disk.
    new = [path for _, path, _, _, code in files if code == "??"]
    paths = sorted({p for _, path, old, _, _ in files for p in (path, old) if p is not None})
    if new:
        git_or_exit("nothing is committed", "--literal-pathspecs", "add", "--", *new)
    result = git("--literal-pathspecs", "commit", "-q", "-m", message, "--", *paths)
    if result.returncode != 0:
        # The index as it was: the files just added were in it as nothing.
        if new:
            git("--literal-pathspecs", "rm", "-q", "--cached", "--", *new)
        sys.exit(f"nothing is committed: `git commit` failed:\n"
                 f"{(result.stderr or result.stdout).strip()}")
    for shown, _, _, kind, _ in files:
        print(f"{shown}: {kind}")
    for path in left_out:
        print(f"{issue_name(path) or path}: locked, not committed")
    print(f"committed: {message}")


# ---------------------------------------------------------------- mocks

def mock_refs(prefix):
    """The refs under MOCKS or FETCHED_MOCKS, as {issue: commit}."""
    out = git_or_exit("the mocks' refs can't be read", "for-each-ref",
                      "--format=%(objectname) %(refname)", prefix.rstrip("/")).stdout
    pairs = [line.split(" ", 1) for line in out.splitlines()]
    return {ref[len(prefix):]: commit for commit, ref in pairs}


def delete_mocks(issues):
    return "git push origin --delete " + " ".join(MOCKS + issue for issue in issues)


def print_left_in_issues(commands):
    """The commands that need the remote, which are not this script's to run."""
    print(f"Left to do, in the issues directory ({ISSUES}):")
    for line in commands:
        print(f"    {line}")


def with_folder(what, folder, index, *args):
    """Run git with a folder as its work tree and an index file of its own, so that the issues
    directory's index, files and branch are never touched. The repository is named, not looked
    for from the folder, which may have a copy of another."""
    git_dir = git_or_exit(what, "rev-parse", "--absolute-git-dir").stdout.strip()
    return git_or_exit(what, f"--git-dir={git_dir}", f"--work-tree={os.path.abspath(folder)}",
                       *args, index=index)


def add_files(what, folder, index):
    """Put a folder's files in an index, all of them (whatever git ignores elsewhere: a mock is
    often something built) but Finder's."""
    with_folder(what, folder, index, "add", "--all", "--force", "--",
                f":(exclude,glob)**/{FINDER_FILE}")


def folder_tree(folder):
    """The tree of a folder's files (`add_files`), written to the repository's objects. The
    empty tree when the folder is missing or has no files, and for None."""
    what = f"{folder} can't be read"
    with tempfile.TemporaryDirectory() as temporary:
        index = os.path.join(temporary, "index")
        if folder and os.path.isdir(folder):
            add_files(what, folder, index)
        return git_or_exit(what, "write-tree", index=index).stdout.strip()


def write_folder(folder, commit):
    """Make a folder what a commit has, once nothing in it is to be kept: only the files that
    differ are written, and those that the commit lacks are removed. (A FINDER_FILE stays where
    it is, but for one in a folder that a file replaces, or when the commit has no files.)"""
    what = f"{folder} is not updated"
    os.makedirs(folder, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        index = os.path.join(temporary, "index")
        add_files(what, folder, index)
        with_folder(what, folder, index, "read-tree", "--reset", "-u", commit)
        if not with_folder(what, folder, index, "ls-files").stdout:
            shutil.rmtree(folder)


def tree_of(commit):
    return git_or_exit("the mocks are left as they are", "rev-parse",
                       commit + "^{tree}").stdout.strip()


def short(commit):
    return git_or_exit("the mocks are left as they are", "rev-parse", "--short",
                       commit).stdout.strip()


def is_ancestor(old, new):
    return git("merge-base", "--is-ancestor", old, new).returncode == 0


def set_mocks(issue, commit, old):
    """Move refs/mocks/<issue> from `old` (None: there is no such ref), and from nothing else,
    so that two agents who do this at once can't undo each other's."""
    git_or_exit(f"{issue}: its mocks' ref is left", "update-ref", MOCKS + issue, commit, old or "")


def remove_closed(issue, local, fetched, empty, say):
    """A closed issue's folder and ref go. What was never published is its person's to remove."""
    folder = in_issues("mocks", issue)
    if os.path.isdir(folder):
        if folder_tree(folder) in [empty] + [tree_of(c) for c in (local, fetched) if c]:
            shutil.rmtree(folder)
            say(f"{issue}: closed: {folder} is removed")
        else:
            say(f"{issue}: closed, but {folder} has changes that were never published: it is "
                f"left, to be removed by hand")
    if local:
        git_or_exit(f"{issue}: its mocks' ref is left", "update-ref", "-d", MOCKS + issue, local)
        say(f"{issue}: closed: {MOCKS}{issue} is deleted")


def bring_in(issue, tree, local, fetched, empty, is_mine, say):
    """Update an open issue's folder, whose files are `tree`, to the mocks that were fetched, if
    they are newer than its own, or say why it is left for a person to settle. False when there
    is nothing newer, and the folder's own changes are still to be looked at."""
    if fetched is None or fetched == local or local and is_ancestor(fetched, local):
        return False
    folder = in_issues("mocks", issue)
    if local and not is_ancestor(local, fetched):
        ref, theirs = MOCKS + issue, FETCHED_MOCKS + issue
        settle = f"put {folder} right by hand, then `git -C {ISSUES} update-ref {ref} {theirs}`, " \
                 f"and run this again, which commits it on top of theirs" if is_mine else \
                 f"to have the published ones, remove {folder}, then `git -C {ISSUES} " \
                 f"update-ref -d {ref}`, and run this again"
        say(f"{issue}: two checkouts have published its mocks, {short(local)} here and "
            f"{short(fetched)} on the remote: nothing is changed. Fetch, and {settle}")
        return True
    if tree != empty and not (local and tree == tree_of(local)):
        say(f"{issue}: {folder} has changes of its own, and newer mocks are published "
            f"({short(fetched)}): nothing is changed. To get them, remove the folder or move it "
            f"elsewhere, and run this again")
        return True
    write_folder(folder, fetched)
    set_mocks(issue, fetched, local)
    say(f"{issue}: updated to {short(fetched)}")
    return True


def commit_folder(issue, tree, parent):
    """A commit of an issue's folder, on top of the last, so that its push is a fast-forward."""
    parents = ["-p", parent] if parent else []
    made = git_or_exit(f"{issue}: its mocks are not committed", "commit-tree", tree, *parents,
                       "-m", f"{issue}: mocks").stdout.strip()
    set_mocks(issue, made, parent)
    return made


def mocks(only_refs):
    """`mocks`. For each issue: a closed one's go; else what was fetched comes in; else what
    changed in the folder of an issue of mine is committed."""
    say = (lambda line: None) if only_refs else print
    names = remotes(ISSUES)
    if names is None:
        sys.exit(f"{ISSUES} isn't in a git repository: its mocks can't be published")
    if "origin" not in names:
        say(f"{ISSUES} has no `origin`: there is nowhere to publish mocks to")
        return
    mine, why = me_or_why(people())
    if mine is None:
        say(f"no mocks are committed, nor to be pushed, without knowing whose this checkout "
            f"is: {why}")
    folders = os.listdir(in_issues("mocks")) if os.path.isdir(in_issues("mocks")) else []
    refs, fetched_refs = mock_refs(MOCKS), mock_refs(FETCHED_MOCKS)
    empty = folder_tree(None)
    to_push, to_delete = [], []
    for issue in sorted({*folders, *refs, *fetched_refs} - {"TODO"}):
        local, fetched = refs.get(issue), fetched_refs.get(issue)
        closed = os.path.exists(in_issues("closed", issue + ".md"))
        paths = issue_paths(issue)
        # What is no issue's isn't this command's.
        if not closed and not paths:
            continue
        if closed + len(paths) > 1:
            say(f"{issue}: it is in more than one folder: its mocks are left as they are")
            continue
        if closed:
            remove_closed(issue, local, fetched, empty, say)
            if fetched:
                to_delete.append(issue)
            continue
        is_mine = mine is not None and folder_of(paths[0]) == mine.folder
        folder = in_issues("mocks", issue)
        tree = folder_tree(folder)
        if bring_in(issue, tree, local, fetched, empty, is_mine, say):
            continue
        if tree != (tree_of(local) if local else empty):
            if is_mine:
                local = commit_folder(issue, tree, local)
                say(f"{issue}: committed as {short(local)}")
            else:
                again = f". To have the published ones again, remove the folder, then `git -C " \
                        f"{ISSUES} update-ref -d {MOCKS}{issue}`, and run this again"
                say(f"{issue}: {folder} has local changes that are not published: only its "
                    f"Owner's side publishes{again if fetched else ''}")
        if is_mine and local and local != fetched:
            to_push.append(MOCKS + issue)
    if only_refs:
        for ref in to_push:
            print(ref)
        return
    left = ["git push origin " + " ".join(to_push)] if to_push else []
    left += [delete_mocks(to_delete)] if to_delete else []
    if left:
        print_left_in_issues(left)


# ---------------------------------------------------------------- list

# `list --color`: each status in bold, in a dark color of the 8 standard ANSI ones (or, for
# "Paused", in bright black, which is a gray in light and dark themes alike).
COLORS = {
    "Ready for Owner": "32",    # green
    "Ready for Agent": "35",    # magenta: purple
    "Agent Working": "33",      # yellow, which terminals show dark: orange or brown
    "Owner Blocked": "31",      # red
    "Agent Blocked": "31",
    "Paused": "90",             # bright black: gray
}

# A truncated line's last column, in "Paused"'s gray with --color.
ELLIPSIS = "…"

# `list --color`: a line of "Blocked on Me" is black on light yellow (229 of the 256 colors,
# the same in every theme). Black with it, since a dark theme's light text can't be read on
# light yellow. After the line's status, the text is black at normal weight again: not
# "\033[0m", which would end the yellow.
YELLOW = "\033[30;48;5;229m"
YELLOW_AGAIN = "\033[22;30m"

# The status column's width: the longest of what it can say.
NOTHING, NO_BLOCK = "nothing checked", "no status block"
STATUS_WIDTH = max(len(text) for text in LABELS + [NOTHING, NO_BLOCK])

# A line of the list, before it is laid out: its group (0 unassigned, 1 mine, 2
# someone else's that needs me, 3 the rest), its status's place in LABELS, its
# three columns, the label to color by, and what follows the columns.
Row = collections.namedtuple("Row", "group rank name who status checked extras")

# The list's sections, in the order they are printed: each a group of Row, and its header. What
# blocks someone else comes first: unblocking them is the top priority in a collaboration.
# Without ME.md no one's issues are other people's, so the last has another header.
SECTIONS = [(2, "Blocked on Me"), (1, "My Issues"), (0, "Unassigned"),
            (3, "Other People's Issues")]
EVERYONE = "Everyone's Issues"


def terminal_width():
    """The terminal's width in columns, or None when there is no terminal to fit (the output
    piped, and COLUMNS not set), so that nothing is truncated."""
    columns = os.environ.get("COLUMNS", "")
    if columns.isdigit() and int(columns) > 0:
        return int(columns)
    try:
        return os.get_terminal_size(sys.stdout.fileno()).columns
    except OSError:
        return None


def fit(plain, span, color, code, width, yellow=False):
    """A line, cut to the width with an ellipsis as its last column if it is longer, then its
    span (`list`'s status, `log`'s event) colored with the ANSI color code, if any: truncating
    the plain text first, so that escape codes neither count toward the width nor are cut in
    half. With `yellow` and color, the whole line is on yellow, to the width when there is
    one."""
    yellow = yellow and color
    padding = " " * (width - len(plain)) if yellow and width is not None else ""
    truncated = width is not None and len(plain) > width
    if truncated:
        plain = plain[:max(width - 1, 0)]
    start, end = span
    end = min(end, len(plain))
    if color and code is not None and start < end:
        plain = (plain[:start] + f"\033[1;{code}m" + plain[start:end]
                 + (YELLOW_AGAIN if yellow else "\033[0m") + plain[end:])
    if truncated:
        plain += f"\033[1;{COLORS['Paused']}m{ELLIPSIS}" if color else ELLIPSIS
    if yellow:
        plain = YELLOW + plain + padding
    return plain + "\033[0m" if yellow or (color and truncated) else plain


def section_header(text, color, width):
    """A section's header: `== <text> ==`, which no issue's line can be taken for. With color, a
    bar across the terminal, in bold reverse video: that swaps the terminal's own text and
    background colors, so it is light on dark in a light theme and dark on light in a dark one,
    with no need to know which. Cut to the width, like any line."""
    if not color:
        return fit(f"== {text} ==", (0, 0), False, None, width)
    # Cut as plain text: the ellipsis is in the bar's own colors.
    bar = fit(f" {text}" + (" " if width is None else ""), (0, 0), False, None, width)
    return f"\033[1;7m{bar:<{width or 0}}\033[0m"


def listed_files():
    """What `list` shows: TODO.md (its folder None), then every .md file in a
    folder of open/, as (name, folder, path)."""
    files = [("TODO", None, in_issues("TODO.md"))]
    if os.path.isdir(in_issues("open")):
        for folder in sorted(os.listdir(in_issues("open"))):
            if os.path.isdir(in_issues("open", folder)):
                files += [(f[:-3], folder, in_issues("open", folder, f))
                          for f in sorted(os.listdir(in_issues("open", folder)))
                          if f.endswith(".md")]
    return files


def list_row(name, folder, path, table, mine, duplicate):
    """A file's line: read from its status block, its header and its last
    response block, and nothing else of it."""
    todo = folder is None
    owner = None if todo else folder_person(folder, table)
    who_column = "-" if todo or owner == NOBODY else owner.name if owner else folder
    # TODO.md is its checkout's, so mine. Without ME.md nothing is.
    is_mine = mine is not None and (todo or owner == mine)
    group = 0 if owner == NOBODY else 1 if is_mine else 3
    problems = ["duplicate name"] if duplicate else []
    try:
        lines, n, checked = read_status(path)
    except SystemExit:
        return Row(group, len(LABELS) + 1, name, who_column, NO_BLOCK, None, problems)
    fields, _ = read_header(lines, n)
    extras = [f"{key}: {fields[key]}" for key in LISTED_KEYS if fields.get(key)]
    response = last_response(lines)
    if response is not None and response[1]:
        extras.append("response written")
    if is_empty(response) and checked == STATUSES["agent"]:
        extras.append("awaiting response")
    if is_empty(response) and not todo:
        asked = named(response[0], owner or NOBODY, table)
        if mine is not None and asked.folder == mine.folder and not is_mine:
            extras.append("needs you")
            group = 2 if group == 3 else group
        elif is_mine and asked.folder != mine.folder and asked.name:
            extras.append(f"waiting for {asked.name}")
    if os.path.exists(lock_file(name)):
        extras.append("locked")
    problem = None if todo else disagreement(folder, fields.get("Assigned", ""), table)
    rank = LABELS.index(checked) if checked else len(LABELS)
    return Row(group, rank, name, who_column, checked or NOTHING, checked,
               extras + ([problem] if problem else []) + problems)


def show_list(color, only_mine, reverse=False):
    """One line per file, in its section, under the section's header (none
    with `only_mine`); within a section TODO.md first, then by status in
    LABELS' order, then by name; files with nothing checked or no status
    block come last in their section. With `reverse`, the sections last
    first, and the lines of each, its header still above them."""
    table = people()
    mine, why = me_or_why(table)
    if only_mine and mine is None:
        sys.exit(why)
    files = listed_files()
    count = collections.Counter(name for name, _, _ in files)
    rows = [list_row(name, folder, path, table, mine,
                     folder is not None and (count[name] > 1 or os.path.exists(
                         in_issues("closed", name + ".md"))))
            for name, folder, path in files]
    rows = sorted((row for row in rows if row.group == 1 or not only_mine),
                  key=lambda row: (row.name != "TODO", row.rank, row.name, row.who))
    name_width = max((len(row.name) for row in rows), default=0)
    who_width = max((len(row.who) for row in rows), default=0)
    columns = terminal_width()
    for group, header in reversed(SECTIONS) if reverse else SECTIONS:
        lines = []
        for row in rows:
            if row.group != group:
                continue
            status = f"{row.status:<{STATUS_WIDTH}}"
            plain = "  ".join([f"{row.name:<{name_width}}", f"{row.who:<{who_width}}", status]
                              + row.extras).rstrip()
            # The status's place in the line (its padding not colored past the line's end).
            start = name_width + who_width + 4
            lines.append(fit(plain, (start, start + len(status)), color,
                             COLORS.get(row.checked), columns, yellow=group == 2))
        if lines and not only_mine:
            if mine is None and group == 3:
                header = EVERYONE
            print(section_header(header, color, columns))
        for line in reversed(lines) if reverse else lines:
            print(line)
    if mine is None:
        print(why, file=sys.stderr)


# ---------------------------------------------------------------- log

# `log --color`: each event in bold, in a color of its own, of the 8 standard ANSI ones that
# `list --color` uses least.
EVENT_COLORS = {
    "opened": "32",     # green
    "closed": "36",     # cyan
}

# An issue opened or closed: the time of the commit (seconds since the epoch), the event, and
# the issue's name.
Event = collections.namedtuple("Event", "time kind name")


def added_issue(path):
    """Where a file added in the history of the issues directory puts an issue, from its path
    there: ("opened", name) for open/<folder>/<issue>.md, or 1.x's open/<issue>.md;
    ("closed", name) for closed/<issue>.md; None for any other file."""
    parts = path.split("/")
    if not parts[-1].endswith(".md") or not NAME.fullmatch(parts[-1][:-3]):
        return None
    if parts[0] == "open" and len(parts) in (2, 3):
        return "opened", parts[-1][:-3]
    if parts[0] == "closed" and len(parts) == 2:
        return "closed", parts[-1][:-3]
    return None


def history():
    """The issues opened and closed, oldest first, as Events, from the git history of open/
    and closed/: the files added there, commit by commit, oldest first, with renames not
    detected, so that a move is its file added at its new place. An issue is opened by a file
    added in open/ when it isn't open, and closed by one added in closed/ when it isn't
    closed: so a move between folders of open/ is nothing, and a move back from closed/ opens
    it again."""
    prefix = git("rev-parse", "--show-prefix")
    if prefix.returncode != 0:
        sys.exit(f"{ISSUES} isn't in a git repository, whose history the log is made from:\n"
                 f"{prefix.stderr.strip()}")
    if git("rev-parse", "--verify", "-q", "HEAD").returncode != 0:
        return []
    out = git_or_exit("no log", "log", "-z", "--reverse", "--date-order", "--no-renames",
                      "--diff-filter=A", "--name-only", "--format=%x01%at", "--",
                      "open", "closed").stdout
    # Per commit: \x01, its time, \0, then each file added, from the repository's root, after
    # a newline for the first, each ending in \0.
    where = {}
    events = []
    for record in out.split("\x01")[1:]:
        time, *paths = record.split("\0")
        for path in paths:
            added = added_issue(path.lstrip("\n")[len(prefix.stdout.strip()):])
            if added is not None and where.get(added[1]) != added[0]:
                where[added[1]] = added[0]
                events.append(Event(int(time), *added))
    return events


def title(issue):
    """An issue's title, from its file where it is now: its first heading, `# <issue>:
    <title>`, without `# <issue>: ` (a heading of another form, whole). Empty when the file
    is gone, or has no heading."""
    paths = [in_issues("closed", issue + ".md")] + issue_paths(issue)
    path = next((path for path in paths if os.path.isfile(path)), None)
    if path is None:
        return ""
    with open(path, encoding="utf-8", errors="replace") as f:
        heading = next((line for line in f if line.startswith("# ")), "")
    text = heading[2:].strip()
    return text[len(issue) + 1:].strip() if text == issue or text.startswith(issue + ":") \
        else text


def when(time):
    """A commit's time, in the local time zone, on a 12-hour clock: `2026-12-18 10:41pm`, the
    hour padded with a space (` 9:57am`, `12:05am`), so that the columns line up."""
    moment = datetime.datetime.fromtimestamp(time)
    return (f"{moment:%Y-%m-%d} {(moment.hour + 11) % 12 + 1:>2}:{moment:%M}"
            f"{'am' if moment.hour < 12 else 'pm'}")


def log_lines(events, color, width):
    """The log's lines, newest first: by time, and a time shared by several in the reverse of
    the history's order. Each line cut to the width, when there is one."""
    events = sorted(reversed(events), key=lambda event: -event.time)
    name_width = max((len(event.name) for event in events), default=0)
    lines = []
    for event in events:
        stamp = when(event.time)
        plain = "  ".join([stamp, event.kind, f"{event.name:<{name_width}}",
                           title(event.name)]).rstrip()
        start = len(stamp) + 2
        lines.append(fit(plain, (start, start + len(event.kind)), color,
                         EVENT_COLORS[event.kind], width))
    return lines


def pager(is_terminal, environment):
    """What `log` shows its lines in: None, to print them, when standard output isn't a
    terminal; else the command $PAGER names, or `less -R` (which shows colors)."""
    if not is_terminal:
        return None
    try:
        command = shlex.split(environment.get("PAGER", ""))
    except ValueError:
        command = []
    return command or ["less", "-R"]


def page(lines, command):
    """Pipe the lines to the pager, and wait for it; False when it can't be started."""
    try:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, encoding="utf-8",
                                   errors="replace")
    except OSError:
        return False
    # Ctrl-C is the pager's, as in git: this process only waits for it.
    interrupt = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        try:
            process.stdin.write("".join(line + "\n" for line in lines))
            process.stdin.close()
        except BrokenPipeError:
            # The pager was quit before the end.
            pass
        process.wait()
    finally:
        signal.signal(signal.SIGINT, interrupt)
    return True


def show_log(color):
    is_terminal = sys.stdout.isatty()
    command = pager(is_terminal, os.environ)
    lines = log_lines(history(), color, terminal_width() if is_terminal else None)
    if not lines or command is None or not page(lines, command):
        try:
            for line in lines:
                print(line)
            sys.stdout.flush()
        except BrokenPipeError:
            # The reader stopped early, as `head` does: nothing more is written.
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


# ---------------------------------------------------------------- migrate

def old_header(lines):
    """A file's header lines, whether its status block is 1.x's or the new
    one, and the line the rest starts at."""
    n = boxes(lines, OLD_LABELS)[0] or boxes(lines, LABELS)[0]
    return read_header(lines, n, HEADER_KEYS + list(OLD_KEYS))


def assigned_already(path, table):
    """The person a 1.x file's own `Assigned:` line names, by name or by
    folder, in any case; None when it has no such line, or one that names
    none of the people. Whoever wrote the line knew whose the issue is, so
    it is kept, unless the command line names the issue."""
    word = old_header(read_lines(path))[0].get("Assigned", "").lower()
    return next((p for p in table if word in (p.name.lower(), p.folder.lower())), None)


def migrated(path, owner, kept=False):
    """A 1.x file's lines in the new form, and what changes, in words. `owner`
    is who the issue goes to, or None for TODO.md, which has the status block
    and no header; `kept` says that the file's own `Assigned:` line chose
    them. Below the header, the lines are the file's own."""
    lines = read_lines(path)
    n, checked, seen = boxes(lines, OLD_LABELS)
    if seen >= set(OLD_LABELS) - OLD_OPTIONAL:
        label = LABELS[OLD_LABELS.index(checked)] if checked else None
        notes = [f"\"{checked}\" becomes \"{label}\"" if checked else "nothing ticked"]
    else:
        # A file already in the new form, as after a migration that stopped half way.
        n, label, seen = boxes(lines, LABELS)
        notes = []
        if seen != set(LABELS):
            sys.exit(f"{path}: no status block at the top: give it one, then migrate again "
                     f"(nothing was changed)")
    if owner is None:
        return block(label) + lines[n:], notes
    fields, h = read_header(lines, n, HEADER_KEYS + list(OLD_KEYS))
    new_fields = {"Assigned": owner.name}
    # The plan says where the owner came from, when not from --assign alone:
    # the file's own line, or a line that gave way.
    was = fields.get("Assigned", owner.name)
    notes.insert(0, (f"Assigned: {owner.name}" if owner.name else "unassigned")
                 + (" (as its own line says)" if kept else
                    f" (was {was or 'no one'})" if was != owner.name else ""))
    for key, value in fields.items():
        if key not in OLD_KEYS:
            new_fields.setdefault(key, value)
        elif OLD_KEYS[key] is None:
            notes.append(f"{key}: {value} dropped")
        else:
            new_fields[OLD_KEYS[key]] = value
            notes.append(f"{key} becomes {OLD_KEYS[key]}")
    return compose(label, new_fields, lines[h:]), notes


def rewrite(path, lines):
    """Write a file whatever its permissions, and leave them as they were: an
    issue held by an agent is read-only, and stays held through a migration."""
    mode = os.stat(path).st_mode
    os.chmod(path, mode | stat.S_IWUSR)
    write_lines(path, lines)
    os.chmod(path, mode)


def migrate(assigns, dry_run):
    table = people()
    names = old_issues()
    if not names and not todo_is_old():
        print(f"{ISSUES} is already in the 2.0.0 layout: nothing to migrate")
        return
    defaults = [word for word in assigns if "=" not in word]
    if len(defaults) != 1:
        sys.exit("migrate needs one `--assign <person>`: who gets the issues that no "
                 "`--assign <person>=<issue>,...` names")
    default = find_person(defaults[0], table, True)
    owners = {}
    for word in assigns:
        person, equals, listed = word.partition("=")
        for name in listed.split(",") if equals else []:
            if name not in names:
                sys.exit(f"--assign {word}: no issue {name} in {in_issues('open')}")
            if name in owners:
                sys.exit(f"--assign {word}: {name} is assigned twice")
            owners[name] = find_person(person, table, True)
    # Everything is read and checked before anything is changed.
    plan = []
    if todo_is_old():
        plan.append((in_issues("TODO.md"), in_issues("TODO.md")) + migrated(
            in_issues("TODO.md"), None))
    for name in names:
        old = in_issues("open", name + ".md")
        # Whose it is: who the command line names for it; else who its own
        # `Assigned:` line names; else who gets the rest.
        own = None if name in owners else assigned_already(old, table)
        owner = owners.get(name, own or default)
        new = in_issues("open", owner.folder, name + ".md")
        if os.path.exists(new):
            sys.exit(f"{old} can't move to {new}, which exists (nothing was changed)")
        lines, notes = migrated(old, owner, own is not None)
        plan.append((old, new, lines, [f"moves to {relative(new)}"] + notes))
    for old, new, lines, notes in plan:
        print(f"{relative(old)}: {'; '.join(notes)}")
        if not dry_run:
            # A tracked file's new form is staged with its move, so that a
            # plain `git commit` takes both.
            tracked = is_tracked(old)
            if old != new:
                move(old, new)
            rewrite(new, lines)
            if tracked:
                git_or_exit(f"{new} is migrated, but not staged", "add", "--", relative(new))
    print("a dry run: nothing was changed" if dry_run else
          "migrated, and staged where git tracks the files; nothing was committed: check it "
          "with `issues.py list`, then commit it", file=sys.stderr)


# ---------------------------------------------------------------- the skill's copy in the project

# The copy's folder where nothing says another, the folder of the skill's repository that it is a
# copy of, and that repository's release branch.
COPY = "skills/darais-issues-workflow-project"
PUBLISHED = "darais-issues-workflow-project"
RELEASES = "main"
# The file in the copy that says what it is a copy of, and what its files were.
SOURCE = "SOURCE"

# What SOURCE says. `files` is what copied_files gives: {path in the copy: (the SHA-256 of its
# content, whether it is executable)}.
Source = collections.namedtuple("Source", "url commit version files")

SOURCE_FILE = re.compile(r"  ([0-9a-f]{64})  (\S+)(  x)?\n")
SOURCE_TEXT = re.compile(r"url: (\S.*)\ncommit: ([0-9a-f]{40,64})\n"
                         r"version: ([0-9]+\.[0-9]+\.[0-9]+)\nfiles:\n"
                         rf"((?:{SOURCE_FILE.pattern})+)")


def need_project():
    if not os.path.exists(".git"):
        sys.exit(f"{os.getcwd()} has no .git: run this from the project's root")


def clean_settings():
    """The settings by their dotted keys, or none of them when config.yaml is missing or isn't
    right: a project that is new to the workflow, or that still has an older version's file,
    needs its copy of the skill first."""
    try:
        return dotted("", settings())
    except (SystemExit, OSError):
        return {}


def copy_folder(given):
    folder = os.path.normpath(given or clean_settings().get("skill.checkout", COPY))
    if not is_relative(folder):
        sys.exit(f"{folder}: the copy's folder is a path from the project's root, with no `..` "
                 f"in it")
    return folder


def is_ignored(path):
    """What is no part of the copy, wherever it is: what Python and macOS's Finder write."""
    return "__pycache__" in path.split("/") or os.path.basename(path) == FINDER_FILE


def file_entry(content, executable):
    return hashlib.sha256(content).hexdigest(), executable


def copied_files(folder):
    """The files in the copy's folder, as SOURCE lists them, SOURCE itself left out. A symbolic
    link, which the skill has none of, has an entry that no file has."""
    found = {}
    for directory, folders, names in os.walk(folder):
        links = [name for name in folders if os.path.islink(os.path.join(directory, name))]
        for name in names + links:
            path = os.path.join(directory, name)
            relative_path = os.path.relpath(path, folder)
            if relative_path == SOURCE or is_ignored(relative_path):
                continue
            if os.path.islink(path):
                found[relative_path] = ("a link to " + os.readlink(path), False)
                continue
            with open(path, "rb") as f:
                found[relative_path] = file_entry(
                    f.read(), bool(os.stat(path).st_mode & stat.S_IXUSR))
    return found


def read_source(folder):
    """What SOURCE says, or None when the folder has none."""
    path = os.path.join(folder, SOURCE)
    if not os.path.exists(path):
        return None
    match = SOURCE_TEXT.fullmatch("\n".join(read_lines(path)))
    if match is None:
        sys.exit(f"{path} isn't as `issues.py skill take` writes it: restore it from the "
                 f"project's history")
    return Source(*match.group(1, 2, 3), {
        name: (digest, bool(mark)) for digest, name, mark in SOURCE_FILE.findall(match.group(4))})


def source_text(source):
    return (f"url: {source.url}\ncommit: {source.commit}\nversion: {source.version}\nfiles:\n"
            + "".join(f"  {digest}  {name}{'  x' if executable else ''}\n"
                      for name, (digest, executable) in sorted(source.files.items())))


def differences(before, after, gone):
    """What happened to the files between one list of them and another, as (word, path), by path:
    `added`, `changed`, or the word `gone` for one that is no longer there."""
    return [("added" if path not in before else gone if path not in after else "changed", path)
            for path in sorted({*before, *after}) if before.get(path) != after.get(path)]


def file_lines(changes):
    return "".join(f"\n    {word:<9}{path}" for word, path in changes)


def show_skill(checkout):
    need_project()
    folder = copy_folder(checkout)
    source = read_source(folder)
    if source is None and not copied_files(folder):
        print(f"copy: none in {folder}")
    elif source is None:
        print(f"copy: none that `issues.py skill take` made: {folder} has files, and no {SOURCE}")
    else:
        edits = differences(source.files, copied_files(folder), "missing")
        print(f"copy: {folder}\nversion: {source.version}\ncommit: {source.commit}\n"
              f"url: {source.url}")
        url = clean_settings().get("skill.url", source.url)
        if url != source.url:
            print(f"skill.url: {url} ({in_issues('config.yaml')} has another URL than the "
                  f"copy's: the next version is taken from there)")
    print("update: " + clean_settings().get(
        "skill.update", f"not set ({in_issues('config.yaml')} is missing, or isn't right)"))
    if source is not None:
        print(f"edited here:{file_lines(edits) or ' no'}")


def release_files(commit):
    """The project skill of a commit of the skill's repository: its version, and its files, as
    {path in the copy: (content, whether it is executable)}. Refused when the commit isn't a
    release: on the skill's development branch, the changelog starts with what isn't released."""
    # -z: a path as it is, never quoted.
    listed = git_in(".", "ls-tree", "-r", "-z", "--full-tree", commit, "--", PUBLISHED + "/")
    files = {}
    for line in listed.stdout.split("\0")[:-1]:
        about, _, path = line.partition("\t")
        mode, _, name = about.split(" ")
        path = path[len(PUBLISHED) + 1:]
        if path == SOURCE or is_ignored(path):
            continue
        if mode not in ("100644", "100755") or re.search(r"\s", path):
            sys.exit(f"{commit} is no release of the skill: {path!r} isn't a plain file with no "
                     f"space in its name")
        content = subprocess.run(["git", "cat-file", "blob", name], capture_output=True)
        if content.returncode != 0:
            sys.exit(f"{commit}: {path} can't be read:\n{content.stderr.decode().strip()}")
        files[path] = (content.stdout, mode == "100755")

    def text(path):
        return files[path][0].decode("utf-8", "replace") if path in files else ""

    where = f"{commit} is no release of the skill: "
    if "SKILL.md" not in files:
        sys.exit(f"{where}it has no {PUBLISHED}/SKILL.md")
    version = re.search(r"(?m)^Version ([0-9]+\.[0-9]+\.[0-9]+)\.", text("SKILL.md"))
    if version is None:
        sys.exit(f"{where}its {PUBLISHED}/SKILL.md has no line that starts with `Version X.Y.Z.`")
    heading = re.search(r"(?m)^## .*", text("CHANGELOG.md"))
    if heading is None:
        sys.exit(f"{where}it has no {PUBLISHED}/CHANGELOG.md with a `## ` heading")
    if not heading.group().startswith(f"## {version.group(1)} ("):
        sys.exit(f"{where}its SKILL.md is version {version.group(1)}, and the first heading of "
                 f"its CHANGELOG.md is `{heading.group().rstrip()}`. The releases are on the "
                 f"branch `{RELEASES}`")
    return version.group(1), files


def skill_url(given, source):
    """The URL that a take uses, and records. The settings come before the old copy's SOURCE, so
    that a project that changes its `skill.url` takes its next version from there."""
    url = given or clean_settings().get("skill.url") or (source.url if source else None)
    if not url:
        sys.exit(f"nothing says what the URL of the skill's repository is (no `skill.url` in "
                 f"{in_issues('config.yaml')}, and no {SOURCE}): give it with `--url <url>`")
    return url


def replace_copy(folder, files, source):
    """Put these files, and their SOURCE, in place of all that the folder has. The new copy is
    written whole beside the old one, and then takes its place: whatever fails, the folder has
    one or the other."""
    # Where a link to the folder leads, so that the link stays.
    folder = os.path.realpath(folder)
    os.makedirs(os.path.dirname(folder), exist_ok=True)
    beside = tempfile.mkdtemp(prefix=".skill-take-", dir=os.path.dirname(folder))
    new, old = os.path.join(beside, "new"), os.path.join(beside, "old")
    try:
        for name, (content, executable) in {
                **files, SOURCE: (source_text(source).encode(), False)}.items():
            path = os.path.join(new, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(content)
            if executable:
                # For whoever may read it.
                mode = stat.S_IMODE(os.stat(path).st_mode)
                os.chmod(path, mode | (mode & 0o444) >> 2)
        if os.path.exists(folder):
            os.rename(folder, old)
        try:
            os.rename(new, folder)
        except OSError:
            if os.path.exists(old):
                os.rename(old, folder)
            raise
    finally:
        shutil.rmtree(beside, True)


def take_skill(commit, checkout, url, discard_edits):
    """`skill take`: everything is read and checked before anything is written."""
    need_project()
    resolved = git_in(".", "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}")
    if resolved.returncode != 0:
        sys.exit(f"no commit {commit} in this repository: `git fetch <the skill's URL> "
                 f"{RELEASES}` first, then `issues.py skill take FETCH_HEAD`")
    commit = resolved.stdout.strip()
    version, files = release_files(commit)
    folder = copy_folder(checkout)
    if os.path.exists(folder) and not os.path.isdir(folder):
        sys.exit(f"{folder} is a file: nothing was changed")
    old, before = read_source(folder), copied_files(folder)
    url = skill_url(url, old)
    if old is None and before:
        sys.exit(f"{folder} has files, and no {SOURCE}: it isn't a copy that this command made, "
                 f"and nothing was changed. Move it away first")
    edits = differences(old.files, before, "missing") if old else []
    if edits and not discard_edits:
        sys.exit(f"{folder} was edited here, and nothing was changed:{file_lines(edits)}\n"
                 f"With --discard-edits, the new version takes the place of these edits too")
    if old and [*map(int, version.split("."))] < [*map(int, old.version.split("."))]:
        sys.exit(f"{folder} has version {old.version}, and {commit} is an older one, {version}: "
                 f"nothing was changed")
    if old and old.commit == commit and not edits:
        print(f"{folder}: {version}, up to date (commit {commit})")
        return
    after = {name: file_entry(*file) for name, file in files.items()}
    try:
        replace_copy(folder, files, Source(url, commit, version, after))
    except OSError as error:
        sys.exit(f"{folder} is as it was: {error}")
    step = f"{old.version} → {version}" if old else version
    print(f"{folder}: {step}{'' if old else ', new'}\ncommit {commit}"
          f"{file_lines(differences(before, after, 'removed'))}\n"
          f"Left to do, from the project's root, on its development branch:\n"
          f"    git add {shlex.quote(folder)}\n"
          f"    git commit -m \"darais-issues-workflow: {step}\"")


def fetch_skill(checkout, url, discard_edits):
    """`skill take --fetch`, for a person: git shows what it does, and asks what it must."""
    need_project()
    url = skill_url(url, read_source(copy_folder(checkout)))
    try:
        status = subprocess.run(["git", "fetch", url, RELEASES]).returncode
    except FileNotFoundError:
        sys.exit("git isn't installed")
    if status != 0:
        sys.exit(f"`git fetch {url} {RELEASES}` failed: nothing was changed")
    take_skill("FETCH_HEAD", checkout, url, discard_edits)


# ---------------------------------------------------------------- the command line

def split_options(args, flags=(), valued=()):
    """A command's arguments, as its positional ones and its options: {flag:
    True} and {option: [values]}. None for an option the command doesn't have,
    or one with its value missing."""
    positional, options = [], {}
    args = list(args)
    while args:
        arg = args.pop(0)
        if arg in flags:
            options[arg] = True
        elif arg in valued and args:
            options.setdefault(arg, []).append(args.pop(0))
        elif arg.startswith("--"):
            return None
        else:
            positional.append(arg)
    return positional, options


def command(args):
    """What a command line asks for, as a function to call; None when it
    isn't one of the commands."""
    name, rest = (args[0], args[1:]) if args else (None, [])
    if name in ("take", "open", "shut", "unblock", "drop", "answer", "close") \
            and len(rest) == 1:
        return {
            "take": lambda: take(rest[0]),
            "open": lambda: set_writable(issue_file(rest[0]), True),
            "shut": lambda: set_writable(issue_file(rest[0]), False),
            "unblock": lambda: unblock(rest[0]),
            "drop": lambda: drop(rest[0]),
            "answer": lambda: answer(rest[0]),
            "close": lambda: close(rest[0]),
        }[name]
    if name == "release":
        parsed = split_options(rest, flags=("--long-lines",))
        if parsed and len(parsed[0]) == 2 and parsed[0][1] in STATUSES:
            return lambda: release(parsed[0][0], parsed[0][1], "--long-lines" in parsed[1])
    if name == "status" and not rest:
        return show_status
    if name == "commit" and not rest:
        return commit
    if name == "mocks" and rest in ([], ["--refs"]):
        return lambda: mocks(bool(rest))
    if name == "who" and not rest:
        return who
    if name == "config" and len(rest) <= 1:
        return lambda: show_config(rest[0] if rest else None)
    if name == "ask" and len(rest) >= 3:
        return lambda: ask(rest[0], rest[1], " ".join(rest[2:]))
    if name == "list":
        parsed = split_options(rest, flags=("--color", "--mine", "--reverse"))
        if parsed and not parsed[0]:
            return lambda: show_list("--color" in parsed[1], "--mine" in parsed[1],
                                     "--reverse" in parsed[1])
    if name == "log":
        parsed = split_options(rest, flags=("--color",))
        if parsed and not parsed[0]:
            return lambda: show_log("--color" in parsed[1])
    if name == "new":
        parsed = split_options(rest, ("--unassigned",), ("--for", "--parent", "--status"))
        if parsed and len(parsed[0]) == 1 and all(v is True or len(v) == 1
                                                  for v in parsed[1].values()) \
                and not ("--unassigned" in parsed[1] and "--for" in parsed[1]) \
                and parsed[1].get("--status", ["owner"])[0] in ("owner", "agent", "working"):
            return lambda: new(parsed[0][0], parsed[1])
    if name == "assign":
        parsed = split_options(rest, flags=("--sync",))
        if parsed and len(parsed[0]) in (1, 2):
            return lambda: assign(parsed[0][0], (parsed[0] + [None])[1], "--sync" in parsed[1])
    if name == "migrate":
        parsed = split_options(rest, flags=("--dry-run",), valued=("--assign",))
        if parsed and not parsed[0]:
            return lambda: migrate(parsed[1].get("--assign", []), "--dry-run" in parsed[1])
    if name == "skill":
        parsed = split_options(rest, ("--fetch", "--discard-edits"), ("--checkout", "--url"))
        if parsed and all(v is True or len(v) == 1 for v in parsed[1].values()):
            words, options = parsed
            checkout, url = (options.get(key, [None])[0] for key in ("--checkout", "--url"))
            discard_edits = "--discard-edits" in options
            if not words and set(options) <= {"--checkout"}:
                return lambda: show_skill(checkout)
            if words == ["take"] and "--fetch" in options:
                return lambda: fetch_skill(checkout, url, discard_edits)
            if len(words) == 2 and words[0] == "take" and "--fetch" not in options:
                return lambda: take_skill(words[1], checkout, url, discard_edits)
    return None


def main(args):
    global ISSUES
    if args[:1] == ["--dir"] and len(args) >= 2:
        ISSUES, args = args[1], args[2:]
    run = command(args)
    if run is None:
        sys.exit(__doc__)
    if args[0] != "skill":
        prepare(args[0])
    run()


if __name__ == "__main__":
    main(sys.argv[1:])

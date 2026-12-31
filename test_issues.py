#!/usr/bin/env python3
"""Tests of issues.py, run as `python3 test_issues.py` (add -v for the names).

Each test builds a small issues directory under a temporary folder and runs
issues.py on it as a command, with --dir, as an agent or a person would.

The tests that need a git repository (`assign` on tracked files, `assign
--sync` against a bare "remote" with two clones, `migrate` with `git mv`,
`commit`, `log`, `close`, `mocks`, `skill`, issues-setup.sh, which makes the
issues directory's clone, project-setup.sh, update.sh, and the Makefile's
pull and push of the issues) skip
themselves where no repository can be made: where `git init` fails in a
temporary folder, as in a sandbox that may not write a repository's hooks and
config, or where there is no git. Elsewhere they all run. The test of `log` to
a terminal skips itself where no pseudo-terminal can be made, as in a sandbox.
"""

import hashlib
import importlib.util
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
# The project skill: what each project has a copy of.
PROJECT = os.path.join(ROOT, "darais-issues-workflow-project")
SCRIPT = os.path.join(PROJECT, "issues.py")
SETUP = os.path.join(PROJECT, "issues-setup.sh")
TEMPLATE = os.path.join(PROJECT, "config.template.yaml")
FULL_CHECKS = os.path.join(PROJECT, "full-checks.sh")
UPDATE = os.path.join(ROOT, "update.sh")
WATCH = os.path.join(PROJECT, "watch.sh")
PROJECT_SETUP = os.path.join(ROOT, "project-setup.sh")
MAKEFILE = os.path.join(PROJECT, "Makefile")
SH = shutil.which("sh") or "/bin/sh"

LABELS = ["Ready for Owner", "Ready for Agent", "Agent Working", "Owner Blocked",
          "Agent Blocked", "Paused"]
OLD_LABELS = ["Ready for Reviewer", "Ready for Worker", "Worker Working",
              "Blocked for Reviewer", "Blocked for Worker", "Paused by Reviewer"]
RULE = "-" * 45
NAMES = {"david": "David", "will": "Will", "ann": "Ann", "unassigned": "", "bob": "Bob"}

# A config.yaml that has every setting but `issues.url`.
CONFIG = """# This project's settings.
workflow-version: 2.12.0

people:
  - name: David
    folder: david
    agent: Claude
  - name: Will
    folder: will
    agent: Claude
  - name: Ann
    folder: ann
    agent: Claude

issues:
  directory: issues
  repository: project      # project | own
  remote: origin
  ignored-by: gitignore

development:
  branch: dev
  remote: origin

release:
  branch: main
  remote: origin

skill:
  checkout: skills/darais-issues-workflow-project
  url: git@example.com:d/skill.git
  update: on-request

worktrees: temporary

checks:
  - name: tests
    directory: .
    run: python3 test_issues.py
"""


def filled(template, choice=0):
    """The settings' template, with its placeholders filled in: `<Name>` by "Name", and `<a |
    b>` by the choice of that number, or the last one if it has fewer."""
    def fill(match):
        choices = match.group(1).split(" | ")
        return choices[min(choice, len(choices) - 1)].replace("another remote's name", "upstream")
    return "\n".join(line if line.lstrip().startswith("#") else re.sub("<(.*?)>", fill, line)
                     for line in template.split("\n"))


def block(status, labels=LABELS):
    return "".join(f"[{'x' if label == status else ' '}] {label}\n" for label in labels)


def response(name="DAVID", text=""):
    """A response block, as it is appended to an issue: for `name`, or the old
    REVIEWER RESPONSE when name is None; empty unless given text."""
    marker = "REVIEWER RESPONSE" if name is None else f"RESPONSE FROM {name}"
    return f"\n{RULE}\n{marker}\n{text}\n{RULE}\n"


def header_text(assigned="", parent="", owner="", agent=""):
    """An open issue's four header lines, in the order issues.py writes them,
    given what the owner and the agent are blocked on; the values not given
    are empty."""
    return "".join(f"{key}: {value}".rstrip() + "\n" for key, value in [
        ("Assigned", assigned), ("Parent", parent), ("Owner Blocked On", owner),
        ("Agent Blocked On", agent)])


def issue_text(name, status="Ready for Agent", assigned="David", header=(), body=""):
    """An issue as issues.py writes it. `header` has the lines that have a
    value, besides `Assigned:`, in any order. With `assigned` None, the
    `Assigned:` line is missing."""
    values = dict(line.split(": ", 1) for line in header)
    lines = header_text(assigned or "", values.pop("Parent", ""),
                        values.pop("Owner Blocked On", ""), values.pop("Agent Blocked On", ""))
    assert not values, values
    if assigned is None:
        lines = lines.split("\n", 1)[1]
    return block(status) + "\n" + lines + f"\n# {name}: a title\n\nSome text.\n" + body


def old_text(name, lines, status="Ready for Agent", body=""):
    """An issue with just these header lines, in this order, as one from
    before every issue had all four."""
    return (block(status) + "\n" + "".join(line + "\n" for line in lines)
            + f"\n# {name}: a title\n\nSome text.\n" + body)


def git_works():
    """Whether a repository can be made here: not in a sandbox that keeps
    .git/hooks and .git/config from being written."""
    probe = tempfile.mkdtemp()
    try:
        return subprocess.run(["git", "init", probe], capture_output=True).returncode == 0
    except OSError:
        return False
    finally:
        shutil.rmtree(probe, ignore_errors=True)


needs_git = unittest.skipUnless(
    git_works(), "no git repository can be made here (`git init` fails): run outside the sandbox")


class Case(unittest.TestCase):
    """A temporary issues directory with a config.yaml, and ME.md saying
    david."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.write("config.yaml", CONFIG)
        self.write("ME.md", "david\n")

    def path(self, *parts, directory=None):
        return os.path.join(directory or self.dir, *parts)

    def write(self, relative, text, directory=None):
        path = self.path(relative, directory=directory)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", newline="") as f:
            f.write(text)
        return path

    def read(self, relative, directory=None):
        with open(self.path(relative, directory=directory), newline="") as f:
            return f.read()

    def exists(self, relative, directory=None):
        return os.path.exists(self.path(relative, directory=directory))

    def issue(self, name, folder="david", **options):
        """An issue in a folder, assigned (unless told otherwise) to the
        folder's person."""
        options.setdefault("assigned", NAMES[folder])
        return self.write(f"open/{folder}/{name}.md", issue_text(name, **options))

    def i_am(self, folder):
        self.write("ME.md", folder + "\n")

    def run_issues(self, *args, columns=None, directory=None, environment=None):
        # The caller's environment, but for the two variables issues.py reads, and with what
        # the test adds.
        env = {k: v for k, v in os.environ.items() if k not in ("COLUMNS", "ISSUES_DIR")}
        if columns is not None:
            env["COLUMNS"] = str(columns)
        env.update(environment or {})
        return subprocess.run([sys.executable, SCRIPT, "--dir", directory or self.dir, *args],
                              capture_output=True, text=True, env=env)

    def ok(self, *args, **options):
        result = self.run_issues(*args, **options)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def fails(self, *args, saying=None, **options):
        result = self.run_issues(*args, **options)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        if saying is not None:
            self.assertIn(saying, result.stderr)
        return result

    def status(self, relative, directory=None):
        ticked = [line[4:] for line in self.read(relative, directory).split("\n")[:6]
                  if line.startswith("[x] ")]
        self.assertEqual(len(ticked), 1, self.read(relative, directory))
        return ticked[0]

    def tree(self):
        """Every file under the directory: its bytes and its permissions."""
        found = {}
        for folder, _, files in os.walk(self.dir):
            for name in files:
                path = os.path.join(folder, name)
                with open(path, "rb") as f:
                    found[os.path.relpath(path, self.dir)] = (f.read(), os.stat(path).st_mode)
        return found


class Locks(Case):
    def test_take_ticks_agent_working_and_locks(self):
        path = self.issue("a")
        result = self.ok("take", "a")
        self.assertIn("issues.py open a", result.stdout)
        self.assertEqual(self.status("open/david/a.md"), "Agent Working")
        self.assertTrue(self.exists("locks/a.lock"))
        self.assertFalse(os.stat(path).st_mode & stat.S_IWUSR)
        self.fails("take", "a", saying="a is locked")

    def test_block_read_in_any_order_and_written_in_order(self):
        text = issue_text("a")
        shuffled = "".join(reversed(text[:len(block("x"))].splitlines(True)))
        self.write("open/david/a.md", shuffled + text[len(block("x")):])
        self.ok("take", "a")
        self.assertEqual(self.read("open/david/a.md"),
                         block("Agent Working") + text[len(block("x")):])

    def test_block_missing_a_label_is_no_block(self):
        text = issue_text("a").replace("[ ] Paused\n", "")
        self.write("open/david/a.md", text)
        self.fails("take", "a", saying="no status block")
        self.assertFalse(self.exists("locks/a.lock"))
        self.assertEqual(self.read("open/david/a.md"), text)

    def test_old_labels_in_an_issue_are_no_block(self):
        self.write("open/david/a.md", block("Ready for Worker", OLD_LABELS) + "\n# a: x\n")
        self.fails("take", "a", saying="no status block")

    def test_take_refuses_what_is_not_ready(self):
        for status in ["Ready for Owner", "Owner Blocked", "Agent Blocked", "Paused"]:
            self.issue("a", status=status)
            self.fails("take", "a", saying=f"not ready for the agent: {status}")
            self.assertFalse(self.exists("locks/a.lock"))
            self.assertEqual(self.status("open/david/a.md"), status)

    def test_take_a_stale_agent_working(self):
        self.issue("a", status="Agent Working")
        self.ok("take", "a")
        self.assertTrue(self.exists("locks/a.lock"))

    def test_take_refuses_an_issue_that_is_not_mine(self):
        self.issue("theirs", "will")
        self.issue("free", "unassigned")
        self.fails("take", "theirs", saying="assigned to Will, not to you (David)")
        self.fails("take", "free", saying="free is unassigned")
        self.assertEqual(self.status("open/will/theirs.md"), "Ready for Agent")
        self.assertFalse(self.exists("locks/theirs.lock"))
        self.assertFalse(self.exists("locks/free.lock"))
        self.i_am("will")
        self.ok("take", "theirs")

    def test_take_refuses_a_folder_and_line_that_disagree(self):
        self.issue("a", assigned="Will")
        self.fails("take", "a", saying="folder david but Assigned: Will")
        self.assertFalse(self.exists("locks/a.lock"))

    def test_take_needs_me(self):
        self.issue("a")
        os.remove(self.path("ME.md"))
        result = self.fails("take", "a", saying="ME.md is missing")
        self.assertIn("david, will, ann", result.stderr)
        self.assertIn("echo <folder> >", result.stderr)
        self.i_am("nobody")
        result = self.fails("take", "a", saying="which is no folder of the people in config.yaml")
        self.assertIn("david, will, ann", result.stderr)
        self.assertFalse(self.exists("locks/a.lock"))

    def test_me_is_the_first_line_that_is_not_empty(self):
        self.issue("a")
        self.write("ME.md", "\n  david  \nsomething else\n")
        self.ok("take", "a")

    def test_take_refuses_an_empty_last_block_in_both_spellings(self):
        for name in ["DAVID", None, "WILL"]:
            self.issue("a", body=response("DAVID", "an older answer") + response(name))
            result = self.fails("take", "a", saying="its last response block is empty")
            self.assertIn(f"waiting for {name or 'its owner'}", result.stderr)
            self.assertIn("issues.py release a owner", result.stderr)
            self.assertFalse(self.exists("locks/a.lock"))
            self.assertEqual(self.status("open/david/a.md"), "Ready for Agent")

    def test_take_accepts_a_last_block_with_text_in_both_spellings(self):
        for name in ["DAVID", None]:
            self.issue("a", body=response(name) + response(name, "go ahead"))
            self.ok("take", "a")
            self.ok("release", "a", "agent")

    def test_take_todo_needs_neither_me_nor_the_people(self):
        os.remove(self.path("ME.md"))
        self.write("config.yaml", "people: nobody\n")
        self.write("TODO.md", block("Ready for Agent") + "\n- a request\n")
        self.ok("take", "TODO")
        self.assertEqual(self.read("TODO.md"), block("Agent Working") + "\n- a request\n")
        self.ok("release", "TODO", "owner")
        self.assertEqual(self.read("TODO.md"), block("Ready for Owner") + "\n- a request\n")
        self.assertFalse(self.exists("locks/TODO.lock"))
        # Its text is left alone, even a line of it that reads as a header line.
        self.write("TODO.md", block("Ready for Agent") + "\n\nParent: x\n\n\n- a request\n")
        for word, label in [("working", "Agent Working"), ("agent", "Ready for Agent"),
                            ("blocked", "Agent Blocked")]:
            self.ok("release", "TODO", word)
            self.assertEqual(self.read("TODO.md"),
                             block(label) + "\n\nParent: x\n\n\n- a request\n")

    def test_open_and_shut(self):
        path = self.issue("a")
        self.ok("take", "a")
        self.ok("open", "a")
        self.assertTrue(os.stat(path).st_mode & stat.S_IWUSR)
        self.ok("shut", "a")
        self.assertFalse(os.stat(path).st_mode & stat.S_IWUSR)
        self.fails("open", "missing", saying="no issue missing")

    def test_release_sets_each_status(self):
        path = self.issue("a", header=["Agent Blocked On: b"])
        for word, label in [("owner", "Ready for Owner"), ("blocked", "Agent Blocked"),
                            ("working", "Agent Working"), ("agent", "Ready for Agent")]:
            self.ok("take", "a") if word != "agent" else None
            result = self.ok("release", "a", word)
            self.assertEqual(self.status("open/david/a.md"), label)
            self.assertFalse(self.exists("locks/a.lock"))
            self.assertTrue(os.stat(path).st_mode & stat.S_IWUSR)
            self.assertEqual("wasn't locked" in result.stderr, word == "agent")
            # Back to what `take` accepts.
            self.issue("a", header=["Agent Blocked On: b"])

    def test_release_blocked_needs_what_it_is_blocked_on(self):
        path = self.issue("a")
        self.write("open/david/b.md", old_text("b", ["Assigned: David"], "Agent Working",
                                               body="Agent Blocked On: c\n"))
        self.write("locks/b.lock", "someone\n")
        os.chmod(self.path("open/david/b.md"), 0o444)
        self.ok("take", "a")
        before = self.tree()
        # The line empty, and missing (the text's isn't it).
        for name in ["a", "b"]:
            result = self.fails("release", name, "blocked",
                                saying=f"{name}: its `Agent Blocked On:` line is empty")
            self.assertIn("Write the issues it waits for in that line first", result.stderr)
            self.assertEqual(self.tree(), before)
        self.ok("open", "a")
        text = self.read("open/david/a.md")
        self.write("open/david/a.md",
                   text.replace("Agent Blocked On:\n", "Agent Blocked On: b, c\n"))
        self.ok("release", "a", "blocked")
        self.assertEqual(self.read("open/david/a.md"), issue_text(
            "a", "Agent Blocked", header=["Agent Blocked On: b, c"]))
        self.assertFalse(self.exists("locks/a.lock"))
        self.assertTrue(os.stat(path).st_mode & stat.S_IWUSR)

    def test_release_refuses_the_old_words(self):
        self.issue("a")
        for word in ["worker", "reviewer", "paused"]:
            self.fails("release", "a", word, saying="issues.py [--dir DIR] <command>")

    def test_release_agent_refuses_an_empty_last_block(self):
        for name in ["DAVID", None]:
            self.issue("a")
            self.ok("take", "a")
            self.ok("open", "a")
            with open(self.path("open/david/a.md"), "a") as f:
                f.write(response(name))
            self.fails("release", "a", "agent", saying="its last response block is empty")
            self.assertTrue(self.exists("locks/a.lock"))
            self.assertEqual(self.status("open/david/a.md"), "Agent Working")
            self.ok("release", "a", "owner")
            self.assertEqual(self.status("open/david/a.md"), "Ready for Owner")

    def test_release_owner_refuses_long_lines_in_what_the_agent_wrote(self):
        path = self.issue("a", body="x" * 100 + "\n\n" + "y" * 101 + "\n" + "z" * 120 + "\n")
        lines = self.read("open/david/a.md").split("\n")
        first, second = lines.index("y" * 101) + 1, lines.index("z" * 120) + 1
        self.ok("take", "a")
        result = self.fails("release", "a", "owner",
                            saying=f"a: 2 of its new lines are over 100 characters "
                                   f"(lines {first}, {second})")
        self.assertIn("issues.py release a owner --long-lines", result.stderr)
        self.assertTrue(self.exists("locks/a.lock"))
        self.assertEqual(self.status("open/david/a.md"), "Agent Working")
        self.assertFalse(os.stat(path).st_mode & stat.S_IWUSR)
        self.ok("release", "a", "owner", "--long-lines")
        self.assertEqual(self.status("open/david/a.md"), "Ready for Owner")
        self.assertFalse(self.exists("locks/a.lock"))

    def test_release_owner_says_one_long_line_and_cuts_a_long_list(self):
        self.issue("a", body="y" * 101 + "\n")
        self.ok("take", "a")
        self.fails("release", "a", "owner",
                   saying="a: 1 of its new lines is over 100 characters (line 16)")
        self.ok("release", "--long-lines", "a", "owner")
        self.issue("b", body=("y" * 101 + "\n") * 12)
        self.ok("take", "b")
        result = self.fails("release", "b", "owner", saying="12 of its new lines are over")
        self.assertIn("(lines 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, ...)", result.stderr)

    def test_release_owner_counts_characters_not_bytes(self):
        self.issue("a", body="é" * 100 + "\n" + "x" * 100 + "\r\n")
        self.ok("take", "a")
        self.ok("release", "a", "owner")

    def test_release_owner_checks_only_what_follows_the_last_answered_block(self):
        # Long lines before an answered block, and in it, were handed over in
        # an earlier round; an empty block after them changes nothing.
        old = "o" * 150 + "\n" + response("DAVID", "d" * 150 + "\n")
        for body, refused in [(old, False),
                              (old + "\nShort.\n" + response("DAVID"), False),
                              (old + "\n" + "n" * 101 + "\n", True),
                              (old + "\n" + "n" * 101 + "\n" + response("DAVID"), True),
                              ("o" * 150 + "\n" + response(None, "fine\n"), False),
                              # No block was answered: the whole file is the agent's.
                              ("o" * 150 + "\n" + response("DAVID"), True)]:
            # Released without a lock: `take` refuses an empty last block.
            self.issue("a", body=body)
            if refused:
                self.fails("release", "a", "owner", saying="over 100 characters")
                self.assertEqual(self.status("open/david/a.md"), "Ready for Agent")
                self.ok("release", "a", "owner", "--long-lines")
            else:
                self.ok("release", "a", "owner")
            self.assertEqual(self.status("open/david/a.md"), "Ready for Owner")

    def test_release_checks_long_lines_only_for_owner_and_not_in_todo(self):
        for word, label in [("blocked", "Agent Blocked"), ("working", "Agent Working"),
                            ("agent", "Ready for Agent")]:
            self.issue("a", header=["Agent Blocked On: b"], body="y" * 101 + "\n")
            self.ok("take", "a")
            self.ok("release", "a", word)
            self.assertEqual(self.status("open/david/a.md"), label)
        self.write("TODO.md", block("Ready for Agent") + "\n- " + "y" * 101 + "\n")
        self.ok("take", "TODO")
        self.ok("release", "TODO", "owner")
        self.assertEqual(self.status("TODO.md"), "Ready for Owner")

    def test_release_refuses_other_options(self):
        self.issue("a")
        self.fails("release", "a", "owner", "--short-lines",
                   saying="issues.py [--dir DIR] <command>")
        self.fails("release", "a", saying="issues.py [--dir DIR] <command>")

    def test_unblock(self):
        self.issue("a", status="Agent Blocked", header=["Agent Blocked On: b, c", "Parent: p"],
                   body="Agent Blocked On: this line is text\n")
        self.ok("unblock", "a")
        self.assertEqual(self.read("open/david/a.md"), issue_text(
            "a", header=["Parent: p"], body="Agent Blocked On: this line is text\n"))
        # The line stays, empty.
        self.assertIn("\nParent: p\nOwner Blocked On:\nAgent Blocked On:\n\n# a: ",
                      self.read("open/david/a.md"))

    def test_unblock_refuses_what_is_not_blocked(self):
        self.issue("a", status="Owner Blocked")
        self.fails("unblock", "a", saying="isn't blocked for the agent: Owner Blocked")

    def test_unblock_hands_an_empty_block_to_the_owner(self):
        for name in ["DAVID", None]:
            self.issue("a", status="Agent Blocked", header=["Agent Blocked On: b"],
                       body=response(name))
            result = self.ok("unblock", "a")
            self.assertIn("\"Ready for Owner\"", result.stderr)
            self.assertEqual(self.read("open/david/a.md"),
                             issue_text("a", status="Ready for Owner", body=response(name)))

    def test_unblock_leaves_an_empty_block_for_someone_else_owner_blocked(self):
        # Will was asked, and hasn't answered: the issue waits for him, not
        # for its owner.
        self.issue("a", status="Agent Blocked", header=["Agent Blocked On: b"],
                   body=response("WILL"))
        result = self.ok("unblock", "a")
        self.assertIn("\"Owner Blocked\"", result.stderr)
        self.assertIn("waiting for WILL", result.stderr)
        self.assertEqual(self.read("open/david/a.md"), issue_text(
            "a", status="Owner Blocked", header=["Owner Blocked On: an answer from Will"],
            body=response("WILL")))
        self.assertIn("waiting for Will", self.ok("list").stdout)

    def test_unblock_keeps_what_the_owner_is_blocked_on(self):
        self.issue("a", status="Agent Blocked",
                   header=["Owner Blocked On: review from Will", "Agent Blocked On: b"],
                   body=response("WILL"))
        self.ok("unblock", "a")
        self.assertEqual(self.read("open/david/a.md"), issue_text(
            "a", status="Owner Blocked", header=["Owner Blocked On: review from Will"],
            body=response("WILL")))

    def test_unblock_with_a_block_for_someone_outside_the_table(self):
        self.issue("a", status="Agent Blocked", header=["Agent Blocked On: b"],
                   body=response("ZED"))
        self.ok("unblock", "a")
        self.assertEqual(self.read("open/david/a.md"), issue_text(
            "a", status="Owner Blocked", header=["Owner Blocked On: an answer from ZED"],
            body=response("ZED")))

    def test_drop_and_status(self):
        path = self.issue("a")
        self.ok("take", "a")
        result = self.ok("status")
        self.assertRegex(result.stdout, r"^a: pid \d+ \S+ \(age 0:00:0\d\)\n$")
        self.ok("drop", "a")
        self.assertFalse(self.exists("locks/a.lock"))
        self.assertTrue(os.stat(path).st_mode & stat.S_IWUSR)
        self.assertEqual(self.status("open/david/a.md"), "Agent Working")
        self.assertEqual(self.ok("status").stdout, "")
        self.assertIn("wasn't locked", self.ok("drop", "a").stderr)

    def test_drop_after_the_issue_closed(self):
        self.issue("a")
        self.ok("take", "a")
        os.makedirs(self.path("closed"))
        os.rename(self.path("open/david/a.md"), self.path("closed/a.md"))
        self.ok("drop", "a")
        self.assertFalse(self.exists("locks/a.lock"))

    def test_a_name_in_two_folders_is_an_error(self):
        self.issue("a")
        self.issue("a", "will")
        for args in [("take", "a"), ("release", "a", "owner"), ("unblock", "a"), ("open", "a"),
                     ("assign", "a"), ("ask", "a", "will", "x"), ("answer", "a")]:
            self.fails(*args, saying="a is in more than one folder")

    def test_usage(self):
        for args in [(), ("nonsense",), ("take",), ("take", "a", "b"), ("list", "--nope"),
                     ("list", "x"), ("who", "x"), ("ask", "a", "will"), ("new",),
                     ("new", "a", "--status", "paused"), ("new", "a", "--for"),
                     ("new", "a", "--unassigned", "--for", "will"), ("migrate", "x"),
                     ("log", "x"), ("log", "--mine"), ("close",), ("close", "a", "b")]:
            result = self.fails(*args, saying="issues.py [--dir DIR] <command>")
            self.assertIn("migrate --assign <person>", result.stderr)

    def test_the_directory_from_the_environment_or_the_working_directory(self):
        self.issue("a")
        env = dict(os.environ, ISSUES_DIR=self.dir)
        result = subprocess.run([sys.executable, SCRIPT, "take", "a"], capture_output=True,
                                text=True, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.exists("locks/a.lock"))
        env.pop("ISSUES_DIR")
        result = subprocess.run([sys.executable, SCRIPT, "status"], capture_output=True,
                                text=True, env=env, cwd=self.dir)
        self.assertIn("no issues directory issues", result.stderr)


class Todo(Case):
    NEW = block("Ready for Owner") + "\n"

    def test_made_when_missing_by_every_command(self):
        self.issue("a")
        for args in [("status",), ("list",), ("who",), ("take", "a"), ("release", "a", "owner"),
                     ("new", "b"), ("assign", "a", "will"), ("drop", "a"), ("take", "none")]:
            self.assertFalse(self.exists("TODO.md"))
            self.run_issues(*args)
            self.assertEqual(self.read("TODO.md"), self.NEW, args)
            os.remove(self.path("TODO.md"))

    def test_left_alone_when_there(self):
        text = block("Ready for Agent") + "\n- a request\n"
        self.write("TODO.md", text)
        self.ok("list")
        self.assertEqual(self.read("TODO.md"), text)

    def test_not_made_on_a_bad_command_line(self):
        self.fails("nonsense")
        self.assertFalse(self.exists("TODO.md"))


class New(Case):
    def test_in_my_folder(self):
        result = self.ok("new", "a")
        self.assertEqual(result.stdout, self.path("open/david/a.md") + "\n")
        self.assertEqual(self.read("open/david/a.md"),
                         block("Ready for Owner") + "\nAssigned: David\nParent:\n"
                         "Owner Blocked On:\nAgent Blocked On:\n\n# a: \n")

    def test_unassigned(self):
        os.remove(self.path("ME.md"))
        result = self.ok("new", "a", "--unassigned")
        self.assertEqual(result.stdout, self.path("open/unassigned/a.md") + "\n")
        self.assertEqual(self.read("open/unassigned/a.md"),
                         block("Ready for Owner") + "\nAssigned:\nParent:\n"
                         "Owner Blocked On:\nAgent Blocked On:\n\n# a: \n")

    def test_for_someone_by_folder_or_name_in_any_case(self):
        os.remove(self.path("ME.md"))
        for number, word in enumerate(["will", "Will", "WILL"]):
            self.ok("new", f"a{number}", "--for", word)
            self.assertEqual(self.read(f"open/will/a{number}.md"), block("Ready for Owner")
                             + "\nAssigned: Will\nParent:\nOwner Blocked On:\n"
                             + f"Agent Blocked On:\n\n# a{number}: \n")

    def test_for_an_unknown_person_or_no_one(self):
        result = self.fails("new", "a", "--for", "zed", saying="no person zed")
        self.assertIn("david, will, ann", result.stderr)
        self.fails("new", "a", "--for", "unassigned", saying="is no one")
        self.assertFalse(self.exists("open"))

    def test_parent_and_status(self):
        self.ok("new", "a", "--parent", "p", "--status", "agent")
        self.assertEqual(self.read("open/david/a.md"), block("Ready for Agent")
                         + "\nAssigned: David\nParent: p\nOwner Blocked On:\n"
                         "Agent Blocked On:\n\n# a: \n")
        self.ok("take", "a")
        self.ok("new", "--unassigned", "--status", "owner", "--parent", "a", "b")
        self.assertEqual(self.read("open/unassigned/b.md"), block("Ready for Owner")
                         + "\nAssigned:\nParent: a\nOwner Blocked On:\n"
                         "Agent Blocked On:\n\n# b: \n")

    def test_status_agent_is_refused_for_someone_else(self):
        self.fails("new", "a", "--for", "will", "--status", "agent",
                   saying="`--status agent` is for an issue of your own")
        self.assertFalse(self.exists("open"))
        self.ok("new", "a", "--for", "will", "--status", "owner")

    def test_status_working_makes_it_taken(self):
        result = self.ok("new", "a", "--status", "working", "--parent", "p")
        path = self.path("open/david/a.md")
        self.assertEqual(result.stdout, path + "\n")
        self.assertIn("a locked; its file is read-only", result.stderr)
        self.assertEqual(self.read("open/david/a.md"), block("Agent Working")
                         + "\nAssigned: David\nParent: p\nOwner Blocked On:\n"
                         "Agent Blocked On:\n\n# a: \n")
        self.assertTrue(self.exists("locks/a.lock"))
        self.assertFalse(os.stat(path).st_mode & stat.S_IWUSR)
        self.assertIn("a", self.ok("status").stdout)
        self.assertIn("locked", self.ok("list").stdout)
        # It is held as a taken issue is: written, then released.
        self.fails("take", "a", saying="a is locked")
        self.ok("open", "a")
        with open(path, "a") as f:
            f.write("\nThe analysis.\n")
        self.ok("release", "a", "owner")
        self.assertEqual(self.status("open/david/a.md"), "Ready for Owner")
        self.assertFalse(self.exists("locks/a.lock"))
        self.assertTrue(os.stat(path).st_mode & stat.S_IWUSR)

    def test_status_working_is_for_an_issue_of_my_own(self):
        self.fails("new", "a", "--for", "will", "--status", "working",
                   saying="`--status working` is for an issue of your own")
        self.fails("new", "a", "--unassigned", "--status", "working",
                   saying="nobody's agent works on an unassigned issue")
        self.assertFalse(self.exists("open"))
        self.assertFalse(self.exists("locks"))

    def test_status_working_refuses_a_lock_left_behind(self):
        self.write("locks/a.lock", "someone\n")
        self.fails("new", "a", "--status", "working",
                   saying="a is locked, though no such issue exists: someone")
        self.assertFalse(self.exists("open"))
        self.ok("drop", "a")
        self.ok("new", "a", "--status", "working")
        self.assertEqual(self.status("open/david/a.md"), "Agent Working")

    def test_status_working_leaves_no_lock_when_the_name_is_refused(self):
        self.issue("a", "will")
        self.fails("new", "a", "--status", "working", saying="a exists already")
        self.fails("new", "a b", "--status", "working", saying="can't name an issue")
        self.assertFalse(self.exists("locks/a.lock"))
        self.assertFalse(self.exists("locks/a b.lock"))

    def test_refuses_a_status_that_is_not_one(self):
        for word in ["blocked", "paused", "done"]:
            self.fails("new", "a", "--status", word, saying="issues.py [--dir DIR] <command>")
        self.assertFalse(self.exists("open"))

    def test_refuses_a_name_that_exists_open_or_closed(self):
        self.issue("a", "will")
        self.write("closed/z.md", "# z: done\n")
        self.fails("new", "a", saying="a exists already: " + self.path("open/will/a.md"))
        self.fails("new", "a", "--unassigned", saying="a exists already")
        self.fails("new", "z", saying="z exists already: " + self.path("closed/z.md"))
        self.assertFalse(self.exists("open/david"))
        self.assertFalse(self.exists("open/unassigned"))

    def test_refuses_names_that_are_not_names(self):
        for name in ["TODO", "a/b", "../a", ".a", "a b"]:
            self.fails("new", name, saying="can't name an issue")

    def test_needs_me(self):
        os.remove(self.path("ME.md"))
        self.fails("new", "a", saying="ME.md is missing")
        self.assertFalse(self.exists("open"))

    def test_needs_the_people(self):
        self.write("config.yaml", CONFIG.replace("folder: will", "folder: Will"))
        self.fails("new", "a", saying="config.yaml, line 9: people.2.folder")
        self.assertFalse(self.exists("open"))


class Assign(Case):
    """On files git doesn't track: here, a directory in no repository."""

    def test_to_me(self):
        self.issue("a", "unassigned", body=response("DAVID", "text"))
        result = self.ok("assign", "a")
        self.assertIn("a is assigned to David", result.stdout)
        self.assertIn("nothing was committed", result.stderr)
        self.assertFalse(self.exists("open/unassigned/a.md"))
        self.assertEqual(self.read("open/david/a.md"),
                         issue_text("a", body=response("DAVID", "text")))

    def test_to_someone_by_folder_or_name(self):
        os.remove(self.path("ME.md"))
        self.issue("a")
        self.ok("assign", "a", "WILL")
        self.assertEqual(self.read("open/will/a.md"), issue_text("a", assigned="Will"))
        self.ok("assign", "a", "ann")
        self.assertEqual(self.read("open/ann/a.md"), issue_text("a", assigned="Ann"))
        self.assertFalse(self.exists("open/will/a.md"))

    def test_giving_it_up(self):
        self.issue("a", header=["Parent: p"], status="Ready for Owner")
        result = self.ok("assign", "a", "unassigned")
        self.assertIn("a is unassigned", result.stdout)
        self.assertEqual(self.read("open/unassigned/a.md"), issue_text(
            "a", assigned="", header=["Parent: p"], status="Ready for Owner"))
        self.assertIn("\nAssigned:\nParent: p\nOwner Blocked On:\nAgent Blocked On:\n",
                      self.read("open/unassigned/a.md"))

    def test_already_there(self):
        self.issue("a")
        self.ok("status")
        before = self.tree()
        result = self.ok("assign", "a")
        self.assertIn("a is already assigned to David", result.stdout)
        self.assertEqual(self.tree(), before)
        self.issue("b", "unassigned")
        self.assertIn("b is already unassigned", self.ok("assign", "b", "unassigned").stdout)

    def test_unknown_person(self):
        self.issue("a")
        self.ok("status")
        before = self.tree()
        result = self.fails("assign", "a", "zed", saying="no person zed")
        self.assertIn("david, will, ann", result.stderr)
        self.assertEqual(self.tree(), before)

    def test_sets_a_line_that_disagrees_with_the_folder(self):
        self.issue("a", assigned="Will")
        self.issue("b", assigned=None)
        self.ok("assign", "a")
        self.ok("assign", "b")
        self.assertEqual(self.read("open/david/a.md"), issue_text("a"))
        self.assertEqual(self.read("open/david/b.md"), issue_text("b"))

    def test_needs_me_only_without_a_person(self):
        self.issue("a", "unassigned")
        os.remove(self.path("ME.md"))
        self.fails("assign", "a", saying="ME.md is missing")
        self.assertTrue(self.exists("open/unassigned/a.md"))
        self.ok("assign", "a", "will")

    def test_refuses_todo_a_missing_issue_and_a_locked_one(self):
        self.issue("a")
        self.fails("assign", "TODO", saying="TODO.md is no one's")
        self.fails("assign", "missing", saying="no issue missing")
        self.ok("take", "a")
        self.fails("assign", "a", "will", saying="a is locked")
        self.assertTrue(self.exists("open/david/a.md"))

    def test_sync_needs_a_repository(self):
        self.issue("a", "unassigned")
        self.fails("assign", "a", "--sync", saying="--sync needs")
        self.assertTrue(self.exists("open/unassigned/a.md"))


class AskAndAnswer(Case):
    BLOCK_FOR_WILL = f"\n{RULE}\nRESPONSE FROM WILL\n\n{RULE}\n"

    def test_ask(self):
        self.issue("a", status="Ready for Owner")
        result = self.ok("ask", "a", "will", "a", "review", "of the plan")
        self.assertIn("waiting for Will", result.stdout)
        self.assertEqual(self.read("open/david/a.md"), issue_text(
            "a", status="Owner Blocked",
            header=["Owner Blocked On: a review of the plan from Will"],
            body=self.BLOCK_FOR_WILL))

    def test_ask_writes_the_header_in_order(self):
        self.write("open/david/a.md", old_text(
            "a", ["Agent Blocked On: b", "Parent: p", "Assigned: David"]))
        self.ok("ask", "a", "Will", "review")
        text = self.read("open/david/a.md")
        self.assertEqual(text, issue_text(
            "a", status="Owner Blocked",
            header=["Parent: p", "Owner Blocked On: review from Will", "Agent Blocked On: b"],
            body=self.BLOCK_FOR_WILL))
        self.assertIn("\nAssigned: David\nParent: p\nOwner Blocked On: review from Will\n"
                      "Agent Blocked On: b\n\n", text)

    def test_ask_again_replaces_the_line(self):
        self.issue("a", status="Owner Blocked", header=["Owner Blocked On: review from Will"],
                   body=response("WILL", "looks right"))
        self.ok("ask", "a", "ann", "a second look")
        text = self.read("open/david/a.md")
        self.assertEqual(text, issue_text(
            "a", status="Owner Blocked", header=["Owner Blocked On: a second look from Ann"],
            body=response("WILL", "looks right") + f"\n{RULE}\nRESPONSE FROM ANN\n\n{RULE}\n"))

    def test_ask_puts_a_blank_line_before_the_block_whatever_the_end(self):
        for end, written in [("", "\n\n"), ("\n", "\n\n"), ("\n\n", "\n\n"), ("\n\n\n", "\n\n\n")]:
            self.write("open/david/a.md", issue_text("a").rstrip("\n") + end)
            self.ok("ask", "a", "will", "review")
            self.assertTrue(self.read("open/david/a.md").endswith(
                "Some text." + written + self.BLOCK_FOR_WILL.lstrip("\n")), repr(end))

    def test_ask_refusals(self):
        self.issue("mine")
        self.issue("waiting", body=response("DAVID"))
        self.issue("waiting-old", body=response(None))
        self.issue("theirs", "will")
        self.issue("free", "unassigned")
        self.issue("held")
        self.ok("take", "held")
        before = self.tree()
        self.fails("ask", "waiting", "will", "review", saying="is empty already")
        self.fails("ask", "waiting-old", "will", "review", saying="is empty already")
        self.fails("ask", "mine", "david", "review", saying="David is you")
        self.fails("ask", "mine", "zed", "review", saying="no person zed")
        self.fails("ask", "mine", "unassigned", "review", saying="is no one")
        self.fails("ask", "theirs", "ann", "review", saying="assigned to Will, not yours")
        self.fails("ask", "free", "ann", "review", saying="unassigned, not yours")
        self.fails("ask", "held", "will", "review", saying="held is locked")
        self.fails("ask", "TODO", "will", "review", saying="TODO.md is no one's")
        self.fails("ask", "missing", "will", "review", saying="no issue missing")
        self.assertEqual(self.tree(), before)
        os.remove(self.path("ME.md"))
        self.fails("ask", "mine", "will", "review", saying="ME.md is missing")

    def test_answer_on_someone_elses_issue(self):
        self.issue("a", "will", status="Owner Blocked",
                   header=["Owner Blocked On: review from David", "Parent: p"],
                   body=response("DAVID", "It reads well."))
        result = self.ok("answer", "a")
        self.assertIn("Ready for Owner", result.stdout)
        self.assertEqual(self.read("open/will/a.md"), issue_text(
            "a", status="Ready for Owner", assigned="Will", header=["Parent: p"],
            body=response("DAVID", "It reads well.")))
        # The line stays, empty.
        self.assertIn("\nParent: p\nOwner Blocked On:\nAgent Blocked On:\n",
                      self.read("open/will/a.md"))

    def test_answer_on_my_own_issue_in_both_spellings(self):
        for name in ["DAVID", None]:
            self.issue("a", status="Ready for Owner", body=response(name, "go ahead"))
            result = self.ok("answer", "a")
            self.assertIn("Ready for Agent", result.stdout)
            self.assertEqual(self.read("open/david/a.md"),
                             issue_text("a", body=response(name, "go ahead")))
            self.ok("take", "a")
            self.ok("release", "a", "owner")

    def test_answer_on_my_own_issue_empties_a_stale_blocked_on_line(self):
        self.issue("a", status="Owner Blocked", header=["Owner Blocked On: a delivery"],
                   body=response("DAVID", "it came"))
        self.ok("answer", "a")
        self.assertEqual(self.read("open/david/a.md"),
                         issue_text("a", body=response("DAVID", "it came")))

    def test_an_indented_or_quoted_marker_is_no_block(self):
        # A section that shows what a block looks like, as an example, after
        # the real block, which has text: the examples are not blocks.
        example = ("\nAn example:\n\n    " + "-" * 45 + "\n    RESPONSE FROM WILL\n\n    "
                   + "-" * 45 + "\n\n> REVIEWER RESPONSE\n>\n> " + "-" * 45 + "\n")
        self.issue("a", status="Ready for Agent", body=response("DAVID", "go ahead") + example)
        self.assertIn("response written", self.ok("list").stdout)
        self.ok("take", "a")
        self.ok("release", "a", "agent")
        # With no real block at all, the examples don't make one.
        self.issue("b", status="Ready for Agent", body=example)
        self.assertNotIn("awaiting response", self.ok("list").stdout)
        self.ok("take", "b")

    def test_answer_refusals(self):
        self.issue("none")
        self.issue("empty", status="Ready for Owner", body=response("DAVID"))
        self.issue("for-will", status="Owner Blocked", body=response("WILL", "text"))
        self.issue("for-a-stranger", "will", body=response("ZED", "text"))
        self.issue("old-theirs", "will", status="Ready for Owner", body=response(None, "text"))
        self.issue("held", status="Agent Working", body=response("DAVID", "text"))
        self.ok("take", "held")
        before = self.tree()
        self.fails("answer", "none", saying="has no response block")
        self.fails("answer", "empty", saying="is empty: write in it first")
        self.fails("answer", "for-will", saying="is for Will, not for you (David)")
        self.fails("answer", "for-a-stranger", saying="is for ZED, not for you (David)")
        self.fails("answer", "old-theirs", saying="is for Will, not for you (David)")
        self.fails("answer", "held", saying="held is locked")
        self.fails("answer", "TODO", saying="TODO.md has no response blocks")
        self.assertEqual(self.tree(), before)
        os.remove(self.path("ME.md"))
        self.fails("answer", "empty", saying="ME.md is missing")

    def test_there_and_back(self):
        self.issue("a", status="Ready for Owner")
        self.ok("ask", "a", "will", "review")
        self.fails("take", "a", saying="not ready for the agent: Owner Blocked")
        self.fails("answer", "a", saying="is for Will, not for you (David)")
        self.i_am("will")
        self.fails("answer", "a", saying="is empty: write in it first")
        text = self.read("open/david/a.md")
        self.write("open/david/a.md",
                   text.replace("RESPONSE FROM WILL\n", "RESPONSE FROM WILL\nok"))
        self.ok("answer", "a")
        self.assertEqual(self.read("open/david/a.md"), issue_text(
            "a", status="Ready for Owner", body=response("WILL", "ok")))
        self.i_am("david")
        self.assertIn("response written", self.ok("list").stdout)


class Header(Case):
    """An issue whose header lines aren't the four, in order: read as it is,
    and given the four by whatever command next writes it."""

    # The header lines of such an issue, for an owner, and the values they have.
    FORMS = [
        (["Assigned: {}"], []),
        # The order of before.
        (["Assigned: {}", "Owner Blocked On: a name from Ann", "Agent Blocked On: x, z",
          "Parent: p"],
         ["Parent: p", "Owner Blocked On: a name from Ann", "Agent Blocked On: x, z"]),
        # Written by hand: another order, blank lines, some lines empty.
        (["", "Parent: p", "", "Agent Blocked On:", "Assigned: {}", ""], ["Parent: p"]),
    ]

    def forms(self, folder="david", **options):
        """Issue `a`, in each form: written, then its values, for the test to
        run a command on it."""
        for lines, values in self.FORMS:
            shutil.rmtree(self.path("open"), True)
            path = f"open/{folder}/a.md"
            text = old_text("a", [line.format(NAMES[folder]) for line in lines], **options)
            self.write(path, text)
            yield path, text, values

    def without(self, key, values):
        return [value for value in values if not value.startswith(key + ":")]

    def test_list_reads_it_and_writes_nothing(self):
        shown = [[], ["Owner Blocked On: a name from Ann", "Agent Blocked On: x, z", "Parent: p"],
                 ["Parent: p"]]
        for (path, text, _), extras in zip(self.forms(), shown):
            self.assertEqual([cells(line) for line in self.ok("list").stdout.splitlines()], [
                ["== My Issues =="], ["TODO", "-", "Ready for Owner"],
                ["a", "David", "Ready for Agent"] + extras])
            self.assertEqual(self.read(path), text)

    def test_take_and_release(self):
        for path, _, values in self.forms():
            self.ok("take", "a")
            self.assertEqual(self.read(path), issue_text("a", "Agent Working", header=values))
            self.ok("release", "a", "owner")
            self.assertEqual(self.read(path), issue_text("a", "Ready for Owner", header=values))

    def test_release_alone(self):
        # As of an issue taken before its skill was updated.
        for word, label in [("owner", "Ready for Owner"), ("agent", "Ready for Agent"),
                            ("working", "Agent Working")]:
            for path, _, values in self.forms(status="Agent Working"):
                self.ok("release", "a", word)
                self.assertEqual(self.read(path), issue_text("a", label, header=values))

    def test_assign(self):
        for path, _, values in self.forms():
            self.ok("assign", "a", "will")
            self.assertFalse(self.exists(path))
            self.assertEqual(self.read("open/will/a.md"),
                             issue_text("a", assigned="Will", header=values))
        for path, text, _ in self.forms():
            # Nothing to do, so nothing is written.
            self.assertIn("nothing to do", self.ok("assign", "a").stdout)
            self.assertEqual(self.read(path), text)

    def test_ask(self):
        for path, _, values in self.forms(status="Ready for Owner"):
            self.ok("ask", "a", "will", "review")
            self.assertEqual(self.read(path), issue_text(
                "a", "Owner Blocked", header=self.without("Owner Blocked On", values)
                + ["Owner Blocked On: review from Will"], body=response("WILL")))

    def test_answer(self):
        for path, _, values in self.forms("will", status="Owner Blocked",
                                          body=response("DAVID", "yes")):
            self.ok("answer", "a")
            self.assertEqual(self.read(path), issue_text(
                "a", "Ready for Owner", assigned="Will",
                header=self.without("Owner Blocked On", values), body=response("DAVID", "yes")))

    def test_unblock(self):
        for path, _, values in self.forms(status="Agent Blocked"):
            self.ok("unblock", "a")
            self.assertEqual(self.read(path), issue_text(
                "a", header=self.without("Agent Blocked On", values)))

    def test_a_file_with_no_title(self):
        # Nothing but blank lines and header lines is replaced.
        for rest in ["", "Text at once, Parent: x\nParent: y\n"]:
            self.write("open/david/a.md",
                       block("Ready for Agent") + "\nAssigned: David\n" + rest)
            self.ok("take", "a")
            self.ok("drop", "a")
            self.assertEqual(self.read("open/david/a.md"), block("Agent Working") + "\n"
                             + header_text("David") + ("\n" + rest if rest else ""))


class Who(Case):
    PEOPLE = "david  David\nwill   Will\nann    Ann\n"

    def test_with_me(self):
        self.assertEqual(self.ok("who").stdout, "I am david (David)\n" + self.PEOPLE)

    def test_without_me(self):
        os.remove(self.path("ME.md"))
        lines = self.ok("who").stdout.splitlines(True)
        self.assertIn("ME.md is missing", lines[0])
        self.assertEqual("".join(lines[1:]), self.PEOPLE)
        self.i_am("zed")
        self.assertIn("which is no folder of the people in config.yaml", self.ok("who").stdout)

    def test_the_people_are_in_the_order_of_the_file(self):
        self.write("config.yaml", CONFIG.replace("""\
  - name: David
    folder: david
    agent: Claude
""", "") + "# The end.\n")
        self.assertEqual(self.ok("who").stdout.splitlines()[1:], ["will  Will", "ann   Ann"])
        self.fails("assign", "a", "david", saying="no person david among the people of "
                   f"{self.path('config.yaml')}: it has will, ann")

    def test_settings_that_are_not_right(self):
        self.write("config.yaml", CONFIG.replace("folder: ann", "folder: will"))
        self.fails("who", saying="config.yaml, line 12: people.3.folder: `will` is there twice")
        # Any of them, not only the people: the file is right as a whole, or it isn't read.
        self.write("config.yaml", CONFIG.replace("update: on-request", "update: daily"))
        self.fails("who", saying="config.yaml, line 32: skill.update")


class NoConfig(Case):
    """An issues directory from before config.yaml, or with settings that aren't right."""

    COMMANDS = [("take", "a"), ("take", "TODO"), ("open", "a"), ("shut", "a"),
                ("release", "a", "owner"), ("unblock", "a"), ("drop", "a"), ("status",),
                ("new", "b"), ("assign", "a", "will"), ("ask", "a", "will", "review"),
                ("answer", "a"), ("close", "a"), ("commit",), ("mocks",), ("who",), ("list",),
                ("log",),
                ("config",), ("config", "checks"), ("config", "development.branch"),
                ("migrate", "--assign", "david")]

    def test_no_file_stops_every_command(self):
        os.remove(self.path("config.yaml"))
        self.write("PROJECT.md", "| Name | Folder |\n|--|--|\n| David | david |\n")
        self.issue("a")
        before = self.tree()
        for args in self.COMMANDS:
            message = self.fails(*args, saying="config.yaml is missing").stderr
            self.assertIn("moved from PROJECT.md to config.yaml in version 3.0.0", message)
            self.assertIn("CHANGELOG.md, 3.0.0", message)
        # Before anything is said of a directory from before 2.0.0.
        self.write("open/old.md", old_text("old", [], "Ready for Owner"))
        self.fails("list", saying="config.yaml is missing")
        os.remove(self.path("open/old.md"))
        self.assertEqual(self.tree(), before)

    def test_a_file_that_is_not_right_stops_the_commands_that_read_it(self):
        self.write("config.yaml", CONFIG + "---\n")
        self.issue("a")
        for args in [("take", "a"), ("new", "b"), ("assign", "a", "will"), ("who",), ("list",),
                     ("ask", "a", "will", "review"), ("answer", "a"), ("config",),
                     ("migrate", "--assign", "david")]:
            self.fails(*args, saying="config.yaml, line 40: a document marker")
        self.assertEqual(self.read("open/david/a.md"), issue_text("a"))
        self.ok("release", "a", "working")
        self.ok("status")


class Config(Case):
    """The settings: config.yaml's reader, the checks of what it has, and `config`."""

    # What `config` prints of CONFIG.
    PRINTED = """\
workflow-version: 2.12.0
people.1.name: David
people.1.folder: david
people.1.agent: Claude
people.2.name: Will
people.2.folder: will
people.2.agent: Claude
people.3.name: Ann
people.3.folder: ann
people.3.agent: Claude
issues.directory: issues
issues.repository: project
issues.remote: origin
issues.ignored-by: gitignore
development.branch: dev
development.remote: origin
release.branch: main
release.remote: origin
skill.checkout: skills/darais-issues-workflow-project
skill.url: git@example.com:d/skill.git
skill.update: on-request
worktrees: temporary
checks.1.name: tests
checks.1.directory: .
checks.1.run: python3 test_issues.py
"""

    def config(self, *changes):
        """Write CONFIG with these changes, each an (old, new) of a text that it has once."""
        text = CONFIG
        for old, new in changes:
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, new)
        self.write("config.yaml", text)

    def refused(self, line, saying):
        """`config` refuses the file, naming it and this line (None: no line), and says why."""
        where = self.path("config.yaml") + (f", line {line}: " if line else ": ")
        result = self.fails("config", saying=saying)
        self.assertEqual(result.stderr[:len(where)], where, result.stderr)
        self.assertEqual(result.stdout, "")
        return result.stderr

    # The command.

    def test_every_setting(self):
        result = self.ok("config")
        self.assertEqual(result.stdout, self.PRINTED)
        self.assertEqual(result.stderr, "")

    def test_in_the_order_of_the_file(self):
        self.config(("worktrees: temporary\n", ""),
                    ("workflow-version", "worktrees: temporary\nworkflow-version"))
        self.assertEqual(self.ok("config").stdout, "worktrees: temporary\n"
                         + self.PRINTED.replace("worktrees: temporary\n", ""))

    def test_one_setting(self):
        for line in self.PRINTED.splitlines():
            key, _, value = line.partition(": ")
            self.assertEqual(self.ok("config", key).stdout, value + "\n")

    def test_a_setting_that_is_not_set(self):
        for key in ("issues.url", "nonsense", "people.4.name", "people.0.name", "development.",
                    "checks.2.run", ""):
            self.assertEqual(self.fails("config", key, saying="isn't set in").stdout, "")
        self.fails("config", "development",
                   saying="it has development.branch, development.remote")

    def test_the_steps_of_the_checks(self):
        self.write("config.yaml", CONFIG + "  - name: lint\n    directory: sub/folder\n"
                   "    run: \"echo '#1' # printed\" # a comment\n")
        self.assertEqual(self.ok("config", "checks").stdout,
                         "tests\t.\tpython3 test_issues.py\n"
                         "lint\tsub/folder\techo '#1' # printed\n")

    def test_a_step_with_both_characters_of_a_placeholder(self):
        self.config(("run: python3 test_issues.py", "run: sort < a > b"))
        self.assertEqual(self.ok("config", "checks").stdout, "tests\t.\tsort < a > b\n")
        self.assertEqual(self.ok("config", "checks.1.run").stdout, "sort < a > b\n")

    def test_no_steps(self):
        self.write("config.yaml", CONFIG[:CONFIG.index("checks:")])
        self.assertEqual(self.ok("config", "checks").stdout, "")
        self.assertEqual(self.ok("config").stdout,
                         self.PRINTED[:self.PRINTED.index("checks.1")])

    def test_an_invalid_file_stops_every_form(self):
        self.config(("update: on-request", "update: daily"))
        for args in ((), ("checks",), ("development.branch",)):
            self.assertEqual(self.fails("config", *args, saying="skill.update").stdout, "")

    def test_a_file_that_is_no_longer_read_is_named(self):
        self.write("PROJECT.md", "Prose.\n")
        result = self.ok("config")
        self.assertEqual(result.stdout, self.PRINTED)
        self.assertIn("PROJECT.md is no longer read", result.stderr)
        self.assertNotIn("checks.sh", result.stderr)
        self.write("checks.sh", "step tests . true\n")
        self.assertIn("checks.sh is no longer read", self.ok("config").stderr)
        # Not in the other forms, nor beside a file that isn't right.
        self.assertEqual(self.ok("config", "checks").stderr, "")
        self.assertEqual(self.ok("config", "worktrees").stderr, "")
        self.config(("worktrees: temporary", "worktrees: many"))
        self.assertNotIn("no longer read", self.fails("config").stderr)

    def test_usage(self):
        self.fails("config", "worktrees", "more", saying="issues.py [--dir DIR] <command>")

    # The reader.

    def test_the_values_it_accepts(self):
        for written, value in [
                ("Will", "Will"),
                ("  Will  ", "Will"),
                ("Will # a comment", "Will"),
                ("Will   #a comment", "Will"),
                ("Will#1", "Will#1"),
                ("Will's # a comment", "Will's"),
                ('Will "the" Second', 'Will "the" Second'),
                ("-x --y", "-x --y"),
                ("a:b", "a:b"),
                ("~/x", "~/x"),
                ("true", "true"),
                ("10", "10"),
                ("Zoë", "Zoë"),
                ("'Will'", "Will"),
                ('"Will"', "Will"),
                ('"Will" # a comment', "Will"),
                ('"a # b: c"', "a # b: c"),
                ("'a \\ # \"b\"'  # a comment", 'a \\ # "b"'),
                ('"[it\'s]"', "[it's]")]:
            self.config(("name: Will", "name: " + written))
            self.assertEqual(self.ok("config", "people.2.name").stdout, value + "\n", written)

    def test_the_values_it_refuses(self):
        # In line 8 of CONFIG.
        for written, saying in [
                ("", "a key with no value"),
                ("# nobody", "a key with no value"),
                ('""', "an empty value"),
                ("''", "an empty value"),
                ('"Will', "doesn't end with it"),
                ("'Will\"", "doesn't end with it"),
                ("'Will' the Second", "more text after"),
                ("'Will's'", "more text after"),
                ("'Will'#x", "more text after"),
                ('"the \\"Second\\""', "a backslash"),
                ("[a, b]", "flow syntax"),
                ("{a: b}", "flow syntax"),
                ("|", "a block scalar"),
                (">-", "a block scalar"),
                ("&x Will", "an anchor"),
                ("*x", "an alias"),
                ("!!str Will", "starts with !"),
                ("@will", "starts with @"),
                ("- Will", "starts with -"),
                ("Will: the Second", "a `:` before a space or at its end"),
                ("Will:", "a `:` before a space or at its end"),
                ("a\tb", "a tab"),
                ("a\x07b", "a control character")]:
            self.config(("name: Will", "name: " + written))
            message = self.refused(8, saying)
            # The line itself, and what is allowed.
            self.assertIn(f"\n      - name: {written}\n", message)
            self.assertIn("What is allowed is a small part of YAML", message)

    def test_comments_blank_lines_and_line_ends(self):
        self.write("config.yaml", "\n  \n" + CONFIG.replace("\n", "\n   # a: [comment\n#\n\n")
                   + "# the last line has no end")
        self.assertEqual(self.ok("config").stdout, self.PRINTED)
        self.write("config.yaml", CONFIG.replace("\n", "\r\n"))
        self.assertEqual(self.ok("config").stdout, self.PRINTED)
        self.config(("people:\n", "people:  # everyone\n"))
        self.assertEqual(self.ok("config").stdout, self.PRINTED)

    def test_the_lines_it_refuses(self):
        worktrees = "worktrees: temporary"
        not_a_pair = "a line that isn't `key: value`"
        for old, new, line, saying in [
                (worktrees, "\t" + worktrees, 34, "a tab"),
                (worktrees, "# a\tcomment", 34, "a tab"),
                (worktrees, "---", 34, "a document marker"),
                (worktrees, "...", 34, "a document marker"),
                (worktrees, "worktrees", 34, not_a_pair),
                (worktrees, "worktrees:temporary", 34, not_a_pair),
                (worktrees, "worktrees : temporary", 34, not_a_pair),
                (worktrees, "Worktrees: temporary", 34, not_a_pair),
                (worktrees, "work_trees: temporary", 34, not_a_pair),
                (worktrees, '"worktrees": temporary', 34, not_a_pair),
                (worktrees, "? worktrees", 34, not_a_pair),
                # A key that occurs twice: at the top, in a mapping, in a record.
                (worktrees, "worktrees: temporary\nworktrees: temporary", 35,
                 "the key `worktrees` a second time"),
                (worktrees, "issues:\n  directory: issues", 34, "the key `issues` a second time"),
                ("  update: on-request", "  update: on-request\n  update: manual", 33,
                 "the key `update` a second time"),
                ("    folder: will", "    folder: will\n    folder: will", 10,
                 "the key `folder` a second time"),
                # A key with nothing: before another key, at the end, in a mapping.
                (worktrees, "worktrees:", 34, "a key with no value, and nothing under it"),
                ("  - name: tests\n    directory: .\n    run: python3 test_issues.py\n",
                 "# none\n", 36, "a key with no value, and nothing under it"),
                ("  update: on-request", "  update:", 32, "a key with no value"),
                # Indentation and nesting.
                (worktrees, " worktrees: temporary", 34, "an indentation of 1 space:"),
                ("  update: on-request", "   update: on-request", 32, "an indentation of 3 spaces"),
                ("    folder: will", "      folder: will", 9, "an indentation of 6 spaces"),
                ("  - name: Will", "- name: Will", 8, "an indentation of 0 spaces before a `-`"),
                ("  - name: Will", "    - name: Will", 8,
                 "an indentation of 4 spaces before a `-`"),
                ("  update: on-request", "  update: on-request\n    more: x", 33, "deeper nesting"),
                ("  update: on-request", "  update:\n    more: x", 32, "a key with no value"),
                (worktrees, "worktrees: temporary\n  more: x", 35, "under no `key:`"),
                (worktrees, "worktrees: temporary\n  - more: x", 35, "under no `key:`"),
                ("# This project's settings.", "  more: x", 1, "under no `key:`"),
                ("skill:\n", "skill:\n    update: manual\n", 30, "with no `  - key: value` above"),
                ("  update: on-request", "  - update: on-request", 32,
                 "a list and a mapping under one key"),
                ("    folder: will", "  folder: will", 9, "a list and a mapping under one key"),
                # Lists of anything but records.
                ("  update: on-request", "  - manual", 32, "a list item that isn't `- key: value`"),
                ("  - name: Will", "  - Will", 8, "a list item that isn't `- key: value`"),
                ("  - name: Will", "  -", 8, "a list item that isn't `- key: value`"),
                ("  - name: Will", "  -   name: Will", 8,
                 "a list item that isn't `- key: value`"),
                # What YAML takes for more of a value, on the lines after it.
                ("  update: on-request", "  update: on-request\n  or by hand", 33, not_a_pair)]:
            self.config((old, new))
            self.refused(line, saying)

    def test_a_file_that_is_not_utf_8(self):
        with open(self.path("config.yaml"), "wb") as f:
            f.write(CONFIG.encode().replace(b"Will", b"W\xff"))
        self.refused(None, "it isn't text in UTF-8")

    # What the settings may be.

    def test_unknown_settings(self):
        for old, new, line, saying in [
                ("worktrees: temporary", "worktree: temporary", 34, "worktree: there is no such "
                 "setting. The keys allowed here: workflow-version, people, issues, "),
                ("  update: on-request", "  updates: on-request", 32, "skill.updates: there is no "
                 "such setting. The keys allowed here: checkout, url, update\n"),
                # What it had before 4.0.0.
                ("  url: git@example.com:d/skill.git\n  update: on-request",
                 "  kind: clone\n  updated-by: hook", 31, "skill.kind: there is no such setting"),
                ("  update: on-request", "  update: on-request\n  updated-by: hook", 33,
                 "skill.updated-by: there is no such setting"),
                ("    folder: will", "    folder: will\n    email: w", 10, "people.2.email: "),
                ("    directory: .", "    in: .", 38, "checks.1.in: ")]:
            self.config((old, new))
            self.refused(line, saying)

    def test_missing_settings(self):
        lines = CONFIG.split("\n")
        # Each line of a section in turn: the section's first line is named.
        for number, line, key in [
                (8, 8, "people.2.name"), (9, 8, "people.2.folder"), (10, 8, "people.2.agent"),
                (16, 15, "issues.directory"), (17, 15, "issues.repository"),
                (18, 15, "issues.remote"), (19, 15, "issues.ignored-by"),
                (22, 21, "development.branch"), (23, 21, "development.remote"),
                (26, 25, "release.branch"), (27, 25, "release.remote"),
                (30, 29, "skill.checkout"), (31, 29, "skill.url"), (32, 29, "skill.update"),
                (37, 37, "checks.1.name"), (38, 37, "checks.1.directory"),
                (39, 37, "checks.1.run")]:
            without = list(lines)
            without[number - 1] = "#"
            if lines[number - 1].startswith("  - "):
                # A record's first line goes, and its second one starts it.
                without[number - 1:number + 1] = ["  - " + lines[number].strip()]
            self.write("config.yaml", "\n".join(without))
            self.refused(line, f"{key}: missing. It takes ")
        # A whole section: there is no line to name.
        for key in ("workflow-version", "people", "issues", "development", "release", "skill",
                    "worktrees"):
            self.write("config.yaml", re.sub(rf"(?m)^{key}:.*\n(  .*\n)*", "", CONFIG))
            self.refused(None, f"{key}: missing. It takes ")
        self.write("config.yaml", "")
        self.refused(None, "workflow-version: missing")

    def test_a_setting_of_another_shape(self):
        for old, new, line, saying in [
                ("worktrees: temporary", "worktrees:\n  kind: temporary", 34,
                 "worktrees: it takes `temporary` or `per-issue`"),
                ("development:\n  branch: dev\n  remote: origin", "development: dev", 21,
                 "development: it takes these keys, under it: branch, remote"),
                ("checks:\n  - name: tests\n    directory: .\n    run: python3 test_issues.py",
                 "checks: checks.sh", 36, "checks: it takes a list of records, under it, each "
                 "with these keys: name, directory, run"),
                ("skill:\n  checkout: skills/darais-issues-workflow-project\n"
                 "  url: git@example.com:d/skill.git\n  update: on-request",
                 "skill:\n  - update: manual", 29, "skill: it takes these")]:
            self.config((old, new))
            self.refused(line, saying)

    def test_values_that_are_not_allowed(self):
        for old, new, line, saying in [
                ("workflow-version: 2.12.0", "workflow-version: 2.12", 2, "a version, `X.Y.Z`"),
                ("workflow-version: 2.12.0", "workflow-version: v2.12.0", 2, "a version"),
                ("folder: will", "folder: Will", 9, "in lower case"),
                ("folder: will", "folder: will w", 9, "with no spaces"),
                ("directory: issues", "directory: /issues", 16, "a relative path"),
                ("directory: issues", "directory: ../issues", 16, "a relative path"),
                ("repository: project", "repository: other", 17, "issues.repository: `other` "
                 "isn't allowed. It takes `project` or `own`"),
                ("ignored-by: gitignore", "ignored-by: .gitignore", 19,
                 "`gitignore` or `exclude`"),
                # The issues' remote is `origin` or none; the code's may have any name.
                ("remote: origin\n  ignored-by", "remote: upstream\n  ignored-by", 18,
                 "issues.remote: `upstream` isn't allowed. It takes `origin` or `none`"),
                ("branch: dev", "branch: the dev", 22, "a branch's name"),
                ("branch: main", "branch: the main", 26, "a branch's name"),
                ("branch: dev\n  remote: origin", "branch: dev\n  remote: not origin", 23,
                 "a remote's name, such as `origin`, or `none`"),
                ("checkout: skills/darais", "checkout: /skills/darais", 30, "a relative path"),
                ("url: git@example.com:d/skill.git", 'url: " "', 31, "some text"),
                ("update: on-request", "update: daily", 32, "skill.update: `daily` isn't "
                 "allowed. It takes `every-round-auto`, `every-round-confirm`, `on-request` or "
                 "`manual`"),
                ("worktrees: temporary", "worktrees: per issue", 34,
                 "`temporary` or `per-issue`"),
                ("name: tests", "name: the tests", 37, "a name of letters, digits"),
                ("name: tests", "name: a/b", 37, "a name of letters, digits"),
                ("directory: .", "directory: /tmp", 38, "a relative path"),
                ("directory: .", "directory: a/../b", 38, "a relative path"),
                ("run: python3 test_issues.py", 'run: " "', 39, "a command line")]:
            self.config((old, new))
            self.refused(line, saying)

    def test_every_alternative(self):
        for old, new in [
                ("ignored-by: gitignore", "ignored-by: exclude"),
                ("branch: dev\n  remote: origin", "branch: dev\n  remote: none"),
                ("branch: dev\n  remote: origin", "branch: dev\n  remote: upstream"),
                ("branch: main\n  remote: origin", "branch: dev\n  remote: upstream"),
                ("branch: main\n  remote: origin", "branch: main\n  remote: none"),
                ("update: on-request", "update: every-round-auto"),
                ("update: on-request", "update: every-round-confirm"),
                ("update: on-request", "update: manual"),
                ("url: git@example.com:d/skill.git", "url: ../skill"),
                ("worktrees: temporary", "worktrees: per-issue"),
                ("name: tests", "name: the-tests_1.2"), ("directory: .", "directory: a..b/c")]:
            self.config((old, new))
            self.ok("config")

    def test_the_url_of_the_issues(self):
        project = "  repository: project      # project | own\n  remote: origin\n"
        url = "  url: git@example.com:x/y.git\n"
        self.config((project, "  repository: own\n  remote: origin\n" + url))
        self.assertEqual(self.ok("config", "issues.url").stdout, "git@example.com:x/y.git\n")
        self.config((project, "  repository: own\n  remote: none\n"))
        self.ok("config")
        self.config((project, "  repository: own\n  remote: origin\n"))
        self.refused(15, "issues.url: missing")
        for others in ("  repository: own\n  remote: none\n",
                       "  repository: project\n  remote: origin\n"):
            self.config((project, others + url))
            self.refused(19, "issues.url: not allowed here")

    def test_the_remote_of_the_issues(self):
        project = "  repository: project      # project | own\n  remote: origin\n"
        url = "  url: git@example.com:x/y.git\n"
        for accepted in (project, "  repository: own\n  remote: none\n",
                         "  repository: own\n  remote: origin\n" + url):
            self.config((project, accepted))
            self.ok("config")
        # None of the workflow's kinds, with a URL or without.
        for more in ("", url):
            self.config((project, "  repository: project\n  remote: none\n" + more))
            message = self.refused(18, "issues.remote: `none` isn't allowed with "
                                       "`repository: project`")
            self.assertIn("Issues with no remote are `repository: own`", message)

    def test_placeholders(self):
        for old, new, line, key in [
                ("branch: dev", "branch: <main | dev>", 22, "development.branch"),
                ("url: git@example.com:d/skill.git", "url: <the URL>", 31, "skill.url"),
                ("update: on-request", "update: <on-request | manual>", 32, "skill.update"),
                ("folder: will", 'folder: "<folder>"', 9, "people.2.folder"),
                ("name: tests", "name: a-<name>", 37, "checks.1.name"),
                ("directory: .", "directory: <folder>", 38, "checks.1.directory")]:
            self.config((old, new))
            self.refused(line, f"{key}: not filled in: ")
        # One of the two characters alone is no placeholder's.
        self.config(("name: Will", "name: Will > Bill"))
        self.ok("config")

    def test_the_people(self):
        for old, new, line, saying in [
                ("folder: will", "folder: unassigned", 9, "is for the issues that are no one's"),
                ("folder: ann", "folder: david", 12, "people.3.folder: `david` is there twice"),
                ("name: Ann", "name: DAVID", 11, "people.3.name: `DAVID` is there twice")]:
            self.config((old, new))
            self.refused(line, saying)

    def test_two_steps_of_one_name(self):
        self.write("config.yaml", CONFIG + CONFIG[CONFIG.index("  - name: tests"):])
        self.refused(40, "checks.2.name: `tests` is there twice: line 37 has it too")

    # The template.

    def test_the_template_is_refused_until_it_is_filled_in(self):
        with open(TEMPLATE) as f:
            template = f.read()
        self.write("config.yaml", template)
        self.fails("config", saying="people.1.name: not filled in: `<Name>`")
        # Each of its placeholders is one of a value that is refused.
        lines, whole = template.split("\n"), filled(template).split("\n")
        places = [i for i, line in enumerate(lines) if line != whole[i]]
        self.assertEqual(len(places), 12)
        for i in places:
            self.write("config.yaml", "\n".join(whole[:i] + [lines[i]] + whole[i + 1:]))
            self.refused(i + 1, "not filled in")

    def test_the_template_filled_in(self):
        with open(TEMPLATE) as f:
            template = f.read()
        self.write("config.yaml", filled(template))
        # But for the version, which a release sets.
        self.assertEqual(self.ok("config").stdout.partition("\n")[2], """\
people.1.name: Name
people.1.folder: folder
people.1.agent: Claude
issues.directory: issues
issues.repository: project
issues.remote: origin
issues.ignored-by: gitignore
development.branch: main
development.remote: origin
release.branch: main
release.remote: origin
skill.checkout: skills/darais-issues-workflow-project
skill.url: the URL of the skill's repository
skill.update: every-round-auto
worktrees: temporary
""")
        for choice in (1, 2, 3):
            self.write("config.yaml", filled(template, choice))
            self.ok("config")
        # Its example step, and its line for the URL, are comments that become settings.
        step = re.search(r"(?m)^# checks:\n(# .*\n)+", template).group()
        text = template.replace(step, re.sub("(?m)^# ", "", step))
        self.write("config.yaml", filled(text.replace("  # url: <url>", "  url: <url>"))
                   .replace("repository: project", "repository: own"))
        self.assertEqual(self.ok("config", "checks").stdout, "tests\t.\tcargo test --workspace\n")
        self.assertEqual(self.ok("config", "issues.url").stdout, "url\n")

    def test_the_template_has_the_version_of_skill_md(self):
        with open(os.path.join(os.path.dirname(SCRIPT), "SKILL.md")) as f:
            version = re.search(r"(?m)^Version ([0-9.]+)\. ", f.read()).group(1)
        with open(TEMPLATE) as f:
            self.assertIn(f"\nworkflow-version: {version}\n", f.read())


def cells(line):
    return re.split(r"\s{2,}", line)


class List(Case):
    def sections(self, *args, **options):
        """The list's sections, in order: each its header, then the names of
        its lines, in order."""
        result = self.ok("list", *args, **options)
        found = []
        for line in result.stdout.splitlines():
            header = re.fullmatch("== (.*) ==", line)
            if header:
                found.append([header[1]])
            else:
                found[-1].append(cells(line)[0])
        return found, result

    def lines(self, *args):
        """The list's lines by name, without the headers: the cells after the
        name."""
        result = self.ok("list", *args)
        return {cells(line)[0]: cells(line)[1:] for line in result.stdout.splitlines()
                if not line.startswith("== ")}

    def several(self):
        self.issue("free", "unassigned", status="Ready for Owner")
        self.issue("alpha")
        self.issue("beta", status="Ready for Owner")
        self.issue("review", "will", status="Owner Blocked",
                   header=["Owner Blocked On: review from David"], body=response("DAVID"))
        self.issue("other", "will")
        self.issue("zed", "ann", status="Ready for Owner")

    def test_the_four_sections_in_order(self):
        self.several()
        sections, result = self.sections()
        self.assertEqual(sections, [["Blocked on Me", "review"],
                                    ["My Issues", "TODO", "beta", "alpha"],
                                    ["Unassigned", "free"],
                                    ["Other People's Issues", "zed", "other"]])
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout, "\n".join([
            "== Blocked on Me ==",
            "review  Will   Owner Blocked    Owner Blocked On: review from David  needs you",
            "== My Issues ==",
            "TODO    -      Ready for Owner",
            "beta    David  Ready for Owner",
            "alpha   David  Ready for Agent",
            "== Unassigned ==",
            "free    -      Ready for Owner",
            "== Other People's Issues ==",
            "zed     Ann    Ready for Owner",
            "other   Will   Ready for Agent",
            ""]))

    def test_as_someone_else(self):
        self.several()
        self.i_am("will")
        sections, _ = self.sections()
        self.assertEqual(sections, [["My Issues", "TODO", "other", "review"],
                                    ["Unassigned", "free"],
                                    ["Other People's Issues", "beta", "zed", "alpha"]])
        self.assertEqual(self.lines()["review"][-1], "waiting for David")

    def test_an_empty_section_has_no_header(self):
        self.assertEqual(self.sections()[0], [["My Issues", "TODO"]])
        self.issue("other", "will")
        self.assertEqual(self.sections()[0], [["My Issues", "TODO"],
                                              ["Other People's Issues", "other"]])

    def test_no_blank_lines(self):
        self.several()
        for flags in [(), ("--reverse",), ("--color",), ("--color", "--reverse"), ("--mine",)]:
            for line in self.ok("list", *flags, columns=40).stdout.splitlines():
                self.assertTrue(re.sub(r"\033\[[0-9;]*m", "", line).strip(), flags)

    def test_reverse_keeps_each_header_above_its_lines(self):
        self.several()
        sections, result = self.sections("--reverse")
        self.assertEqual(sections, [["Other People's Issues", "other", "zed"],
                                    ["Unassigned", "free"],
                                    ["My Issues", "alpha", "beta", "TODO"],
                                    ["Blocked on Me", "review"]])
        # The same lines; the last is the first section's first.
        lines = self.ok("list").stdout.splitlines()
        self.assertEqual(sorted(result.stdout.splitlines()), sorted(lines))
        self.assertEqual(result.stdout.splitlines()[-1], lines[1])
        colored = self.ok("list", "--color", "--reverse").stdout.splitlines()
        self.assertEqual(sorted(colored), sorted(self.ok("list", "--color").stdout.splitlines()))
        self.assertEqual([line for line in colored if line.startswith("\033[1;7m")],
                         [f"\033[1;7m {section[0]} \033[0m" for section in sections])
        # --mine has no header to keep: its lines last first.
        self.assertEqual(self.ok("list", "--mine", "--reverse").stdout.splitlines(),
                         self.ok("list", "--mine").stdout.splitlines()[::-1])

    def test_mine_has_no_header(self):
        self.several()
        self.assertEqual(self.ok("list", "--mine").stdout, "\n".join([
            "TODO   -      Ready for Owner",
            "beta   David  Ready for Owner",
            "alpha  David  Ready for Agent",
            ""]))
        self.assertNotIn("\033[1;7m", self.ok("list", "--mine", "--color").stdout)
        os.remove(self.path("ME.md"))
        self.fails("list", "--mine", saying="ME.md is missing")

    def test_without_me(self):
        self.several()
        os.remove(self.path("ME.md"))
        sections, result = self.sections()
        self.assertEqual(sections, [
            ["Unassigned", "free"],
            ["Everyone's Issues", "TODO", "beta", "zed", "alpha", "other", "review"]])
        self.assertIn("ME.md is missing", result.stderr.rstrip("\n").split("\n")[-1])
        self.assertNotIn("needs you", result.stdout)
        self.assertNotIn("waiting for", result.stdout)
        self.i_am("zed")
        sections, result = self.sections()
        self.assertEqual([section[0] for section in sections], ["Unassigned", "Everyone's Issues"])
        self.assertIn("which is no folder of the people in config.yaml", result.stderr)

    def test_within_a_section_by_status_then_name(self):
        for name, status in [("f", "Paused"), ("e", "Agent Blocked"), ("d", "Owner Blocked"),
                             ("c", "Agent Working"), ("b2", "Ready for Agent"),
                             ("b1", "Ready for Agent"), ("a", "Ready for Owner"),
                             ("g", "nothing")]:
            self.issue(name, status=status)
        self.write("open/david/0.md", "# 0: no block\n")
        self.write("TODO.md", block("Paused") + "\n")
        self.assertEqual(self.sections()[0], [
            ["My Issues", "TODO", "a", "b1", "b2", "c", "d", "e", "f", "g", "0"]])
        lines = self.lines()
        self.assertEqual(lines["g"], ["David", "nothing checked"])
        self.assertEqual(lines["0"], ["David", "no status block"])
        self.assertEqual(lines["TODO"], ["-", "Paused"])

    def test_marks(self):
        self.issue("written", body=response("DAVID") + response("DAVID", "yes"))
        self.issue("written-old", status="Ready for Owner", body=response(None, "yes"))
        self.issue("await", body=response("DAVID", "yes") + response("DAVID"))
        self.issue("await-old", body=response(None))
        self.issue("to-me", status="Ready for Owner", body=response("DAVID"))
        self.issue("asked", status="Owner Blocked", header=["Owner Blocked On: review from Will"],
                   body=response("WILL"))
        self.issue("asked-a-stranger", status="Owner Blocked", body=response("ZED"))
        self.issue("blocked", status="Agent Blocked",
                   header=["Agent Blocked On: written, await", "Parent: asked"])
        self.issue("needs", "will", status="Owner Blocked", body=response("DAVID"))
        self.issue("theirs", "will", status="Ready for Owner", body=response(None))
        self.issue("theirs-third", "will", status="Owner Blocked", body=response("ANN"))
        self.issue("free", "unassigned", body=response("DAVID"))
        self.issue("held")
        self.ok("take", "held")
        lines = self.lines()
        self.assertEqual(lines["written"], ["David", "Ready for Agent", "response written"])
        self.assertEqual(lines["written-old"], ["David", "Ready for Owner", "response written"])
        self.assertEqual(lines["await"], ["David", "Ready for Agent", "awaiting response"])
        self.assertEqual(lines["await-old"], ["David", "Ready for Agent", "awaiting response"])
        self.assertEqual(lines["to-me"], ["David", "Ready for Owner"])
        self.assertEqual(lines["asked"], ["David", "Owner Blocked",
                                          "Owner Blocked On: review from Will", "waiting for Will"])
        self.assertEqual(lines["asked-a-stranger"], ["David", "Owner Blocked", "waiting for ZED"])
        self.assertEqual(lines["blocked"], ["David", "Agent Blocked",
                                            "Agent Blocked On: written, await", "Parent: asked"])
        self.assertEqual(lines["needs"], ["Will", "Owner Blocked", "needs you"])
        self.assertEqual(lines["theirs"], ["Will", "Ready for Owner"])
        self.assertEqual(lines["theirs-third"], ["Will", "Owner Blocked"])
        self.assertEqual(lines["free"], ["-", "Ready for Agent", "awaiting response", "needs you"])
        self.assertEqual(lines["held"], ["David", "Agent Working", "locked"])
        sections, _ = self.sections()
        self.assertEqual([sections[0], *sections[2:]],
                         [["Blocked on Me", "needs"], ["Unassigned", "free"],
                          ["Other People's Issues", "theirs", "theirs-third"]])

    def test_header_lines_with_a_value_in_their_order(self):
        self.issue("all", header=["Parent: p", "Owner Blocked On: a name from Will",
                                  "Agent Blocked On: b, c"], body=response("WILL"))
        self.issue("none")
        self.issue("free", "unassigned")
        self.assertIn("\nParent:\nOwner Blocked On:\nAgent Blocked On:\n",
                      self.read("open/david/none.md"))
        lines = self.lines()
        # What blocks it, then its parent, which comes first in the file; then the marks.
        self.assertEqual(lines["all"], [
            "David", "Ready for Agent", "Owner Blocked On: a name from Will",
            "Agent Blocked On: b, c", "Parent: p", "awaiting response", "waiting for Will"])
        self.assertEqual(lines["none"], ["David", "Ready for Agent"])
        self.assertEqual(lines["free"], ["-", "Ready for Agent"])

    def test_problems(self):
        self.issue("wrong", assigned="Will")
        self.issue("held-on", "unassigned", assigned="David")
        self.issue("no-line", "will", assigned=None)
        self.issue("twice")
        self.issue("twice", "will")
        self.issue("closed-too")
        self.write("closed/closed-too.md", "# closed-too: done\n")
        self.write("open/david/broken.md", "# broken: no block\n")
        self.write("open/will/broken.md", "Assigned: Will\n\n# broken: no block either\n")
        self.issue("lost", "bob")
        self.issue("fine")
        result = self.ok("list")
        rows = [cells(line) for line in result.stdout.split("\n") if line]
        self.assertIn(["wrong", "David", "Ready for Agent",
                       "folder david but Assigned: Will"], rows)
        self.assertIn(["held-on", "-", "Ready for Agent",
                       "folder unassigned but Assigned: David"], rows)
        self.assertIn(["no-line", "Will", "Ready for Agent",
                       "folder will but Assigned: (no one)"], rows)
        self.assertIn(["twice", "David", "Ready for Agent", "duplicate name"], rows)
        self.assertIn(["twice", "Will", "Ready for Agent", "duplicate name"], rows)
        self.assertIn(["closed-too", "David", "Ready for Agent", "duplicate name"], rows)
        self.assertIn(["broken", "David", "no status block", "duplicate name"], rows)
        self.assertIn(["broken", "Will", "no status block", "duplicate name"], rows)
        self.assertIn(["lost", "bob", "Ready for Agent", "unknown folder bob"], rows)
        self.assertIn(["fine", "David", "Ready for Agent"], rows)
        self.assertIn(["TODO", "-", "Ready for Owner"], rows)
        header, *mine = self.sections()[0][0]
        self.assertEqual(header, "My Issues")
        self.assertEqual(mine[0], "TODO")
        self.assertEqual(mine[-1], "broken")

    def test_needs_the_people(self):
        self.write("config.yaml", CONFIG.replace("people:", "persons:"))
        self.fails("list", saying="persons: there is no such setting")

    def test_files_that_are_not_issues_are_not_listed(self):
        self.issue("a")
        self.write("open/david/notes.txt", "x\n")
        self.write("open/david/deeper/b.md", issue_text("b"))
        self.assertEqual(sorted(self.lines()), ["TODO", "a"])

    def test_plain_output_has_no_escape_codes_and_color_has(self):
        self.several()
        self.assertNotIn("\033", self.ok("list").stdout)
        self.assertNotIn("\033", self.ok("list", columns=20).stdout)
        colored = self.ok("list", "--color").stdout
        for line in ["free    -      \033[1;32mReady for Owner\033[0m",
                     "alpha   David  \033[1;35mReady for Agent\033[0m",
                     "\033[30;48;5;229mreview  Will   \033[1;31mOwner Blocked  \033[22;30m  Owner "
                     "Blocked On: review from David  needs you\033[0m"]:
            self.assertIn(line + "\n", colored)
        # The same text, but for the headers' form.
        self.assertEqual(re.sub(r"\033\[[0-9;]*m", "", re.sub(
            r"\033\[1;7m (.*) \033\[0m", r"== \1 ==", colored)), self.ok("list").stdout)
        self.assertEqual(self.ok("list", "--mine", "--color").stdout,
                         self.ok("list", "--color", "--mine").stdout)

    def test_each_status_has_its_color(self):
        colors = {"Ready for Owner": "32", "Ready for Agent": "35", "Agent Working": "33",
                  "Owner Blocked": "31", "Agent Blocked": "31", "Paused": "90"}
        for number, status in enumerate(LABELS):
            self.issue(f"i{number}", status=status)
        colored = self.ok("list", "--color").stdout
        for number, status in enumerate(LABELS):
            self.assertIn(f"i{number}    David  \033[1;{colors[status]}m{status}\033[0m\n",
                          colored)

    def test_lines_are_cut_to_the_width(self):
        self.several()
        whole = self.ok("list").stdout.split("\n")
        self.assertEqual(self.ok("list", columns=500).stdout.split("\n"), whole)
        cut = self.ok("list", columns=30).stdout.split("\n")
        self.assertEqual(len(cut), len(whole))
        for short, line in zip(cut, whole):
            self.assertEqual(short, line if len(line) <= 30 else line[:29] + "…")
        self.assertEqual([line[:6] for line in cut if line.endswith("…")], ["review"])
        self.assertIn("free    -      Ready for Owner", cut)
        # With color: the same text (the headers apart), the ellipsis gray, and no escape code
        # cut.
        colored = self.ok("list", "--color", columns=30).stdout.split("\n")
        self.assertEqual([re.sub(r"\033\[[0-9;]*m", "", line) for line in colored
                          if not line.startswith("\033[1;7m")],
                         [line for line in cut if not line.startswith("== ")])
        self.assertIn("\033[30;48;5;229mreview  Will   \033[1;31mOwner Blocked \033[22;30m"
                      "\033[1;90m…\033[0m", colored)
        narrow = self.ok("list", "--color", columns=20).stdout.split("\n")
        self.assertIn("alpha   David  \033[1;35mRead\033[0m\033[1;90m…\033[0m", narrow)

    def test_a_colored_header_is_a_bar_across_the_terminal(self):
        self.several()
        headers = ["Blocked on Me", "My Issues", "Unassigned", "Other People's Issues"]
        for columns in (40, 22):
            colored = self.ok("list", "--color", columns=columns).stdout.splitlines()
            self.assertEqual([line for line in colored if "\033[1;7m" in line],
                             ["\033[1;7m" + f" {header}".ljust(columns) + "\033[0m"
                              for header in headers])
        # With no width known: a space on each side.
        colored = self.ok("list", "--color").stdout.splitlines()
        self.assertEqual([line for line in colored if "\033[1;7m" in line],
                         [f"\033[1;7m {header} \033[0m" for header in headers])

    def test_a_header_is_cut_to_the_width(self):
        self.several()
        self.assertIn("\n== Other People's Is…\n", self.ok("list", columns=21).stdout)
        self.assertIn("\n\033[1;7m Other People's Issu…\033[0m\n",
                      self.ok("list", "--color", columns=21).stdout)

    def test_blocked_on_me_is_on_yellow(self):
        self.several()
        self.issue("unticked", "ann", status="nothing", body=response("DAVID"))
        text = "Owner Blocked On: review from David  needs you"
        # To the terminal's width, and to the line's end when that isn't known. The yellow ends
        # with the line only: no reset before that.
        for columns, width in [(100, 100), (None, 0)]:
            colored = self.ok("list", "--color", columns=columns).stdout.splitlines()
            lines = ["\033[30;48;5;229mreview    Will   \033[1;31mOwner Blocked  \033[22;30m  "
                     + text + " " * (width - len(f"review    Will   Owner Blocked    {text}"))
                     + "\033[0m",
                     "\033[30;48;5;229m"
                     + "unticked  Ann    nothing checked  needs you".ljust(width) + "\033[0m"]
            self.assertEqual([line for line in colored if "48;5;229" in line], lines)
            # The section's lines, and not its header.
            self.assertEqual(colored[1:3], lines)
            self.assertTrue(colored[0].startswith("\033[1;7m Blocked on Me "))
        self.assertNotIn("\033", self.ok("list", columns=100).stdout)
        self.assertNotIn("48;5;229", self.ok("list", "--color", "--mine").stdout)

    def test_a_cut_line_on_yellow(self):
        self.several()
        for columns, line in [
                (40, "review  Will   \033[1;31mOwner Blocked  \033[22;30m  Owner B"),
                (20, "review  Will   \033[1;31mOwne\033[22;30m"),
                (10, "review  W")]:
            colored = self.ok("list", "--color", columns=columns).stdout.splitlines()
            self.assertEqual(colored[1],
                             "\033[30;48;5;229m" + line + "\033[1;90m…\033[0m")
            self.assertEqual(len(re.sub(r"\033\[[0-9;]*m", "", colored[1])), columns)


# A 1.6.0 directory: the old labels, `Priority:` lines, flat open/.
OLD_BODY_A = ("# a: the first\n\nText, with a line that looks like a header:\n\nPriority: High\n"
              + response(None, "go ahead") + "\n## Claude, 2026-11-01 10:00: done\n\n"
              "No newline at the end")
OLD_BODY_B = "# b: the second\n\n    [ ] Ready for Reviewer\n" + response(None)
OLD = {
    "TODO.md": block("Ready for Reviewer", OLD_LABELS) + "\n- a request\n- another\n",
    "open/a.md": (block("Worker Working", OLD_LABELS)
                  + "\nPriority: Medium\nParent: collaboration\n\n" + OLD_BODY_A),
    # From before 1.4.0: no "Paused by Reviewer" line; and its lines out of order.
    "open/b.md": ("[ ] Blocked for Worker\n[ ] Ready for Worker\n[x] Ready for Reviewer\n"
                  "[ ] Worker Working\n[ ] Blocked for Reviewer\n\nPriority: Auto\n\n"
                  + OLD_BODY_B),
    "open/c.md": (block("Blocked for Worker", OLD_LABELS) + "\nPriority: Low\n"
                  "Worker Blocked On: a, b\nParent: a\n\n# c: the third\n"),
    "open/d.md": (block("Blocked for Reviewer", OLD_LABELS) + "\nPriority: High\n"
                  "Reviewer Blocked On: feedback from a colleague\n\n# d: the fourth\n"),
    "open/e.md": block("Paused by Reviewer", OLD_LABELS) + "\nPriority: Low\n\n# e: the fifth\n",
    "open/f.md": block("Ready for Worker", OLD_LABELS) + "\nPriority: High\n\n# f: the sixth\n",
    "closed/z.md": "Parent: a\n\n# z: closed\n",
    "README.md": "# Issues\n",
}
MIGRATED = {
    "TODO.md": block("Ready for Owner") + "\n- a request\n- another\n",
    "open/david/a.md": (block("Agent Working") + "\n"
                        + header_text("David", parent="collaboration") + "\n" + OLD_BODY_A),
    "open/will/b.md": block("Ready for Owner") + "\n" + header_text("Will") + "\n" + OLD_BODY_B,
    "open/david/c.md": (block("Agent Blocked") + "\nAssigned: David\nParent: a\n"
                        "Owner Blocked On:\nAgent Blocked On: a, b\n\n# c: the third\n"),
    "open/will/d.md": (block("Owner Blocked") + "\n"
                       + header_text("Will", owner="feedback from a colleague")
                       + "\n# d: the fourth\n"),
    "open/unassigned/e.md": block("Paused") + "\n" + header_text() + "\n# e: the fifth\n",
    "open/david/f.md": (block("Ready for Agent") + "\n" + header_text("David")
                        + "\n# f: the sixth\n"),
    "closed/z.md": OLD["closed/z.md"],
    "README.md": OLD["README.md"],
}
ASSIGNS = ["--assign", "david", "--assign", "Will=b,d", "--assign", "unassigned=e"]
PLAN = """\
TODO.md: "Ready for Reviewer" becomes "Ready for Owner"
open/a.md: moves to open/david/a.md; Assigned: David; "Worker Working" becomes "Agent Working"; \
Priority: Medium dropped
open/b.md: moves to open/will/b.md; Assigned: Will; "Ready for Reviewer" becomes \
"Ready for Owner"; Priority: Auto dropped
open/c.md: moves to open/david/c.md; Assigned: David; "Blocked for Worker" becomes \
"Agent Blocked"; Priority: Low dropped; Worker Blocked On becomes Agent Blocked On
open/d.md: moves to open/will/d.md; Assigned: Will; "Blocked for Reviewer" becomes \
"Owner Blocked"; Priority: High dropped; Reviewer Blocked On becomes Owner Blocked On
open/e.md: moves to open/unassigned/e.md; unassigned; "Paused by Reviewer" becomes "Paused"; \
Priority: Low dropped
open/f.md: moves to open/david/f.md; Assigned: David; "Ready for Worker" becomes \
"Ready for Agent"; Priority: High dropped
"""


class Migrate(Case):
    def setUp(self):
        super().setUp()
        for relative, text in OLD.items():
            self.write(relative, text)

    def texts(self):
        return {relative: found[0].decode() for relative, found in self.tree().items()
                if relative not in ("config.yaml", "ME.md")}

    def test_other_commands_refuse_a_1x_directory(self):
        before = self.tree()
        for args in [("list",), ("list", "--mine"), ("take", "a"), ("take", "TODO"), ("who",),
                     ("status",), ("new", "g"), ("assign", "a"), ("release", "a", "owner"),
                     ("open", "a"), ("drop", "a"), ("unblock", "c"), ("answer", "a"),
                     ("ask", "a", "will", "review")]:
            result = self.fails(*args, saying="run `issues.py migrate`")
            self.assertIn("CHANGELOG.md, 2.0.0", result.stderr)
        self.assertEqual(self.tree(), before)

    def test_either_sign_makes_a_1x_directory(self):
        shutil.rmtree(self.path("open"))
        self.fails("list", saying="run `issues.py migrate`")
        self.write("TODO.md", block("Ready for Owner") + "\n")
        self.ok("list")
        self.write("open/a.md", issue_text("a"))
        self.fails("list", saying="run `issues.py migrate`")
        os.remove(self.path("TODO.md"))
        self.fails("list", saying="run `issues.py migrate`")
        self.assertFalse(self.exists("TODO.md"))

    def test_dry_run_changes_nothing(self):
        os.chmod(self.path("open/a.md"), 0o444)
        self.write("locks/a.lock", "pid 1 2026-12-01T10:00:00\n")
        before = self.tree()
        result = self.ok("migrate", "--dry-run", *ASSIGNS)
        self.assertEqual(result.stdout, PLAN)
        self.assertIn("nothing was changed", result.stderr)
        self.assertEqual(self.tree(), before)
        self.assertEqual(self.ok("migrate", *ASSIGNS, "--dry-run").stdout, PLAN)
        self.assertEqual(self.tree(), before)

    def test_migrate(self):
        result = self.ok("migrate", *ASSIGNS)
        self.assertEqual(result.stdout, PLAN)
        self.assertIn("nothing was committed", result.stderr)
        self.assertEqual(self.texts(), MIGRATED)

    def test_bodies_are_unchanged(self):
        self.ok("migrate", *ASSIGNS)
        for old, new in [("open/a.md", "open/david/a.md"), ("open/b.md", "open/will/b.md")]:
            title = OLD[old].index("\n# ") + 1
            self.assertEqual(self.read(new)[self.read(new).index("\n# ") + 1:], OLD[old][title:])
        self.assertEqual(self.read("TODO.md")[len(block("x")):],
                         OLD["TODO.md"][len(block("x", OLD_LABELS)):])

    def test_line_ends_and_bytes_are_kept(self):
        body = b"# g: bytes\r\n\r\nCaf\xe9, na\xc3\xafve, and a tab\t\r\n"
        with open(self.path("open/g.md"), "wb") as f:
            f.write((block("Ready for Worker", OLD_LABELS) + "\nPriority: Low\n\n").encode() + body)
        self.ok("migrate", "--assign", "ann")
        with open(self.path("open/ann/g.md"), "rb") as f:
            self.assertEqual(f.read(), (block("Ready for Agent") + "\n" + header_text("Ann")
                                        + "\n").encode() + body)

    def test_a_held_issue_stays_held(self):
        os.chmod(self.path("open/a.md"), 0o444)
        self.write("locks/a.lock", "pid 1 2026-12-01T10:00:00\n")
        self.ok("migrate", *ASSIGNS)
        self.assertEqual(self.read("open/david/a.md"), MIGRATED["open/david/a.md"])
        self.assertFalse(os.stat(self.path("open/david/a.md")).st_mode & stat.S_IWUSR)
        self.assertIn("locked", self.ok("list").stdout)
        self.ok("open", "a")
        self.ok("release", "a", "owner")
        self.assertEqual(self.status("open/david/a.md"), "Ready for Owner")

    def test_the_commands_work_after_it(self):
        self.ok("migrate", *ASSIGNS)
        result = self.ok("list")
        self.assertEqual(result.stdout, "\n".join([
            "== My Issues ==",
            "TODO  -      Ready for Owner",
            "f     David  Ready for Agent",
            "a     David  Agent Working    Parent: collaboration  response written",
            "c     David  Agent Blocked    Agent Blocked On: a, b  Parent: a",
            "== Unassigned ==",
            "e     -      Paused",
            "== Other People's Issues ==",
            "b     Will   Ready for Owner",
            "d     Will   Owner Blocked    Owner Blocked On: feedback from a colleague",
            ""]))
        self.ok("take", "f")
        self.fails("take", "b", saying="assigned to Will")

    def test_migrating_again_does_nothing(self):
        self.ok("migrate", *ASSIGNS)
        before = self.tree()
        result = self.ok("migrate", *ASSIGNS)
        self.assertIn("already in the 2.0.0 layout", result.stdout)
        self.assertEqual(self.tree(), before)
        self.assertIn("already", self.ok("migrate", "--assign", "david", "--dry-run").stdout)

    def test_todo_alone(self):
        shutil.rmtree(self.path("open"))
        result = self.ok("migrate", "--assign", "david")
        self.assertEqual(result.stdout, PLAN.split("\n")[0] + "\n")
        self.assertEqual(self.read("TODO.md"), MIGRATED["TODO.md"])

    def test_todo_is_not_made(self):
        os.remove(self.path("TODO.md"))
        self.ok("migrate", *ASSIGNS)
        self.assertFalse(self.exists("TODO.md"))
        self.assertEqual(self.read("open/david/a.md"), MIGRATED["open/david/a.md"])

    def test_a_migration_that_stopped_half_way_is_finished(self):
        self.write("TODO.md", MIGRATED["TODO.md"])
        os.remove(self.path("open/a.md"))
        self.write("open/david/a.md", MIGRATED["open/david/a.md"])
        self.write("open/f.md", MIGRATED["open/david/f.md"])
        result = self.ok("migrate", *ASSIGNS)
        self.assertIn("open/f.md: moves to open/david/f.md; Assigned: David (as its own line "
                      "says)\n", result.stdout)
        self.assertEqual(self.texts(), MIGRATED)

    def test_refusals_change_nothing(self):
        before = self.tree()
        self.fails("migrate", saying="needs one `--assign <person>`")
        self.fails("migrate", "--dry-run", "--assign", "will=a", saying="needs one `--assign")
        self.fails("migrate", "--assign", "david", "--assign", "will",
                   saying="needs one `--assign")
        self.fails("migrate", "--assign", "zed", saying="no person zed")
        self.fails("migrate", "--assign", "david", "--assign", "zed=a", saying="no person zed")
        self.fails("migrate", "--assign", "david", "--assign", "will=a,nope",
                   saying="no issue nope")
        self.fails("migrate", "--assign", "david", "--assign", "will=a", "--assign", "ann=a",
                   saying="a is assigned twice")
        self.write("open/will/b.md", "taken\n")
        self.fails("migrate", *ASSIGNS, saying="which exists")
        os.remove(self.path("open/will/b.md"))
        os.rmdir(self.path("open/will"))
        self.assertEqual(self.tree(), before)
        self.write("open/zz.md", "# zz: no block\n")
        before = self.tree()
        self.fails("migrate", *ASSIGNS, saying="no status block at the top")
        self.assertEqual(self.tree(), before)

    def test_a_file_that_says_whose_it_is_goes_to_them(self):
        # Its own line wins over the plain --assign, by name or by folder.
        self.write("open/h.md", block("Ready for Reviewer", OLD_LABELS)
                   + "\nAssigned: Will\nPriority: Auto\n\nNo title, and text at once.\n")
        self.write("open/i.md", block("Ready for Worker", OLD_LABELS) + "\nAssigned: ann\n\n# i\n")
        for dry in [["--dry-run"], []]:
            result = self.ok("migrate", "--assign", "david", *dry)
            self.assertIn("open/h.md: moves to open/will/h.md; Assigned: Will (as its own line "
                          "says); ", result.stdout)
            self.assertIn("open/i.md: moves to open/ann/i.md; Assigned: Ann (as its own line "
                          "says); ", result.stdout)
        self.assertEqual(self.read("open/will/h.md"), block("Ready for Owner")
                         + "\n" + header_text("Will") + "\nNo title, and text at once.\n")
        self.assertEqual(self.read("open/ann/i.md"), block("Ready for Agent")
                         + "\n" + header_text("Ann") + "\n# i\n")
        self.assertEqual(self.ok("list").stderr, "")

    def test_a_line_gives_way_to_the_command_line_and_the_plan_says_so(self):
        # Named on the command line; no name; a name that is nobody's.
        self.write("open/h.md", block("Ready for Reviewer", OLD_LABELS)
                   + "\nAssigned: Will\nPriority: Auto\n\nNo title, and text at once.\n")
        self.write("open/i.md", block("Ready for Worker", OLD_LABELS) + "\nAssigned:\n\n# i: x\n")
        self.write("open/j.md", block("Ready for Worker", OLD_LABELS) + "\nAssigned: Zed\n\n# j\n")
        self.write("open/k.md", block("Ready for Worker", OLD_LABELS) + "\nAssigned: Will\n\n# k\n")
        result = self.ok("migrate", "--assign", "david", "--assign", "david=h", "--assign",
                         "will=i", "--assign", "unassigned=k")
        self.assertIn("open/h.md: moves to open/david/h.md; Assigned: David (was Will); ",
                      result.stdout)
        self.assertIn("open/i.md: moves to open/will/i.md; Assigned: Will (was no one); ",
                      result.stdout)
        self.assertIn("open/j.md: moves to open/david/j.md; Assigned: David (was Zed); ",
                      result.stdout)
        self.assertIn("open/k.md: moves to open/unassigned/k.md; unassigned (was Will); ",
                      result.stdout)
        self.assertEqual(self.read("open/david/h.md"), block("Ready for Owner")
                         + "\n" + header_text("David") + "\nNo title, and text at once.\n")

    def test_needs_the_settings(self):
        self.write("config.yaml", CONFIG.replace("people:", "persons:"))
        before = self.tree()
        self.fails("migrate", "--assign", "david", saying="persons: there is no such setting")
        self.assertEqual(self.tree(), before)
        os.remove(self.path("config.yaml"))
        self.write("PROJECT.md", "- **The Reviewer's name:** David\n")
        before = self.tree()
        self.fails("migrate", "--assign", "david", saying="CHANGELOG.md, 3.0.0")
        self.assertEqual(self.tree(), before)


class GitCase(Case):
    """A bare "remote", and two clones of it, `a` (David's, the one the
    helpers work in) and `b` (Will's), each with the issues directory in
    issues/, on the branch main. The remote starts with the files of START."""

    START = {
        "issues/config.yaml": CONFIG,
        "issues/.gitignore": "ME.md\nTODO.md\nlocks/\nmocks/\n",
        "issues/open/unassigned/x.md": issue_text("x", assigned="", status="Ready for Owner"),
        "issues/open/david/y.md": issue_text("y"),
    }

    def git(self, repository, *args):
        result = subprocess.run(["git", "-C", repository, *args], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, f"git {' '.join(args)}:\n{result.stderr}")
        return result.stdout

    def clone(self, name, me):
        repository = os.path.join(self.root, name)
        self.git(self.root, "clone", "-q", self.remote, repository)
        self.settings(repository)
        self.write("issues/ME.md", me + "\n", directory=repository)
        return repository

    def settings(self, repository):
        # The repository's own, so that commits work whatever the user's are.
        hooks = os.path.join(repository, ".git", "hooks")
        for key, value in [("user.name", "A Test"), ("user.email", "test@example.com"),
                           ("commit.gpgsign", "false"), ("core.hooksPath", hooks)]:
            self.git(repository, "config", key, value)

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.remote = os.path.join(self.root, "remote.git")
        seed = os.path.join(self.root, "seed")
        self.git(self.root, "init", "-q", "--bare", self.remote)
        self.git(self.root, "init", "-q", seed)
        self.settings(seed)
        for relative, text in self.START.items():
            self.write(relative, text, directory=seed)
        self.git(seed, "add", "-A")
        self.git(seed, "commit", "-q", "-m", "start")
        self.git(seed, "branch", "-M", "main")
        self.git(seed, "push", "-q", self.remote, "main")
        self.git(self.remote, "symbolic-ref", "HEAD", "refs/heads/main")
        self.a = self.clone("a", "david")
        self.b = self.clone("b", "will")
        self.dir = os.path.join(self.a, "issues")
        self.b_dir = os.path.join(self.b, "issues")

    def head(self, repository):
        return self.git(repository, "rev-parse", "HEAD").strip()

    def subject(self, repository):
        return self.git(repository, "log", "-1", "--format=%s").strip()

    def changed(self, repository):
        """The files the last commit touched."""
        return sorted(self.git(repository, "show", "--format=", "--name-only", "--no-renames",
                               "HEAD").split())

    def dirty(self, repository):
        return self.git(repository, "status", "--porcelain")

    def racing(self, repository, other):
        """Make `repository`'s next push lose a race: a pre-push hook that,
        the first time it runs, pushes `other`'s commits, between this push's
        look at the remote and its own update of it."""
        hooks = os.path.join(repository, ".git", "hooks")
        os.makedirs(hooks, exist_ok=True)
        marker = os.path.join(self.root, "raced")
        with open(os.path.join(hooks, "pre-push"), "w") as f:
            f.write("#!/bin/sh\ncat > /dev/null\n"
                    f"if [ ! -e '{marker}' ]; then\n"
                    f"  : > '{marker}'\n"
                    "  unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_PREFIX\n"
                    f"  git -C '{other}' push -q origin main || exit 1\n"
                    "fi\nexit 0\n")
        os.chmod(os.path.join(hooks, "pre-push"), 0o755)
        return marker


@needs_git
class AssignTracked(GitCase):
    def test_the_move_is_committed_alone(self):
        self.write("open/david/y.md", issue_text("y") + "More.\n")
        self.git(self.a, "add", "issues/open/david/y.md")
        start = self.head(self.a)
        result = self.ok("assign", "x")
        self.assertNotIn("nothing was committed", result.stderr)
        self.assertEqual(self.read("open/david/x.md"), issue_text("x", status="Ready for Owner"))
        self.assertFalse(self.exists("open/unassigned/x.md"))
        self.assertEqual(self.subject(self.a), "x: assigned to David")
        self.assertEqual(self.git(self.a, "rev-parse", "HEAD~1").strip(), start)
        self.assertEqual(self.changed(self.a),
                         ["issues/open/david/x.md", "issues/open/unassigned/x.md"])
        # What was staged before is still staged, and not committed.
        self.assertEqual(self.dirty(self.a), "M  issues/open/david/y.md\n")
        # Neither pulled nor pushed.
        self.assertEqual(self.head(self.remote), start)

    def test_giving_it_up(self):
        self.ok("assign", "y", "unassigned")
        self.assertEqual(self.subject(self.a), "y: unassigned")
        self.assertEqual(self.changed(self.a),
                         ["issues/open/david/y.md", "issues/open/unassigned/y.md"])
        self.assertEqual(self.dirty(self.a), "")

    def test_a_line_that_disagrees_is_committed_too(self):
        self.write("open/david/y.md", issue_text("y", assigned="Will"))
        self.git(self.a, "commit", "-q", "-m", "wrong", "issues/open/david/y.md")
        self.ok("assign", "y")
        self.assertEqual(self.subject(self.a), "y: assigned to David")
        self.assertEqual(self.changed(self.a), ["issues/open/david/y.md"])
        self.assertEqual(self.dirty(self.a), "")

    def test_refuses_uncommitted_changes(self):
        start = self.head(self.a)
        for stage in [False, True]:
            self.write("open/unassigned/x.md", self.START["issues/open/unassigned/x.md"] + "Half\n")
            if stage:
                self.git(self.a, "add", "issues/open/unassigned/x.md")
            self.fails("assign", "x", saying="has uncommitted changes")
            self.assertTrue(self.exists("open/unassigned/x.md"))
            self.assertFalse(self.exists("open/david/x.md"))
            self.assertEqual(self.head(self.a), start)

    def test_refuses_an_issue_never_committed(self):
        # Staged by hand (`new` leaves it untracked), and then changed too: its whole text is
        # uncommitted, and isn't committed under the move's name.
        start = self.head(self.a)
        for change in [False, True]:
            self.issue("new", "unassigned")
            self.git(self.a, "add", "issues/open/unassigned/new.md")
            if change:
                self.write("open/unassigned/new.md", issue_text("new", assigned="") + "Half\n")
            text, status = self.read("open/unassigned/new.md"), self.dirty(self.a)
            result = self.fails("assign", "new", saying=f"{self.path('open/unassigned/new.md')} "
                                "has never been committed: commit it first")
            self.assertNotIn("uncommitted changes", result.stderr)
            self.assertEqual(status, ("AM" if change else "A ")
                             + " issues/open/unassigned/new.md\n")
            self.assertEqual(self.dirty(self.a), status)
            self.assertEqual(self.read("open/unassigned/new.md"), text)
            self.assertFalse(self.exists("open/david/new.md"))
            self.assertEqual(self.head(self.a), start)

    def test_an_issue_never_committed_is_assigned_once_it_is(self):
        self.issue("new", "unassigned")
        self.git(self.a, "add", "issues/open/unassigned/new.md")
        self.fails("assign", "new", saying="has never been committed")
        self.ok("commit")
        self.ok("assign", "new")
        self.assertEqual(self.read("open/david/new.md"), issue_text("new"))
        self.assertEqual(self.subject(self.a), "new: assigned to David")
        self.assertEqual(self.changed(self.a),
                         ["issues/open/david/new.md", "issues/open/unassigned/new.md"])
        self.assertEqual(self.dirty(self.a), "")

    def test_already_there_commits_nothing(self):
        start = self.head(self.a)
        self.assertIn("already assigned to David", self.ok("assign", "y").stdout)
        self.assertEqual(self.head(self.a), start)

    def test_an_untracked_file_in_a_repository_is_only_moved(self):
        start = self.head(self.a)
        self.issue("new", "unassigned")
        result = self.ok("assign", "new")
        self.assertIn("nothing was committed", result.stderr)
        self.assertEqual(self.read("open/david/new.md"), issue_text("new"))
        self.assertEqual(self.head(self.a), start)
        self.assertEqual(self.dirty(self.a), "?? issues/open/david/new.md\n")


@needs_git
class AssignSync(GitCase):
    def test_pulls_first_and_pushes_after(self):
        self.ok("assign", "y", "will", directory=self.b_dir)
        self.git(self.b, "push", "-q", "origin", "main")
        result = self.ok("assign", "x", "--sync")
        self.assertIn("x is assigned to David", result.stdout)
        # Will's commit came with the pull, and David's went with the push.
        self.assertTrue(self.exists("open/will/y.md"))
        self.assertEqual(self.subject(self.a), "x: assigned to David")
        self.assertEqual(self.git(self.a, "rev-parse", "HEAD~1").strip(), self.head(self.b))
        self.assertEqual(self.head(self.remote), self.head(self.a))
        self.assertEqual(self.dirty(self.a), "")

    def test_an_issue_someone_took_before_the_pull_is_taken_from_them(self):
        self.ok("assign", "x", directory=self.b_dir)
        self.git(self.b, "push", "-q", "origin", "main")
        self.ok("assign", "x", "--sync")
        self.assertEqual(self.read("open/david/x.md"), issue_text("x", status="Ready for Owner"))
        self.assertFalse(self.exists("open/will/x.md"))
        self.assertEqual(self.head(self.remote), self.head(self.a))

    def test_uncommitted_changes_elsewhere_stay_uncommitted(self):
        self.write("open/david/y.md", issue_text("y") + "Half written.\n")
        self.git(self.b, "commit", "-q", "--allow-empty", "-m", "something else")
        self.git(self.b, "push", "-q", "origin", "main")
        self.ok("assign", "x", "--sync")
        self.assertEqual(self.changed(self.a),
                         ["issues/open/david/x.md", "issues/open/unassigned/x.md"])
        self.assertEqual(self.head(self.remote), self.head(self.a))
        self.assertEqual(self.read("open/david/y.md"), issue_text("y") + "Half written.\n")
        self.assertEqual(self.dirty(self.a), " M issues/open/david/y.md\n")

    def test_an_issue_never_committed_is_refused_after_the_pull(self):
        self.git(self.b, "commit", "-q", "--allow-empty", "-m", "something else")
        self.git(self.b, "push", "-q", "origin", "main")
        self.issue("new", "unassigned")
        self.git(self.a, "add", "issues/open/unassigned/new.md")
        self.fails("assign", "new", "--sync", saying="has never been committed")
        # Pulled, and the file is as it was, still staged: nothing committed, nothing pushed.
        self.assertEqual(self.head(self.a), self.head(self.b))
        self.assertEqual(self.head(self.remote), self.head(self.b))
        self.assertEqual(self.read("open/unassigned/new.md"), issue_text("new", assigned=""))
        self.assertEqual(self.dirty(self.a), "A  issues/open/unassigned/new.md\n")

    def test_an_untracked_issue_is_only_moved(self):
        start = self.head(self.a)
        self.issue("new", "unassigned")
        result = self.ok("assign", "new", "--sync")
        self.assertIn("nothing was committed", result.stderr)
        self.assertEqual(self.read("open/david/new.md"), issue_text("new"))
        self.assertEqual(self.head(self.a), start)
        self.assertEqual(self.head(self.remote), start)
        self.assertEqual(self.dirty(self.a), "?? issues/open/david/new.md\n")

    def test_a_push_that_loses_to_an_unrelated_commit_is_done_again(self):
        self.write("open/david/y.md", issue_text("y") + "More.\n", directory=self.b_dir)
        self.git(self.b, "commit", "-q", "-m", "y: more", "issues/open/david/y.md")
        marker = self.racing(self.a, self.b)
        self.ok("assign", "x", "--sync")
        self.assertTrue(os.path.exists(marker))
        self.assertEqual(self.subject(self.a), "x: assigned to David")
        self.assertEqual(self.git(self.a, "rev-parse", "HEAD~1").strip(), self.head(self.b))
        self.assertEqual(self.head(self.remote), self.head(self.a))
        self.assertEqual(self.read("open/david/y.md"), issue_text("y") + "More.\n")
        self.assertEqual(self.dirty(self.a), "")

    def test_with_no_origin_it_only_assigns(self):
        # The one copy of the issues: another remote, if it has one, is no origin.
        start = self.head(self.remote)
        self.git(self.a, "remote", "rename", "origin", "backup")
        result = self.ok("assign", "x", "--sync")
        self.assertEqual(result.stdout, f"{self.dir} has no `origin`: nothing to pull or push\n"
                                        f"x is assigned to David: {self.path('open/david/x.md')}\n")
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.read("open/david/x.md"), issue_text("x", status="Ready for Owner"))
        self.assertEqual(self.subject(self.a), "x: assigned to David")
        self.assertEqual(self.git(self.a, "rev-parse", "HEAD~1").strip(), start)
        self.assertEqual(self.head(self.remote), start)
        self.assertEqual(self.dirty(self.a), "")
        self.git(self.a, "remote", "remove", "backup")
        self.assertIn("nothing to pull or push",
                      self.ok("assign", "x", "unassigned", "--sync").stdout)
        self.assertEqual(self.subject(self.a), "x: unassigned")

    def test_two_people_racing_for_one_issue(self):
        self.race()

    def test_racing_when_git_takes_the_two_moves_for_different_files(self):
        # Then David's rebase has no conflict, and would leave x in two folders.
        self.git(self.a, "config", "merge.renames", "false")
        self.race()

    def race(self):
        # Will takes x, and his push lands between David's pull and David's push.
        self.ok("assign", "x", directory=self.b_dir)
        marker = self.racing(self.a, self.b)
        result = self.fails("assign", "x", "--sync", saying="moved by someone else first")
        self.assertTrue(os.path.exists(marker))
        self.assertIn("x is assigned to Will", result.stderr)
        self.assertIn(self.path("open/will/x.md"), result.stderr)
        # David's commit is undone, and his clone is where the remote is: Will's.
        self.assertEqual(self.head(self.a), self.head(self.b))
        self.assertEqual(self.head(self.remote), self.head(self.b))
        self.assertEqual(self.read("open/will/x.md"),
                         issue_text("x", assigned="Will", status="Ready for Owner"))
        self.assertFalse(self.exists("open/david/x.md"))
        self.assertFalse(self.exists("open/unassigned/x.md"))
        self.assertEqual(self.dirty(self.a), "")
        self.assertRegex(self.ok("list").stdout, r"x +Will +Ready for Owner\n")


@needs_git
class MigrateTracked(GitCase):
    START = dict({"issues/" + relative: text for relative, text in OLD.items()},
                 **{"issues/config.yaml": CONFIG, "issues/.gitignore": "ME.md\nlocks/\n"})

    def test_tracked_files_are_moved_with_git_and_nothing_is_committed(self):
        start = self.head(self.a)
        self.write("open/g.md", block("Ready for Worker", OLD_LABELS) + "\n# g: untracked\n")
        result = self.ok("migrate", *ASSIGNS)
        self.assertIn("nothing was committed", result.stderr)
        self.assertEqual(self.head(self.a), start)
        for relative, text in MIGRATED.items():
            self.assertEqual(self.read(relative), text)
        tracked = self.git(self.a, "ls-files").split()
        for relative in MIGRATED:
            self.assertIn("issues/" + relative, tracked)
        for relative in OLD:
            if relative.startswith("open/"):
                self.assertNotIn("issues/" + relative, tracked)
        # The moves are staged as renames, with the files' new form; the
        # untracked issue is only moved.
        status = self.dirty(self.a).split("\n")
        self.assertIn("R  issues/open/a.md -> issues/open/david/a.md", status)
        self.assertIn("M  issues/TODO.md", status)
        self.assertIn("?? issues/open/david/g.md", status)
        self.assertEqual(self.read("open/david/g.md"),
                         block("Ready for Agent") + "\n" + header_text("David")
                         + "\n# g: untracked\n")
        # So a plain commit takes all of it, and leaves the untracked one.
        self.git(self.a, "commit", "-q", "-m", "migrated")
        for relative, text in MIGRATED.items():
            self.assertEqual(self.git(self.a, "show", "HEAD:issues/" + relative), text)
        self.assertEqual(self.dirty(self.a), "?? issues/open/david/g.md\n")


@needs_git
class Commit(GitCase):
    """`commit`: everything its person changed, in one commit, but a locked
    issue's file. The issues directory here is below the repository's root;
    `test_at_the_root` has it as the root, as in a project."""

    def set_status(self, relative, status, more=""):
        text = self.read(relative)
        lines = text.split("\n")
        self.write(relative, block(status) + "\n".join(lines[len(LABELS):]) + more)

    def committed(self, *args, **options):
        """Run commit; check that it made one commit, on the last, and
        neither pulled nor pushed. Its output's lines."""
        start = self.head(self.a)
        remote = self.head(self.remote)
        result = self.ok("commit", *args, **options)
        self.assertEqual(self.git(self.a, "rev-parse", "HEAD~1").strip(), start)
        self.assertEqual(self.head(self.remote), remote)
        return result.stdout.splitlines()

    def test_a_changed_status_alone(self):
        self.set_status("open/david/y.md", "Paused")
        self.assertEqual(self.committed(), ["y: Ready for Agent → Paused",
                                            "committed: David's changes: y"])
        self.assertEqual(self.subject(self.a), "David's changes: y")
        self.assertEqual(self.changed(self.a), ["issues/open/david/y.md"])
        self.assertEqual(self.dirty(self.a), "")

    def test_a_half_written_answer_in_a_paused_issue_is_committed_whole(self):
        self.set_status("open/unassigned/x.md", "Paused", response("DAVID", "Half of an"))
        text = self.read("open/unassigned/x.md")
        self.assertEqual(self.committed()[0], "x: Ready for Owner → Paused")
        self.assertEqual(self.git(self.a, "show", "HEAD:issues/open/unassigned/x.md"), text)
        # More of it, the status unchanged: just changed.
        self.write("open/unassigned/x.md", text + "answer.\n")
        self.assertEqual(self.committed()[0], "x: changed")
        self.assertEqual(self.dirty(self.a), "")

    def test_a_new_file_and_a_deleted_file(self):
        # In a folder that didn't exist: the file, not its folder.
        self.issue("z", "will", status="Ready for Owner")
        os.remove(self.path("open/unassigned/x.md"))
        self.assertEqual(self.committed(), ["x: deleted", "z: new",
                                            "committed: David's changes: x, z"])
        self.assertEqual(self.changed(self.a),
                         ["issues/open/unassigned/x.md", "issues/open/will/z.md"])
        self.assertEqual(self.dirty(self.a), "")

    def test_a_staged_move(self):
        os.makedirs(self.path("closed"))
        self.git(self.a, "mv", "issues/open/unassigned/x.md", "issues/closed/x.md")
        self.assertEqual(self.committed(), ["x: moved from open/unassigned/x.md",
                                            "committed: David's changes: x"])
        self.assertEqual(self.changed(self.a),
                         ["issues/closed/x.md", "issues/open/unassigned/x.md"])
        self.assertEqual(self.dirty(self.a), "")

    def test_a_locked_issue_is_left_out(self):
        self.ok("take", "y")
        self.set_status("open/unassigned/x.md", "Paused")
        self.assertEqual(self.committed(), ["x: Ready for Owner → Paused",
                                            "y: locked, not committed",
                                            "committed: David's changes: x"])
        self.assertEqual(self.changed(self.a), ["issues/open/unassigned/x.md"])
        self.assertEqual(self.dirty(self.a), " M issues/open/david/y.md\n")
        self.assertEqual(self.status("open/david/y.md"), "Agent Working")

    def test_a_new_issue_an_agent_is_writing_is_left_out(self):
        self.ok("new", "z", "--status", "working")
        self.assertEqual(self.ok("commit").stdout, "z: locked, not committed\nnothing to commit\n")
        self.assertEqual(self.dirty(self.a), "?? issues/open/david/z.md\n")

    def test_a_locked_issue_already_staged_is_not_committed(self):
        self.write("open/david/y.md", issue_text("y") + "Staged.\n")
        self.git(self.a, "add", "issues/open/david/y.md")
        self.write("locks/y.lock", "pid 1 2026-12-17T10:00:00\n")
        os.remove(self.path("open/unassigned/x.md"))
        self.assertEqual(self.committed()[:2], ["x: deleted", "y: locked, not committed"])
        self.assertEqual(self.changed(self.a), ["issues/open/unassigned/x.md"])
        # Still staged, as it was.
        self.assertEqual(self.dirty(self.a), "M  issues/open/david/y.md\n")

    def test_nothing_to_commit(self):
        start = self.head(self.a)
        self.assertEqual(self.ok("commit").stdout, "nothing to commit\n")
        # Nor when the only change is a locked issue's.
        self.ok("take", "y")
        self.assertEqual(self.ok("commit").stdout, "y: locked, not committed\nnothing to commit\n")
        self.assertEqual(self.head(self.a), start)

    def test_the_message_with_several_and_with_more_than_six(self):
        for name in ["b", "c"]:
            self.issue(name, status="Ready for Owner")
        self.committed()
        self.assertEqual(self.subject(self.a), "David's changes: b, c")
        for name in ["d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8"]:
            self.issue(name, status="Ready for Owner")
        self.assertEqual(len(self.committed()), 9)
        self.assertEqual(self.subject(self.a),
                         "David's changes: d1, d2, d3, d4, d5, d6 and 2 more")

    def test_an_issue_in_two_places_is_named_once(self):
        os.remove(self.path("open/david/y.md"))
        self.issue("y", "will", status="Ready for Owner")
        self.assertEqual(self.committed()[:2], ["y: deleted", "y: new"])
        self.assertEqual(self.subject(self.a), "David's changes: y")

    def test_without_me(self):
        os.remove(self.path("ME.md"))
        self.set_status("open/david/y.md", "Paused")
        self.committed()
        self.assertEqual(self.subject(self.a), "Changes: y")
        self.i_am("nobody")
        self.set_status("open/david/y.md", "Ready for Owner")
        self.committed()
        self.assertEqual(self.subject(self.a), "Changes: y")

    def test_someone_else_commits_under_their_name(self):
        self.ok("assign", "x", "will")
        # Will's checkout, as `a` stands in for it.
        self.i_am("will")
        self.write("open/will/x.md", self.read("open/will/x.md") + "Another.\n")
        self.committed()
        self.assertEqual(self.subject(self.a), "Will's changes: x")

    def test_todo_me_locks_and_mocks_are_never_committed(self):
        self.write("TODO.md", block("Ready for Agent") + "\n- a request\n")
        self.write("ME.md", "david\n\n")
        self.write("locks/gone.lock", "pid 1\n")
        os.makedirs(self.path("mocks/x"))
        self.write("mocks/x/page.html", "<p>a copy for review</p>\n")
        self.assertEqual(self.ok("commit").stdout, "nothing to commit\n")
        self.set_status("open/david/y.md", "Paused")
        self.committed()
        self.assertEqual(self.changed(self.a), ["issues/open/david/y.md"])
        self.assertEqual(self.dirty(self.a), "")
        self.assertTrue(self.exists("TODO.md"))

    def test_finders_files_are_never_committed(self):
        # By the line in .gitignore, as `issues-setup.sh --new` writes it.
        self.write(".gitignore", self.read(".gitignore") + ".DS_Store\n")
        self.assertEqual(self.committed()[0], ".gitignore: changed")
        self.write("open/david/.DS_Store", "Finder's\n")
        self.write(".DS_Store", "Finder's\n")
        self.assertEqual(self.ok("commit").stdout, "nothing to commit\n")
        self.set_status("open/david/y.md", "Paused")
        self.committed()
        self.assertEqual(self.changed(self.a), ["issues/open/david/y.md"])
        self.assertEqual(self.dirty(self.a), "")

    def test_files_outside_open(self):
        self.write("config.yaml", CONFIG + "# More.\n")
        os.makedirs(self.path("notes/x"))
        with open(self.path("notes/x/y.png"), "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n\xff\x00")
        self.assertEqual(self.committed(), ["config.yaml: changed", "notes/x/y.png: new",
                                            "committed: David's changes: config.yaml, "
                                            "notes/x/y.png"])
        self.assertEqual(self.changed(self.a), ["issues/config.yaml", "issues/notes/x/y.png"])

    def test_nothing_outside_the_issues_directory(self):
        self.write("README.md", "the project\n", directory=self.a)
        self.assertEqual(self.ok("commit").stdout, "nothing to commit\n")
        self.assertEqual(self.dirty(self.a), "?? README.md\n")

    def test_a_failure_of_git_leaves_everything_as_it_was(self):
        hook = os.path.join(self.a, ".git", "hooks", "pre-commit")
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        with open(hook, "w") as f:
            f.write("#!/bin/sh\necho 'the hook says no' >&2\nexit 1\n")
        os.chmod(hook, 0o755)
        self.issue("z", status="Ready for Owner")
        self.set_status("open/david/y.md", "Paused")
        self.git(self.a, "add", "issues/open/david/y.md")
        start, before = self.head(self.a), self.dirty(self.a)
        result = self.fails("commit", saying="the hook says no")
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.head(self.a), start)
        self.assertEqual(self.dirty(self.a), before)
        self.assertEqual(before, "M  issues/open/david/y.md\n?? issues/open/david/z.md\n")

    def test_refuses_an_unmerged_file(self):
        self.set_status("open/david/y.md", "Paused")
        self.git(self.a, "commit", "-q", "-am", "mine")
        self.write("open/david/y.md", issue_text("y", status="Agent Blocked"),
                   directory=self.b_dir)
        self.git(self.b, "commit", "-q", "-am", "theirs")
        self.git(self.b, "push", "-q", "origin", "main")
        result = subprocess.run(["git", "-C", self.a, "pull", "-q", "--rebase", "origin", "main"],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        start = self.head(self.a)
        self.fails("commit", saying="rebase --abort")
        self.assertEqual(self.head(self.a), start)

    def test_needs_a_repository(self):
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, True)
        self.write("config.yaml", CONFIG, directory=directory)
        self.fails("commit", saying="nothing is committed", directory=directory)

    def test_at_the_root(self):
        # As in a project: the issues directory is a clone of its own.
        issues = os.path.join(self.root, "issues")
        self.git(self.root, "init", "-q", "-b", "issues", issues)
        self.settings(issues)
        self.write(".gitignore", "/ME.md\n/TODO.md\n/locks/\n/mocks/\n", directory=issues)
        self.write("config.yaml", CONFIG, directory=issues)
        self.write("open/david/y.md", issue_text("y"), directory=issues)
        self.git(issues, "add", "-A")
        self.git(issues, "commit", "-q", "-m", "start")
        self.write("ME.md", "david\n", directory=issues)
        self.write("open/david/y.md", issue_text("y", status="Paused"), directory=issues)
        self.write("open/will/z.md", issue_text("z", assigned="Will"), directory=issues)
        result = self.ok("commit", directory=issues)
        self.assertEqual(result.stdout.splitlines(),
                         ["y: Ready for Agent → Paused", "z: new",
                          "committed: David's changes: y, z"])
        self.assertEqual(self.git(issues, "status", "--porcelain"), "")


def load_issues():
    """issues.py as a module, for what is tested by calling it: what `log` shows its lines in."""
    spec = importlib.util.spec_from_file_location("issues_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@needs_git
class Log(GitCase):
    """`log`, from the history of an issues directory below the repository's root, in a time
    zone of the test's own, so that the times don't depend on the machine's."""

    START = {"issues/config.yaml": CONFIG,
             "issues/.gitignore": "ME.md\nTODO.md\nlocks/\nmocks/\n"}

    def commit_at(self, moment, committed=None):
        """Commit everything in the issues directory, at that time (ISO 8601, UTC) as its
        author's, and at `committed` as its committer's, or the same."""
        env = dict(os.environ, GIT_AUTHOR_DATE=moment + "+0000",
                   GIT_COMMITTER_DATE=(committed or moment) + "+0000")
        for args in (["add", "-A", "issues"], ["commit", "-q", "-m", "at " + moment]):
            result = subprocess.run(["git", "-C", self.a, *args], capture_output=True, text=True,
                                    env=env)
            self.assertEqual(result.returncode, 0, result.stderr)

    def move(self, old, new):
        os.makedirs(os.path.dirname(self.path(new)), exist_ok=True)
        self.git(self.a, "mv", "issues/" + old, "issues/" + new)

    def log(self, *args, zone="UTC", **options):
        return self.ok("log", *args, environment={"TZ": zone}, **options).stdout.splitlines()

    def test_opened_and_closed_newest_first(self):
        self.issue("a")
        self.commit_at("2026-12-18T09:57:00")
        self.issue("bravo", "will", status="Ready for Owner")
        self.commit_at("2026-12-18T12:00:00")
        self.move("open/david/a.md", "closed/a.md")
        self.commit_at("2026-12-18T22:41:00")
        self.assertEqual(self.log(), [
            "2026-12-18 10:41pm  closed  a      a title",
            "2026-12-18 12:00pm  opened  bravo  a title",
            "2026-12-18  9:57am  opened  a      a title"])

    def test_the_twelve_hour_clock_in_the_local_time_zone(self):
        # The commits are at 05:05, 14:57, 17:00 and 03:41 the next day, in UTC; five hours
        # west, they are at 00:05, 09:57, 12:00 and 22:41.
        for name, moment in [("a", "2026-12-18T05:05:00"), ("b", "2026-12-18T14:57:00"),
                             ("c", "2026-12-18T17:00:00"), ("d", "2026-12-19T03:41:00")]:
            self.issue(name)
            self.commit_at(moment)
        self.assertEqual([line[:18] for line in self.log(zone="EST5")],
                         ["2026-12-18 10:41pm", "2026-12-18 12:00pm", "2026-12-18  9:57am",
                          "2026-12-18 12:05am"])
        self.assertEqual(self.log()[0][:18], "2026-12-19  3:41am")

    def test_the_time_is_the_authors(self):
        self.issue("a")
        self.commit_at("2026-12-18T09:57:00", committed="2026-12-18T23:00:00")
        self.assertEqual(self.log(), ["2026-12-18  9:57am  opened  a  a title"])

    def test_a_move_between_folders_is_no_event(self):
        self.issue("a", "unassigned", assigned="")
        self.commit_at("2026-12-18T09:00:00")
        self.move("open/unassigned/a.md", "open/david/a.md")
        self.commit_at("2026-12-18T10:00:00")
        self.move("open/david/a.md", "open/will/a.md")
        self.commit_at("2026-12-18T11:00:00")
        self.assertEqual(self.log(), ["2026-12-18  9:00am  opened  a  a title"])

    def test_an_issue_closed_and_opened_again(self):
        self.issue("a")
        self.commit_at("2026-12-18T09:00:00")
        self.move("open/david/a.md", "closed/a.md")
        self.commit_at("2026-12-18T10:00:00")
        self.move("closed/a.md", "open/will/a.md")
        self.commit_at("2026-12-18T11:00:00")
        self.assertEqual([line[20:26] for line in self.log()], ["opened", "closed", "opened"])

    def test_an_issue_of_the_1x_layout_moved_to_a_folder(self):
        self.write("open/a.md", issue_text("a"))
        self.commit_at("2026-12-18T09:00:00")
        self.move("open/a.md", "open/david/a.md")
        self.commit_at("2026-12-18T10:00:00")
        self.assertEqual(self.log(), ["2026-12-18  9:00am  opened  a  a title"])

    def test_other_files_are_no_events(self):
        for relative in ["closed/.gitkeep", "open/unassigned/.gitkeep", "open/david/notes.txt",
                         "open/david/deeper/b.md", "closed/deeper/c.md", "README.md",
                         "checks.sh", "open/david/not a name.md"]:
            self.write(relative, "text\n")
        self.commit_at("2026-12-18T09:00:00")
        self.assertEqual(self.log(), [])

    def test_the_title_from_where_the_file_is_now_or_none(self):
        for name in ["kept", "gone", "bare", "plain", "untitled", "moved"]:
            self.issue(name)
        self.write("open/david/bare.md", issue_text("bare").replace("# bare: a title", "# bare"))
        self.write("open/david/plain.md",
                   issue_text("plain").replace("# plain: a title", "# Another heading"))
        self.write("open/david/untitled.md", block("Ready for Owner") + "\nAssigned: David\n")
        self.commit_at("2026-12-18T09:00:00")
        self.git(self.a, "rm", "-q", "issues/open/david/gone.md")
        self.write("open/david/moved.md", issue_text("moved").replace("a title", "renamed"))
        self.move("open/david/moved.md", "closed/moved.md")
        self.commit_at("2026-12-18T10:00:00")
        # After the time, which is 20 columns: the event, the name, the title.
        lines = {cells(line[20:])[1]: cells(line[20:])[2:] for line in self.log()}
        self.assertEqual(lines, {"kept": ["a title"], "gone": [], "bare": [],
                                 "plain": ["Another heading"], "untitled": [],
                                 "moved": ["renamed"]})
        self.assertIn("2026-12-18  9:00am  opened  gone", self.log())

    def test_uncommitted_issues_are_left_out(self):
        self.issue("a")
        self.commit_at("2026-12-18T09:00:00")
        self.issue("b")
        os.makedirs(self.path("closed"))
        os.rename(self.path("open/david/a.md"), self.path("closed/a.md"))
        self.assertEqual(self.log(), ["2026-12-18  9:00am  opened  a  a title"])

    def test_color(self):
        self.issue("a")
        self.commit_at("2026-12-18T09:00:00")
        self.move("open/david/a.md", "closed/a.md")
        self.commit_at("2026-12-18T10:00:00")
        colored = self.log("--color")
        self.assertEqual(colored, [
            "2026-12-18 10:00am  \033[1;36mclosed\033[0m  a  a title",
            "2026-12-18  9:00am  \033[1;32mopened\033[0m  a  a title"])
        self.assertEqual([re.sub(r"\033\[[0-9;]*m", "", line) for line in colored], self.log())

    def test_lines_are_whole_when_not_to_a_terminal(self):
        self.write("open/david/a.md", issue_text("a").replace("a title", "t" * 120))
        self.commit_at("2026-12-18T09:00:00")
        whole = self.log()
        self.assertEqual(whole, ["2026-12-18  9:00am  opened  a  " + "t" * 120])
        self.assertEqual(self.log(columns=30), whole)
        self.assertEqual(self.ok("log", environment={"TZ": "UTC", "PAGER": "false"}).stdout,
                         whole[0] + "\n")

    def test_to_a_terminal_cut_to_its_width_and_paged(self):
        try:
            import pty
            master, terminal = pty.openpty()
        except (ImportError, OSError) as error:
            self.skipTest(f"no terminal can be made here: {error}")
        os.close(master)
        os.close(terminal)
        self.issue("a")
        self.write("open/david/a.md", issue_text("a").replace("a title", "t" * 120))
        self.commit_at("2026-12-18T09:00:00")
        # cat as the pager; and one that can't be started, so the lines are printed.
        for pager in ["cat", os.path.join(self.root, "no-such-pager")]:
            self.assertEqual(self.on_a_terminal(pager), "2026-12-18  9:00am  opened  a  tttt…\n")

    def on_a_terminal(self, pager):
        """What `log` writes to a terminal 36 columns wide, with $PAGER set so."""
        import pty
        import select
        master, terminal = pty.openpty()
        env = {k: v for k, v in os.environ.items() if k not in ("COLUMNS", "ISSUES_DIR")}
        env.update(TZ="UTC", PAGER=pager, COLUMNS="36")
        process = subprocess.Popen([sys.executable, SCRIPT, "--dir", self.dir, "log"],
                                   stdout=terminal, stderr=subprocess.PIPE, env=env)
        os.close(terminal)
        out = b""
        try:
            while True:
                ready, _, _ = select.select([master], [], [], 20)
                if not ready:
                    break
                try:
                    data = os.read(master, 4096)
                except OSError:
                    break
                if not data:
                    break
                out += data
        finally:
            os.close(master)
            process.wait(timeout=20)
        self.assertEqual(process.returncode, 0, process.stderr.read())
        process.stderr.close()
        # A terminal ends a line with a carriage return too.
        return out.decode().replace("\r\n", "\n")

    def test_where_to_show_it(self):
        pager = load_issues().pager
        self.assertIsNone(pager(False, {}))
        self.assertIsNone(pager(False, {"PAGER": "most"}))
        self.assertEqual(pager(True, {}), ["less", "-R"])
        self.assertEqual(pager(True, {"PAGER": ""}), ["less", "-R"])
        self.assertEqual(pager(True, {"PAGER": "most -s"}), ["most", "-s"])
        self.assertEqual(pager(True, {"PAGER": "'my pager' -x"}), ["my pager", "-x"])

    def test_the_pager_is_given_the_lines(self):
        issues = load_issues()
        copy = os.path.join(self.root, "paged")
        lines = ["first", "second …"]
        self.assertTrue(issues.page(lines, [sys.executable, "-c", "import sys; open(sys.argv[1], "
                                            "'w', encoding='utf-8').write(sys.stdin.read())",
                                            copy]))
        with open(copy, encoding="utf-8") as f:
            self.assertEqual(f.read(), "first\nsecond …\n")
        # One that quits before reading it all, as `q` in less.
        self.assertTrue(issues.page(["x" * 100] * 10000, [sys.executable, "-c", "pass"]))
        self.assertFalse(issues.page(lines, [os.path.join(self.root, "no-such-pager")]))

    def test_cut_to_a_width(self):
        self.write("open/david/a.md", issue_text("a").replace("a title", "t" * 120))
        self.commit_at("2026-12-18T09:00:00")
        issues = load_issues()
        issues.ISSUES = self.dir
        (line,) = issues.log_lines(issues.history(), False, 36)
        self.assertEqual(len(line), 36)
        self.assertTrue(line.endswith("  opened  a  tttt…"), line)
        (line,) = issues.log_lines(issues.history(), True, 36)
        self.assertTrue(line.endswith("tttt\033[1;90m…\033[0m"), line)

    def test_no_history(self):
        issues = os.path.join(self.root, "issues")
        self.git(self.root, "init", "-q", issues)
        self.write("config.yaml", CONFIG, directory=issues)
        self.write("open/david/a.md", issue_text("a"), directory=issues)
        self.assertEqual(self.ok("log", directory=issues).stdout, "")
        self.assertEqual(self.log(), [])

    def test_not_in_a_repository(self):
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, True)
        self.write("config.yaml", CONFIG, directory=directory)
        self.fails("log", directory=directory, saying="isn't in a git repository")


@needs_git
class Close(GitCase):
    """`close`, in an issues directory below the repository's root."""

    def closed(self, issue, **options):
        """Run close; check that it made one commit, on the last, named for the issue, and
        neither pulled nor pushed. Its output's lines."""
        start, remote = self.head(self.a), self.head(self.remote)
        result = self.ok("close", issue, **options)
        self.assertEqual(self.git(self.a, "rev-parse", "HEAD~1").strip(), start)
        self.assertEqual(self.subject(self.a), f"{issue}: closed")
        self.assertEqual(self.head(self.remote), remote)
        self.assertEqual(result.stderr, "")
        return result.stdout.splitlines()

    def test_the_file_after_it(self):
        self.write("open/david/y.md", issue_text(
            "y", status="Agent Blocked", header=["Owner Blocked On: review from Will",
                                                 "Agent Blocked On: b", "Parent: p"],
            body="Agent Blocked On: this line is text\n"))
        self.git(self.a, "commit", "-q", "-am", "y blocked")
        # The closing notes, not committed.
        with open(self.path("open/david/y.md"), "a") as f:
            f.write("\n## Claude, 2026-12-18 22:41: closed\n\nDone.\n")
        lines = self.closed("y")
        self.assertEqual(lines[0], f"y is closed: {self.path('closed/y.md')}, committed as "
                                   f"\"y: closed\"")
        text = ("Assigned: David\nParent: p\n\n# y: a title\n\nSome text.\n"
                "Agent Blocked On: this line is text\n\n## Claude, 2026-12-18 22:41: closed\n\n"
                "Done.\n")
        self.assertEqual(self.read("closed/y.md"), text)
        self.assertEqual(self.git(self.a, "show", "HEAD:issues/closed/y.md"), text)
        self.assertFalse(self.exists("open/david/y.md"))
        self.assertEqual(self.changed(self.a), ["issues/closed/y.md", "issues/open/david/y.md"])
        self.assertEqual(self.dirty(self.a), "")

    def test_an_unassigned_issue_keeps_its_empty_line(self):
        # And no other.
        self.assertIn("\nAssigned:\nParent:\nOwner Blocked On:\nAgent Blocked On:\n",
                      self.read("open/unassigned/x.md"))
        self.closed("x")
        self.assertEqual(self.read("closed/x.md"), "Assigned:\n\n# x: a title\n\nSome text.\n")

    def test_an_issue_with_other_header_lines(self):
        # Those of before: some missing, or in the order they had.
        for name, lines, kept in [
                ("o1", ["Assigned: David"], "Assigned: David\n"),
                ("o2", ["Assigned: David", "Owner Blocked On: a", "Agent Blocked On: b",
                        "Parent: p"], "Assigned: David\nParent: p\n"),
                ("o3", ["Assigned: David", "Agent Blocked On:", "Parent:"], "Assigned: David\n")]:
            self.write(f"open/david/{name}.md", old_text(name, lines, body="Parent:\n"))
            self.closed(name)
            self.assertEqual(self.read(f"closed/{name}.md"),
                             kept + f"\n# {name}: a title\n\nSome text.\nParent:\n")

    def test_only_that_file_is_committed(self):
        self.write("open/unassigned/x.md", self.read("open/unassigned/x.md") + "Staged.\n")
        self.git(self.a, "add", "issues/open/unassigned/x.md")
        self.write("config.yaml", CONFIG + "# More.\n")
        self.issue("z", status="Ready for Owner")
        self.closed("y")
        self.assertEqual(self.changed(self.a), ["issues/closed/y.md", "issues/open/david/y.md"])
        self.assertEqual(self.dirty(self.a), " M issues/config.yaml\n"
                                             "M  issues/open/unassigned/x.md\n"
                                             "?? issues/open/david/\n")

    def test_an_issue_never_committed(self):
        self.issue("z", status="Ready for Owner")
        lines = self.closed("z")
        self.assertTrue(lines[0].endswith("committed as \"z: closed\" (its first commit)"))
        self.assertEqual(self.changed(self.a), ["issues/closed/z.md"])
        self.assertEqual(self.read("closed/z.md"),
                         "Assigned: David\n\n# z: a title\n\nSome text.\n")
        self.assertEqual(self.dirty(self.a), "")

    def test_an_issue_staged_but_never_committed(self):
        self.issue("z", status="Ready for Owner")
        self.git(self.a, "add", "issues/open/david/z.md")
        lines = self.closed("z")
        self.assertTrue(lines[0].endswith("(its first commit)"))
        self.assertEqual(self.changed(self.a), ["issues/closed/z.md"])
        self.assertEqual(self.dirty(self.a), "")

    def test_its_lock_and_its_copies_for_review_are_removed(self):
        self.ok("take", "y")
        self.write("mocks/y/page.html", "<p>a copy</p>\n")
        self.write("mocks/y/deeper/more.txt", "more\n")
        self.write("mocks/x/page.html", "<p>another</p>\n")
        lines = self.closed("y")
        self.assertIn("y: its lock is removed", lines)
        self.assertIn(f"y: {self.path('mocks/y')} is removed", lines)
        self.assertFalse(self.exists("locks/y.lock"))
        self.assertFalse(self.exists("mocks/y"))
        self.assertTrue(self.exists("mocks/x/page.html"))
        self.assertTrue(os.stat(self.path("closed/y.md")).st_mode & stat.S_IWUSR)
        self.assertEqual(self.ok("status").stdout, "")

    def left_to_do(self, *remotes):
        """Close y, whose branch is to be deleted on these remotes, and no other."""
        self.assertEqual(self.closed("y")[1:], [
            "Left to do, from the project's root, for what exists of it:",
            "    git branch -d issue/y",
            *(f"    git push {remote} --delete issue/y" for remote in remotes),
            "    rm -rf .worktrees/y-checks",
            "    rm -rf .worktrees/y-checks.index",
            "    rm -rf .worktrees/y-checks.logs"])

    def other_remote(self):
        """A second remote of the project's, `other`."""
        other = os.path.join(self.root, "other.git")
        self.git(self.root, "init", "-q", "--bare", other)
        self.git(self.a, "remote", "add", "other", other)

    def push_branch(self, remote, branch="issue/y"):
        self.git(self.a, "push", "-q", remote, f"HEAD:refs/heads/{branch}")

    def test_what_is_left_to_do(self):
        self.push_branch("origin")
        self.left_to_do("origin")

    def test_what_is_left_to_do_in_a_project_with_no_remote(self):
        self.git(self.a, "remote", "remove", "origin")
        self.left_to_do()

    def test_what_is_left_to_do_when_no_remote_has_the_branch(self):
        # Another issue's branch, and one whose name only ends the same, are not it.
        self.other_remote()
        self.push_branch("origin", "issue/yy")
        self.push_branch("other", "old/issue/y")
        self.left_to_do()

    def test_what_is_left_to_do_when_another_remote_has_the_branch(self):
        # An origin that has only the release branch gets no deletion.
        self.other_remote()
        self.push_branch("other")
        self.left_to_do("other")

    def test_what_is_left_to_do_when_two_remotes_have_the_branch(self):
        self.other_remote()
        self.push_branch("origin")
        self.push_branch("other")
        self.left_to_do("origin", "other")

    def test_the_issues_blocked_on_it(self):
        self.write("closed/gone.md", "Assigned: David\n\n# gone: closed\n")
        self.issue("b1", status="Agent Blocked", header=["Agent Blocked On: y, x"])
        self.issue("b2", "will", status="Agent Blocked", header=["Agent Blocked On: y"])
        self.issue("b3", status="Agent Blocked", header=["Agent Blocked On: gone,y"])
        self.issue("b4", status="Agent Blocked", header=["Agent Blocked On: x, yy"],
                   body="Agent Blocked On: y\n")
        # Blocked on nothing: the line empty, and missing.
        self.issue("b5", status="Agent Blocked")
        self.write("open/david/b6.md", old_text("b6", ["Assigned: David"], "Agent Blocked"))
        lines = self.closed("y")
        self.assertEqual(lines[lines.index("Blocked on y:"):], [
            "Blocked on y:",
            "    b1: still blocked on x",
            "    b3: nothing else blocks it: issues.py unblock b3",
            "    b2: nothing else blocks it: issues.py unblock b2"])
        # Named, and left as they were.
        self.assertEqual(self.status("open/david/b1.md"), "Agent Blocked")
        self.assertEqual(self.status("open/will/b2.md"), "Agent Blocked")

    def test_the_log_has_it(self):
        self.closed("y")
        self.assertEqual([cells(line[20:])[:2] for line in self.ok("log").stdout.splitlines()],
                         [["closed", "y"], ["opened", "x"], ["opened", "y"]])

    def test_refusals_change_nothing(self):
        self.ok("take", "y")
        self.write("closed/x.md", "# x: closed already\n")
        self.git(self.a, "add", "issues/closed/x.md")
        start, before, status = self.head(self.a), self.tree(), self.dirty(self.a)
        self.fails("close", "TODO", saying="TODO.md is no one's issue")
        self.fails("close", "missing", saying="no issue missing")
        self.fails("close", "x", saying="closed/x.md exists already")
        self.issue("y", "will")
        self.fails("close", "y", saying="y is in more than one folder")
        os.remove(self.path("open/will/y.md"))
        os.rmdir(self.path("open/will"))
        self.assertEqual(self.head(self.a), start)
        self.assertEqual(self.tree(), before)
        self.assertEqual(self.dirty(self.a), status)

    def test_refused_outside_a_repository(self):
        directory = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, directory, True)
        self.write("config.yaml", CONFIG, directory=directory)
        self.write("ME.md", "david\n", directory=directory)
        self.write("open/david/a.md", issue_text("a"), directory=directory)
        self.write("mocks/a/page.html", "<p>a copy</p>\n", directory=directory)
        self.run_issues("status", directory=directory)
        self.dir = directory
        before = self.tree()
        self.fails("close", "a", saying="isn't in a git repository")
        self.assertEqual(self.tree(), before)


class SetupCase(unittest.TestCase):
    """A bare "remote" of a project whose development branch ignores issues/
    and whose `issues` branch holds the issues directory, and checkouts of
    its development branch, where issues-setup.sh is run."""

    ISSUES = {
        ".gitignore": "/ME.md\n/TODO.md\n/locks/\n/mocks/\n",
        "config.yaml": CONFIG,
        "open/unassigned/x.md": issue_text("x", assigned="", status="Ready for Owner"),
        "open/david/y.md": issue_text("y"),
        "closed/z.md": "# z: closed\n",
    }

    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        # No settings of the user's: no signing, no hooks, a name to commit as.
        empty = os.path.join(self.root, "gitconfig")
        with open(empty, "w") as f:
            f.write("[user]\n\tname = A Test\n\temail = test@example.com\n")
        self.env = dict({k: v for k, v in os.environ.items() if k != "ISSUES_DIR"},
                        GIT_CONFIG_GLOBAL=empty, GIT_CONFIG_NOSYSTEM="1")
        self.remote = os.path.join(self.root, "remote.git")
        self.git(self.root, "init", "-q", "--bare", self.remote)
        self.seed("main", {".gitignore": "/issues/\n", "code.txt": "code\n"})
        self.git(self.remote, "symbolic-ref", "HEAD", "refs/heads/main")

    def git(self, repository, *args):
        result = subprocess.run(["git", "-C", repository, *args], capture_output=True, text=True,
                                env=self.env)
        self.assertEqual(result.returncode, 0, f"git {' '.join(args)}:\n{result.stderr}")
        return result.stdout

    def seed(self, branch, files, remote=None):
        """A branch of the remote (the project's, or another), with these
        files as its one commit."""
        seed = os.path.join(self.root, "seed-" + branch)
        self.git(self.root, "init", "-q", "-b", branch, seed)
        for relative, text in files.items():
            self.put(seed, relative, text)
        self.git(seed, "add", "-A")
        self.git(seed, "commit", "-q", "-m", "start of " + branch)
        self.git(seed, "push", "-q", remote or self.remote, branch)

    def own_repository(self):
        """A bare repository for the issues alone, with nothing in it yet."""
        own = os.path.join(self.root, "own.git")
        self.git(self.root, "init", "-q", "--bare", own)
        return own

    def branches(self, repository):
        return self.git(repository, "branch", "--format=%(refname:short)").split()

    def put(self, directory, relative, text):
        path = os.path.join(directory, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def get(self, directory, relative):
        with open(os.path.join(directory, relative)) as f:
            return f.read()

    def checkout(self, name):
        path = os.path.join(self.root, name)
        self.git(self.root, "clone", "-q", self.remote, path)
        return path

    def setup(self, checkout, *args, fails=False, cwd=None):
        result = subprocess.run(["sh", SETUP, *args], cwd=cwd or checkout, env=self.env,
                                capture_output=True, text=True)
        (self.assertNotEqual if fails else self.assertEqual)(
            result.returncode, 0, result.stdout + result.stderr)
        return result

    def issues_py(self, checkout, *args):
        result = subprocess.run(
            [sys.executable, SCRIPT, "--dir", os.path.join(checkout, "issues"), *args],
            capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result


@needs_git
class Mocks(SetupCase):
    """`mocks`, in the issues directories of two people's checkouts, `a` (David's) and `b`
    (Will's), each a clone of the branch `issues` of a bare remote; the pushes and the fetches
    are plain git's, as SKILL.md has them."""

    def setUp(self):
        super().setUp()
        self.seed("issues", dict(self.ISSUES, **{"open/will/w.md": issue_text("w",
                                                                              assigned="Will")}))
        self.a, self.b = self.person("a", "david"), self.person("b", "will")

    def person(self, name, me):
        checkout = self.checkout(name)
        self.setup(checkout)
        issues = os.path.join(checkout, "issues")
        self.put(issues, "ME.md", me + "\n")
        return issues

    def mocks(self, issues, *args):
        """What `mocks` prints. It never pushes, fetches or commits to the branch, and leaves
        the index and every file outside mocks/ as they were."""
        def around():
            return (self.git(self.remote, "for-each-ref"), self.git(issues, "rev-parse", "HEAD"),
                    self.git(issues, "status", "--porcelain"),
                    self.git(issues, "ls-files", "--stage"),
                    self.git(issues, "for-each-ref", "refs/heads", "refs/remotes",
                             "refs/fetched-mocks"),
                    {path: text for path, text in self.files(issues).items()
                     if not path.startswith("mocks/")})
        # (issues.py makes TODO.md.)
        self.issues_py(os.path.dirname(issues), "list")
        before = around()
        result = self.issues_py(os.path.dirname(issues), "mocks", *args)
        self.assertEqual(around(), before)
        self.assertEqual(result.stderr, "")
        return result.stdout.splitlines()

    def files(self, directory):
        found = {}
        for folder, folders, files in os.walk(directory):
            if ".git" in folders:
                folders.remove(".git")
            for name in files:
                path = os.path.join(folder, name)
                with open(path, "rb") as f:
                    found[os.path.relpath(path, directory)] = f.read()
        return found

    def fetch(self, issues):
        self.git(issues, "fetch", "-q", "--prune", "origin",
                 "+refs/mocks/*:refs/fetched-mocks/*")

    def commit_of(self, repository, issue="y", refs="mocks"):
        """The commit of a mocks ref; None when there is none."""
        return self.git(repository, "for-each-ref", "--format=%(objectname)",
                        f"refs/{refs}/{issue}").strip() or None

    def short(self, repository, commit):
        return self.git(repository, "rev-parse", "--short", commit).strip()

    def left(self, issues, *commands):
        return [f"Left to do, in the issues directory ({issues}):",
                *("    " + command for command in commands)]

    def publish(self, issues, issue="y", files=None):
        """Put files in an issue's folder, in place of what is there, and publish them, by the
        command that `mocks` prints."""
        shutil.rmtree(os.path.join(issues, "mocks", issue), ignore_errors=True)
        for relative, text in (files or {"page.html": "<p>a page</p>\n"}).items():
            self.put(issues, f"mocks/{issue}/{relative}", text)
        push = self.mocks(issues)[-1].strip()
        self.assertEqual(push, f"git push origin refs/mocks/{issue}")
        self.git(issues, *shlex.split(push)[1:], "-q")
        return self.commit_of(issues, issue)

    def close(self, issues, issue="y"):
        """Close an issue as a pull shows it: its file moved, and nothing done to its mocks."""
        os.rename(os.path.join(issues, f"open/david/{issue}.md"),
                  os.path.join(issues, f"closed/{issue}.md"))

    def test_a_folder_is_committed(self):
        self.put(self.a, "mocks/y/page.html", "<p>a page</p>\n")
        self.put(self.a, "mocks/y/deeper/still/more.txt", "more\n")
        # Something staged and something changed, which `mocks` checks are left as they are.
        self.put(self.a, "open/david/new.md", issue_text("new"))
        self.git(self.a, "add", "open/david/new.md")
        self.put(self.a, "config.yaml", CONFIG + "# More.\n")
        lines = self.mocks(self.a)
        first = self.commit_of(self.a)
        self.assertEqual(lines, [f"y: committed as {self.short(self.a, first)}",
                                 *self.left(self.a, "git push origin refs/mocks/y")])
        self.assertEqual(self.git(self.a, "ls-tree", "-r", "--name-only", first).splitlines(),
                         ["deeper/still/more.txt", "page.html"])
        self.assertEqual(self.git(self.a, "show", first + ":deeper/still/more.txt"), "more\n")
        self.assertEqual(self.git(self.a, "log", "--format=%s", first), "y: mocks\n")
        # No change: no commit, and the push is still to do.
        self.assertEqual(self.mocks(self.a), self.left(self.a, "git push origin refs/mocks/y"))
        self.assertEqual(self.commit_of(self.a), first)
        # A change: a commit on top.
        self.put(self.a, "mocks/y/page.html", "<p>another</p>\n")
        self.mocks(self.a)
        second = self.commit_of(self.a)
        self.assertEqual(self.git(self.a, "rev-parse", second + "^").strip(), first)
        # The folder gone: the empty tree, once.
        shutil.rmtree(os.path.join(self.a, "mocks/y"))
        self.mocks(self.a)
        third = self.commit_of(self.a)
        self.assertEqual(self.git(self.a, "rev-parse", third + "^").strip(), second)
        self.assertEqual(self.git(self.a, "ls-tree", third), "")
        self.mocks(self.a)
        self.assertEqual(self.commit_of(self.a), third)

    def test_a_file_that_git_ignores_elsewhere_is_published(self):
        self.put(self.root, "ignored", "*.pdf\n")
        self.git(self.a, "config", "core.excludesFile", os.path.join(self.root, "ignored"))
        self.publish(self.a, files={"paper.pdf": "a paper\n", "built/x.o": "x\n",
                                    ".gitignore": "built/\n"})
        self.fetch(self.b)
        self.mocks(self.b)
        self.assertEqual(self.files(os.path.join(self.b, "mocks/y")),
                         self.files(os.path.join(self.a, "mocks/y")))
        self.assertEqual(len(self.files(os.path.join(self.b, "mocks/y"))), 3)

    def finder(self, issues, *folders):
        """Finder has shown these folders."""
        for folder in folders:
            self.put(issues, f"mocks/{folder}/.DS_Store", "Finder's\n")

    def test_finders_files_are_not_published(self):
        self.put(self.a, "mocks/y/page.html", "<p>a page</p>\n")
        self.put(self.a, "mocks/y/a/b/more.txt", "more\n")
        self.put(self.a, "mocks/y/not.DS_Store", "a file like any other\n")
        self.finder(self.a, "", "y", "y/a", "y/a/b", "y/empty")
        self.mocks(self.a)
        first = self.commit_of(self.a)
        self.assertEqual(self.git(self.a, "ls-tree", "-r", "--name-only", first).splitlines(),
                         ["a/b/more.txt", "not.DS_Store", "page.html"])
        # One that changes, and one more, are no change.
        self.put(self.a, "mocks/y/.DS_Store", "Finder's, again\n")
        self.finder(self.a, "y/another")
        self.assertEqual(self.mocks(self.a), self.left(self.a, "git push origin refs/mocks/y"))
        self.assertEqual(self.commit_of(self.a), first)

    def test_a_folder_with_only_finders_files_is_as_none(self):
        self.finder(self.a, "y", "y/a/b", "w")
        self.assertEqual(self.mocks(self.a), [])
        self.assertIsNone(self.commit_of(self.a))
        # Once the mocks were published, it is a folder that was removed.
        self.publish(self.a)
        os.remove(os.path.join(self.a, "mocks/y/page.html"))
        self.finder(self.a, "y")
        self.mocks(self.a)
        self.assertEqual(self.git(self.a, "ls-tree", self.commit_of(self.a)), "")
        # And for someone else, the published ones are written to it.
        self.finder(self.b, "y")
        self.fetch(self.b)
        self.mocks(self.b)
        self.assertEqual(sorted(self.files(os.path.join(self.b, "mocks/y"))),
                         [".DS_Store", "page.html"])

    def test_finders_files_dont_keep_a_folder_from_being_updated(self):
        self.publish(self.a, files={"page.html": "<p>a page</p>\n", "gone/x": "x\n",
                                    "deeper/more.txt": "more\n"})
        self.fetch(self.b)
        self.mocks(self.b)
        self.finder(self.b, "y", "y/gone", "y/deeper")
        self.assertEqual(self.mocks(self.b), [])
        # They stay where they are, but for the one in a folder that is a file now.
        second = self.publish(self.a, files={"page.html": "<p>newer</p>\n", "deeper": "a file\n"})
        self.fetch(self.b)
        self.assertEqual(self.mocks(self.b), [f"y: updated to {self.short(self.b, second)}"])
        folder = os.path.join(self.b, "mocks/y")
        self.assertEqual(self.files(folder), {
            "page.html": b"<p>newer</p>\n", "deeper": b"a file\n", ".DS_Store": b"Finder's\n",
            "gone/.DS_Store": b"Finder's\n"})
        self.assertEqual(self.mocks(self.b), [])
        # Nothing is left of a folder whose files are all gone.
        shutil.rmtree(os.path.join(self.a, "mocks/y"))
        self.git(self.a, *shlex.split(self.mocks(self.a)[-1])[1:], "-q")
        self.fetch(self.b)
        self.mocks(self.b)
        self.assertFalse(os.path.exists(folder))

    def test_a_closed_issues_folder_goes_with_finders_files(self):
        self.publish(self.a)
        self.finder(self.a, "y", "y/a/b", "z")
        self.close(self.a)
        lines = self.mocks(self.a)
        for issue in ("y", "z"):
            self.assertIn(f"{issue}: closed: {self.a}/mocks/{issue} is removed", lines)
            self.assertFalse(os.path.exists(os.path.join(self.a, "mocks", issue)))

    def test_the_refs_to_push_alone(self):
        self.assertEqual(self.mocks(self.a, "--refs"), [])
        self.put(self.a, "open/david/also.md", issue_text("also"))
        self.put(self.a, "mocks/also/a.txt", "a\n")
        self.put(self.a, "mocks/y/y.txt", "y\n")
        self.put(self.a, "mocks/w/w.txt", "not mine\n")
        self.assertEqual(self.mocks(self.a, "--refs"), ["refs/mocks/also", "refs/mocks/y"])
        # They were committed; and one command pushes both.
        push = "git push origin refs/mocks/also refs/mocks/y"
        self.assertEqual(self.mocks(self.a)[-1], "    " + push)
        self.git(self.a, *shlex.split(push)[1:], "-q")
        self.fetch(self.a)
        self.assertEqual(self.mocks(self.a, "--refs"), [])

    def test_there_and_updated(self):
        files = {"page.html": "<p>a page</p>\n", "deeper/more.txt": "more\n", "gone/x": "x\n"}
        first = self.publish(self.a, files=files)
        # An ordinary fetch, and a new clone, don't have it.
        self.git(self.b, "fetch", "-q")
        self.assertIsNone(self.commit_of(self.b, refs="fetched-mocks"))
        self.assertEqual(self.mocks(self.b), [])
        self.fetch(self.b)
        self.assertEqual(self.mocks(self.b), [f"y: updated to {self.short(self.b, first)}"])
        self.assertEqual(self.files(os.path.join(self.b, "mocks/y")),
                         {path: text.encode() for path, text in files.items()})
        self.assertEqual(self.commit_of(self.b), first)
        self.assertEqual(self.mocks(self.b), [])
        # Changed, removed, added; and a file where there was a folder.
        files = {"page.html": "<p>another</p>\n", "new/n.txt": "new\n", "deeper": "a file\n"}
        second = self.publish(self.a, files=files)
        self.fetch(self.b)
        self.assertEqual(self.mocks(self.b), [f"y: updated to {self.short(self.b, second)}"])
        self.assertEqual(self.files(os.path.join(self.b, "mocks/y")),
                         {path: text.encode() for path, text in files.items()})
        self.assertFalse(os.path.exists(os.path.join(self.b, "mocks/y/gone")))
        # At the side that published, there is nothing left once it has fetched.
        self.fetch(self.a)
        self.assertEqual(self.mocks(self.a), [])
        # A folder that was removed here is written again by the next ones, and nothing is left
        # of one whose files are all gone.
        shutil.rmtree(os.path.join(self.b, "mocks/y"))
        self.publish(self.a, files={"page.html": "<p>a third</p>\n"})
        self.fetch(self.b)
        self.mocks(self.b)
        self.assertEqual(self.files(os.path.join(self.b, "mocks/y")),
                         {"page.html": b"<p>a third</p>\n"})
        shutil.rmtree(os.path.join(self.a, "mocks/y"))
        self.git(self.a, *shlex.split(self.mocks(self.a)[-1])[1:], "-q")
        self.fetch(self.b)
        self.mocks(self.b)
        self.assertFalse(os.path.exists(os.path.join(self.b, "mocks/y")))

    def test_someone_elses_change_is_neither_committed_nor_written_over(self):
        first = self.publish(self.a)
        self.fetch(self.b)
        self.mocks(self.b)
        self.put(self.b, "mocks/y/page.html", "<p>Will's</p>\n")
        folder = os.path.join(self.b, "mocks/y")
        line, = self.mocks(self.b)
        self.assertTrue(line.startswith(f"y: {folder} has local changes that are not published: "
                                        f"only its Owner's side publishes. "), line)
        self.assertEqual(self.commit_of(self.b), first)
        self.assertEqual(self.files(folder), {"page.html": b"<p>Will's</p>\n"})
        # As it says to, to have the published ones again.
        shutil.rmtree(folder)
        command = re.search("`git -C (.*?)`", line).group(1)
        self.git(*shlex.split(command))
        self.assertEqual(self.mocks(self.b), [f"y: updated to {self.short(self.b, first)}"])
        # With newer ones published, they wait too.
        self.put(self.b, "mocks/y/page.html", "<p>Will's</p>\n")
        second = self.publish(self.a, files={"page.html": "<p>newer</p>\n"})
        self.fetch(self.b)
        self.assertEqual(self.mocks(self.b), [
            f"y: {folder} has changes of its own, and newer mocks are published "
            f"({self.short(self.b, second)}): nothing is changed. To get them, remove the folder "
            f"or move it elsewhere, and run this again"])
        self.assertEqual(self.commit_of(self.b), first)
        self.assertEqual(self.files(folder), {"page.html": b"<p>Will's</p>\n"})
        os.rename(folder, os.path.join(self.root, "elsewhere"))
        self.assertEqual(self.mocks(self.b), [f"y: updated to {self.short(self.b, second)}"])
        self.assertEqual(self.files(folder), {"page.html": b"<p>newer</p>\n"})

    def test_my_own_change_with_newer_ones_published_waits(self):
        # David's other checkout has published since.
        self.publish(self.a)
        other = self.person("c", "david")
        self.fetch(other)
        self.mocks(other)
        second = self.publish(other, files={"page.html": "<p>newer</p>\n"})
        self.put(self.a, "mocks/y/page.html", "<p>mine</p>\n")
        first = self.commit_of(self.a)
        self.fetch(self.a)
        line, = self.mocks(self.a)
        self.assertIn("has changes of its own, and newer mocks are published", line)
        self.assertEqual(self.mocks(self.a, "--refs"), [])
        self.assertEqual(self.commit_of(self.a), first)
        self.assertNotEqual(first, second)

    def test_two_checkouts_that_both_published(self):
        self.publish(self.a)
        other = self.person("c", "david")
        self.put(other, "mocks/y/page.html", "<p>the other's</p>\n")
        self.mocks(other)
        ours, theirs = self.commit_of(other), self.commit_of(self.a)
        self.fetch(other)
        folder = os.path.join(other, "mocks/y")
        line, = self.mocks(other)
        self.assertTrue(line.startswith(
            f"y: two checkouts have published its mocks, {self.short(other, ours)} here and "
            f"{self.short(other, theirs)} on the remote: nothing is changed. "), line)
        self.assertEqual(self.mocks(other, "--refs"), [])
        self.assertEqual(self.commit_of(other), ours)
        self.assertEqual(self.files(folder), {"page.html": b"<p>the other's</p>\n"})
        # As it says: the folder goes on top of what the remote has, with nothing forced.
        self.git(*shlex.split(re.search("`git -C (.*?)`", line).group(1)))
        self.assertEqual(self.mocks(other)[-1].strip(), "git push origin refs/mocks/y")
        self.git(other, "push", "-q", "origin", "refs/mocks/y")
        self.assertEqual(self.git(other, "rev-parse", "refs/mocks/y^").strip(), theirs)
        self.fetch(self.a)
        self.mocks(self.a)
        self.assertEqual(self.files(os.path.join(self.a, "mocks/y")),
                         {"page.html": b"<p>the other's</p>\n"})

    def test_only_an_issue_of_mine_is_committed(self):
        self.put(self.a, "mocks/w/w.txt", "Will's\n")
        self.put(self.a, "mocks/x/x.txt", "nobody's\n")
        self.assertEqual(self.mocks(self.a), [
            f"{issue}: {self.a}/mocks/{issue} has local changes that are not published: only its "
            f"Owner's side publishes" for issue in ("w", "x")])
        self.assertEqual(self.git(self.a, "for-each-ref", "refs/mocks"), "")

    def test_a_closed_issue(self):
        self.publish(self.a)
        self.fetch(self.b)
        self.mocks(self.b)
        self.close(self.b)
        folder = os.path.join(self.b, "mocks/y")
        deletion = self.left(self.b, "git push origin --delete refs/mocks/y")
        self.assertEqual(self.mocks(self.b), [f"y: closed: {folder} is removed",
                                              "y: closed: refs/mocks/y is deleted", *deletion])
        self.assertFalse(os.path.exists(folder))
        self.assertIsNone(self.commit_of(self.b))
        # For as long as the remote has it, as last fetched.
        self.assertEqual(self.mocks(self.b), deletion)
        self.assertEqual(self.mocks(self.b, "--refs"), [])
        self.git(self.b, *shlex.split(deletion[1])[1:], "-q")
        self.assertIsNone(self.commit_of(self.remote))
        self.fetch(self.b)
        self.assertEqual(self.mocks(self.b), [])

    def test_a_closed_issues_unpublished_files_are_left(self):
        self.publish(self.a)
        self.put(self.a, "mocks/y/more.txt", "never published\n")
        # An issue that is closed already, with a folder and no refs.
        self.put(self.a, "mocks/z/z.txt", "never published\n")
        self.close(self.a)
        lines = self.mocks(self.a)
        for issue in ("y", "z"):
            self.assertIn(f"{issue}: closed, but {self.a}/mocks/{issue} has changes that were "
                          f"never published: it is left, to be removed by hand", lines)
        self.assertEqual(sorted(self.files(os.path.join(self.a, "mocks"))),
                         ["y/more.txt", "y/page.html", "z/z.txt"])
        self.assertIsNone(self.commit_of(self.a))

    def test_close(self):
        self.publish(self.a)
        project = os.path.dirname(self.a)
        lines = self.issues_py(project, "close", "y").stdout.splitlines()
        self.assertIn("y: refs/mocks/y is deleted", lines)
        self.assertEqual(lines[-2:], self.left(self.a, "git push origin --delete refs/mocks/y"))
        self.assertIsNone(self.commit_of(self.a))
        # The fetched ref alone is enough; and with neither, nothing is said.
        self.put(self.b, "open/will/v.md", issue_text("v", assigned="Will"))
        self.fetch(self.b)
        project = os.path.dirname(self.b)
        self.assertNotIn("refs/mocks", self.issues_py(project, "close", "v").stdout)
        lines = self.issues_py(project, "close", "y").stdout.splitlines()
        self.assertNotIn("y: refs/mocks/y is deleted", lines)
        self.assertEqual(lines[-2:], self.left(self.b, "git push origin --delete refs/mocks/y"))

    def test_with_no_origin(self):
        self.put(self.a, "mocks/y/page.html", "<p>a page</p>\n")
        self.git(self.a, "remote", "remove", "origin")
        self.assertEqual(self.mocks(self.a),
                         [f"{self.a} has no `origin`: there is nowhere to publish mocks to"])
        self.assertEqual(self.mocks(self.a, "--refs"), [])
        self.assertIsNone(self.commit_of(self.a))

    def test_without_me(self):
        first = self.publish(self.a)
        self.fetch(self.b)
        os.remove(os.path.join(self.b, "ME.md"))
        self.put(self.b, "mocks/w/w.txt", "w\n")
        lines = self.mocks(self.b)
        self.assertIn("without knowing whose this checkout is", lines[0])
        self.assertIn("ME.md is missing", lines[0])
        self.assertEqual(lines[1:], [
            f"w: {self.b}/mocks/w has local changes that are not published: only its Owner's "
            f"side publishes", f"y: updated to {self.short(self.b, first)}"])
        self.assertIsNone(self.commit_of(self.b, "w"))

    def test_what_is_no_issue_is_left_alone(self):
        self.put(self.a, "mocks/TODO/t.txt", "t\n")
        self.put(self.a, "mocks/notes/n.txt", "n\n")
        self.put(self.a, "mocks/file.txt", "f\n")
        self.git(self.a, "push", "-q", "origin", "HEAD:refs/mocks/unknown")
        self.fetch(self.a)
        self.assertEqual(self.mocks(self.a), [])
        self.assertEqual(sorted(self.files(os.path.join(self.a, "mocks"))),
                         ["TODO/t.txt", "file.txt", "notes/n.txt"])
        self.assertIsNone(self.commit_of(self.a, "unknown"))

    def test_an_issue_in_two_places_is_left_alone(self):
        self.publish(self.a)
        self.put(self.a, "closed/y.md", "# y: closed too\n")
        self.assertEqual(self.mocks(self.a),
                         ["y: it is in more than one folder: its mocks are left as they are"])
        self.assertTrue(os.path.exists(os.path.join(self.a, "mocks/y/page.html")))

    def test_usage(self):
        result = subprocess.run([sys.executable, SCRIPT, "--dir", self.a, "mocks", "y"],
                                capture_output=True, text=True, env=self.env)
        self.assertNotEqual(result.returncode, 0)


@needs_git
class Setup(SetupCase):
    """issues-setup.sh."""

    def settings(self, issues, *known):
        """config.yaml is the template with these lines under `issues:`, and all the rest of it
        as it was, but for the URL's line where there is none. Once a person has filled that
        in, it is right. There is no file of before 3.0.0."""
        text = self.get(issues, "config.yaml")
        lines = [line for line in text[text.index("\nissues:"):text.index("\ndevelopment:")]
                 .splitlines() if re.match("  [a-z]", line)]
        self.assertEqual(lines[:-1], list(known))
        self.assertEqual(lines[-1], "  ignored-by: <gitignore | exclude>")
        with open(TEMPLATE) as f:
            template = f.read()
        left = [line for line in template.splitlines() if line not in text.splitlines()]
        self.assertEqual([line.partition(": ")[0] for line in left],
                         ["  repository", "  remote", "  # url"])
        self.put(issues, "filled/config.yaml", filled(text))
        result = subprocess.run([sys.executable, SCRIPT, "--dir", os.path.join(issues, "filled"),
                                 "config"], capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        for line in known:
            self.assertIn(f"issues.{line.strip()}\n", result.stdout)
        shutil.rmtree(os.path.join(issues, "filled"))
        self.assertFalse(os.path.exists(os.path.join(issues, "PROJECT.md")))
        self.assertFalse(os.path.exists(os.path.join(issues, "checks.sh")))

    def test_no_folder_yet_it_is_cloned(self):
        self.seed("issues", self.ISSUES)
        a = self.checkout("a")
        result = self.setup(a)
        issues = os.path.join(a, "issues")
        self.assertIn("is a clone of `issues`", result.stdout)
        self.assertEqual(self.git(issues, "symbolic-ref", "--short", "HEAD").strip(), "issues")
        self.assertEqual(self.git(issues, "rev-parse", "--show-toplevel").strip(), issues)
        for relative, text in self.ISSUES.items():
            self.assertEqual(self.get(issues, relative), text)
        # The one branch, and nothing of the code's.
        self.assertEqual(self.git(issues, "branch", "-a", "--format=%(refname)").split(),
                         ["refs/heads/issues", "refs/remotes/origin/issues"])
        self.assertFalse(os.path.exists(os.path.join(issues, "code.txt")))
        # The project's checkout sees nothing of it.
        self.assertEqual(self.git(a, "status", "--porcelain"), "")
        # It says who is to be named in ME.md.
        self.assertIn("ME.md is missing", result.stdout)
        self.assertIn("david", result.stdout)

    def test_from_a_folder_below_the_root(self):
        self.seed("issues", self.ISSUES)
        a = self.checkout("a")
        os.makedirs(os.path.join(a, "sub", "folder"))
        self.setup(a, cwd=os.path.join(a, "sub", "folder"))
        self.assertTrue(os.path.isdir(os.path.join(a, "issues", ".git")))
        self.assertFalse(os.path.exists(os.path.join(a, "sub", "folder", "issues")))

    def test_a_folder_that_is_there_becomes_the_clone_and_keeps_everything(self):
        self.seed("issues", self.ISSUES)
        a = self.checkout("a")
        issues = os.path.join(a, "issues")
        # As it was before the move, with a half-written answer, a file of
        # one's own, and what git ignores; one file is gone.
        for relative, text in self.ISSUES.items():
            self.put(issues, relative, text)
        os.remove(os.path.join(issues, "closed/z.md"))
        self.put(issues, "open/david/y.md", self.ISSUES["open/david/y.md"] + "Half an answer.\n")
        self.put(issues, "open/david/mine.md", issue_text("mine"))
        self.put(issues, "ME.md", "david\n")
        self.put(issues, "TODO.md", "my list\n")
        self.put(issues, "locks/y.lock", "pid 1\n")
        os.chmod(os.path.join(issues, "open/david/y.md"), 0o444)
        result = self.setup(a)
        self.assertIn("what was in it is kept", result.stdout)
        self.assertEqual(self.git(issues, "status", "--porcelain").split("\n"),
                         [" M open/david/y.md", "?? open/david/mine.md", ""])
        self.assertIn(" M open/david/y.md", result.stdout)
        self.assertTrue(self.get(issues, "open/david/y.md").endswith("Half an answer.\n"))
        self.assertFalse(os.stat(os.path.join(issues, "open/david/y.md")).st_mode & stat.S_IWUSR)
        self.assertEqual(self.get(issues, "closed/z.md"), self.ISSUES["closed/z.md"])
        self.assertEqual(self.get(issues, "ME.md"), "david\n")
        self.assertEqual(self.get(issues, "TODO.md"), "my list\n")
        self.assertEqual(self.get(issues, "locks/y.lock"), "pid 1\n")
        self.assertEqual(self.git(issues, "symbolic-ref", "--short", "HEAD").strip(), "issues")
        self.assertEqual(self.git(a, "status", "--porcelain"), "")
        self.assertEqual(sorted(os.listdir(a)), [".git", ".gitignore", "code.txt", "issues"])
        # ME.md is there: nothing is said of it.
        self.assertNotIn("ME.md", result.stdout)

    def test_what_a_pull_of_the_move_left_is_filled_in(self):
        # Someone else's checkout: pulling the development branch's commit that drops
        # the folder removed its tracked files, and left what git ignored.
        self.seed("issues", self.ISSUES)
        a = self.checkout("a")
        issues = os.path.join(a, "issues")
        self.put(issues, "locks/.keep", "")
        self.put(issues, "open/will/unpushed.md", issue_text("unpushed", assigned="Will"))
        self.setup(a)
        for relative, text in self.ISSUES.items():
            self.assertEqual(self.get(issues, relative), text)
        self.assertEqual(self.git(issues, "status", "--porcelain", "-uall"),
                         "?? open/will/unpushed.md\n")

    def test_a_clone_already_is_left_alone(self):
        self.seed("issues", self.ISSUES)
        a = self.checkout("a")
        self.setup(a)
        issues = os.path.join(a, "issues")
        self.put(issues, "open/david/y.md", "changed\n")
        head = self.git(issues, "rev-parse", "HEAD")
        result = self.setup(a)
        self.assertIn("is a clone already, on issues", result.stdout)
        self.assertEqual(self.get(issues, "open/david/y.md"), "changed\n")
        self.assertEqual(self.git(issues, "rev-parse", "HEAD"), head)

    def test_commits_and_pushes_from_the_clone_and_assigning(self):
        self.seed("issues", self.ISSUES)
        a, b = self.checkout("a"), self.checkout("b")
        self.setup(a)
        self.setup(b)
        self.put(a, "issues/ME.md", "david\n")
        self.put(b, "issues/ME.md", "will\n")
        self.issues_py(a, "assign", "x", "--sync")
        self.assertEqual(self.git(self.remote, "log", "-1", "--format=%s", "issues").strip(),
                         "x: assigned to David")
        self.assertEqual(self.git(self.remote, "rev-parse", "issues"),
                         self.git(os.path.join(a, "issues"), "rev-parse", "HEAD"))
        self.git(os.path.join(b, "issues"), "pull", "-q", "--rebase", "--autostash", "origin",
                 "issues")
        self.assertRegex(self.issues_py(b, "list").stdout, r"x +David +Ready for Owner")
        # Neither checkout's development branch has seen anything.
        for checkout in (a, b):
            self.assertEqual(self.git(checkout, "status", "--porcelain"), "")
            self.assertEqual(self.git(checkout, "rev-parse", "HEAD"),
                             self.git(self.remote, "rev-parse", "main"))

    def test_refused_while_the_development_branch_tracks_the_folder(self):
        self.seed("issues", self.ISSUES)
        a = self.checkout("a")
        self.put(a, ".gitignore", "")
        self.put(a, "issues/config.yaml", CONFIG)
        self.git(a, "add", "-A")
        self.git(a, "commit", "-q", "-m", "the issues, in main")
        result = self.setup(a, fails=True)
        self.assertIn("issues is tracked by this branch (main)", result.stderr)
        self.assertFalse(os.path.exists(os.path.join(a, "issues", ".git")))

    def test_refused_outside_a_repository(self):
        result = self.setup(self.root, fails=True)
        self.assertIn("not in a git repository", result.stderr)

    def test_no_branch_and_no_new(self):
        a = self.checkout("a")
        result = self.setup(a, fails=True)
        self.assertIn("no branch `issues` at", result.stderr)
        self.assertIn("--new starts one", result.stderr)
        self.assertEqual(sorted(os.listdir(a)), [".git", ".gitignore", "code.txt"])

    def test_new_starts_the_branch_and_pushes_it(self):
        a = self.checkout("a")
        result = self.setup(a, "--new")
        issues = os.path.join(a, "issues")
        self.assertIn("pushed to", result.stdout)
        self.assertEqual(sorted(self.git(issues, "ls-files").split()),
                         [".gitignore", "closed/.gitkeep", "config.yaml",
                          "open/unassigned/.gitkeep"])
        self.assertEqual(self.get(issues, ".gitignore"),
                         "/ME.md\n/TODO.md\n/locks/\n/mocks/\n.DS_Store\n")
        self.settings(issues, "  directory: issues", "  repository: project", "  remote: origin")
        self.assertIn("next: fill in issues/config.yaml", result.stdout)
        self.assertEqual(self.git(self.remote, "rev-parse", "issues"),
                         self.git(issues, "rev-parse", "HEAD"))
        self.assertEqual(self.git(issues, "rev-parse", "--abbrev-ref", "issues@{upstream}")
                         .strip(), "origin/issues")
        self.assertEqual(self.git(a, "status", "--porcelain"), "")
        # The next person clones it.
        b = self.checkout("b")
        self.setup(b)
        self.assertEqual(self.get(os.path.join(b, "issues"), "config.yaml"),
                         self.get(issues, "config.yaml"))
        # And --new is refused from then on.
        c = self.checkout("c")
        self.assertIn("has a branch `issues` already", self.setup(c, "--new", fails=True).stderr)
        self.assertFalse(os.path.exists(os.path.join(c, "issues")))

    def test_new_in_a_projects_copy_of_the_skill_fills_in_its_url(self):
        a = self.checkout("a")
        skill = os.path.join(a, "skills/darais-issues-workflow-project")
        shutil.copytree(PROJECT, skill, ignore=shutil.ignore_patterns("__pycache__"))
        self.put(skill, "SOURCE", "url: git@example.com:d/skill.git\ncommit: x\n")
        result = subprocess.run(["sh", os.path.join(skill, "issues-setup.sh"), "--new"], cwd=a,
                                env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.get(a, "issues/config.yaml")
        self.assertIn("\n  url: git@example.com:d/skill.git\n", text)
        # Nothing else is filled in with it, and without SOURCE it is left to fill in.
        self.assertEqual(text.count("d/skill.git"), 1)
        self.setup(self.checkout("b"), "--new", "--no-remote")
        self.assertIn("\n  url: <the URL of the skill's repository>\n",
                      self.get(self.root, "b/issues/config.yaml"))

    def test_new_says_when_the_development_branch_does_not_ignore_the_folder(self):
        a = self.checkout("a")
        self.put(a, ".gitignore", "")
        self.git(a, "commit", "-q", "-am", "nothing ignored")
        result = self.setup(a, "--new")
        self.assertIn("add the line /issues/", result.stderr)

    def test_a_project_with_no_remote(self):
        # The clone's origin is the project's own repository, whose branch
        # `issues` nobody checks out.
        project = os.path.join(self.root, "alone")
        self.git(self.root, "init", "-q", "-b", "main", project)
        self.put(project, ".gitignore", "/issues/\n")
        self.git(project, "add", "-A")
        self.git(project, "commit", "-q", "-m", "start")
        self.setup(project, "--new")
        issues = os.path.join(project, "issues")
        self.assertEqual(self.git(issues, "remote", "get-url", "origin").strip(), project)
        self.assertEqual(self.git(project, "rev-parse", "refs/heads/issues"),
                         self.git(issues, "rev-parse", "HEAD"))
        self.put(issues, "open/unassigned/x.md", issue_text("x", assigned=""))
        self.git(issues, "add", "-A")
        self.git(issues, "commit", "-q", "-m", "x")
        self.git(issues, "push", "-q", "origin", "issues")
        self.assertEqual(self.git(project, "rev-parse", "refs/heads/issues"),
                         self.git(issues, "rev-parse", "HEAD"))
        self.assertEqual(self.git(project, "symbolic-ref", "--short", "HEAD").strip(), "main")
        self.assertEqual(self.git(project, "status", "--porcelain"), "")
        # What closing leaves to do has no push: the clone has an origin, the project none.
        self.assertEqual(self.issues_py(project, "close", "x").stdout.splitlines()[1:], [
            "Left to do, from the project's root, for what exists of it:",
            "    git branch -d issue/x",
            "    rm -rf .worktrees/x-checks",
            "    rm -rf .worktrees/x-checks.index",
            "    rm -rf .worktrees/x-checks.logs"])
        # A second checkout of the folder, made the plain way: the close wasn't pushed.
        shutil.rmtree(issues)
        self.setup(project)
        self.assertTrue(os.path.exists(os.path.join(issues, "open/unassigned/x.md")))

    def test_from_clones_a_repository_of_the_issues_own(self):
        own = self.own_repository()
        self.seed("issues", self.ISSUES, remote=own)
        a = self.checkout("a")
        # Without the option, the project's origin is asked, and the option named.
        self.assertIn("--from <url>", self.setup(a, fails=True).stderr)
        result = self.setup(a, "--from", own)
        issues = os.path.join(a, "issues")
        self.assertIn(f"is a clone of `issues`, from {own}", result.stdout)
        self.assertEqual(self.git(issues, "remote", "get-url", "origin").strip(), own)
        self.assertEqual(self.git(issues, "symbolic-ref", "--short", "HEAD").strip(), "issues")
        for relative, text in self.ISSUES.items():
            self.assertEqual(self.get(issues, relative), text)
        # Assigning goes to the issues' repository, and the project's has nothing of them.
        self.put(issues, "ME.md", "david\n")
        self.issues_py(a, "assign", "x", "--sync")
        self.assertEqual(self.git(own, "log", "-1", "--format=%s", "issues").strip(),
                         "x: assigned to David")
        self.assertEqual(self.branches(self.remote), ["main"])
        self.assertEqual(self.branches(a), ["main"])
        self.assertEqual(self.git(a, "status", "--porcelain"), "")
        self.assertIn(f"is a clone already, on issues, from {own}",
                      self.setup(a, "--from", own).stdout)

    def test_from_a_folder_named_from_where_the_person_is(self):
        self.seed("issues", self.ISSUES, remote=self.own_repository())
        a = self.checkout("a")
        os.makedirs(os.path.join(a, "sub"))
        self.setup(a, "--from", "../../own.git", cwd=os.path.join(a, "sub"))
        self.git(os.path.join(a, "issues"), "pull", "-q", "origin", "issues")

    def test_from_in_a_folder_that_is_there(self):
        own = self.own_repository()
        self.seed("issues", self.ISSUES, remote=own)
        a = self.checkout("a")
        issues = os.path.join(a, "issues")
        self.put(issues, "open/david/mine.md", issue_text("mine"))
        self.assertIn("what was in it is kept", self.setup(a, "--from", own).stdout)
        self.assertEqual(self.git(issues, "status", "--porcelain"), "?? open/david/mine.md\n")
        self.assertEqual(self.get(issues, "closed/z.md"), self.ISSUES["closed/z.md"])

    def test_from_a_repository_with_no_branch(self):
        a = self.checkout("a")
        result = self.setup(a, "--from", self.own_repository(), fails=True)
        self.assertIn("no branch `issues` at", result.stderr)
        self.assertNotIn("--from", result.stderr)
        self.assertFalse(os.path.exists(os.path.join(a, "issues")))

    def test_new_from_starts_the_branch_there(self):
        own = self.own_repository()
        a, b = self.checkout("a"), self.checkout("b")
        result = self.setup(a, "--new", "--from", own)
        issues = os.path.join(a, "issues")
        self.assertIn(f"pushed to {own}", result.stdout)
        self.assertEqual(self.git(issues, "remote", "get-url", "origin").strip(), own)
        self.assertEqual(self.git(own, "rev-parse", "issues"),
                         self.git(issues, "rev-parse", "HEAD"))
        self.assertEqual(self.git(issues, "rev-parse", "--abbrev-ref", "issues@{upstream}")
                         .strip(), "origin/issues")
        self.assertEqual(self.branches(self.remote), ["main"])
        # The next person clones it, and it is started only once, in either order.
        self.assertIn("has a branch `issues` already",
                      self.setup(b, "--from", own, "--new", fails=True).stderr)
        self.setup(b, "--from", own)
        self.assertEqual(self.get(b, "issues/config.yaml"), self.get(a, "issues/config.yaml"))
        self.settings(issues, "  directory: issues", "  repository: own", "  remote: origin",
                      f"  url: {own}")

    def test_new_with_no_remote(self):
        a = self.checkout("a")
        result = self.setup(a, "--new", "--no-remote")
        issues = os.path.join(a, "issues")
        self.assertIn("nothing is pushed", result.stdout)
        self.assertNotIn("commit and push", result.stdout)
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.git(issues, "remote"), "")
        self.assertEqual(self.git(issues, "symbolic-ref", "--short", "HEAD").strip(), "issues")
        self.assertEqual(self.git(issues, "rev-list", "--count", "HEAD").strip(), "1")
        self.assertEqual(self.git(issues, "status", "--porcelain"), "")
        self.settings(issues, "  directory: issues", "  repository: own", "  remote: none")
        # Neither the project's repository nor its remote has anything of it.
        self.assertEqual(self.branches(a), ["main"])
        self.assertEqual(self.branches(self.remote), ["main"])
        self.assertEqual(self.git(a, "status", "--porcelain"), "")
        self.assertIn("is a repository already, on issues, with no origin: nothing to do",
                      self.setup(a).stdout)

    def test_the_folder_ignored_in_this_checkout_alone(self):
        a = self.checkout("a")
        self.put(a, ".gitignore", "")
        self.git(a, "commit", "-q", "-am", "nothing ignored")
        self.put(a, ".git/info/exclude", "/issues/\n")
        self.assertEqual(self.setup(a, "--new", "--no-remote").stderr, "")
        self.assertEqual(self.git(a, "status", "--porcelain"), "")

    def test_other_arguments_are_refused(self):
        a = self.checkout("a")
        for args in (["--old"], ["--from"], ["--from", ""], ["--from", "--new"], ["--no-remote"],
                     ["--new", "--no-remote", "--from", self.remote], ["--new", "more"]):
            result = self.setup(a, *args, fails=True)
            self.assertEqual(result.returncode, 2, args)
            self.assertIn("usage", result.stderr)
            self.assertFalse(os.path.exists(os.path.join(a, "issues")), args)


@needs_git
class FullChecks(SetupCase):
    """full-checks.sh, run in a checkout whose issues directory has a config.yaml with the
    test's steps, on a branch issue/x that has a file more than the development branch."""

    def setUp(self):
        super().setUp()
        self.a = self.checkout("a")
        self.git(self.a, "switch", "-q", "-c", "issue/x")
        self.put(self.a, "sub/folder/there.txt", "on the branch\n")
        self.git(self.a, "add", "sub")
        self.git(self.a, "commit", "-q", "-m", "x")
        self.git(self.a, "switch", "-q", "-")
        self.checks = os.path.join(self.a, ".worktrees", "x-checks")

    def steps(self, *steps, issues="issues"):
        """Give the project these steps, each a (name, directory, run)."""
        text = CONFIG[:CONFIG.index("checks:")]
        if steps:
            text += "checks:\n" + "".join(f"  - name: {name}\n    directory: {directory}\n"
                                          f"    run: {run}\n" for name, directory, run in steps)
        self.put(self.a, issues + "/config.yaml", text)

    def full_checks(self, *args, status=0, **variables):
        """Run it, with a line on its standard input: its output's lines, the times left out."""
        result = subprocess.run(["sh", FULL_CHECKS, *(args or ["x"])], cwd=self.a,
                                env=dict(self.env, **variables), capture_output=True, text=True,
                                input="from outside\n", timeout=60)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.stderr = result.stderr
        return re.sub(r"\d\d:\d\d:\d\d", "TIME", result.stdout).splitlines()[1:]

    def log(self, name):
        return self.get(self.checks + ".logs", name + ".log")

    def failed(self, name):
        return f"FAIL {name} (see {self.checks}.logs/{name}.log)"

    def test_a_step_that_passes_and_one_that_fails(self):
        self.steps(("good", ".", "cat code.txt"), ("bad", ".", "echo why >&2; exit 3"),
                   ("after", ".", "true"))
        self.assertEqual(self.full_checks(status=1),
                         ["started TIME", "PASS good", self.failed("bad"), "PASS after",
                          "finished TIME: overall 1"])
        self.assertEqual(self.log("good"), "code\n")
        self.assertEqual(self.log("bad"), "why\n")

    def test_the_directory_is_in_the_checks_checkout(self):
        self.steps(("root", ".", "pwd"), ("below", "sub/folder", "pwd; cat there.txt"),
                   ("none", "no/such", "true"))
        self.assertEqual(self.full_checks(status=1)[1:4],
                         ["PASS root", "PASS below", self.failed("none")])
        self.assertEqual(self.log("root"), self.checks + "\n")
        self.assertEqual(self.log("below"), self.checks + "/sub/folder\non the branch\n")

    def test_shell_syntax(self):
        self.steps(("and", ".", "true && echo ok"), ("pipe", ".", "echo 'a  b' | tr a c > out"),
                   ("quoted", ".", """'x="1 2"; echo "$x # $((1 + 1))" \\\\n'"""),
                   ("last", ".", "cat out; false || true"))
        self.assertEqual(self.full_checks(),
                         ["started TIME", "PASS and", "PASS pipe", "PASS quoted", "PASS last",
                          "finished TIME: overall 0"])
        self.assertEqual(self.log("and"), "ok\n")
        self.assertEqual(self.log("last"), "c  b\n")
        self.assertTrue(self.log("quoted").startswith("1 2 # 2 "))

    def test_a_step_that_reads_its_standard_input_leaves_the_next(self):
        self.steps(("reads", ".", "cat"), ("next", ".", "echo next"))
        self.assertEqual(self.full_checks()[1:3], ["PASS reads", "PASS next"])
        # What it reads is the script's own standard input.
        self.assertEqual(self.log("reads"), "from outside\n")
        self.assertEqual(self.log("next"), "next\n")

    def test_no_steps(self):
        self.steps()
        self.assertEqual(self.full_checks(),
                         ["started TIME", "no steps: issues/config.yaml has no `checks`",
                          "finished TIME: overall 0"])
        self.assertTrue(os.path.exists(os.path.join(self.checks, "code.txt")))

    def test_the_issues_directory_from_the_environment(self):
        self.steps(("here", ".", "echo issues"))
        self.steps(("there", ".", "echo elsewhere"), issues="else where")
        self.assertEqual(self.full_checks(ISSUES_DIR="else where")[1:2], ["PASS there"])

    def test_settings_that_can_not_be_read_stop_it_first(self):
        self.steps(("a b", ".", "true"))
        self.assertEqual(self.full_checks(status=1), [])
        self.assertIn("checks.1.name", self.stderr)
        os.remove(os.path.join(self.a, "issues/config.yaml"))
        self.assertEqual(self.full_checks(status=1), [])
        self.assertIn("config.yaml is missing", self.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.a, ".worktrees")))

    def test_no_such_branch(self):
        self.steps(("a", ".", "true"))
        self.assertEqual(self.full_checks("y", status=1), [])
        self.assertIn("no commit issue/y", self.stderr)


COPY = "skills/darais-issues-workflow-project"


class SkillCase(SetupCase):
    """Besides the project and its checkout `a`: a repository that stands in for the skill's,
    with small files, whose branch `main` has its releases."""

    # The files of its first release, but for the two that have its version.
    FILES = {"issues.py": "print('one')\n", "tool.sh": "echo one\n", "sub/deep/note.md": "one\n"}

    def setUp(self):
        super().setUp()
        self.a = self.checkout("a")
        self.skill = os.path.join(self.root, "skill")
        self.git(self.root, "init", "-q", "-b", "main", self.skill)

    def commit(self, files, executable=("tool.sh",)):
        """A commit of the skill's repository, with just these files in the project skill's
        folder."""
        folder = os.path.join(self.skill, "darais-issues-workflow-project")
        shutil.rmtree(folder, True)
        self.put(self.skill, "README.md", "The skill's own.\n")
        for relative, text in files.items():
            self.put(folder, relative, text)
            if relative in executable:
                os.chmod(os.path.join(folder, relative), 0o755)
        self.git(self.skill, "add", "-A")
        self.git(self.skill, "commit", "-q", "--allow-empty", "-m", "a commit")
        return self.git(self.skill, "rev-parse", "HEAD").strip()

    def release(self, version, files=None, heading=None, **options):
        return self.commit({
            "SKILL.md": f"# A skill\n\nVersion {version}. More.\n",
            "CHANGELOG.md": f"# Changes\n\n## {heading or version + ' (2027-01-01)'}\n\nWhat.\n",
            **(self.FILES if files is None else files)}, **options)

    def run_skill(self, *args, fails=None, cwd=None):
        """`issues.py skill` in the project's root: what it prints, or, when it is to fail
        saying something, what it says."""
        result = subprocess.run([sys.executable, SCRIPT, "skill", *args], cwd=cwd or self.a,
                                env=self.env, capture_output=True, text=True, timeout=60)
        if fails is None:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result.stdout
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn(fails, result.stderr)
        return result.stderr

    def take(self, *args, **options):
        self.git(self.a, "fetch", "-q", self.skill, "main")
        return self.run_skill("take", "FETCH_HEAD", *args, **options)

    def first(self, version="4.0.0"):
        """A first copy, of a release of that version."""
        commit = self.release(version)
        self.take("--url", self.skill)
        return commit

    def tree(self, folder):
        """The files below a folder: {path: (bytes, whether it is executable)}."""
        found = {}
        for directory, _, names in os.walk(folder):
            for name in names:
                path = os.path.join(directory, name)
                with open(path, "rb") as f:
                    found[os.path.relpath(path, folder)] = (
                        f.read(), bool(os.stat(path).st_mode & stat.S_IXUSR))
        return found

    def files(self):
        """The files of the copy: {path: (text, whether it is executable)}."""
        return {path: (content.decode(), executable) for path, (content, executable)
                in self.tree(os.path.join(self.a, COPY)).items()}

    def unchanged(self, *args, fails):
        """`skill take` is refused, and leaves the project as it was, with its .git."""
        self.git(self.a, "fetch", "-q", self.skill, "main")
        before = self.tree(self.a)
        message = self.run_skill("take", "FETCH_HEAD", *args, fails=fails)
        self.assertEqual(self.tree(self.a), before)
        return message


@needs_git
class Skill(SkillCase):
    """`skill`, which says what the project's copy of the skill is."""

    NOT_SET = "update: not set (issues/config.yaml is missing, or isn't right)\n"

    def test_no_copy(self):
        self.assertEqual(self.run_skill(), f"copy: none in {COPY}\n" + self.NOT_SET)

    def test_a_folder_that_is_no_copy(self):
        self.put(self.a, COPY + "/SKILL.md", "mine\n")
        self.assertEqual(self.run_skill(), "copy: none that `issues.py skill take` made: "
                         f"{COPY} has files, and no SOURCE\n" + self.NOT_SET)

    def about(self, commit):
        return f"copy: {COPY}\nversion: 4.0.0\ncommit: {commit}\nurl: {self.skill}\n"

    def test_a_fresh_copy(self):
        commit = self.first()
        self.assertEqual(self.run_skill(),
                         self.about(commit) + self.NOT_SET + "edited here: no\n")
        self.put(self.a, "issues/config.yaml",
                 CONFIG.replace("git@example.com:d/skill.git", self.skill))
        self.assertEqual(self.run_skill(),
                         self.about(commit) + "update: on-request\nedited here: no\n")
        # What Python and the Finder write is no edit.
        self.put(self.a, COPY + "/sub/__pycache__/x.pyc", "x")
        self.put(self.a, COPY + "/sub/.DS_Store", "x")
        self.assertIn("edited here: no\n", self.run_skill())

    def test_settings_with_another_url(self):
        commit = self.first()
        self.put(self.a, "issues/config.yaml", CONFIG)
        self.assertEqual(self.run_skill(), self.about(commit) + (
            "skill.url: git@example.com:d/skill.git (issues/config.yaml has another URL than the "
            "copy's: the next version is taken from there)\n"
            "update: on-request\nedited here: no\n"))
        # With no copy, there is no other URL.
        self.assertNotIn("skill.url", self.run_skill("--checkout", "tools/none"))

    def test_an_edited_copy(self):
        commit = self.first()
        folder = os.path.join(self.a, COPY)
        self.put(folder, "issues.py", "print('mine')\n")
        os.remove(os.path.join(folder, "sub/deep/note.md"))
        self.put(folder, "sub/a new one.md", "mine\n")
        os.chmod(os.path.join(folder, "tool.sh"), 0o644)
        os.symlink("sub", os.path.join(folder, "link"))
        self.assertEqual(self.run_skill(), self.about(commit) + self.NOT_SET + """\
edited here:
    changed  issues.py
    added    link
    added    sub/a new one.md
    missing  sub/deep/note.md
    changed  tool.sh
""")

    def test_an_executable_bit_that_was_added(self):
        self.first()
        os.chmod(os.path.join(self.a, COPY, "issues.py"), 0o755)
        self.assertTrue(self.run_skill().endswith("edited here:\n    changed  issues.py\n"))

    def test_the_folder(self):
        self.release("4.0.0")
        self.take("--url", self.skill, "--checkout", "tools/skill")
        self.assertIn(f"copy: none in {COPY}\n", self.run_skill())
        self.assertIn("copy: tools/skill\n", self.run_skill("--checkout", "tools/skill/"))
        self.put(self.a, "issues/config.yaml", CONFIG.replace(COPY, "tools/skill"))
        self.assertIn("copy: tools/skill\n", self.run_skill())
        self.assertIn(f"copy: none in {COPY}\n", self.run_skill("--checkout", COPY))
        for path in ("/tmp/skill", "../skill", "a/../../skill"):
            self.run_skill("--checkout", path, fails="a path from the project's root")

    def test_a_source_that_is_not_right(self):
        self.first()
        text = self.get(self.a, COPY + "/SOURCE")
        for wrong in ("", text.replace("commit: ", "commit: x"), text + "more\n",
                      "<<<<<<< ours\n" + text):
            self.put(self.a, COPY + "/SOURCE", wrong)
            self.run_skill(fails=f"{COPY}/SOURCE isn't as `issues.py skill take` writes it")

    def test_only_in_the_root_of_a_project(self):
        os.makedirs(os.path.join(self.a, "sub"))
        for args in ((), ("take", "HEAD"), ("take", "--fetch")):
            self.run_skill(*args, cwd=os.path.join(self.a, "sub"),
                           fails="has no .git: run this from the project's root")

    def test_usage(self):
        for args in (["give"], ["take"], ["take", "a", "b"], ["take", "a", "--fetch"], ["--fetch"],
                     ["--url", "x"], ["take", "a", "--url"], ["take", "a", "--old"],
                     ["take", "a", "--url", "x", "--url", "y"]):
            self.run_skill(*args, fails="issues.py [--dir DIR] <command>")


@needs_git
class SkillTake(SkillCase):
    """`skill take`."""

    def test_a_first_copy(self):
        commit = self.release("4.0.0")
        refs = self.git(self.a, "for-each-ref")
        head = self.git(self.a, "rev-parse", "HEAD")
        self.assertEqual(self.take("--url", self.skill), f"""\
{COPY}: 4.0.0, new
commit {commit}
    added    CHANGELOG.md
    added    SKILL.md
    added    issues.py
    added    sub/deep/note.md
    added    tool.sh
Left to do, from the project's root, on its development branch:
    git add {COPY}
    git commit -m "darais-issues-workflow: 4.0.0"
""")
        files = self.files()
        source = files.pop("SOURCE")
        self.assertEqual(files, {
            "SKILL.md": ("# A skill\n\nVersion 4.0.0. More.\n", False),
            "CHANGELOG.md": ("# Changes\n\n## 4.0.0 (2027-01-01)\n\nWhat.\n", False),
            "issues.py": ("print('one')\n", False), "tool.sh": ("echo one\n", True),
            "sub/deep/note.md": ("one\n", False)})
        lines = "".join(
            f"  {hashlib.sha256(files[name][0].encode()).hexdigest()}  {name}"
            f"{'  x' if name == 'tool.sh' else ''}\n" for name in sorted(files))
        self.assertEqual(source, (f"url: {self.skill}\ncommit: {commit}\nversion: 4.0.0\n"
                                  f"files:\n{lines}", False))
        # Nothing is committed or staged, no ref is new, and nothing else is left behind.
        self.assertEqual(self.git(self.a, "for-each-ref"), refs)
        self.assertEqual(self.git(self.a, "rev-parse", "HEAD"), head)
        self.assertEqual(self.git(self.a, "status", "--porcelain"), "?? skills/\n")
        self.assertEqual(os.listdir(os.path.join(self.a, "skills")), [os.path.basename(COPY)])

    def test_an_update(self):
        self.first()
        self.git(self.a, "add", "skills")
        self.git(self.a, "commit", "-q", "-m", "the skill")
        commit = self.release("4.10.0", {"issues.py": "print('two')\n", "tool.sh": "echo one\n",
                                         "new/run.sh": "echo new\n"},
                              executable=("tool.sh", "new/run.sh"))
        self.assertEqual(self.take(), f"""\
{COPY}: 4.0.0 → 4.10.0
commit {commit}
    changed  CHANGELOG.md
    changed  SKILL.md
    changed  issues.py
    added    new/run.sh
    removed  sub/deep/note.md
Left to do, from the project's root, on its development branch:
    git add {COPY}
    git commit -m "darais-issues-workflow: 4.0.0 → 4.10.0"
""")
        files = self.files()
        self.assertEqual(sorted(files), ["CHANGELOG.md", "SKILL.md", "SOURCE", "issues.py",
                                         "new/run.sh", "tool.sh"])
        self.assertEqual(files["issues.py"], ("print('two')\n", False))
        self.assertEqual(files["new/run.sh"], ("echo new\n", True))
        self.assertEqual(files["tool.sh"], ("echo one\n", True))
        self.assertFalse(os.path.exists(os.path.join(self.a, COPY, "sub")))
        self.assertIn("edited here: no\n", self.run_skill())
        # The versions are compared as numbers: 4.9.0 is older than 4.10.0.
        self.release("4.9.0")
        self.unchanged(fails="has version 4.10.0, and ")
        # An executable bit alone is a change too.
        self.release("4.11.0", {"issues.py": "print('two')\n", "tool.sh": "echo one\n",
                                "new/run.sh": "echo new\n"}, executable=("new/run.sh",))
        self.assertIn("    changed  tool.sh\n", self.take())
        self.assertFalse(self.files()["tool.sh"][1])

    def test_the_same_commit_again(self):
        commit = self.first()
        before = self.files()
        for args in ((), ("--discard-edits",)):
            self.assertEqual(self.take(*args), f"{COPY}: 4.0.0, up to date (commit {commit})\n")
        self.assertEqual(self.files(), before)

    def test_an_older_version(self):
        self.first("4.1.0")
        self.release("4.0.9")
        self.assertIn("is an older one, 4.0.9: nothing was changed",
                      self.unchanged(fails=f"{COPY} has version 4.1.0"))

    def test_no_such_commit(self):
        self.run_skill("take", "FETCH_HEAD", "--url", "x",
                       fails="no commit FETCH_HEAD in this repository")

    def test_a_commit_that_is_no_release(self):
        # The project's own commit, which has nothing of the skill.
        self.run_skill("take", "HEAD", "--url", "x",
                       fails="it has no darais-issues-workflow-project/SKILL.md")
        skill, log = "# A skill\n\nVersion 4.0.0. More.\n", "# Changes\n\n## 4.0.0 (2027-01-01)\n"
        for files, saying in [
                ({"SKILL.md": "# A skill\n", "CHANGELOG.md": log},
                 "SKILL.md has no line that starts with `Version X.Y.Z.`"),
                ({"SKILL.md": skill},
                 "it has no darais-issues-workflow-project/CHANGELOG.md with a `## ` heading"),
                ({"SKILL.md": skill, "CHANGELOG.md": "# Changes\n"}, "with a `## ` heading"),
                ({"SKILL.md": skill, "CHANGELOG.md": log.replace("4.0.0", "4.0.1")},
                 "SKILL.md is version 4.0.0, and the first heading of its CHANGELOG.md is "
                 "`## 4.0.1 (2027-01-01)`"),
                ({"SKILL.md": skill, "CHANGELOG.md": log, "a file": "x\n"}, "'a file' isn't a "
                 "plain file with no space in its name")]:
            self.commit(files)
            self.unchanged("--url", self.skill, fails=saying)
        # The development branch, once something has been merged into it since the release.
        self.release("4.0.0", heading="Unreleased")
        self.unchanged("--url", self.skill, fails="CHANGELOG.md is `## Unreleased`. The "
                                                  "releases are on the branch `main`")
        self.assertFalse(os.path.exists(os.path.join(self.a, "skills")))

    def test_an_edited_copy(self):
        commit = self.first()
        folder = os.path.join(self.a, COPY)

        def edit():
            self.put(folder, "tool.sh", "echo mine\n")
            self.put(folder, "mine/more.md", "mine\n")
            os.remove(os.path.join(folder, "issues.py"))
            os.chmod(os.path.join(folder, "tool.sh"), 0o444)

        edit()
        edits = "\n    missing  issues.py\n    added    mine/more.md\n    changed  tool.sh\n"
        # The commit it is a copy of already: its files are put back.
        self.assertIn(edits, self.unchanged(fails=f"{COPY} was edited here"))
        said = self.take("--discard-edits")
        self.assertIn(f"commit {commit}\n    added    issues.py\n    removed  mine/more.md\n"
                      "    changed  tool.sh\n", said)
        self.assertIn("edited here: no\n", self.run_skill())
        self.assertFalse(os.path.exists(os.path.join(folder, "mine")))
        # Another version.
        edit()
        self.release("4.1.0")
        self.assertIn(edits, self.unchanged(fails=f"{COPY} was edited here"))
        self.assertIn("4.0.0 → 4.1.0\n", self.take("--discard-edits"))
        self.assertEqual(self.files()["tool.sh"], ("echo one\n", True))
        self.assertIn("edited here: no\n", self.run_skill())

    def test_a_folder_that_is_no_copy(self):
        self.release("4.0.0")
        self.put(self.a, COPY + "/mine.md", "mine\n")
        for args in ((), ("--discard-edits",)):
            self.unchanged("--url", self.skill, *args, fails=f"{COPY} has files, and no SOURCE")
        # With nothing in it, it is taken for none.
        os.remove(os.path.join(self.a, COPY, "mine.md"))
        self.put(self.a, COPY + "/.DS_Store", "x")
        self.assertIn(f"{COPY}: 4.0.0, new\n", self.take("--url", self.skill))
        self.put(self.a, "a-file", "x\n")
        self.unchanged("--url", self.skill, "--checkout", "a-file", fails="a-file is a file")

    def recorded(self):
        return self.get(self.a, COPY + "/SOURCE").splitlines()[0]

    def test_the_url(self):
        self.release("4.0.0")
        self.unchanged(fails="give it with `--url <url>`")
        # The settings', for a first copy; the old copy's, with no settings or with some that
        # aren't right; and the option's, before both.
        self.put(self.a, "issues/config.yaml", CONFIG)
        self.take()
        self.assertEqual(self.recorded(), "url: git@example.com:d/skill.git")
        self.put(self.a, "issues/config.yaml", "---\n")
        self.release("4.0.1")
        self.take()
        self.assertEqual(self.recorded(), "url: git@example.com:d/skill.git")
        os.remove(os.path.join(self.a, "issues/config.yaml"))
        self.release("4.0.2")
        self.take()
        self.assertEqual(self.recorded(), "url: git@example.com:d/skill.git")
        self.put(self.a, "issues/config.yaml", CONFIG)
        self.release("4.0.3")
        self.take("--url", "https://example.com/new")
        self.assertEqual(self.recorded(), "url: https://example.com/new")

    def test_the_settings_url_comes_before_the_old_copys(self):
        self.first()
        self.put(self.a, "issues/config.yaml", CONFIG)
        # The commit that the copy is of already changes nothing, the URL included.
        self.assertIn("up to date", self.take())
        self.assertEqual(self.recorded(), f"url: {self.skill}")
        self.release("4.1.0")
        self.take()
        self.assertEqual(self.recorded(), "url: git@example.com:d/skill.git")

    def test_the_folder(self):
        self.release("4.0.0")
        self.put(self.a, "issues/config.yaml", CONFIG.replace(COPY, "tools/one"))
        self.assertIn("    git add tools/one\n", self.take())
        self.assertIn("tools/two: 4.0.0, new\n", self.take("--checkout", "tools/two"))
        self.assertEqual(sorted(os.listdir(os.path.join(self.a, "tools"))), ["one", "two"])
        self.unchanged("--checkout", "../out", fails="a path from the project's root")
        self.assertFalse(os.path.exists(os.path.join(self.a, "skills")))

    def test_by_a_link_to_the_folder(self):
        self.first()
        link = os.path.join(self.a, "link")
        os.symlink(COPY, link)
        self.release("4.1.0")
        self.assertIn("link: 4.0.0 → 4.1.0\n", self.take("--checkout", "link"))
        self.assertTrue(os.path.islink(link))
        self.assertIn("version: 4.1.0\n", self.run_skill())

    def test_settings_that_are_not_right(self):
        # Those of a project that is still to be moved from 3.x, and a file that can't be read.
        old = CONFIG.replace(f"  checkout: {COPY}\n  url: git@example.com:d/skill.git\n"
                             "  update: on-request\n",
                             "  checkout: ~/.claude/skills/darais-issues-workflow\n"
                             "  kind: clone\n  updated-by: hook\n")
        self.assertIn("kind: clone", old)
        for number, text in enumerate((old, "---\n")):
            self.put(self.a, "issues/config.yaml", text)
            self.release(f"4.0.{number}")
            if number == 0:
                self.unchanged(fails="give it with `--url <url>`")
            self.assertIn(f"{COPY}: ", self.take("--url", self.skill))
            self.assertIn("update: not set", self.run_skill())
        # No TODO.md is made, as the other commands make it.
        self.assertEqual(os.listdir(os.path.join(self.a, "issues")), ["config.yaml"])

    def test_the_real_script_from_the_copy_replaces_itself(self):
        with open(SCRIPT) as f:
            script = f.read()
        self.release("4.0.0", {"issues.py": script})
        self.take("--url", self.skill)
        self.release("4.1.0", {"issues.py": script + "# More.\n"})
        self.git(self.a, "fetch", "-q", self.skill, "main")
        for said in ("4.0.0 → 4.1.0\n", "4.1.0, up to date"):
            result = subprocess.run([sys.executable, COPY + "/issues.py", "skill", "take",
                                     "FETCH_HEAD"], cwd=self.a, env=self.env, capture_output=True,
                                    text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(said, result.stdout)
        self.assertTrue(self.files()["issues.py"][0].endswith("# More.\n"))

    def test_fetch(self):
        self.release("4.0.0")
        refs = self.git(self.a, "for-each-ref")
        self.run_skill("take", "--fetch", fails="give it with `--url <url>`")
        self.assertIn(f"{COPY}: 4.0.0, new\n",
                      self.run_skill("take", "--fetch", "--url", self.skill))
        self.release("4.1.0")
        # From the URL that the copy has.
        self.assertIn("4.0.0 → 4.1.0\n", self.run_skill("take", "--fetch"))
        self.assertIn("4.1.0, up to date", self.run_skill("take", "--fetch"))
        self.assertEqual(self.git(self.a, "for-each-ref"), refs)
        self.assertEqual(self.git(self.a, "status", "--porcelain"), "?? skills/\n")
        nowhere = os.path.join(self.root, "nowhere")
        self.run_skill("take", "--fetch", "--url", nowhere,
                       fails=f"`git fetch {nowhere} main` failed: nothing was changed")

    def test_fetch_from_the_settings_url(self):
        self.first()
        # The skill's repository has moved, and only the new one has the next release.
        moved = os.path.join(self.root, "moved.git")
        self.release("4.1.0")
        self.git(self.root, "clone", "-q", "--bare", self.skill, moved)
        self.git(self.skill, "reset", "-q", "--hard", "HEAD~1")
        self.put(self.a, "issues/config.yaml",
                 CONFIG.replace("git@example.com:d/skill.git", moved))
        self.assertIn("4.0.0 → 4.1.0\n", self.run_skill("take", "--fetch"))
        self.assertEqual(self.recorded(), f"url: {moved}")

    @unittest.skipUnless(shutil.which("make"), "no make")
    def test_make_skill_update(self):
        with open(SCRIPT) as f:
            script = f.read()
        self.release("4.0.0", {"issues.py": script})
        self.take("--url", self.skill)
        self.release("4.1.0", {"issues.py": script})
        result = subprocess.run(["make", "-f", MAKEFILE, "skill-update"], cwd=self.a, env=self.env,
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("4.0.0 → 4.1.0\n", result.stdout)


@needs_git
class ProjectSetup(SkillCase):
    """project-setup.sh, in a clone of the stand-in for the skill's repository, which has the
    real issues.py."""

    LINKS = [".claude/skills/darais-issues-workflow-project",
             ".agents/skills/darais-issues-workflow-project"]

    def setUp(self):
        super().setUp()
        with open(SCRIPT) as f:
            script = f.read()
        shutil.copy(PROJECT_SETUP, self.skill)
        self.release("4.0.0", {"issues.py": script})
        self.clone = os.path.join(self.root, "clone")
        self.git(self.root, "clone", "-q", self.skill, self.clone)

    def project_setup(self, *args, fails=None, cwd=None):
        env = dict(self.env, GIT_CEILING_DIRECTORIES=self.root)
        result = subprocess.run(["sh", os.path.join(self.clone, "project-setup.sh"), *args],
                                cwd=cwd or self.a, env=env, capture_output=True, text=True,
                                timeout=60)
        if fails is None:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn(fails, result.stderr)
        self.stderr = result.stderr
        return result.stdout

    def status(self):
        return self.git(self.a, "status", "--porcelain", "-uall").splitlines()

    def test_a_first_run_and_a_second(self):
        said = self.project_setup()
        self.assertEqual(self.stderr, "")
        self.assertIn(f"{COPY}: 4.0.0, new\n", said)
        self.assertNotIn("git commit", said)
        self.assertIn(f"    git add {' '.join([COPY, *self.LINKS])}\n", said)
        self.assertIn(f"    sh {COPY}/issues-setup.sh\n(with --new, ", said)
        for link in self.LINKS:
            self.assertEqual(os.readlink(os.path.join(self.a, link)), "../../" + COPY)
            self.assertIn("Version 4.0.0.", self.get(self.a, link + "/SKILL.md"))
        self.assertIn(f"url: {self.skill}\n", self.get(self.a, COPY + "/SOURCE"))
        before = self.status()
        self.assertEqual(before, sorted(["?? " + link for link in self.LINKS] + [
            f"?? {COPY}/{name}" for name in ("CHANGELOG.md", "SKILL.md", "SOURCE", "issues.py")]))
        # Again, when there is a newer release: it isn't this script's to take.
        self.release("4.1.0")
        files = self.files()
        said = self.project_setup()
        for path in (COPY, *self.LINKS):
            self.assertIn(f"{path} is there already: left as it is\n", said)
        self.assertEqual(self.files(), files)
        self.assertEqual(self.status(), before)

    def test_the_issues_directory_is_next_where_there_is_none(self):
        # A folder with no .git is none yet.
        self.put(self.a, "issues/config.yaml", CONFIG)
        self.assertTrue(self.project_setup().endswith(
            f"    git add {' '.join([COPY, *self.LINKS])}\nthen make the issues directory:\n"
            f"    sh {COPY}/issues-setup.sh\n"
            "(with --new, for a project that is new to the workflow)\n"))

    def test_an_issues_directory_that_is_there_is_not_next(self):
        self.git(self.root, "clone", "-q", self.skill, os.path.join(self.a, "issues"))
        said = self.project_setup()
        self.assertTrue(said.endswith(f"    git add {' '.join([COPY, *self.LINKS])}\n"), said)
        self.assertNotIn("issues directory", said)
        self.assertNotIn("issues-setup.sh", said)

    def test_what_is_missing_is_made(self):
        self.project_setup()
        os.remove(os.path.join(self.a, self.LINKS[1]))
        self.assertIn(f"{self.LINKS[1]} is a link to ../../{COPY}\n", self.project_setup())
        self.assertTrue(os.path.islink(os.path.join(self.a, self.LINKS[1])))

    def test_one_folder_of_links_is_a_link_to_the_other(self):
        os.makedirs(os.path.join(self.a, ".claude/skills"))
        os.makedirs(os.path.join(self.a, ".agents"))
        os.symlink("../.claude/skills", os.path.join(self.a, ".agents/skills"))
        self.project_setup()
        for link in self.LINKS:
            self.assertIn("Version 4.0.0.", self.get(self.a, link + "/SKILL.md"))

    def test_something_else_in_a_links_place(self):
        path = os.path.join(self.a, self.LINKS[1])
        os.makedirs(path)
        self.project_setup(fails=f"{self.LINKS[1]} is a folder, and not a link to ../../{COPY}")
        os.rmdir(path)
        self.put(self.a, self.LINKS[1], "x\n")
        self.project_setup(fails=f"{self.LINKS[1]} is a file")
        os.remove(path)
        os.symlink("../elsewhere", path)
        self.project_setup(fails=f"{self.LINKS[1]} is a link to ../elsewhere")
        self.assertEqual(self.status(), ["?? " + self.LINKS[1]])

    def test_a_folder_that_is_no_copy_stops_it_before_the_links(self):
        self.put(self.a, COPY + "/mine.md", "mine\n")
        self.project_setup(fails=f"{COPY} has files, and no SOURCE")
        self.assertEqual(self.status(), [f"?? {COPY}/mine.md"])

    def test_the_url(self):
        # Another repository than the clone's.
        other = os.path.join(self.root, "other.git")
        self.git(self.root, "clone", "-q", "--bare", self.skill, other)
        self.project_setup("--url", other)
        self.assertIn(f"url: {other}\n", self.get(self.a, COPY + "/SOURCE"))
        # Neither: a clone with no origin, then a folder that is no clone.
        self.git(self.clone, "remote", "remove", "origin")
        self.project_setup(fails="is no clone with an `origin`")
        shutil.rmtree(os.path.join(self.clone, ".git"))
        self.project_setup(fails="--url <url>")

    def test_a_url_that_can_not_be_fetched(self):
        self.project_setup("--url", os.path.join(self.root, "nowhere"),
                           fails="failed: nothing was changed")
        self.assertEqual(self.status(), [])

    def test_only_in_the_root_of_a_checkout(self):
        os.makedirs(os.path.join(self.a, "sub"))
        for cwd in (os.path.join(self.a, "sub"), os.path.join(self.a, ".git"), self.root):
            self.project_setup(cwd=cwd, fails="run this from the project's root")
        self.assertEqual(self.status(), [])

    def test_paths_that_git_ignores(self):
        self.put(self.a, ".gitignore", "/issues/\n/.claude/\n")
        self.project_setup()
        self.assertIn(f"NOTE: git ignores {self.LINKS[0]}, which is meant to be committed",
                      self.stderr)
        self.assertEqual(self.stderr.count("NOTE"), 1)

    def test_usage(self):
        for args in (["--old"], ["--url"], ["--url", ""], ["--url", "--new"], ["more"]):
            self.project_setup(*args, fails="usage: project-setup.sh [--url <url>]")
        self.assertEqual(self.status(), [])


@needs_git
class Update(SetupCase):
    """update.sh, what is left of the SessionStart hook: run from a clone of a repository that
    stands in for the skill's, in checkouts of a project."""

    END = "remove it from ~/.claude/settings.json\n"
    GO = "darais-issues-workflow: this SessionStart hook is no longer needed since 4.0.0: " + END

    def setUp(self):
        super().setUp()
        self.skill = os.path.join(self.root, "skill")
        self.git(self.root, "init", "-q", "-b", "main", self.skill)
        shutil.copy(UPDATE, self.skill)
        self.git(self.skill, "add", "-A")
        self.git(self.skill, "commit", "-q", "-m", "one")
        self.clone = os.path.join(self.root, "clone")
        self.git(self.root, "clone", "-q", self.skill, self.clone)
        self.a = self.checkout("a")

    def move(self, version):
        """What it prints in a project of that version that has no copy of the skill."""
        return (f"darais-issues-workflow: this project has the workflow of before 4.0.0 (its "
                f"version {version}); since 4.0.0 the skill is a copy in the project, and \"make "
                f"progress on issues\" starts the move. This SessionStart hook is no longer "
                f"needed: " + self.END)

    def update(self, **variables):
        env = dict(self.env, GIT_CEILING_DIRECTORIES=self.root, **variables)
        result = subprocess.run(["sh", os.path.join(self.clone, "update.sh")], cwd=self.a,
                                env=env, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return result.stdout

    def test_it_updates_its_clone_quietly(self):
        self.git(self.skill, "commit", "-q", "--allow-empty", "-m", "two")
        self.assertEqual(self.update(), "")
        self.assertEqual(self.git(self.clone, "rev-parse", "HEAD"),
                         self.git(self.skill, "rev-parse", "HEAD"))
        # Where it can't, it says nothing of it.
        self.git(self.clone, "remote", "remove", "origin")
        self.assertEqual(self.update(), "")

    def test_a_project_with_no_copy_of_the_skill(self):
        old = "- **Workflow version:** `1.2.3`, the version applied.\n"
        for written in ("3.1.0", '"3.1.0"', "'3.1.0'  # applied", "  3.1.0"):
            self.put(self.a, "issues/config.yaml", CONFIG.replace("2.12.0", written))
            self.assertEqual(self.update(), self.move("3.1.0"), written)
            # PROJECT.md, if it is still there, says nothing any more.
            self.put(self.a, "issues/PROJECT.md", old)
        self.put(self.a, "issues/config.yaml", "")
        self.assertEqual(self.update(), self.move("unknown"))
        self.put(self.a, "elsewhere/config.yaml", CONFIG)
        self.assertEqual(self.update(ISSUES_DIR="elsewhere"), self.move("2.12.0"))

    def test_a_project_from_before_config_yaml(self):
        self.put(self.a, "issues/PROJECT.md",
                 "# Settings\n\n- **Workflow version:** `2.12.0`, the version applied.\n")
        self.assertEqual(self.update(), self.move("2.12.0"))
        self.put(self.a, "issues/PROJECT.md", "# Settings\n")
        self.assertEqual(self.update(), self.move("unknown"))

    def test_a_project_with_its_copy(self):
        self.put(self.a, "issues/config.yaml", CONFIG)
        self.put(self.a, COPY + "/SKILL.md", "# A skill\n")
        self.assertEqual(self.update(), self.GO)

    def test_nothing_elsewhere(self):
        self.assertEqual(self.update(), "")
        self.put(self.a, "issues/notes.md", "another kind of issues\n")
        self.put(self.a, COPY + "/SKILL.md", "# A skill\n")
        self.assertEqual(self.update(), "")


# A stand-in for entr: it writes its arguments (each ending in a NUL), its
# standard input, and how many times it has run, to files in $ENTR_LOG, and
# exits with the status $ENTR_EXITS gives for that run (the first word for the
# first run, ...), or 0.
FAKE_ENTR = """#!/bin/sh
n=$(cat "$ENTR_LOG/count" 2>/dev/null || echo 0)
n=$((n + 1))
echo "$n" > "$ENTR_LOG/count"
printf '%s\\0' "$@" > "$ENTR_LOG/args"
cat > "$ENTR_LOG/stdin"
set -- $ENTR_EXITS 0 0 0
shift $((n - 1))
exit "$1"
"""


class Watch(Case):
    """watch.sh, the loop of `make watch`, run with a stand-in for entr that
    records what it was given and ends the loop."""

    def setUp(self):
        super().setUp()
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.log = os.path.join(self.root, "log")
        os.mkdir(self.log)
        self.bin = os.path.join(self.root, "bin")
        os.mkdir(self.bin)
        entr = os.path.join(self.bin, "entr")
        with open(entr, "w") as f:
            f.write(FAKE_ENTR)
        os.chmod(entr, 0o755)

    def env(self, path=None, **variables):
        env = {k: v for k, v in os.environ.items() if k not in ("COLUMNS", "ISSUES_DIR")}
        env["PATH"] = path if path is not None else self.bin + os.pathsep + env["PATH"]
        env["ENTR_LOG"] = self.log
        env.update(variables)
        return env

    def watch(self, *args, script=WATCH, cwd=None, **options):
        # sh by its full path: the test without entr runs it with a PATH of its own.
        return subprocess.run([SH, script, *args], capture_output=True, text=True,
                              cwd=cwd, env=self.env(**options), timeout=20)

    def project(self, directory):
        """An issues directory with TODO.md, two issues, and a file that
        isn't an issue; the files entr should be given."""
        self.write("config.yaml", CONFIG, directory=directory)
        self.write("ME.md", "david\n", directory=directory)
        self.write("TODO.md", "# TODO\n", directory=directory)
        self.write("open/david/a-thing.md", issue_text("a-thing"), directory=directory)
        self.write("open/unassigned/b-thing.md",
                   issue_text("b-thing", assigned="", status="Ready for Owner"),
                   directory=directory)
        self.write("open/david/notes.txt", "not an issue\n", directory=directory)
        return sorted(os.path.join(directory, relative) for relative in (
            "TODO.md", "config.yaml", "ME.md", "open/david/a-thing.md",
            "open/unassigned/b-thing.md"))

    def logged(self, name):
        with open(os.path.join(self.log, name)) as f:
            return f.read()

    def given(self, directory, files, script=WATCH):
        """entr was run once, on exactly these files, with the list of the
        issues.py beside the script as its command; that command prints the
        list."""
        self.assertEqual(self.logged("count"), "1\n")
        self.assertEqual(sorted(self.logged("stdin").splitlines()), files)
        args = self.logged("args").split("\0")[:-1]
        self.assertEqual(args[:-1], ["-n", "-a", "-d", "-c", "-c", "-s"])
        issues_py = os.path.join(os.path.dirname(script), "issues.py")
        self.assertEqual(shlex.split(args[-1]),
                         ["python3", issues_py, "--dir", directory, "list", "--color",
                          "--reverse"])
        listed = subprocess.run(["sh", "-c", args[-1]], capture_output=True, text=True,
                                env=self.env(), timeout=20)
        self.assertEqual(listed.returncode, 0, listed.stdout + listed.stderr)
        self.assertIn("a-thing", listed.stdout)
        self.assertIn("b-thing", listed.stdout)

    def test_the_script_parses(self):
        result = subprocess.run(["sh", "-n", WATCH], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_with_dir(self):
        files = self.project(self.dir)
        result = self.watch("--dir", self.dir)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.given(self.dir, files)

    def test_with_issues_dir(self):
        files = self.project(self.dir)
        result = self.watch(ISSUES_DIR=self.dir)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.given(self.dir, files)

    def test_with_a_file_missing(self):
        files = self.project(self.dir)
        for name in ("config.yaml", "ME.md"):
            os.remove(self.path(name))
            files.remove(self.path(name))
        self.assertEqual(self.watch("--dir", self.dir).returncode, 0)
        self.assertEqual(sorted(self.logged("stdin").splitlines()), files)

    def test_issues_in_the_working_directory(self):
        directory = os.path.join(self.root, "issues")
        self.project(directory)
        result = self.watch(cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(sorted(self.logged("stdin").splitlines()), sorted(
            os.path.join("issues", relative) for relative in (
                "TODO.md", "config.yaml", "ME.md", "open/david/a-thing.md",
                "open/unassigned/b-thing.md")))
        command = self.logged("args").split("\0")[-2]
        self.assertEqual(shlex.split(command)[2:4], ["--dir", "issues"])

    def test_paths_with_spaces_and_quotes(self):
        # The issues directory, and the skill's own folder, are both awkward.
        skill = os.path.join(self.root, "the skill's copy")
        os.mkdir(skill)
        shutil.copy(WATCH, skill)
        shutil.copy(SCRIPT, skill)
        script = os.path.join(skill, "watch.sh")
        directory = os.path.join(self.root, "my 'issues' here")
        files = self.project(directory)
        result = self.watch("--dir", directory, script=script)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.given(directory, files, script=script)

    def test_an_issue_comes_or_goes_and_the_loop_starts_again(self):
        self.project(self.dir)
        result = self.watch("--dir", self.dir, ENTR_EXITS="1 2")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.logged("count"), "3\n")

    def test_without_entr(self):
        # A PATH of the programs the script could use, but not entr.
        tools = os.path.join(self.root, "tools")
        os.mkdir(tools)
        for name in ("dirname", "sed", "find", "python3", "sleep", "cat"):
            found = shutil.which(name)
            self.assertIsNotNone(found, name)
            os.symlink(found, os.path.join(tools, name))
        self.project(self.dir)
        result = self.watch("--dir", self.dir, path=tools)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("entr isn't installed", result.stderr)
        self.assertIn("https://eradman.com/entrproject/", result.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.log, "count")))

    def test_a_bad_argument(self):
        for args in (["--old"], ["--dir"], ["--dir", self.dir, "more"], ["x", "y"]):
            result = self.watch(*args)
            self.assertEqual(result.returncode, 2, args)
            self.assertEqual(result.stderr, "usage: watch.sh [--dir DIR]\n")
        self.assertFalse(os.path.exists(os.path.join(self.log, "count")))

    def test_the_makefile_runs_it(self):
        with open(MAKEFILE) as f:
            text = f.read()
        self.assertIn("\nISSUES_SKILL = skills/darais-issues-workflow-project\n", text)
        self.assertIn("\nISSUES_PY = python3 $(ISSUES_SKILL)/issues.py\n", text)
        self.assertIn("\nwatch:\n\t@sh $(ISSUES_SKILL)/watch.sh\n\n", text)


@unittest.skipUnless(shutil.which("make"), "no make")
class MakeIssues(unittest.TestCase):
    """The Makefile's targets for the issues, as `make -n` shows them."""

    def commands(self, target):
        result = subprocess.run(["make", "-s", "-n", "-f", MAKEFILE, target],
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout.splitlines()

    def test_issues_push_commits_everything_then_pushes(self):
        commands = self.commands("issues-push")
        self.assertEqual(commands[0],
                         "python3 skills/darais-issues-workflow-project/issues.py commit")
        self.assertIn("git -C issues push origin issues $mocks;", commands[-1])

    def test_issues_pull(self):
        # The pull, then the fetch of the mocks, then what brings them into the folders.
        commands = "\n".join(self.commands("issues-pull"))
        places = [commands.index(command) for command in [
            "git -C issues pull --rebase --autostash origin issues ",
            "git -C issues fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*' ",
            "python3 skills/darais-issues-workflow-project/issues.py mocks;"]]
        self.assertEqual(places, sorted(places))

    def test_issues_log(self):
        self.assertEqual(self.commands("issues-log"),
                         ["python3 skills/darais-issues-workflow-project/issues.py log --color"])

    def test_skill_update(self):
        self.assertEqual(self.commands("skill-update"), [
            "python3 skills/darais-issues-workflow-project/issues.py skill take --fetch"])


@needs_git
@unittest.skipUnless(shutil.which("make"), "no make")
class MakePullAndPush(SetupCase):
    """The Makefile's pull and push of the issues, run in checkouts of a
    project, with the project skill's folder as the skill's."""

    def make(self, checkout, target, fails=False):
        result = subprocess.run(["make", "-f", MAKEFILE, target,
                                 f"ISSUES_SKILL={shlex.quote(os.path.dirname(SCRIPT))}"],
                                cwd=checkout, env=self.env, capture_output=True, text=True,
                                timeout=20)
        (self.assertNotEqual if fails else self.assertEqual)(
            result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_with_an_origin(self):
        self.seed("issues", self.ISSUES)
        a, b = self.checkout("a"), self.checkout("b")
        for checkout, me in ((a, "david"), (b, "will")):
            self.setup(checkout)
            self.put(checkout, "issues/ME.md", me + "\n")
        self.put(a, "issues/open/david/new.md", issue_text("new"))
        self.assertNotIn("nothing to", self.make(a, "issues-push"))
        self.assertEqual(self.git(self.remote, "log", "-1", "--format=%s", "issues").strip(),
                         "David's changes: new")
        self.assertNotIn("nothing to", self.make(b, "issues-pull"))
        self.assertEqual(self.get(b, "issues/open/david/new.md"), issue_text("new"))
        # With no mocks, only the branch was pushed.
        self.assertEqual(self.mocks_of_the_remote(), [])

    def mocks_of_the_remote(self):
        return self.git(self.remote, "for-each-ref", "--format=%(refname)", "refs/mocks").split()

    def test_the_mocks_go_along(self):
        self.seed("issues", self.ISSUES)
        a, b = self.checkout("a"), self.checkout("b")
        for checkout, me in ((a, "david"), (b, "will")):
            self.setup(checkout)
            self.put(checkout, "issues/ME.md", me + "\n")
        self.put(a, "issues/open/david/new.md", issue_text("new"))
        self.put(a, "issues/mocks/new/page.html", "<p>a page</p>\n")
        self.put(a, "issues/mocks/y/deeper/more.txt", "more\n")
        self.make(a, "issues-push")
        self.assertEqual(self.mocks_of_the_remote(), ["refs/mocks/new", "refs/mocks/y"])
        self.assertIn("y: updated to ", self.make(b, "issues-pull"))
        self.assertEqual(self.get(b, "issues/mocks/new/page.html"), "<p>a page</p>\n")
        self.assertEqual(self.get(b, "issues/mocks/y/deeper/more.txt"), "more\n")
        # A closed issue's go, and the pull says which deletion is left.
        self.issues_py(a, "close", "y")
        self.make(a, "issues-push")
        self.assertIn("    git push origin --delete refs/mocks/y\n", self.make(b, "issues-pull"))
        self.assertFalse(os.path.exists(os.path.join(b, "issues/mocks/y")))
        self.assertTrue(os.path.exists(os.path.join(b, "issues/mocks/new")))

    def test_with_no_origin(self):
        a = self.checkout("a")
        self.setup(a, "--new", "--no-remote")
        issues = os.path.join(a, "issues")
        self.put(issues, "config.yaml", CONFIG)
        self.put(issues, "ME.md", "david\n")
        self.put(issues, "open/david/new.md", issue_text("new"))
        self.put(issues, "mocks/new/page.html", "<p>a page</p>\n")
        self.assertEqual(self.make(a, "issues-pull"),
                         "issues has no `origin`: nothing to pull\n")
        # The push still commits.
        self.assertEqual(self.make(a, "issues-push").splitlines()[-1],
                         "issues has no `origin`: nothing to push")
        self.assertEqual(self.git(issues, "status", "--porcelain"), "")
        self.assertEqual(self.git(issues, "log", "-1", "--format=%s").strip(),
                         "David's changes: config.yaml, new")
        self.assertEqual(self.branches(self.remote), ["main"])
        self.assertEqual(self.git(issues, "for-each-ref", "refs/mocks"), "")

    def test_with_no_issues_directory_the_pull_fails(self):
        # Not taken for one that has no origin.
        self.assertNotIn("nothing to pull", self.make(self.checkout("a"), "issues-pull",
                                                      fails=True))


if __name__ == "__main__":
    unittest.main()

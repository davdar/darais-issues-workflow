Assigned: David

# watch-section-headers: section headers in the list that `make watch` shows

## Claude, 2026-12-30 16:58: the request, what is there now, and three questions

### The request

David, in `TODO.md` (2026-12-30):

> I want to implement some improvements to the script behind `make watch`.
>
> I want "section headers" for each of the "sections" in the output. Right now
> there are newlines between sections, and I want to replace that newline with a
> section header... Some headers for the sections could be:
>
> - Blocked on Me
> - My Issues
> - Unassigned
> - Other People's Issues
>
> and I want them to appear in that order (the first sections appearing "at the
> bottom"...)
>
> I want the header to be light text on dark background when the terminal is
> light themed, and the inverse when the terminal is dark themed, if possible.
> (Does the output even support dark themed terminals??)
>
> Also, as part of this issue, I want "Blocked on Me" to be highlighted with a
> light yellow highlight background.

### What is there now

`make watch` runs `watch.sh`, which prints `issues.py list --color --reverse` again at every
change. The list is made by `show_list` in `issues.py`: every file gets a group, the groups
are printed in order with a blank line between them, and `--reverse` prints the lines last
first. Today's groups, and where each would go:

| Today (top to bottom, `list`) | Group | New header            | New place (top to bottom) |
|-------------------------------|-------|-----------------------|---------------------------|
| unassigned                    | 0     | Unassigned            | third                     |
| mine, `TODO` first            | 1     | My Issues             | second                    |
| other people's that need me   | 2     | Blocked on Me         | first                     |
| other people's, the rest      | 3     | Other People's Issues | fourth                    |

`make watch` prints that last first, so "Blocked on Me" is at the bottom of the window, with
"My Issues" above it, as asked.

### The two things asked about terminals

- **Light on dark in a light terminal, and the inverse in a dark one: yes, and with no
  detection.** A terminal has a "reverse video" mode (the ANSI code 7), which swaps its own
  text and background colors. So a header printed in it is light on dark in a light theme
  and dark on light in a dark one, by itself. Finding out the theme instead would mean asking
  the terminal for its background color, which not every terminal answers, and which is
  awkward under `entr`.
- **Does the output support dark terminals? Mostly, by construction; I haven't looked at
  one.** The statuses use the 8 standard ANSI colors, in bold, and never set a background, so
  a dark theme shows them in its own versions of those colors, which a theme picks to be
  readable on its background. One status is off: "Paused" is ANSI white, chosen because a
  light theme shows it as a light gray that recedes. A dark theme shows it as bold white,
  the most prominent text of the list. This is from how the codes work, not from a test in a
  dark terminal.

### The plan, unless the answers change it

- **Headers:** a section that has lines gets a header above them (in `make watch` too, where
  the lines are reversed: the header stays on top of its section). A section with no lines
  gets no header. No blank lines are left.
- **With `--color`,** a header is its text in reverse video, padded with spaces to the
  terminal's width, so that it reads as a bar. Without `--color` (an Agent reading the list,
  or a pipe), it is a plain line that no issue's line can be taken for: `== My Issues ==`.
- **The yellow** is black text on a fixed light yellow (the 256-color code 229), not the
  theme's own yellow: a theme's yellow is often dark (olive or orange), and light yellow
  under a dark theme's light text can't be read, so the text color is set with it.
- **`list --mine`** stays as it is: this person's files, `TODO` first, with no header. It is
  an Agent's triage, and has one section.
- **Where it changes:** `issues.py` (`show_list`, its usage text) and `test_issues.py`; the
  descriptions of the list in `SKILL.md` ("The script, and locks") and `README.md`
  ("Watching the issues"); the comment of `watch.sh`; and an entry under "Unreleased" in
  `CHANGELOG.md`. `watch.sh`'s loop doesn't change.

### Questions

1. **What is in "Blocked on Me"?** Two readings:
   - **(a) Today's group, renamed:** other people's issues whose empty response block names
     you. In a project with one person it is always empty, so the header never shows there.
   - **(b) Everything that waits for you:** those, and your own issues that are "Ready for
     Owner", or "Ready for Agent" with an empty response block for you ("awaiting
     response"). "My Issues" then has the rest of yours: `TODO` (always, whatever its box:
     "Ready for Owner" is where it rests), and those "Ready for Agent", "Agent Working",
     "Owner Blocked", "Agent Blocked" and "Paused".

   I recommend (b), though it goes past what you wrote: what waits for you is the question
   the watch answers, and with (a) the section, and its yellow, would show in none of your
   one-person projects.
2. **What gets the light yellow?** The header of "Blocked on Me" alone (the other headers in
   reverse video), or every line of that section? I recommend the header alone: a line's
   status is already in a color, and green, red and above all "Paused"'s gray read poorly on
   yellow.
3. **"Paused" in a dark terminal:** shall this issue fix it too? It would become "bright
   black" (the ANSI code 90), which is a gray in light and dark themes alike, in place of
   white. I recommend yes; it is a line of code. (A few themes, Solarized Dark among them,
   show bright black nearly as their background. If you use one, say so.)

---------------------------------------------
RESPONSE FROM DAVID

> ### Questions
> 
> 1. **What is in "Blocked on Me"?** Two readings:
>    - **(a) Today's group, renamed:** other people's issues whose empty response block names
>      you. In a project with one person it is always empty, so the header never shows there.
>    - **(b) Everything that waits for you:** those, and your own issues that are "Ready for
>      Owner", or "Ready for Agent" with an empty response block for you ("awaiting
>      response"). "My Issues" then has the rest of yours: `TODO` (always, whatever its box:
>      "Ready for Owner" is where it rests), and those "Ready for Agent", "Agent Working",
>      "Owner Blocked", "Agent Blocked" and "Paused".
> 
>    I recommend (b), though it goes past what you wrote: what waits for you is the question
>    the watch answers, and with (a) the section, and its yellow, would show in none of your
>    one-person projects.

I want (a). Unblocking other collaborators blocked on you is the top priority in
a collaboration.

> 2. **What gets the light yellow?** The header of "Blocked on Me" alone (the other headers in
>    reverse video), or every line of that section? I recommend the header alone: a line's
>    status is already in a color, and green, red and above all "Paused"'s gray read poorly on
>    yellow.

I just want the light yellow on every line in the Blocked on Me section... and
not on the section header.

> 3. **"Paused" in a dark terminal:** shall this issue fix it too? It would become "bright
>    black" (the ANSI code 90), which is a gray in light and dark themes alike, in place of
>    white. I recommend yes; it is a line of code. (A few themes, Solarized Dark among them,
>    show bright black nearly as their background. If you use one, say so.)

Yes, go for it.

---------------------------------------------

## Claude, 2026-12-30 17:20: built as answered

Built on `issue/watch-section-headers`, by a subagent, with one correction that I asked for
after reading the diff (a sentence of the changelog gave the wrong reason for the gray).

### What was built

- **"Blocked on Me" is today's group, renamed** (your answer 1): other people's issues whose
  empty response block names you. No issue changed section; the sections are printed in the
  order you gave, each under its header, with no blank lines. A section with no lines has no
  header.
- **The yellow is on every line of "Blocked on Me", and not on its header** (your answer 2):
  black text on a fixed light yellow, across the window. A line's status keeps its own color.
- **"Paused" is ANSI bright black** (your answer 3), and so is the `…` of a line that was
  cut, in `list` and in `log`.
- **The headers** are bars in reverse video with `--color`, and the line `== My Issues ==`
  without. `--reverse`, which `make watch` uses, prints the sections last first, each header
  still above its lines.
- **`list --mine`** prints what it did, with no header: an Agent's triage is unchanged.

The plain list, of a sample directory with two people (yours is David's checkout):

    == Blocked on Me ==
    names       Will   Owner Blocked    Owner Blocked On: a name from David  [...]  needs you
    review-api  Will   Owner Blocked    Owner Blocked On: review from David  needs you
    == My Issues ==
    TODO        -      Ready for Owner
    printer     David  Ready for Owner
    parser      David  Ready for Agent
    speed       David  Agent Working
    waits       David  Agent Blocked    Agent Blocked On: parser
    later       David  Paused
    == Unassigned ==
    idea        -      Ready for Owner
    == Other People's Issues ==
    docs        Will   Ready for Owner
    cache       Will   Agent Working

### Three things I decided, that you didn't answer

- **Without `ME.md`** nothing is anyone's, so the list has two sections, "Unassigned" and
  "Everyone's Issues" ("Other People's Issues" would be wrong of a checkout that doesn't know
  whose it is).
- **The headers and the new order are in every `list`,** not only in `make watch`: `make
  status` has them too, and an Agent that reads the plain list sees the `== ... ==` lines.
- **A header and a yellow line reach across the window,** padded with spaces to its width.

### What I can't check from here

- **How it looks.** I checked the escape codes, not a screen: the sandbox has no terminal to
  look at. The samples below are for that, in a light theme and a dark one.
- **A status on the yellow.** "Owner Blocked" (red) is what a line of "Blocked on Me" nearly
  always has, since an issue that waits for your answer is "Owner Blocked" by `issues.py
  ask`. The one most likely to read poorly is "Agent Working" (ANSI yellow, on light
  yellow), which such a line has only if its Owner ticks the box by hand.

### As it was, and still is

An unassigned issue whose empty response block names you is marked "needs you", but stays
under "Unassigned", without the yellow: the groups were so before, and your answer 1 keeps
them. Say if it should move to "Blocked on Me"; that would be a separate, small issue.

### In the history

The commits between `010e666` and `14da874` fail one test (of the list after a migration,
which held the old order), which `53a1179` updates. The branch's last commit passes all of
them. Pushed commits aren't rewritten, so this stays.

## Merge request

### What the branch changes

`issues.py list`: four sections under headers, "Blocked on Me" first and on light yellow,
"Paused" in a gray for every theme; with the tests, the documents (`SKILL.md`, `README.md`,
the comment of `watch.sh`) and the entry under `## Unreleased` in `CHANGELOG.md`. No version
number is set.

Its commits (`git log --oneline dev..issue/watch-section-headers`):

    1039c12 Changelog: the right reason for the gray of "Paused"
    53a1179 The test of the list after a migration: the sections and their headers
    14da874 The documents: the list's sections, their headers and the yellow
    1d9ef56 list --color: the lines of "Blocked on Me" in black on light yellow
    010e666 list: four sections, each under a header, what is blocked on me first
    23908cb "Paused" and the ellipsis in bright black, a gray in every theme

Its files (`git diff --stat dev...issue/watch-section-headers`):

    CHANGELOG.md   |  55 +++++++++++++++
    README.md      |  24 ++++---
    SKILL.md       |  38 +++++++----
    issues.py      | 118 +++++++++++++++++++++-----------
    test_issues.py | 209 +++++++++++++++++++++++++++++++++++++++++----------------
    watch.sh       |   5 +-
    6 files changed, 327 insertions(+), 122 deletions(-)

### The full checks

`full-checks.sh watch-section-headers`, on `1039c12`: `PASS tests` (`Ran 201 tests in
37.149s`, `OK (skipped=1)`; 196 on `dev`). The one skipped is the old test that needs a pty,
which the sandbox doesn't give. `dev` hasn't moved since the branch was made, so `1039c12`
is the commit that `dev` would become, if this merges before `own-repos-and-remotes`.

Both branches add a section `## Unreleased` at the top of `CHANGELOG.md`. So whichever
merges second first has `dev` merged into it, with a conflict there that is mechanical (both
entries are kept), and its checks run again.

### To look at it

In `issues/mocks/watch-section-headers/`, all made from the commit `1039c12`, by its
`issues.py` on a sample directory:

| Copy                  | What it is                                                     |
|-----------------------|----------------------------------------------------------------|
| `watch-color-80.txt`  | what `make watch` prints, 80 columns wide: `list --color       |
|                       | --reverse`                                                     |
| `watch-color-60.txt`  | the same, 60 columns wide, so that lines are cut               |
| `status-color-80.txt` | what `make status` prints, 80 columns wide: `list --color`     |
| `list.txt`            | the plain list, as quoted above                                |
| `list-reverse.txt`    | the plain list, last first                                     |
| `branch.diff`         | the whole change: `git diff dev...1039c12`                     |

The three colored ones have the escape codes in them: `cat` shows them as your terminal
would, in a window at least as wide as the file's number:

    cat issues/mocks/watch-section-headers/watch-color-80.txt

The branch is `issue/watch-section-headers`, pushed.

Answer "merge" to merge it into `dev`, or say what should change first: the colors, above
all, are yours to judge on a screen.

---------------------------------------------
RESPONSE FROM DAVID

This looks good. Please merge, upstream to release, and then close this issue.

---------------------------------------------

## Claude, 2026-12-30 17:44: merged, released as 2.11.0, and closed

- **`dev` merged into the branch first,** since `dev` had moved (the release of 2.10.0): by
  a subagent, as the merge commit `cbf4ff6`. Only `CHANGELOG.md` conflicted, mechanically:
  this issue's "Unreleased" went above 2.10.0's entry, both kept whole. The full checks ran
  again on `cbf4ff6`: `PASS tests` (`Ran 215 tests`, `OK (skipped=1)`, the skipped one the
  old pty test).
- **Merged into `dev`:** `dev` moved to `cbf4ff6` by a fast-forward, and was pushed.
- **Released as 2.11.0,** as `CLAUDE.md`, "Releases", says: a minor version, since what a
  script prints changes and nothing is to migrate. The release commit, on `dev`, is
  `8fd75ea` ("2.11.0: the list's sections under headers, what is blocked on me first"): the
  changelog's "Unreleased" is "2.11.0 (2026-12-30)", and the version is set in `SKILL.md`
  and `PROJECT.template.md`. Part one of `COLLABORATION.template.md` didn't change, so its
  first line keeps 2.10.0. The tests pass at that commit (`Ran 215 tests`, `OK
  (skipped=1)`). `main` moved to `8fd75ea` by a fast-forward, on `origin` and here.
- **What you'll see, and when:** `make watch` runs the skill in `~/.claude/skills/`, which
  the hook pulls when a session starts. So the headers show after your next session start,
  or after a `git pull` in that folder.
- **Closed,** as asked: the branch `issue/watch-section-headers` is deleted here and on
  `origin`, with its checks checkout and its copies in `mocks/`.

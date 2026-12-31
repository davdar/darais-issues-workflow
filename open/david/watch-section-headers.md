[ ] Ready for Owner
[x] Ready for Agent
[ ] Agent Working
[ ] Owner Blocked
[ ] Agent Blocked
[ ] Paused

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

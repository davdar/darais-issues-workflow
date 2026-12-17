# Watching a project's issues (README.md, "Watching the issues"): copy this
# file to the project's root, or its targets into the project's Makefile, and
# change issues.py's path, below, if the skill isn't in ~/.claude/skills.
ISSUES_PY = python3 ~/.claude/skills/darais-issues-workflow/issues.py

# The issues, one line each, grouped by whose they are, and sorted and
# highlighted by status. It reads local files only: it never fetches or pulls.
.PHONY: status
status:
	@$(ISSUES_PY) list --color

# The list again whenever an issue file changes, with entr
# (https://eradman.com/entrproject/), and whenever the terminal changes size,
# since the list is cut to the terminal's width.
#
# - The list is printed last first (`list --reverse`): a terminal shows the
#   end of what is printed, and nothing a program prints scrolls it back. So
#   of a list longer than the terminal, the top is in view, at the bottom of
#   the window: TODO.md and the issues that wait for you. Scroll up for the
#   rest.
# - A file changes: entr prints the list again. With `-a` that holds for a
#   change that comes while the list is being printed, too: without it entr
#   drops such a change, so of two changes a few hundredths of a second
#   apart, as when an agent runs two commands in a row, the second could go
#   unseen, and the list stayed wrong until the next change. (`-a` would loop
#   if the command changed a watched file. The list only reads them.)
# - An issue comes or goes: entr exits when a watched file is removed (status
#   1: an issue closed, so moved to closed/, or assigned, so moved to another
#   folder) or a file is added to a watched directory (status 2: a new
#   issue), so the loop starts it again with the new list of files. The files
#   are TODO.md, PROJECT.md and ME.md, which the list reads, and the issues in
#   every folder of open/. (A person's first issue, in a folder that didn't
#   exist, shows at the next change of any watched file.)
# - The terminal changes size: entr doesn't watch for that, so the shell does.
#   entr runs in the background while the shell waits for it. On SIGWINCH the
#   shell's trap sets r and stops entr, and the loop starts it again, which
#   prints the list at the new width. The second `wait` collects the stopped
#   entr, since the first returned early, for the signal.
# - Ctrl-C ends it: a background command ignores SIGINT in a shell without
#   job control, so the shell's trap stops entr and exits.
# - Any other exit of entr (an error, or entr not installed) ends the loop.
.PHONY: watch
watch:
	@trap 'r=1; kill $$p 2>/dev/null' WINCH; \
	trap 'kill $$p 2>/dev/null; exit 0' INT TERM; \
	while true; do \
	  r=0; \
	  find issues/TODO.md issues/PROJECT.md issues/ME.md issues/open -name '*.md' \
	    2>/dev/null | entr -n -a -d -c -c -s "$(ISSUES_PY) list --color --reverse" & p=$$!; \
	  wait $$p; s=$$?; \
	  if [ $$r = 1 ]; then wait $$p; continue; fi; \
	  case $$s in 1|2) sleep 0.2 ;; *) break ;; esac; \
	done

# The pull and the push of the issues, for a person: the issues directory is
# a clone of the project's `issues` branch (SKILL.md, "Where the issues
# live"). The pull sets aside what isn't committed and puts it back. (An
# agent in a sandbox runs these as plain commands of its own instead.)
.PHONY: issues-pull issues-push
issues-pull:
	@git -C issues pull --rebase --autostash origin issues
issues-push:
	@git -C issues push origin issues

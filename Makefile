# Watching a project's issues (README.md, "Watching the issues"): copy this
# file to the project's root, or its targets into the project's Makefile, and
# change issues.py's path, below, if the skill isn't in ~/.claude/skills.
ISSUES_PY = python3 ~/.claude/skills/darais-issues-workflow/issues.py

# The issues, one line each, grouped by whose they are, and sorted and
# highlighted by status. It reads local files only: it never fetches or pulls.
.PHONY: status
status:
	@$(ISSUES_PY) list --color

# The same, cut to the terminal's height, so that the top of a list longer
# than the terminal stays on the screen (its last line says how many more
# there are). `make watch` prints this; `make status` has the whole list.
.PHONY: watch-list
watch-list:
	@$(ISSUES_PY) list --color --fit

# How often `make watch` prints the list even when it saw no change, in
# seconds (`make watch WATCH_REFRESH=10`).
WATCH_REFRESH = 60

# `make watch-list` again whenever an issue file changes, with entr
# (https://eradman.com/entrproject/), whenever the terminal changes size,
# since the list is cut to the terminal's size, and once a minute anyway.
#
# - A file changes: entr runs `make watch-list` again.
# - An issue comes or goes: entr exits when a watched file is removed (status
#   1: an issue closed, so moved to closed/, or assigned, so moved to another
#   folder) or a file is added to a watched directory (status 2: a new
#   issue), so the loop starts it again with the new list of files. The files
#   are TODO.md, PROJECT.md and ME.md, which the list reads, and the issues in
#   every folder of open/. (A person's first issue, in a folder that didn't
#   exist, shows at the next refresh.)
# - Once a minute: entr misses some changes. While it prints the list it sees
#   nothing, so of two changes a few hundredths of a second apart, as when an
#   agent runs two commands in a row, the second can go unseen, and the list
#   would stay wrong until the next change. So a file of the watch's own, in
#   a temporary folder, is among the watched ones, and a second shell writes
#   the time to it every WATCH_REFRESH seconds. (It writes, since entr takes
#   no notice of `touch`: of a file's attributes, only a change of its mode
#   counts. And the file is the watch's own, not TODO.md: an editor that has
#   TODO.md open would say, each minute, that it changed on the disk.)
# - The terminal changes size: entr doesn't watch for that, so the shell does.
#   entr runs in the background while the shell waits for it. On SIGWINCH the
#   shell's trap sets r and stops entr, and the loop starts it again, which
#   prints the list at the new size. The second `wait` collects the stopped
#   entr, since the first returned early, for the signal.
# - Ctrl-C ends it: a background command ignores SIGINT in a shell without
#   job control, so the shell's trap stops entr and the second shell (and
#   that shell's `sleep`, first, which would outlive it), removes the
#   temporary folder, and exits.
# - Any other exit of entr (an error, or entr not installed) ends the loop,
#   with the same tidying up.
.PHONY: watch
watch:
	@d=$$(mktemp -d "$${TMPDIR:-/tmp}/issues-watch.XXXXXX") || exit 1; \
	t="$$d/tick"; : > "$$t"; p=; \
	sh -c 'while sleep "$$1"; do date > "$$0"; done' "$$t" $(WATCH_REFRESH) & k=$$!; \
	tidy() { pkill -P $$k 2>/dev/null; kill $$k $$p 2>/dev/null; rm -f "$$t"; rmdir "$$d"; }; \
	trap 'r=1; kill $$p 2>/dev/null' WINCH; \
	trap 'tidy; exit 0' INT TERM HUP; \
	while true; do \
	  r=0; \
	  { echo "$$t"; \
	    find issues/TODO.md issues/PROJECT.md issues/ME.md issues/open -name '*.md' \
	      2>/dev/null; } | entr -n -d -c -c -s "make watch-list" & p=$$!; \
	  wait $$p; s=$$?; \
	  if [ $$r = 1 ]; then wait $$p; continue; fi; \
	  case $$s in 1|2) sleep 0.2 ;; *) break ;; esac; \
	done; tidy

# The pull and the push of the issues, for a person: the issues directory is
# a clone of the project's `issues` branch (SKILL.md, "Where the issues
# live"). The pull sets aside what isn't committed and puts it back. (An
# agent in a sandbox runs these as plain commands of its own instead.)
.PHONY: issues-pull issues-push
issues-pull:
	@git -C issues pull --rebase --autostash origin issues
issues-push:
	@git -C issues push origin issues

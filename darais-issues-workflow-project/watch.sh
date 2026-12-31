#!/bin/sh
# The list of the issues (`issues.py list`), printed again whenever an issue
# file changes, with entr (https://eradman.com/entrproject/), and whenever the
# terminal changes size, since the list is cut to the terminal's width, until
# Ctrl-C. `make watch` runs it (README.md, beside this script, "Watching the
# issues"); so can a person, from the project's root:
#
#     sh skills/darais-issues-workflow-project/watch.sh [--dir DIR]
#
# The issues directory is found as issues.py finds it: --dir DIR, else the
# environment variable ISSUES_DIR, else `issues` in the working directory. The
# issues.py it runs is the one beside this script.
#
# - The list is printed last first (`list --reverse`): a terminal shows the
#   end of what is printed, and nothing a program prints scrolls it back. So
#   of a list longer than the terminal, the top is in view, at the bottom of
#   the window: the section "Blocked on Me" (other people's issues that wait
#   for you), and above it "My Issues", TODO.md the lowest of its lines. Each
#   section's header is still above its lines. Scroll up for the rest.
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
#   are TODO.md, config.yaml and ME.md, which the list reads, and the issues
#   in every folder of open/. (A person's first issue, in a folder that didn't
#   exist, shows at the next change of any watched file.)
# - The terminal changes size: entr doesn't watch for that, so the shell does.
#   entr runs in the background while the shell waits for it. On SIGWINCH the
#   shell's trap sets r and stops entr, and the loop starts it again, which
#   prints the list at the new width. The second `wait` collects the stopped
#   entr, since the first returned early, for the signal.
# - Ctrl-C ends it: a background command ignores SIGINT in a shell without
#   job control, so the shell's trap stops entr and exits.
# - Any other exit of entr (an error) ends the loop. Without entr installed,
#   the script says so and exits with status 1, before the loop.

usage() { echo "usage: watch.sh [--dir DIR]" >&2; exit 2; }
if [ $# = 2 ] && [ "x$1" = x--dir ]; then dir=$2
elif [ $# = 0 ]; then dir=${ISSUES_DIR-issues}
else usage
fi

command -v entr >/dev/null 2>&1 || {
  echo "watch.sh: entr isn't installed (https://eradman.com/entrproject/)" >&2
  exit 1
}

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)

# A word for the shell that entr -s starts: in single quotes, each ' as '\''.
quote() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }
list="python3 $(quote "$here/issues.py") --dir $(quote "$dir")"
list="$list list --color --reverse"

# The directory's files, as issues.py joins them: an empty DIR is the working
# directory.
at=${dir:+$dir/}

trap 'r=1; kill $p 2>/dev/null' WINCH
trap 'kill $p 2>/dev/null; exit 0' INT TERM
while true; do
  r=0
  find "${at}TODO.md" "${at}config.yaml" "${at}ME.md" "${at}open" \
    \( -name '*.md' -o -name config.yaml \) 2>/dev/null | entr -n -a -d -c -c -s "$list" & p=$!
  wait $p; s=$?
  if [ $r = 1 ]; then wait $p; continue; fi
  case $s in 1|2) sleep 0.2 ;; *) break ;; esac
done

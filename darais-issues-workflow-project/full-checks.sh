#!/bin/sh
# Runs a project's full checks in an issue's checks checkout,
# .worktrees/<issue>-checks, which checkout.sh (beside this file) brings to
# the issue's branch first ("Branches and worktrees" in SKILL.md). Run from
# the root of the project's main checkout:
#
#   sh skills/darais-issues-workflow-project/full-checks.sh <issue>
#
# The steps are the project's: `checks` in config.yaml, in its issues
# directory (issues/, or the ISSUES_DIR environment variable, as for
# issues.py), read from the main checkout, each with
#
#   - name: <name>
#     directory: <directory>
#     run: <command line>
#
# which runs the command line with `sh -c` in that directory of the checks
# checkout ("." for its root). Each step's output goes to
# .worktrees/<issue>-checks.logs/<name>.log; a line per step says whether it
# passed, and the exit status is nonzero if any failed. With no steps, none is
# run, and the status is 0. A config.yaml that can't be read stops this before
# anything is checked out.
set -u
issue=${1:?usage: full-checks.sh <issue>}
here=$(cd "$(dirname "$0")" && pwd)
repo=$(git rev-parse --show-toplevel) || exit 1
issues=${ISSUES_DIR:-issues}
# A line per step: its name, its directory and its command line, with tabs between.
steps=$(python3 "$here/issues.py" --dir "$issues" config checks) || exit 1
sh "$here/checkout.sh" "$issue" || exit 1
w="$repo/.worktrees/$issue-checks"
logs="$w.logs"
mkdir -p "$logs"
status=0
tab=$(printf '\t')
echo "started $(date +%T)"
if [ -z "$steps" ]; then echo "no steps: $issues/config.yaml has no \`checks\`"; fi
# The steps are read from descriptor 3, which no step's command gets: one that reads its
# standard input can't take the steps after it.
while IFS="$tab" read -r name dir run <&3; do
  if [ -z "$name" ]; then continue; fi
  if (cd "$w/$dir" && sh -c "$run") > "$logs/$name.log" 2>&1 3<&-; then
    echo "PASS $name"
  else
    echo "FAIL $name (see $logs/$name.log)"; status=1
  fi
done 3<<STEPS
$steps
STEPS
echo "finished $(date +%T): overall $status"
exit $status

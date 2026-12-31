#!/bin/sh
# What is left of the Claude Code SessionStart hook of before 4.0.0, for the
# people whose ~/.claude/settings.json still runs it. Since 4.0.0 each project
# has its own copy of the skill, which nothing here changes, so the hook has
# nothing to do any more. It still updates this checkout of the skill's
# repository, quietly. Then, in a project that uses the workflow (its issues
# directory has a config.yaml, or the PROJECT.md of before 3.0.0), it prints
# one line, which goes into the session's context: that the hook can go, and,
# in a project that has no copy of the skill yet, that it is still to be moved
# to 4.0.0. It prints nothing in any other directory, so other projects'
# sessions see nothing.
here=$(cd "$(dirname "$0")" && pwd)
git -C "$here" pull --ff-only -q >/dev/null 2>&1
dir=${ISSUES_DIR:-issues}
# The version is in config.yaml; in a project not yet migrated to 3.0.0, in PROJECT.md.
if [ -e "$dir/config.yaml" ]
then project=$(sed -n "s/^workflow-version: *[\"']\{0,1\}\([0-9][0-9.]*\).*/\1/p" \
  "$dir/config.yaml" 2>/dev/null)
elif [ -e "$dir/PROJECT.md" ]
then project=$(sed -n 's/.*Workflow version:\*\* `\([0-9][0-9.]*\)`.*/\1/p' \
  "$dir/PROJECT.md" 2>/dev/null)
else exit 0
fi
if [ -e skills/darais-issues-workflow-project/SKILL.md ]
then echo "darais-issues-workflow: this SessionStart hook is no longer needed since 4.0.0:" \
  "remove it from ~/.claude/settings.json"
else echo "darais-issues-workflow: this project has the workflow of before 4.0.0 (its version" \
  "${project:-unknown}); since 4.0.0 the skill is a copy in the project, and \"make progress" \
  "on issues\" starts the move. This SessionStart hook is no longer needed: remove it from" \
  "~/.claude/settings.json"
fi

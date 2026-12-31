#!/bin/sh
# A Claude Code SessionStart hook (README.md says how to set it up): update
# this checkout of the skill, and print one line, which goes into the
# session's context, with the skill's version and the version the project in
# the current directory has applied. It is an addition to the Agent's own
# update, at the start of every round, which doesn't rely on this one
# ("Keeping this skill current" in SKILL.md). In a checkout whose issues
# directory isn't set up (the branch it is on ignores the folder, the remote
# has a branch `issues`, and the folder is no clone of it), the line says so. It
# prints nothing in any other directory without an issues directory, so
# other projects' sessions see nothing.
here=$(cd "$(dirname "$0")" && pwd)
if git -C "$here" pull --ff-only -q >/dev/null 2>&1
then updated="checkout updated"
else updated="checkout NOT updated (the pull failed: offline, or not a clone?)"
fi
skill=$(sed -n 's/^Version \([0-9][0-9.]*\)\..*/\1/p' "$here/SKILL.md" | head -1)
dir=${ISSUES_DIR:-issues}
# The version is in config.yaml; in a project not yet migrated to 3.0.0, in PROJECT.md.
if [ -e "$dir/config.yaml" ]
then project=$(sed -n "s/^workflow-version: *[\"']\{0,1\}\([0-9][0-9.]*\).*/\1/p" \
  "$dir/config.yaml" 2>/dev/null)
else project=$(sed -n 's/.*Workflow version:\*\* `\([0-9][0-9.]*\)`.*/\1/p' \
  "$dir/PROJECT.md" 2>/dev/null)
fi
if [ -n "$project" ]
then echo "darais-issues-workflow: $updated; skill version $skill, this project's $project"
elif [ ! -e "$dir/.git" ] && git check-ignore -q "$dir/config.yaml" 2>/dev/null \
  && git rev-parse -q --verify refs/remotes/origin/issues >/dev/null 2>&1
then echo "darais-issues-workflow: $updated; skill version $skill; this checkout has no" \
  "clone of the project's \`issues\` branch in $dir/: its person runs" \
  "\`sh $here/issues-setup.sh\` from the project's root (an agent can't)"
fi

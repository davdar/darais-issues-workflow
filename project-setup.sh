#!/bin/sh
# Gives a project its copy of the skill: the folder
# skills/darais-issues-workflow-project, taken from the latest release in the
# skill's repository, and the two symbolic links by which agents find it, in
# .claude/skills/ and .agents/skills/. Run by a person, once per project, from
# the project's root, on its development branch, in their own terminal, from
# their clone of the skill's repository:
#
#   sh <clone>/project-setup.sh [--url <url>]
#
# An agent in a sandbox can't run it: it can't reach an SSH remote, and may not
# write in .claude/skills/.
#
# - --url <url>: the skill's repository; without it, the `origin` of the clone
#   that this script is in. <url> is whatever `git fetch` takes. The copy's file
#   SOURCE records it, and an update uses it where config.yaml has no
#   `skill.url`.
# - A copy that is there already stays as it is: a newer version is taken with
#   `issues.py skill take` (`make skill-update`).
# - A link that is right already is left alone. Anything else in a link's place
#   stops this, before anything is changed.
#
# It commits nothing: what it made is the project's to commit.
set -eu
usage() {
  echo "usage: project-setup.sh [--url <url>]" >&2
  exit 2
}
url=
while [ $# -gt 0 ]; do
  case "$1" in
    --url)
      case "${2:-}" in ""|-*) usage ;; esac
      url=$2
      shift ;;
    *) usage ;;
  esac
  shift
done
here=$(cd "$(dirname "$0")" && pwd)
copy=skills/darais-issues-workflow-project
claude=.claude/skills/darais-issues-workflow-project
agents=.agents/skills/darais-issues-workflow-project
target=../../$copy

if [ ! -e .git ] || ! up=$(git rev-parse --show-cdup 2>/dev/null) || [ -n "$up" ]; then
  echo "not the root of a git repository's checkout: run this from the project's root" >&2
  exit 1
fi
if [ -z "$url" ]; then
  # (A folder that is no clone may be in another repository, whose origin is not the skill's.)
  if [ ! -e "$here/.git" ] || ! url=$(git -C "$here" remote get-url origin 2>/dev/null); then
    echo "$here is no clone with an \`origin\`: give the URL of the skill's repository with" \
      "--url <url>" >&2
    exit 1
  fi
fi
for link in "$claude" "$agents"; do
  if [ -L "$link" ]; then
    to=$(readlink "$link")
    if [ "$to" = "$target" ]; then continue; fi
    what="a link to $to"
  elif [ -d "$link" ]; then what="a folder"
  elif [ -e "$link" ]; then what="a file"
  else continue
  fi
  echo "$link is $what, and not a link to $target: move it away first (nothing was changed)" >&2
  exit 1
done

if [ -e "$copy/SOURCE" ]; then
  echo "$copy is there already: left as it is"
else
  git fetch -q "$url" main || {
    echo "\`git fetch $url main\` failed: nothing was changed" >&2; exit 1; }
  # What it says is left to do is a part of what this script says at its end.
  said=$(python3 "$here/darais-issues-workflow-project/issues.py" skill take FETCH_HEAD \
    --url "$url" --checkout "$copy")
  printf '%s\n' "$said" | sed '/^Left to do/,$d'
fi
for link in "$claude" "$agents"; do
  # (Looked at again: one of the two folders may be a link to the other.)
  if [ -L "$link" ]; then
    echo "$link is there already: left as it is"
  else
    mkdir -p "$(dirname "$link")"
    ln -s "$target" "$link"
    echo "$link is a link to $target"
  fi
done
for path in "$copy" "$claude" "$agents"; do
  if git check-ignore -q "$path" 2>/dev/null; then
    echo "NOTE: git ignores $path, which is meant to be committed: change the project's" \
      ".gitignore" >&2
  fi
done
echo "next: commit these on the development branch, unless they are committed already:"
echo "    git add $copy $claude $agents"
# (A project that is moved from an earlier version has its issues directory already.)
if [ ! -e issues/.git ]; then
  echo "then make the issues directory:"
  echo "    sh $copy/issues-setup.sh"
  echo "(with --new, for a project that is new to the workflow)"
fi

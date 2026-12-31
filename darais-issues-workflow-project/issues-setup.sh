#!/bin/sh
# Makes a checkout's issues directory: a clone of the branch `issues`, the
# project's or that of a repository of its own, in the folder issues/ of the
# project's checkout, which the development branch ignores ("Where the issues
# live" in SKILL.md). Run by a person, once per checkout, from its root (or
# from anywhere in it, by the script's path from there), on the development
# branch, in their own terminal:
#
#   sh skills/darais-issues-workflow-project/issues-setup.sh \
#       [--new] [--from <url> | --no-remote]
#
# An agent in a sandbox can't run it: a sandbox may not create a repository,
# and can't reach an SSH remote.
#
# - No folder yet: the branch is cloned into it.
# - A folder that is no clone yet (a checkout from before the project's issues
#   moved to the branch, or what a pull of that move left of it): it becomes
#   the clone where it stands. Whatever is in it stays: a file that differs
#   from the branch shows as a change, a file the branch lacks as untracked,
#   and the files it lacks are checked out.
# - Already a clone: nothing to do.
# - --new, for a project that has no `issues` branch: the branch is started
#   in the folder, with a .gitignore, config.yaml (the template, with what
#   this script knows of `issues` filled in: the folder, whose repository it
#   is, its remote and its URL; and the skill's URL, from the file SOURCE
#   beside this script), open/unassigned/ and closed/, as one commit, and
#   pushed.
# - --from <url>, for a project whose issues are in a repository of their own:
#   the branch is cloned from there, or, with --new, started here and pushed
#   there. <url> is whatever `git clone` takes.
# - --new --no-remote, for issues in a repository of their own that has no
#   remote: the repository is started in the folder, with no origin, and
#   nothing is pushed. The folder is then the one copy of the issues.
#
# Without --from or --no-remote, the clone's origin is the project's own
# origin; in a project with no remote, the project's repository itself. The
# folder is issues/, or the ISSUES_DIR environment variable, as for issues.py.
set -eu
usage() {
  echo "usage: issues-setup.sh [--new] [--from <url>]" >&2
  echo "       issues-setup.sh --new --no-remote" >&2
  exit 2
}
new=0
from=
remote=1
while [ $# -gt 0 ]; do
  case "$1" in
    --new) new=1 ;;
    --no-remote) remote=0 ;;
    --from)
      case "${2:-}" in ""|-*) usage ;; esac
      from=$2
      shift ;;
    *) usage ;;
  esac
  shift
done
if [ $remote = 0 ] && { [ $new = 0 ] || [ -n "$from" ]; }; then usage; fi
# A folder is named from where the person is, and what follows runs elsewhere.
if [ -d "$from" ]; then from=$(cd "$from" && pwd); fi
here=$(cd "$(dirname "$0")" && pwd)
root=$(git rev-parse --show-toplevel 2>/dev/null) || {
  echo "not in a git repository: run this from the project's checkout" >&2; exit 1; }
cd "$root"
dir=${ISSUES_DIR:-issues}
branch=issues
me() {
  # Who this checkout's person is: asked for when ME.md doesn't say.
  # (Silently, where issues.py can't say: settings still to be filled in, a
  # directory not yet migrated.)
  if [ -f "$dir/config.yaml" ] && [ ! -f "$dir/ME.md" ]; then
    if said=$(python3 "$here/issues.py" --dir "$dir" who 2>&1); then echo "$said"; fi
  fi
}
config() {
  # The template of config.yaml, with what is known here filled in, under its `issues:`. The
  # line for the URL stays, no longer a comment, only where there is one to give. And, under its
  # `skill:`, the URL that SOURCE has, where this script is in a project's copy of the skill.
  skill_url=
  if [ -f "$here/SOURCE" ]; then skill_url=$(sed -n 's/^url: //p' "$here/SOURCE"); fi
  section=
  while IFS= read -r line; do
    case "$line" in [a-z]*) section=${line%%:*} ;; esac
    case "$section$line" in
      "issues  directory: "*) line="  directory: ${dir#"$root"/}" ;;
      "issues  repository: "*)
        if [ $remote = 0 ] || [ -n "$from" ]
        then line="  repository: own"
        else line="  repository: project"
        fi ;;
      "issues  remote: "*)
        if [ $remote = 0 ]; then line="  remote: none"; else line="  remote: origin"; fi ;;
      "issues  # url: "*)
        if [ -z "$from" ]; then continue; fi
        line="  url: $from" ;;
      "skill  url: "*)
        if [ -n "$skill_url" ]; then line="  url: $skill_url"; fi ;;
    esac
    printf '%s\n' "$line"
  done < "$here/config.template.yaml"
}

if [ -e "$dir/.git" ]; then
  on=$(git -C "$dir" symbolic-ref --short HEAD 2>/dev/null) || on="no branch"
  if url=$(git -C "$dir" remote get-url origin 2>/dev/null)
  then echo "$dir is a clone already, on $on, from $url: nothing to do"
  else echo "$dir is a repository already, on $on, with no origin: nothing to do"
  fi
  me
  exit 0
fi
if [ -n "$(git ls-files -- "$dir" | head -1)" ]; then
  echo "$dir is tracked by this branch ($(git symbolic-ref --short HEAD 2>/dev/null \
    || echo 'no branch')): the project's issues haven't moved to a branch \`$branch\` yet" >&2
  echo "(or this checkout hasn't pulled that move, or isn't on the project's development" >&2
  echo "branch). CHANGELOG.md, 2.0.0, has the move." >&2
  exit 1
fi
if [ -n "$from" ]; then url=$from
else url=$(git remote get-url origin 2>/dev/null) || url=$root
fi
# With --no-remote the issues are in no other repository: none is looked at.
if [ $remote = 1 ] \
  && git ls-remote --exit-code --heads "$url" "$branch" > /dev/null 2>&1; then exists=1
else exists=0
fi

if [ $new = 1 ]; then
  if [ $exists = 1 ]; then
    echo "$url has a branch \`$branch\` already: run this without --new, to clone it" >&2
    exit 1
  fi
  mkdir -p "$dir/open/unassigned" "$dir/closed"
  git init -q -b "$branch" "$dir"
  if [ $remote = 1 ]; then git -C "$dir" remote add origin "$url"; fi
  # (.DS_Store, at any depth: macOS's Finder writes one in every folder that it shows.)
  [ -e "$dir/.gitignore" ] \
    || printf '/ME.md\n/TODO.md\n/locks/\n/mocks/\n.DS_Store\n' > "$dir/.gitignore"
  [ -e "$dir/config.yaml" ] || config > "$dir/config.yaml"
  : >> "$dir/open/unassigned/.gitkeep"
  : >> "$dir/closed/.gitkeep"
  git -C "$dir" add .gitignore config.yaml open/unassigned/.gitkeep closed/.gitkeep
  git -C "$dir" commit -q -m "The issues directory, for the Darais Issues Workflow"
  echo "$dir is a new repository, on a new branch \`$branch\`, with its first commit"
  if [ $remote = 0 ]; then
    echo "it has no remote: nothing is pushed, and $dir is the one copy of the issues"
  elif git -C "$dir" push -q -u origin "$branch"; then
    echo "pushed to $url"
  else
    echo "NOT pushed: run \`git -C $dir push -u origin $branch\` when $url can be reached" >&2
  fi
  echo "next: fill in $dir/config.yaml, where it has < and > (the people, the branches, the"
  echo "skill's checkout, the worktrees) and at its end (the full checks), until"
  echo "    python3 $here/issues.py --dir $dir config"
  echo "prints the settings; write your folder name in $dir/ME.md; and commit$(
    [ $remote = 0 ] || echo ' and push') in $dir"
elif [ $exists = 0 ]; then
  echo "no branch \`$branch\` at $url" >&2
  echo "For a project that is new to the workflow, --new starts one. For a project whose" >&2
  echo "issues are still in its development branch, CHANGELOG.md, 2.0.0, has the move." >&2
  if [ -z "$from" ]; then
    echo "For a project whose issues are in a repository of their own, --from <url> clones" >&2
    echo "them: the project's COLLABORATION.md has its URL." >&2
  fi
  exit 1
elif [ ! -e "$dir" ]; then
  git clone -q --single-branch --branch "$branch" "$url" "$dir"
  echo "$dir is a clone of \`$branch\`, from $url"
else
  # In place: a clone with nothing checked out, made beside the folder, gives
  # the folder its .git; `git reset` then reads the branch into the index and
  # leaves every file as it is; and the files the folder lacks are checked
  # out, one by one, so that none that is there is written over.
  temporary="$dir.setup.$$"
  git clone -q --no-checkout --single-branch --branch "$branch" "$url" "$temporary"
  mv "$temporary/.git" "$dir/.git"
  rmdir "$temporary"
  git -C "$dir" reset -q
  git -C "$dir" ls-files -z --deleted | git -C "$dir" checkout-index -z --stdin
  echo "$dir is now a clone of \`$branch\`, from $url; what was in it is kept"
  if [ -n "$(git -C "$dir" status --porcelain)" ]; then
    echo "these differ from the branch (yours: nothing was changed):"
    git -C "$dir" status --short
  fi
fi

if ! git check-ignore -q "$dir/config.yaml"; then
  echo "NOTE: this branch doesn't ignore $dir: add the line /$dir/ to $root/.gitignore," >&2
  echo "or, to keep it out of the project's repository, to $(git rev-parse --git-path \
    info/exclude)" >&2
fi
me

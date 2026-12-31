# Watching a project's issues (README.md, in the project's copy of the skill,
# "Watching the issues"): copy this file to the project's root, or its targets
# into the project's Makefile, and change the folder of the project's copy of
# the skill, ISSUES_SKILL, if it is another one.
ISSUES_SKILL = skills/darais-issues-workflow-project
ISSUES_PY = python3 $(ISSUES_SKILL)/issues.py

# The issues, one line each, grouped by whose they are, and sorted and
# highlighted by status. It reads local files only: it never fetches or pulls.
.PHONY: status
status:
	@$(ISSUES_PY) list --color

# The list again whenever an issue file changes, with entr
# (https://eradman.com/entrproject/), and whenever the terminal changes size,
# printed last first, until Ctrl-C. The skill's watch.sh has the loop, and its
# comment the details.
.PHONY: watch
watch:
	@sh $(ISSUES_SKILL)/watch.sh

# The issues opened and closed, newest first, one line each, with their titles:
# for finding a past issue whose name you've forgotten. Made from the history
# of the issues directory's git repository, so an issue shows once its file is
# committed. Shown in $PAGER, or less.
.PHONY: issues-log
issues-log:
	@$(ISSUES_PY) log --color

# The pull and the push of the issues, for a person: the issues directory is
# a clone of the branch `issues` (SKILL.md, "Where the issues live"). The
# pull sets aside what isn't committed and puts it back. The push
# first commits everything you changed in the issues directory, whatever each
# issue's status (all but the file of an issue an agent has locked, which it
# commits itself), then pushes: so a pause, or a half-written answer, is
# published without waiting for your agent's next round, which starts the
# same way. Both take the issues' mocks along (SKILL.md, "Copies for review"),
# each issue's in a ref of its own: the pull fetches everyone's and updates
# the folders in issues/mocks/, and the push publishes your issues'. Where the
# issues directory's repository has no `origin`, it is the one copy of the
# issues: there is nothing to pull or push, and each says so.
# (An agent in a sandbox runs these as plain commands of its own.)
.PHONY: issues-pull issues-push
issues-pull:
	@if [ -e issues/.git ] && ! git -C issues remote get-url origin > /dev/null 2>&1; \
	then echo 'issues has no `origin`: nothing to pull'; \
	else git -C issues pull --rebase --autostash origin issues \
	&& git -C issues fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*' \
	&& $(ISSUES_PY) mocks; fi
issues-push:
	@$(ISSUES_PY) commit
	@if [ -e issues/.git ] && ! git -C issues remote get-url origin > /dev/null 2>&1; \
	then echo 'issues has no `origin`: nothing to push'; \
	else mocks=$$($(ISSUES_PY) mocks --refs) \
	&& git -C issues push origin issues $$mocks; fi

# A new version of the skill, for a person: it fetches the skill's releases,
# and replaces the project's copy with the latest. It commits nothing, and
# prints what is left to do. (An agent in a sandbox runs the fetch as a plain
# command of its own, then `issues.py skill take FETCH_HEAD`.)
.PHONY: skill-update
skill-update:
	@$(ISSUES_PY) skill take --fetch

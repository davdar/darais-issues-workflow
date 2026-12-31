//! The project's settings: the model's parameters.
//!
//! Today they are `PROJECT.md`'s, in prose (`SKILL.md`, "The project's
//! settings"). They are named here by the keys that the issue `config-yaml`
//! gives them in a `config.yaml`, which is how `PROTOCOL.md`, "The
//! settings", names them too. Only the settings that turn a transition off,
//! or change one, are here. The others
//! (`workflow-version`, `issues.directory`, `issues.url`, `skill.checkout`)
//! name things, and change no transition.

use crate::actors::Person;

/// A project's settings.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Config {
    /// `people`: who works in the project. With one person, no transition
    /// between people can be made: there is no one to ask, and no one else's
    /// issue.
    pub people: Vec<Person>,
    /// `issues`
    pub issues: IssuesSettings,
    /// `development`
    pub development: BranchSettings,
    /// `release`: the development branch's name and remote again, in a
    /// project with no release branch apart.
    pub release: BranchSettings,
    /// `skill`
    pub skill: SkillSettings,
    /// `worktrees`
    pub worktrees: Worktrees,
    /// `checks`
    pub checks: Checks,
}

/// `issues`: where the issues are (`SKILL.md`, "Where the issues live").
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct IssuesSettings {
    /// `issues.repository`
    pub repository: IssuesRepository,
    /// `issues.remote`
    pub remote: IssuesRemote,
    /// `issues.ignored-by`
    pub ignored_by: IgnoredBy,
}

/// `issues.repository`: whose branch `issues` is. It changes how the issues
/// directory is made (`issues-setup.sh`, or `issues-setup.sh --from <url>`),
/// and no transition of these machines: `origin`, in the issues directory,
/// is the directory's own either way.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum IssuesRepository {
    /// `project`: a branch of the project's repository.
    Project,
    /// `own`: a branch of a repository of the issues' own.
    Own,
}

/// `issues.remote`: where the issues directory is pulled from and pushed to.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum IssuesRemote {
    /// `origin`: the issues directory's own `origin`.
    Origin,
    /// `none`: the directory is the one copy of the issues. Every pull and
    /// push of the `issues` branch is skipped (`effects::pull_issues`,
    /// `effects::push_issues`).
    None,
}

/// `issues.ignored-by`: what keeps the issues directory out of the code's
/// branches. It changes where the line `/issues/` is, and no transition.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum IgnoredBy {
    /// `gitignore`: the development branch's `.gitignore` (and the release
    /// branch's, where it is apart).
    Gitignore,
    /// `exclude`: each checkout's `.git/info/exclude`.
    Exclude,
}

/// `development` and `release`: a branch of the code, and its remote.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct BranchSettings {
    /// `development.branch`, `release.branch`: the branch's name.
    pub branch: &'static str,
    /// `development.remote`, `release.remote`
    pub remote: Remote,
}

/// `development.remote`, `release.remote`: where a branch of the code is
/// pulled from and pushed to. An issue's branch goes where the development
/// branch goes.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Remote {
    /// `origin`, or another remote of the project's repository, by its name.
    Named(&'static str),
    /// `none`: the branch is local. Every command with `<remote>` in it is
    /// skipped (`effects::pull_development` and the functions after it).
    None,
}

/// `skill`: how the project has this skill (`SKILL.md`, "Keeping this skill
/// current"). It changes only a round's `CheckSkill`.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct SkillSettings {
    /// `skill.kind`
    pub kind: SkillKind,
    /// `skill.updated-by`
    pub updated_by: UpdatedBy,
}

/// `skill.kind`: what the skill's checkout is.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum SkillKind {
    /// `clone`: a clone of the skill's repository.
    Clone,
    /// `link`: a symbolic link to a clone that the person keeps elsewhere.
    Link,
    /// `submodule`: a git submodule of the project, or a link to one.
    Submodule,
}

/// `skill.updated-by`: what keeps the skill's checkout current.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum UpdatedBy {
    /// `hook`: a `SessionStart` hook that runs the checkout's `update.sh`.
    Hook,
    /// `agent`: the Agent, once per session.
    Agent,
}

/// `worktrees`: where the work on an issue's branch is done (`SKILL.md`,
/// "Branches and worktrees").
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Worktrees {
    /// `temporary`: subagents, each in a worktree that Claude Code makes for
    /// it; the full checks in `.worktrees/<issue>-checks`.
    Temporary,
    /// `per-issue`: one long-lived worktree for each issue, where the Agent
    /// can commit in a worktree that it made itself; the full checks there.
    PerIssue,
}

/// `checks`: the steps of the full checks.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Checks {
    /// The project has steps: `full-checks.sh <issue>` runs them.
    Steps,
    /// The project has no steps (today: a `checks.sh` with no `step` line):
    /// `full-checks.sh <issue>` checks the branch out, runs nothing, and
    /// passes. (FINDING 7.)
    NoSteps,
}

/// Whether the project has a release branch apart from its development
/// branch. Where it has none, machine 4 has no transitions (`SKILL.md`, "The
/// development branch and the release branch": "nothing here about a release
/// branch applies").
pub fn release_is_apart(config: &Config) -> bool {
    config.release.branch != config.development.branch
}

/// What is wrong with a combination of settings, if anything.
pub fn refused(config: &Config) -> Option<&'static str> {
    match (config.issues.repository, config.issues.remote) {
        (IssuesRepository::Project, IssuesRemote::None) => Some(
            "`issues.remote` is never `none` with `issues.repository: project`: \
             a clone of the project's branch always has an `origin`",
        ),
        (IssuesRepository::Project, IssuesRemote::Origin) => None,
        (IssuesRepository::Own, IssuesRemote::Origin) => None,
        (IssuesRepository::Own, IssuesRemote::None) => None,
    }
}

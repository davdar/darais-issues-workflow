//! What a transition does besides moving its machine to the next state: the
//! commands that are run, as they are run today, and the ones that a setting
//! leaves out. And how a transition is refused.
//!
//! A machine's `step` returns the next state with a list of [`Effect`]s, in
//! the order they happen. What an effect changes inside the machine (a
//! status box, a lock) is in the next state; the effects are what reaches
//! outside it: a commit, a pull, a push. "No remote: nothing is pushed" is an
//! [`Effect::Skipped`], made by the functions at the end of this file: they
//! are the only place where a remote's setting turns a command off. (The
//! machines read the same settings for their states: a branch with no remote
//! is never ahead of one, and never on one.)

use crate::config::{Config, IssuesRemote, Remote};

/// A command of the workflow, as it is run today. `issues.py` stands for
/// `python3 <checkout>/issues.py`, run from the project's root, and
/// `workflow.py` for `python3 <checkout>/workflow.py`, whose `commit` and
/// `mocks` are `issues.py`'s.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Command {
    // ---- `issues.py` (`SKILL.md`, "The script, and locks"). It works in
    // the issues directory, and neither pulls nor pushes, but for
    // `assign --sync`.
    /// `issues.py new <issue> [--unassigned | --for <person>]
    /// [--parent <issue>] [--status owner|agent|working]`
    IssuesNew,
    /// `issues.py take <issue>`
    IssuesTake,
    /// `issues.py open <issue>`
    IssuesOpen,
    /// `issues.py shut <issue>`
    IssuesShut,
    /// `issues.py release <issue> owner|agent|blocked|working
    /// [--long-lines]`
    IssuesRelease,
    /// `issues.py unblock <issue>`
    IssuesUnblock,
    /// `issues.py drop <issue>`
    IssuesDrop,
    /// `issues.py assign <issue> [<person>]`, which commits the move.
    IssuesAssign,
    /// `issues.py assign <issue> [<person>] --sync`, for a person: the pull,
    /// the assignment and the push in one.
    IssuesAssignSync,
    /// `issues.py ask <issue> <person> <what for>`
    IssuesAsk,
    /// `issues.py answer <issue>`
    IssuesAnswer,
    /// `issues.py close <issue>`, which commits the closed file.
    IssuesClose,
    /// `workflow.py commit`: one commit of everything its person changed in
    /// the issues directory, but for the files of locked issues.
    IssuesCommit,
    /// `workflow.py mocks`: it brings the folders `mocks/<issue>/` and the
    /// refs that they are published as into step, and prints the push and the
    /// deletion that are left to run (`SKILL.md`, "Copies for review").
    IssuesMocks,
    /// `issues.py list --mine`: an Agent's triage.
    IssuesListMine,

    // ---- git, in the issues directory (`SKILL.md`, "Where the issues
    // live"). A pull or a push is three plain commands for an Agent in a
    // sandbox: `cd issues`, the git command, `cd ..`.
    /// `git -C issues add <file>`: the Agent's own commits stage by name.
    GitAddIssueFile,
    /// `git -C issues commit`
    GitCommitIssueFile,
    /// `git pull --rebase --autostash origin issues`
    GitPullIssues,
    /// `git push origin issues`
    GitPushIssues,
    /// `git -C issues rebase --abort`
    GitRebaseAbort,
    /// `git -C issues rebase --skip`
    GitRebaseSkip,
    /// `git -C issues reset --keep HEAD~1`
    GitResetKeep,
    /// `git fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'`: every
    /// issue's mocks, into refs that say what the remote has, in the issues
    /// directory, after the pull.
    GitFetchMocks,
    /// `git push origin refs/mocks/<issue>`. At a hand-off it is one command
    /// with the push of the branch: `git push origin issues
    /// refs/mocks/<issue>`.
    GitPushMocks,
    /// `git push origin --delete refs/mocks/<issue>`, after the push of the
    /// branch that has the issue closed.
    GitDeleteMocksOnRemote,

    // ---- git, in the main checkout, on the development branch (`SKILL.md`,
    // "Merging into the development branch", "Closing an issue").
    /// `git pull --ff-only <remote> <development branch>`
    GitPullDevelopment,
    /// `git merge --ff-only issue/<issue>`
    GitMergeIssueBranch,
    /// `git push <remote> <development branch>`
    GitPushDevelopment,
    /// `git push <remote> issue/<issue>`
    GitPushIssueBranch,
    /// `git branch -d issue/<issue>`
    GitDeleteIssueBranch,
    /// `git push <remote> --delete issue/<issue>`
    GitDeleteIssueBranchOnRemote,
    /// A commit on the development branch of the files that the workflow
    /// keeps beside the code (`COLLABORATION.md`'s part one, the
    /// `Makefile`'s targets, a submodule's new commit): `SKILL.md`, "Keeping
    /// this skill current".
    GitCommitWorkflowFiles,
    /// `git worktree add <folder>/<issue> -b issue/<issue>
    /// <development branch>` (`worktrees: per-issue`)
    GitWorktreeAdd,
    /// `git worktree remove <folder>/<issue>` (`worktrees: per-issue`)
    GitWorktreeRemove,

    // ---- git, in a subagent's worktree, on an issue's branch (`SKILL.md`,
    // "Branches and worktrees").
    /// `git switch -c issue/<issue> <development branch>`, or, for a stacked
    /// branch, `git switch -c issue/<issue> issue/<the other issue>`
    GitSwitchCreate,
    /// `git commit`, on the issue's branch. Never `--amend`, never a rebase.
    GitCommitOnIssueBranch,
    /// `git merge <development branch>`, on the issue's branch.
    GitMergeDevelopmentIn,
    /// `git merge --abort`
    GitMergeAbort,
    /// `git switch -`, at a subagent's end, so that Claude Code removes its
    /// worktree.
    GitSwitchBack,

    // ---- the skill's other scripts.
    /// `sh <checkout>/full-checks.sh <issue>`, from the main checkout.
    FullChecks,
    /// `rm -rf` on each of `.worktrees/<issue>-checks`,
    /// `.worktrees/<issue>-checks.index` and `.worktrees/<issue>-checks.logs`,
    /// each as its own command.
    RemoveChecksCheckout,
    /// `git show issue/<issue>:<path> > issues/mocks/<issue>/<name>`: a copy
    /// for review (`SKILL.md`, "Copies for review").
    CopyForReview,
    /// `make issues-pull`: a person's pull of the issues, then the fetch of
    /// the mocks and `issues.py mocks`.
    MakeIssuesPull,
    /// `make issues-push`: a person's `issues.py commit`, then the push of
    /// the branch and of their issues' mocks.
    MakeIssuesPush,

    // ---- the skill's own checkout (`SKILL.md`, "Keeping this skill
    // current"). A clone is updated by four calls, each a plain command of
    // its own; a submodule by one.
    /// `cd <checkout>`
    CdToSkillCheckout,
    /// `pwd`, after the `cd` has returned: the pull is run only if it prints
    /// the checkout's path.
    Pwd,
    /// `git pull --ff-only`, in the skill's checkout.
    GitPullSkill,
    /// `cd` back to the project.
    CdBackToProject,
    /// `git submodule update --remote <checkout>`, from the project's root.
    GitSubmoduleUpdate,

    // ---- a release (`SKILL.md`, "The development branch and the release
    // branch"): the project's own.
    /// The steps of the project's release procedure, which the issues
    /// directory's `README.md` gives, or says where they are.
    ProjectsReleaseSteps,
    /// What the project's procedure pushes: the release branch, a tag.
    GitPushRelease,
}

/// One thing that a transition does outside its machine.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Effect {
    /// The command is run.
    Run(Command),
    /// The command is not run, because of a setting.
    Skipped(Command, Because),
    /// Something written by hand, by a person in an editor or by an Agent
    /// with its file tools: no command does it.
    ByHand(&'static str),
}

/// The setting that leaves a command out.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Because {
    /// `issues.remote: none` (`SKILL.md`, "Where the issues live": "Issues
    /// with no remote").
    IssuesHaveNoRemote,
    /// `development.remote: none` (`SKILL.md`, "The development branch and
    /// the release branch": "Each command with `<remote>` in it is then
    /// skipped").
    DevelopmentHasNoRemote,
    /// `release.remote: none`
    ReleaseHasNoRemote,
}

/// A transition that isn't made.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Refusal {
    /// Why not.
    pub why: &'static str,
    /// What refuses it today.
    pub by: RefusedBy,
}

/// What stands behind a refusal today.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum RefusedBy {
    /// `issues.py`, or git itself, refuses it, and changes nothing.
    Script,
    /// Only `SKILL.md` says so. Nothing checks it: an actor who does it
    /// anyway is not stopped.
    Rule,
}

/// A refusal that `issues.py` or git makes today.
pub fn script(why: &'static str) -> Refusal {
    Refusal { why, by: RefusedBy::Script }
}

/// A refusal that only `SKILL.md` makes.
pub fn rule(why: &'static str) -> Refusal {
    Refusal { why, by: RefusedBy::Rule }
}

// ---------------------------------------------------------------- remotes
//
// The functions below are where a remote's setting turns a command off.
// Every transition that pulls or pushes gets its effect from one of them.
// FINDING 10 has the list of what each setting skips, and the one push that
// the text's own list leaves out: a new version's changes to the development
// branch. (The mocks came after it: `PROTOCOL.md`, "The settings", has them.)

/// The pull of the `issues` branch.
pub fn pull_issues(config: &Config) -> Effect {
    issues(config, Command::GitPullIssues)
}

/// The push of the `issues` branch.
pub fn push_issues(config: &Config) -> Effect {
    issues(config, Command::GitPushIssues)
}

/// The fetch of every issue's mocks.
pub fn fetch_mocks(config: &Config) -> Effect {
    issues(config, Command::GitFetchMocks)
}

/// `issues.py mocks`. It reaches no remote, and is skipped with the fetch and
/// the push all the same: "where the issues have no remote, it says so and
/// does nothing", since there is nowhere to publish the mocks to.
pub fn reconcile_mocks(config: &Config) -> Effect {
    issues(config, Command::IssuesMocks)
}

/// The push of an issue's mocks.
pub fn push_mocks(config: &Config) -> Effect {
    issues(config, Command::GitPushMocks)
}

/// The deletion of a closed issue's mocks on the remote.
pub fn delete_mocks_on_remote(config: &Config) -> Effect {
    issues(config, Command::GitDeleteMocksOnRemote)
}

/// A command that needs the issues' remote: run where they have one, skipped
/// where the issues directory is their one copy.
fn issues(config: &Config, command: Command) -> Effect {
    match config.issues.remote {
        IssuesRemote::Origin => Effect::Run(command),
        IssuesRemote::None => Effect::Skipped(command, Because::IssuesHaveNoRemote),
    }
}

/// The pull of the development branch, in the main checkout.
pub fn pull_development(config: &Config) -> Effect {
    code(config.development.remote, Command::GitPullDevelopment, Because::DevelopmentHasNoRemote)
}

/// The push of the development branch.
pub fn push_development(config: &Config) -> Effect {
    code(config.development.remote, Command::GitPushDevelopment, Because::DevelopmentHasNoRemote)
}

/// The push of an issue's branch, which goes where the development branch
/// goes.
pub fn push_issue_branch(config: &Config) -> Effect {
    code(config.development.remote, Command::GitPushIssueBranch, Because::DevelopmentHasNoRemote)
}

/// The deletion of an issue's branch on the remote.
pub fn delete_issue_branch_on_remote(config: &Config) -> Effect {
    code(
        config.development.remote,
        Command::GitDeleteIssueBranchOnRemote,
        Because::DevelopmentHasNoRemote,
    )
}

/// The push of a release.
pub fn push_release(config: &Config) -> Effect {
    code(config.release.remote, Command::GitPushRelease, Because::ReleaseHasNoRemote)
}

/// A command with `<remote>` in it: run where the branch has a remote,
/// skipped where it has none.
fn code(remote: Remote, command: Command, because: Because) -> Effect {
    match remote {
        Remote::Named(_) => Effect::Run(command),
        Remote::None => Effect::Skipped(command, because),
    }
}

// ---------------------------------------------------------------- procedures
//
// Three lists of effects that more than one transition has.

/// The commands of a round's first step that a look runs again (`SKILL.md`,
/// "A round", steps 1 and 8): commit its person's changes, pull the issues,
/// push them, bring in the mocks, pull the code. Each is a plain command of
/// its own. With `issues.remote: none`, it is `issues.py commit` alone, of
/// those in the issues directory; with `development.remote: none`, the last
/// is skipped. (The update of the skill's checkout comes before them, once
/// in a round: `round::Transition::UpdateSkill`.)
pub fn sync_commands(config: &Config) -> Vec<Effect> {
    vec![
        Effect::Run(Command::IssuesCommit),
        pull_issues(config),
        // Run when `commit` made a commit, or when the folder is ahead of
        // the remote for another reason.
        push_issues(config),
        fetch_mocks(config),
        reconcile_mocks(config),
        // "The commands that it prints, of a push or a deletion still to do,
        // are run then too": each when `issues.py mocks` prints it.
        push_mocks(config),
        delete_mocks_on_remote(config),
        pull_development(config),
    ]
}

/// The commit and the push of one issue's file, by an Agent (`SKILL.md`, "A
/// round", steps 2 and 6): staged by name, never all of `open/` at once.
/// With `issues.remote: none`, it is committed and not pushed.
pub fn publish_issue_file(config: &Config) -> Vec<Effect> {
    vec![
        Effect::Run(Command::GitAddIssueFile),
        Effect::Run(Command::GitCommitIssueFile),
        push_issues(config),
    ]
}

/// What a hand-off publishes (`SKILL.md`, "A round", step 6): the issue's
/// file, committed by name; its copies for review, committed by `issues.py
/// mocks`; and both pushed, in one command, `git push origin issues
/// refs/mocks/<issue>`. With `issues.remote: none`, the file is committed,
/// and nothing else is done.
pub fn publish_hand_off(config: &Config) -> Vec<Effect> {
    vec![
        Effect::Run(Command::GitAddIssueFile),
        Effect::Run(Command::GitCommitIssueFile),
        reconcile_mocks(config),
        push_issues(config),
        // "The branch alone, when `issues.py mocks` doesn't name the ref
        // among those to push: the issue has no mocks, or no new ones."
        push_mocks(config),
    ]
}

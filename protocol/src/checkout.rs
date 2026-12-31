//! Machine 3: a checkout against its remotes.
//!
//! `PROTOCOL.md`, "3. A checkout against its remotes". The rules are
//! `SKILL.md`'s "Where the issues live", "The development branch and the
//! release branch", "A round" (steps 1 and 6) and "Merging into the
//! development branch".
//!
//! A person's checkout has two clones that are pulled and pushed: the
//! issues directory, on the branch `issues`, and the project's checkout,
//! on the development branch. Each is one part of this machine's state.
//! (What a remote has of an issue's branch is machine 2's
//! [`crate::branch::OnRemote`].)

use crate::actors::Actor;
use crate::config::{Config, IssuesRemote, Remote};
use crate::effects::{pull_development, pull_issues, push_development, push_issues};
use crate::effects::{rule, script, Command, Effect, Refusal};

// ---------------------------------------------------------------- states

/// A checkout: its two clones.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Checkout {
    /// The issues directory.
    pub issues: IssuesClone,
    /// The main checkout's development branch.
    pub development: DevelopmentBranch,
}

/// The issues directory's branch `issues`, against its remote's. What
/// others have pushed is not in the state: only a pull shows it.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum IssuesClone {
    /// It has no commit that the remote lacks. With `issues.remote: none`,
    /// always: there is nothing to be ahead of.
    InStep,
    /// It has commits that the remote lacks: `git status -sb` says `ahead`.
    Ahead,
    /// A pull stopped on a conflict: a rebase is under way.
    RebaseStopped,
}

/// The main checkout's development branch, against its remote's.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum DevelopmentBranch {
    /// It has no commit that the remote lacks: "the main checkout has no
    /// commits of its own". With `development.remote: none`, always.
    InStep,
    /// It has moved, by a merge of an issue's branch or a commit of the
    /// workflow's files, and isn't pushed.
    Ahead,
    /// Its push was refused: someone else merged first, and each of the
    /// two branches has commits that the other lacks. (FINDING 1.)
    Diverged,
}

// ---------------------------------------------------------------- transitions

/// What can happen to a checkout. `by` is who does it: the checkout's
/// person, their Agent, or a subagent of it.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Transition {
    // ---- the issues directory
    /// `issues.py commit`: one commit of everything its person changed.
    /// `anything_changed`: there was something to commit.
    CommitPersonsChanges { by: Actor, anything_changed: bool },
    /// A commit of one issue's file, by name: an Agent's own (`git -C
    /// issues add <file>`, `git -C issues commit`), or the one that
    /// `issues.py assign` and `issues.py close` make.
    CommitIssueFile { by: Actor },
    /// `git pull --rebase --autostash origin issues`
    PullIssues { by: Actor, result: Pull },
    /// `git -C issues rebase --abort`: the folder as it was before the
    /// pull.
    AbortRebase { by: Actor },
    /// `git -C issues rebase --skip`: this checkout's own assignment lost a
    /// race, and is dropped.
    SkipRebase { by: Actor },
    /// `git -C issues reset --keep HEAD~1`: the same, when the pull ended
    /// with the issue in two folders.
    TakeBackAssignment { by: Actor },
    /// `git push origin issues`
    PushIssues { by: Actor, result: Push },

    // ---- the development branch
    /// `git pull --ff-only <remote> <development branch>`
    PullDevelopment { by: Actor, result: Pull },
    /// `git merge --ff-only issue/<issue>`: machine 2's `Merge`, as the
    /// development branch sees it.
    MergeIssueBranch { by: Actor },
    /// A commit, on the development branch, of the files that a new version
    /// of the skill changes there. `its_person_said_yes`: to those changes,
    /// shown in the Agent's reply.
    CommitWorkflowFiles { by: Actor, its_person_said_yes: bool },
    /// `git push <remote> <development branch>`
    PushDevelopment { by: Actor, result: Push },
}

/// How a pull went.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Pull {
    /// It brought in what others pushed, if anything.
    Done,
    /// It stopped on a conflict: two people changed one file.
    Conflict,
    /// It failed for want of a network.
    NoNetwork,
}

/// How a push went.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Push {
    /// The remote took it.
    Accepted,
    /// It was refused: someone else pushed first.
    Refused,
    /// It failed for want of a network.
    NoNetwork,
}

/// The next state of a checkout, with what was run, or why not.
pub type Outcome = Result<(Checkout, Vec<Effect>), Refusal>;

/// Machine 3's transition function.
pub fn step(checkout: &Checkout, transition: &Transition, config: &Config) -> Outcome {
    match *transition {
        Transition::CommitPersonsChanges { by, anything_changed } => {
            commit_persons_changes(checkout, by, anything_changed, config)
        }
        Transition::CommitIssueFile { by } => commit_issue_file(checkout, by, config),
        Transition::PullIssues { by, result } => pull_issues_clone(checkout, by, result, config),
        Transition::AbortRebase { by } => abort_rebase(checkout, by),
        Transition::SkipRebase { by } => skip_rebase(checkout, by),
        Transition::TakeBackAssignment { by } => take_back_assignment(checkout, by),
        Transition::PushIssues { by, result } => push_issues_clone(checkout, by, result, config),
        Transition::PullDevelopment { by, result } => {
            pull_development_branch(checkout, by, result, config)
        }
        Transition::MergeIssueBranch { by } => merge_issue_branch(checkout, by, config),
        Transition::CommitWorkflowFiles { by, its_person_said_yes } => {
            commit_workflow_files(checkout, by, its_person_said_yes, config)
        }
        Transition::PushDevelopment { by, result } => {
            push_development_branch(checkout, by, result, config)
        }
    }
}

// ---------------------------------------------------------------- who

/// Who commits, pulls and pushes in the issues directory: the checkout's
/// person (`make issues-pull`, `make issues-push`), and their Agent, each
/// as a plain command of its own. Never a subagent: "Issue files live only
/// in the main checkout's issues directory."
fn in_issues_directory(by: Actor) -> Result<(), Refusal> {
    match by {
        Actor::Person(_) | Actor::Agent(_) => Ok(()),
        Actor::Subagent(_) => Err(rule("a subagent has no issue files")),
    }
}

/// Who moves the development branch in the main checkout: the Agent's main
/// session. A person asks for a merge, and a subagent never leaves its
/// worktree.
fn on_development_branch(by: Actor) -> Result<(), Refusal> {
    match by {
        Actor::Agent(_) => Ok(()),
        Actor::Person(_) => Err(rule(
            "the workflow has the Agent's main session merge and push: a person asks for it",
        )),
        Actor::Subagent(_) => {
            Err(rule("the main session merges and pushes, in the main checkout: not a subagent"))
        }
    }
}

// ---------------------------------------------------------------- the issues directory

/// What a new commit makes of the issues directory: ahead of its remote,
/// where it has one.
fn after_commit(issues: IssuesClone, config: &Config) -> IssuesClone {
    match (issues, config.issues.remote) {
        (IssuesClone::InStep | IssuesClone::Ahead, IssuesRemote::Origin) => IssuesClone::Ahead,
        (IssuesClone::InStep | IssuesClone::Ahead, IssuesRemote::None) => IssuesClone::InStep,
        (IssuesClone::RebaseStopped, IssuesRemote::Origin | IssuesRemote::None) => {
            IssuesClone::RebaseStopped
        }
    }
}

/// `CommitPersonsChanges`: `SKILL.md`, "A round", steps 1 and 2 ("Everything
/// its person wrote is published at the start of every round, half written
/// or not"), "The script, and locks" (`issues.py commit`).
fn commit_persons_changes(
    checkout: &Checkout,
    by: Actor,
    anything_changed: bool,
    config: &Config,
) -> Outcome {
    in_issues_directory(by)?;
    match checkout.issues {
        IssuesClone::InStep | IssuesClone::Ahead => {}
        IssuesClone::RebaseStopped => {
            return Err(script(
                "a file is unmerged: a pull stopped on a conflict, and nothing is committed",
            ))
        }
    }
    // It leaves out the file of a locked issue: "an Agent is writing it
    // and commits it at its hand-off".
    let issues =
        if anything_changed { after_commit(checkout.issues, config) } else { checkout.issues };
    Ok((Checkout { issues, ..*checkout }, vec![Effect::Run(Command::IssuesCommit)]))
}

/// `CommitIssueFile`: `SKILL.md`, "Where the issues live" ("Issue files are
/// committed in the issues directory"), "A round", step 2 ("The Agent's own
/// commits stage files by name").
fn commit_issue_file(checkout: &Checkout, by: Actor, config: &Config) -> Outcome {
    in_issues_directory(by)?;
    match checkout.issues {
        IssuesClone::InStep | IssuesClone::Ahead => {}
        IssuesClone::RebaseStopped => {
            return Err(rule("a pull stopped on a conflict: the Agent changes nothing more"))
        }
    }
    Ok((
        Checkout { issues: after_commit(checkout.issues, config), ..*checkout },
        vec![Effect::Run(Command::GitAddIssueFile), Effect::Run(Command::GitCommitIssueFile)],
    ))
}

/// `PullIssues`: `SKILL.md`, "Where the issues live" ("A pull rebases", "A
/// pull that stops on a conflict"), "A round", step 1. With `issues.remote:
/// none`, it is skipped.
fn pull_issues_clone(checkout: &Checkout, by: Actor, result: Pull, config: &Config) -> Outcome {
    in_issues_directory(by)?;
    match config.issues.remote {
        IssuesRemote::Origin => {}
        IssuesRemote::None => return Ok((*checkout, vec![pull_issues(config)])),
    }
    // FINDING 17: a round commits its person's changes before it pulls, so
    // that a conflict stops the rebase with their text safe in a commit.
    // `make issues-pull`, a person's pull, commits nothing first.
    let issues = match (checkout.issues, result) {
        // The pull moves only this checkout's own commits that aren't
        // pushed yet, on top of what others pushed.
        (IssuesClone::InStep, Pull::Done) => IssuesClone::InStep,
        (IssuesClone::Ahead, Pull::Done) => IssuesClone::Ahead,
        // With no commit of its own, there is nothing to rebase, and so
        // nothing for the rebase to stop on.
        (IssuesClone::InStep, Pull::Conflict) => {
            return Err(script("a rebase stops only on a commit of this checkout's own"))
        }
        (IssuesClone::Ahead, Pull::Conflict) => IssuesClone::RebaseStopped,
        // "If a pull or the push fails for want of a network, the Agent
        // says so and goes on."
        (IssuesClone::InStep, Pull::NoNetwork) => IssuesClone::InStep,
        (IssuesClone::Ahead, Pull::NoNetwork) => IssuesClone::Ahead,
        (IssuesClone::RebaseStopped, Pull::Done | Pull::Conflict | Pull::NoNetwork) => {
            return Err(script("a rebase is under way: it is aborted, or skipped, first"))
        }
    };
    Ok((Checkout { issues, ..*checkout }, vec![pull_issues(config)]))
}

/// `AbortRebase`: `SKILL.md`, "Where the issues live": "The Agent puts the
/// folder back as it was (`git -C issues rebase --abort`), changes nothing
/// more, and tells its person which file it is."
fn abort_rebase(checkout: &Checkout, by: Actor) -> Outcome {
    in_issues_directory(by)?;
    match checkout.issues {
        IssuesClone::RebaseStopped => {}
        IssuesClone::InStep | IssuesClone::Ahead => return Err(script("no rebase is under way")),
    }
    // Its commits are as they were, and still not pushed. FINDING 11:
    // nothing says how the round goes on from here.
    Ok((
        Checkout { issues: IssuesClone::Ahead, ..*checkout },
        vec![
            Effect::Run(Command::GitRebaseAbort),
            Effect::ByHand("the Agent tells its person which file the conflict is in"),
        ],
    ))
}

/// `SkipRebase`: `SKILL.md`, "Assignment": "If that pull stops on a conflict
/// in the issue's own file, they took the same issue, and it is theirs: `git
/// -C issues rebase --skip` drops the Agent's assignment and finishes the
/// pull."
fn skip_rebase(checkout: &Checkout, by: Actor) -> Outcome {
    in_issues_directory(by)?;
    match checkout.issues {
        IssuesClone::RebaseStopped => {}
        IssuesClone::InStep | IssuesClone::Ahead => return Err(script("no rebase is under way")),
    }
    // The assignment was the one commit of its own ("pull, assign, push").
    Ok((
        Checkout { issues: IssuesClone::InStep, ..*checkout },
        vec![
            Effect::Run(Command::GitRebaseSkip),
            Effect::ByHand("the Agent tells its person who has the issue"),
        ],
    ))
}

/// `TakeBackAssignment`: `SKILL.md`, "Assignment": "If the pull ends with
/// the issue in two folders [...], the same happened without git noticing:
/// `git -C issues reset --keep HEAD~1` takes the assignment, the last
/// commit, back."
fn take_back_assignment(checkout: &Checkout, by: Actor) -> Outcome {
    in_issues_directory(by)?;
    match checkout.issues {
        IssuesClone::Ahead => {}
        IssuesClone::InStep => return Err(rule("there is no assignment of its own to take back")),
        IssuesClone::RebaseStopped => {
            return Err(script("a rebase is under way: it is aborted, or skipped, first"))
        }
    }
    Ok((
        Checkout { issues: IssuesClone::InStep, ..*checkout },
        vec![
            Effect::Run(Command::GitResetKeep),
            Effect::ByHand("the Agent tells its person who has the issue"),
        ],
    ))
}

/// `PushIssues`: `SKILL.md`, "Where the issues live" ("nothing is ever
/// pushed with force. [...] A push that is refused means someone else
/// pushed first: pull, and push again"), "A round", steps 1 and 6. With
/// `issues.remote: none`, it is skipped.
fn push_issues_clone(checkout: &Checkout, by: Actor, result: Push, config: &Config) -> Outcome {
    in_issues_directory(by)?;
    match config.issues.remote {
        IssuesRemote::Origin => {}
        IssuesRemote::None => return Ok((*checkout, vec![push_issues(config)])),
    }
    let issues = match (checkout.issues, result) {
        (IssuesClone::Ahead, Push::Accepted) => IssuesClone::InStep,
        // Pull, and push again.
        (IssuesClone::Ahead, Push::Refused) => IssuesClone::Ahead,
        // The next round's push publishes it: "when the folder is ahead of
        // the remote for another reason, such as an earlier push that
        // failed".
        (IssuesClone::Ahead, Push::NoNetwork) => IssuesClone::Ahead,
        // "It is run when `commit` made one, or when the folder is ahead of
        // the remote": with nothing to push, it changes nothing.
        (IssuesClone::InStep, Push::Accepted | Push::Refused | Push::NoNetwork) => {
            IssuesClone::InStep
        }
        (IssuesClone::RebaseStopped, Push::Accepted | Push::Refused | Push::NoNetwork) => {
            return Err(rule("a pull stopped on a conflict: the Agent changes nothing more"))
        }
    };
    Ok((Checkout { issues, ..*checkout }, vec![push_issues(config)]))
}

// ---------------------------------------------------------------- the development branch

/// `PullDevelopment`: `SKILL.md`, "A round", step 1 ("The pull of the code
/// lets work start from what others merged, and is always a fast-forward"),
/// "Merging into the development branch", step 1. With
/// `development.remote: none`, it is skipped.
fn pull_development_branch(
    checkout: &Checkout,
    by: Actor,
    result: Pull,
    config: &Config,
) -> Outcome {
    on_development_branch(by)?;
    match config.development.remote {
        Remote::Named(_) => {}
        Remote::None => return Ok((*checkout, vec![pull_development(config)])),
    }
    let development = match (checkout.development, result) {
        (DevelopmentBranch::InStep, Pull::Done | Pull::NoNetwork) => DevelopmentBranch::InStep,
        // A fast-forward merges nothing, so it can't conflict.
        (DevelopmentBranch::InStep | DevelopmentBranch::Ahead, Pull::Conflict) => {
            return Err(script("a fast-forward has no conflicts"))
        }
        // Its own commit is still to be pushed. If the remote has moved
        // too, this pull is the refused one below.
        (DevelopmentBranch::Ahead, Pull::Done | Pull::NoNetwork) => DevelopmentBranch::Ahead,
        // FINDING 1: "If the push is refused, someone merged first: back
        // to 1." But step 1 is this pull, and `git pull --ff-only` refuses
        // a branch that has commits of its own: "Not possible to
        // fast-forward". The text has no command that leaves this state.
        (DevelopmentBranch::Diverged, Pull::Done | Pull::Conflict | Pull::NoNetwork) => {
            return Err(script(
                "the development branch and its remote's have each commits that the other \
                 lacks: `git pull --ff-only` can't fast-forward",
            ))
        }
    };
    Ok((Checkout { development, ..*checkout }, vec![pull_development(config)]))
}

/// What a new commit makes of the development branch: ahead of its remote,
/// where it has one.
fn after_move(development: DevelopmentBranch, config: &Config) -> DevelopmentBranch {
    match (development, config.development.remote) {
        (DevelopmentBranch::InStep | DevelopmentBranch::Ahead, Remote::Named(_)) => {
            DevelopmentBranch::Ahead
        }
        (DevelopmentBranch::InStep | DevelopmentBranch::Ahead, Remote::None) => {
            DevelopmentBranch::InStep
        }
        (DevelopmentBranch::Diverged, Remote::Named(_) | Remote::None) => {
            DevelopmentBranch::Diverged
        }
    }
}

/// `MergeIssueBranch`: `SKILL.md`, "Merging into the development branch",
/// step 3. Its guards are machine 2's `Merge`'s: a person's "merge", the
/// development branch contained, the checks passed on that commit.
fn merge_issue_branch(checkout: &Checkout, by: Actor, config: &Config) -> Outcome {
    on_development_branch(by)?;
    match checkout.development {
        DevelopmentBranch::InStep => {}
        // An earlier merge, or the workflow's files, not pushed yet (the
        // network was down, say): nothing says that a merge waits for it.
        DevelopmentBranch::Ahead => {}
        DevelopmentBranch::Diverged => {
            return Err(rule("a refused push is settled before anything else is merged"))
        }
    }
    Ok((
        Checkout { development: after_move(checkout.development, config), ..*checkout },
        vec![Effect::Run(Command::GitMergeIssueBranch)],
    ))
}

/// `CommitWorkflowFiles`: `SKILL.md`, "Keeping this skill current": "What a
/// new version changes on the development branch waits for its person's
/// yes: the development branch is everyone's, and this is the one change to
/// it that has no issue to ask for a merge in." (FINDING 15: and a
/// submodule's new commit, which no one is asked about.)
fn commit_workflow_files(
    checkout: &Checkout,
    by: Actor,
    its_person_said_yes: bool,
    config: &Config,
) -> Outcome {
    on_development_branch(by)?;
    if !its_person_said_yes {
        return Err(rule(
            "what a new version changes on the development branch waits for its person's yes",
        ));
    }
    match checkout.development {
        DevelopmentBranch::InStep | DevelopmentBranch::Ahead => {}
        DevelopmentBranch::Diverged => {
            return Err(rule("a refused push is settled before anything else is committed"))
        }
    }
    Ok((
        Checkout { development: after_move(checkout.development, config), ..*checkout },
        vec![Effect::Run(Command::GitCommitWorkflowFiles)],
    ))
}

/// `PushDevelopment`: `SKILL.md`, "Merging into the development branch",
/// step 3; "A round", step 6 ("the development branch only by a merge that
/// a person asked for"); "Keeping this skill current" ("commits and pushes
/// that"). With `development.remote: none`, it is skipped.
fn push_development_branch(
    checkout: &Checkout,
    by: Actor,
    result: Push,
    config: &Config,
) -> Outcome {
    on_development_branch(by)?;
    match config.development.remote {
        Remote::Named(_) => {}
        Remote::None => return Ok((*checkout, vec![push_development(config)])),
    }
    let development = match (checkout.development, result) {
        (DevelopmentBranch::Ahead, Push::Accepted) => DevelopmentBranch::InStep,
        // "If the push is refused, someone merged first".
        (DevelopmentBranch::Ahead, Push::Refused) => DevelopmentBranch::Diverged,
        // FINDING 11: nothing says what a merge does when its push fails
        // for want of a network. The commit stays, to be pushed later.
        (DevelopmentBranch::Ahead, Push::NoNetwork) => DevelopmentBranch::Ahead,
        (DevelopmentBranch::InStep, Push::Accepted | Push::Refused | Push::NoNetwork) => {
            return Err(rule(
                "the development branch is pushed only by a merge that a person asked for",
            ))
        }
        // Nothing is ever pushed with force.
        (DevelopmentBranch::Diverged, Push::Accepted | Push::Refused | Push::NoNetwork) => {
            return Err(script("the remote refuses it: it has commits that this branch lacks"))
        }
    };
    Ok((Checkout { development, ..*checkout }, vec![push_development(config)]))
}

//! Machine 3: a checkout against its remotes.
//!
//! `PROTOCOL.md`, "3. A checkout against its remotes". The rules are
//! `SKILL.md`'s "Where the issues live", "Copies for review", "The
//! development branch and the release branch", "A round" (steps 1 and 6)
//! and "Merging into the development branch".
//!
//! A person's checkout has two clones that are pulled and pushed: the
//! issues directory, on the branch `issues`, and the project's checkout,
//! on the development branch. And the issues directory has, for each issue,
//! its mocks, which are fetched and pushed as a ref of their own. Each of
//! the three is one part of this machine's state. (What a remote has of an
//! issue's branch is machine 2's [`crate::branch::OnRemote`].)

use crate::actors::Actor;
use crate::config::{Config, IssuesRemote, Remote};
use crate::effects::{delete_mocks_on_remote, fetch_mocks, push_mocks, reconcile_mocks};
use crate::effects::{pull_development, pull_issues, push_development, push_issues};
use crate::effects::{rule, script, Command, Effect, Refusal};

// ---------------------------------------------------------------- states

/// A checkout: its two clones, and one issue's mocks.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Checkout {
    /// The issues directory.
    pub issues: IssuesClone,
    /// The mocks of one issue, in the issues directory. A checkout has this
    /// part once for each issue: the model follows one.
    pub mocks: Mocks,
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

/// One issue's mocks in this checkout, against the issues' remote (`SKILL.md`,
/// "Copies for review"). Here they are the folder `mocks/<issue>/` and the
/// ref `refs/mocks/<issue>`, which is "what the folder was last published
/// as, or last updated to"; the remote has a ref of the same name, and
/// `refs/fetched-mocks/<issue>` is "what the remote had at the last fetch".
/// The states compare the two refs. Whether the folder has changed since
/// its ref was made is a fact that `ReconcileMocks` is given.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Mocks {
    /// The issue has no ref here, and none on the remote: it has no mocks, or
    /// none that were published, or it is closed and they are deleted. With
    /// `issues.remote: none`, always: there is nowhere to publish them to.
    NoMocks,
    /// This checkout's ref has a publication that the remote lacks: `issues.py
    /// mocks` committed the folder, and the push is left.
    Ahead,
    /// The remote's ref is this checkout's.
    InStep,
    /// A fetch brought newer mocks, which the folder doesn't have yet.
    Behind,
    /// "Two checkouts published, neither with the other's in it (one
    /// person's two machines, say)". Nothing is written over, and nothing is
    /// forced: it is settled by hand.
    Diverged,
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

    // ---- an issue's mocks
    /// `git fetch --prune origin '+refs/mocks/*:refs/fetched-mocks/*'`: every
    /// issue's mocks at once. `brought`: what it brought of this issue's.
    FetchMocks { by: Actor, brought: Fetched },
    /// `issues.py mocks`: for every issue at once, it updates the folder to
    /// what was fetched, commits a changed folder of its person's issue, or
    /// removes a closed issue's. `issue`: what this issue is to the
    /// checkout's person. `folder`: whether `mocks/<issue>/` has changed
    /// since its ref was made.
    ReconcileMocks { by: Actor, issue: MocksOf, folder: Folder },
    /// `git push origin refs/mocks/<issue>`, with the push of the `issues`
    /// branch. `issue_is_its_persons`: the issue is assigned to the
    /// checkout's person.
    PushMocks { by: Actor, issue_is_its_persons: bool, result: Push },
    /// By hand, after two checkouts published: the folder is put right, and
    /// this checkout's ref is set to the remote's.
    SettleMocks { by: Actor },
    /// Machine 1's `Close`, as the issue's mocks see it: `issues.py close`
    /// removes the folder and the ref, and the published ref is deleted.
    DeleteMocks { by: Actor },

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

/// What a fetch of the mocks brought, of one issue's.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Fetched {
    /// Nothing that this checkout's ref doesn't have.
    Nothing,
    /// Mocks that were published elsewhere, and are not in this checkout's
    /// ref.
    Newer,
    /// It failed for want of a network.
    NoNetwork,
}

/// What an issue is to the checkout's person, as `issues.py mocks` sees it.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum MocksOf {
    /// An open issue of the checkout's person: this is its Owner's side.
    Mine,
    /// An open issue of someone else's, or of no one's.
    SomeoneElses,
    /// A closed issue.
    Closed,
}

/// The folder `mocks/<issue>/`, against the ref it was last published as,
/// or last updated to. A `.DS_Store` is "no part of it, and no change to
/// it".
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Folder {
    /// It has what the ref has (or there is neither).
    AsPublished,
    /// It has changes of its own: copies that the Agent made or replaced for
    /// a hand-off, or a file that someone changed.
    Changed,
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
        Transition::FetchMocks { by, brought } => fetch_mocks_refs(checkout, by, brought, config),
        Transition::ReconcileMocks { by, issue, folder } => {
            reconcile_mocks_folder(checkout, by, issue, folder, config)
        }
        Transition::PushMocks { by, issue_is_its_persons, result } => {
            push_mocks_ref(checkout, by, issue_is_its_persons, result, config)
        }
        Transition::SettleMocks { by } => settle_mocks(checkout, by),
        Transition::DeleteMocks { by } => delete_mocks(checkout, by, config),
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

// ---------------------------------------------------------------- an issue's mocks

/// `FetchMocks`: `SKILL.md`, "Copies for review" ("Everyone who pulls the
/// issues gets every issue's mocks"), "A round", step 1. With
/// `issues.remote: none`, it is skipped.
fn fetch_mocks_refs(checkout: &Checkout, by: Actor, brought: Fetched, config: &Config) -> Outcome {
    in_issues_directory(by)?;
    match config.issues.remote {
        IssuesRemote::Origin => {}
        IssuesRemote::None => return Ok((*checkout, vec![fetch_mocks(config)])),
    }
    let mocks = match (checkout.mocks, brought) {
        // Someone published: the folder is updated by `issues.py mocks`,
        // which a round and `make issues-pull` run next.
        (Mocks::NoMocks | Mocks::InStep | Mocks::Behind, Fetched::Newer) => Mocks::Behind,
        // This checkout has a publication of its own that the other lacks,
        // and the other has one that this lacks.
        (Mocks::Ahead | Mocks::Diverged, Fetched::Newer) => Mocks::Diverged,
        // "If a pull, the fetch or a push fails for want of a network, the
        // Agent says so and goes on."
        (Mocks::NoMocks, Fetched::Nothing | Fetched::NoNetwork) => Mocks::NoMocks,
        (Mocks::Ahead, Fetched::Nothing | Fetched::NoNetwork) => Mocks::Ahead,
        (Mocks::InStep, Fetched::Nothing | Fetched::NoNetwork) => Mocks::InStep,
        (Mocks::Behind, Fetched::Nothing | Fetched::NoNetwork) => Mocks::Behind,
        (Mocks::Diverged, Fetched::Nothing | Fetched::NoNetwork) => Mocks::Diverged,
    };
    Ok((Checkout { mocks, ..*checkout }, vec![fetch_mocks(config)]))
}

/// `ReconcileMocks`: `SKILL.md`, "The script, and locks" (`issues.py mocks`),
/// "Copies for review" ("Only the side of an issue's Owner publishes",
/// "Nothing that someone changed is written over, and nothing is forced").
/// It neither fetches nor pushes: it prints the push that is left, which is
/// `PushMocks`. With `issues.remote: none`, "it says so and does nothing".
fn reconcile_mocks_folder(
    checkout: &Checkout,
    by: Actor,
    issue: MocksOf,
    folder: Folder,
    config: &Config,
) -> Outcome {
    in_issues_directory(by)?;
    match config.issues.remote {
        IssuesRemote::Origin => {}
        IssuesRemote::None => return Ok((*checkout, vec![reconcile_mocks(config)])),
    }
    let mut effects = vec![reconcile_mocks(config)];
    let mocks = match issue {
        MocksOf::Mine => reconciled_open(checkout.mocks, folder, true, &mut effects),
        MocksOf::SomeoneElses => reconciled_open(checkout.mocks, folder, false, &mut effects),
        // "When the issue closes, its folder is removed [...]. In everyone
        // else's checkout, `issues.py mocks` removes it after the pull that
        // brings the closed issue, unless it has something that was never
        // published." Its ref goes too.
        MocksOf::Closed => {
            match folder {
                Folder::AsPublished => {}
                Folder::Changed => effects.push(Effect::ByHand(
                    "`issues.py mocks` says that the folder has changes that were never \
                     published: it is left, to be removed by hand",
                )),
            }
            match checkout.mocks {
                Mocks::NoMocks => {}
                // It prints the deletion of the published ref, when the
                // remote still had it at the last fetch, to be run in the
                // issues directory.
                Mocks::Ahead | Mocks::InStep | Mocks::Behind | Mocks::Diverged => {
                    effects.push(delete_mocks_on_remote(config))
                }
            }
            Mocks::NoMocks
        }
    };
    Ok((Checkout { mocks, ..*checkout }, effects))
}

/// What `issues.py mocks` makes of an open issue's mocks. `its_persons`: the
/// issue is assigned to the checkout's person, by `ME.md`.
fn reconciled_open(
    mocks: Mocks,
    folder: Folder,
    its_persons: bool,
    effects: &mut Vec<Effect>,
) -> Mocks {
    match (mocks, folder) {
        // "Two checkouts published [...]: the push of the second is refused.
        // It fetches, the folder is put right by hand, and the command that
        // it is given makes the next publication go on top of the first."
        (Mocks::Diverged, Folder::AsPublished | Folder::Changed) => {
            effects.push(Effect::ByHand(
                "`issues.py mocks` says that two checkouts have published the issue's mocks, \
                 changes nothing, and gives the command that settles it",
            ));
            Mocks::Diverged
        }
        // Newer mocks were fetched: the folder is updated to them.
        (Mocks::Behind, Folder::AsPublished) => Mocks::InStep,
        // "The folder has changes of its own, and newer mocks are published:
        // it is updated once the folder is removed, or moved elsewhere."
        (Mocks::Behind, Folder::Changed) => {
            effects.push(Effect::ByHand(
                "`issues.py mocks` says that the folder has changes of its own, and changes \
                 nothing: its person removes the folder, or moves it elsewhere",
            ));
            Mocks::Behind
        }
        // Nothing newer was fetched, and the folder has changed.
        (Mocks::NoMocks | Mocks::InStep | Mocks::Ahead, Folder::Changed) => {
            if its_persons {
                // "`issues.py mocks` commits the folder of each issue of its
                // person's that has changed", on top of the last publication.
                Mocks::Ahead
            } else {
                // "The folder of someone else's issue has changes of its
                // own, and nothing newer is published: they stay on this
                // machine."
                effects.push(Effect::ByHand(
                    "`issues.py mocks` says that only the issue's Owner's side publishes: the \
                     changes stay on this machine",
                ));
                mocks
            }
        }
        (Mocks::NoMocks, Folder::AsPublished) => Mocks::NoMocks,
        (Mocks::InStep, Folder::AsPublished) => Mocks::InStep,
        // An earlier push failed: it prints the push again.
        (Mocks::Ahead, Folder::AsPublished) => Mocks::Ahead,
    }
}

/// `PushMocks`: `SKILL.md`, "A round", step 6 ("both are pushed, the
/// `issues` branch and the issue's mocks"), "Copies for review". With
/// `issues.remote: none`, it is skipped.
fn push_mocks_ref(
    checkout: &Checkout,
    by: Actor,
    issue_is_its_persons: bool,
    result: Push,
    config: &Config,
) -> Outcome {
    in_issues_directory(by)?;
    // `issues.py mocks` commits, and names among the refs to push, only its
    // person's issues' mocks. Nothing checks the push itself.
    if !issue_is_its_persons {
        return Err(rule("only the side of an issue's Owner publishes its mocks"));
    }
    match config.issues.remote {
        IssuesRemote::Origin => {}
        IssuesRemote::None => return Ok((*checkout, vec![push_mocks(config)])),
    }
    let mocks = match (checkout.mocks, result) {
        (Mocks::Ahead, Push::Accepted) => Mocks::InStep,
        // Another checkout of its person's published first. The next fetch
        // shows it: the two have diverged.
        (Mocks::Ahead, Push::Refused) => Mocks::Ahead,
        // The next round's `issues.py mocks` prints the push again.
        (Mocks::Ahead, Push::NoNetwork) => Mocks::Ahead,
        // "The branch alone, when `issues.py mocks` doesn't name the ref
        // among those to push: the issue has no mocks, or no new ones."
        (Mocks::NoMocks | Mocks::InStep, Push::Accepted | Push::Refused | Push::NoNetwork) => {
            return Err(rule("the issue has no new mocks: the branch is pushed alone"))
        }
        // Nothing is ever pushed with force.
        (Mocks::Behind | Mocks::Diverged, Push::Accepted | Push::Refused | Push::NoNetwork) => {
            return Err(script("the remote refuses it: it has mocks that this checkout lacks"))
        }
    };
    Ok((Checkout { mocks, ..*checkout }, vec![push_mocks(config)]))
}

/// `SettleMocks`: `SKILL.md`, "Copies for review": "the folder is put right
/// by hand, and the command that it is given makes the next publication go
/// on top of the first."
fn settle_mocks(checkout: &Checkout, by: Actor) -> Outcome {
    in_issues_directory(by)?;
    match checkout.mocks {
        Mocks::Diverged => {}
        Mocks::NoMocks | Mocks::Ahead | Mocks::InStep | Mocks::Behind => {
            return Err(rule("no two checkouts have published: there is nothing to settle"))
        }
    }
    // This checkout's ref is the remote's now. If the folder differs from
    // it, the next `issues.py mocks` commits it on top: `ReconcileMocks`.
    Ok((
        Checkout { mocks: Mocks::InStep, ..*checkout },
        vec![Effect::ByHand(
            "the folder is put right by hand, then `git -C issues update-ref \
             refs/mocks/<issue> refs/fetched-mocks/<issue>`, the command that `issues.py \
             mocks` gives",
        )],
    ))
}

/// `DeleteMocks`: `SKILL.md`, "Closing an issue", step 2. `issues.py close`
/// removes the folder and the ref (it is machine 1's `Close` that runs it);
/// the Agent then deletes the published ref, after the push of the branch,
/// "so that whoever pulls in between finds the issue closed, and doesn't
/// publish its mocks again".
fn delete_mocks(checkout: &Checkout, by: Actor, config: &Config) -> Outcome {
    in_issues_directory(by)?;
    let effects = match checkout.mocks {
        // "if it had any".
        Mocks::NoMocks => vec![],
        Mocks::Ahead | Mocks::InStep | Mocks::Behind | Mocks::Diverged => {
            vec![delete_mocks_on_remote(config)]
        }
    };
    Ok((Checkout { mocks: Mocks::NoMocks, ..*checkout }, effects))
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

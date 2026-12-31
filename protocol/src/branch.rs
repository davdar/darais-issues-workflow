//! Machine 2: an issue's branch, `issue/<issue>`.
//!
//! `PROTOCOL.md`, "2. An issue's branch". The rules are `SKILL.md`'s
//! "Branches and worktrees", "Merging into the development branch" and
//! "Closing an issue" (step 3).
//!
//! A branch's state has two parts: where it is in its life ([`Phase`]), and
//! what the remote has of it ([`OnRemote`]). What a merge waits for beyond
//! them is outside the branch, and so is carried by the transition: a
//! person's "merge" is in the issue, and whether the branch contains the
//! development branch depends on where that branch is now.

use crate::actors::Role;
use crate::config::{Checks, Config, Remote, Worktrees};
use crate::effects::{delete_issue_branch_on_remote, pull_development, push_development};
use crate::effects::{push_issue_branch, rule, script, Command, Effect, Refusal};

// ---------------------------------------------------------------- states

/// An issue's branch.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Branch {
    /// Where it is in its life.
    pub phase: Phase,
    /// What it was made from. It never changes.
    pub base: Base,
    /// What the remote has of it.
    pub on_remote: OnRemote,
}

/// Where an issue's branch is in its life.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Phase {
    /// The issue has no branch: its work, so far, is in its file.
    NoBranch,
    /// Work in progress: the branch's last commit is one that the full
    /// checks haven't passed on.
    InProgress,
    /// The full checks passed on its last commit.
    Checked,
    /// Checked, and the Agent's hand-off ended with a "Merge request".
    MergeRequested,
    /// The development branch has moved to it, by a fast-forward.
    Merged,
    /// Deleted, in the main checkout and on the remote, after its issue
    /// closed.
    Deleted,
}

/// What a branch was made from.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Base {
    /// The development branch: "One branch per issue, `issue/<issue>`, made
    /// from the development branch."
    Development,
    /// Another issue's branch, whose unmerged work it needs: *stacked*.
    /// (FINDING 18.)
    AnotherIssuesBranch,
}

/// What the remote has of an issue's branch. An issue's branch goes to the
/// development branch's remote; with `development.remote: none`, it is
/// always [`OnRemote::Absent`].
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum OnRemote {
    /// The remote doesn't have the branch: never pushed, or deleted there.
    Absent,
    /// The remote has it, without its newest commits.
    Behind,
    /// The remote has its last commit.
    Current,
}

// ---------------------------------------------------------------- transitions

/// What can happen to an issue's branch. `by` is what the one who does it
/// is to the branch's issue. A `bool` is a fact from outside the machine.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Transition {
    /// The branch is made, from the development branch or, stacked, from
    /// another issue's branch.
    Create { by: Role, from: Base },
    /// A commit of work. Never an amended one, and never a rebase.
    Commit { by: Role },
    /// The development branch is merged into the issue's branch, to take in
    /// other issues' work.
    MergeDevelopmentIn { by: Role, conflict: Conflict },
    /// `full-checks.sh <issue>`, on the branch's last commit.
    RunFullChecks { by: Role, passed: bool },
    /// `git push <remote> issue/<issue>`
    Push { by: Role },
    /// The Agent's hand-off ends with a section headed "Merge request".
    /// `work_looks_finished`: the Agent has nothing left to build, and
    /// nothing left to ask but the merge itself. `contains_development`:
    /// `git merge-base --is-ancestor <development branch> issue/<issue>`.
    RequestMerge { by: Role, work_looks_finished: bool, contains_development: bool },
    /// The development branch is moved to the issue's branch.
    /// `person_wrote_merge`: a person asked for this merge, in the issue
    /// ("merge", or "close"). `contains_development`: as above, after the
    /// pull. `base_has_merged`: for a stacked branch, the issue it was made
    /// from has merged.
    Merge { by: Role, person_wrote_merge: bool, contains_development: bool, base_has_merged: bool },
    /// The branch is deleted, here and on the remote, and its checks
    /// checkout with it. `issue_is_closed`: its issue is in `closed/`.
    Delete { by: Role, issue_is_closed: bool },
}

/// How a merge of the development branch into an issue's branch goes.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Conflict {
    /// No conflict.
    None,
    /// A mechanical one, which the subagent resolves.
    Mechanical,
    /// One that needs a decision: two people's changes disagree in what
    /// they intend.
    NeedsDecision,
}

/// The next state of a branch, with what was run, or why not.
pub type Outcome = Result<(Branch, Vec<Effect>), Refusal>;

/// Machine 2's transition function.
pub fn step(branch: &Branch, transition: &Transition, config: &Config) -> Outcome {
    match *transition {
        Transition::Create { by, from } => create(branch, by, from, config),
        Transition::Commit { by } => commit(branch, by, config),
        Transition::MergeDevelopmentIn { by, conflict } => {
            merge_development_in(branch, by, conflict, config)
        }
        Transition::RunFullChecks { by, passed } => run_full_checks(branch, by, passed, config),
        Transition::Push { by } => push(branch, by, config),
        Transition::RequestMerge { by, work_looks_finished, contains_development } => {
            request_merge(branch, by, work_looks_finished, contains_development, config)
        }
        Transition::Merge { by, person_wrote_merge, contains_development, base_has_merged } => {
            merge(branch, by, person_wrote_merge, contains_development, base_has_merged, config)
        }
        Transition::Delete { by, issue_is_closed } => delete(branch, by, issue_is_closed, config),
    }
}

// ---------------------------------------------------------------- who

/// Who changes an issue's branch: `SKILL.md`, "Branches and worktrees".
/// "The work on a branch is done by subagents, each in a temporary worktree
/// that Claude Code makes for it. [...] Every change to the branch goes
/// this way, small ones included." Nothing checks it.
fn works_on_branch(by: Role, config: &Config) -> Result<(), Refusal> {
    match (by, config.worktrees) {
        (Role::Subagent, Worktrees::Temporary | Worktrees::PerIssue) => Ok(()),
        (Role::OwnersAgent, Worktrees::Temporary) => Err(rule(
            "the main session stays in the main checkout, on the development branch: a \
             subagent changes the branch, in a temporary worktree",
        )),
        // FINDING 19: with one long-lived worktree per issue, "where the
        // Agent can commit in a worktree it made itself", nothing says
        // whether the main session or a subagent works there. The model
        // lets both.
        (Role::OwnersAgent, Worktrees::PerIssue) => Ok(()),
        (Role::Owner | Role::OtherPerson, Worktrees::Temporary | Worktrees::PerIssue) => {
            Err(rule("an issue's branch is worked on by its Owner's Agent: a person reads it"))
        }
        (Role::OtherPersonsAgent, Worktrees::Temporary | Worktrees::PerIssue) => {
            Err(rule("nobody works on an issue that isn't assigned to them"))
        }
    }
}

/// Who merges, pushes, runs the full checks and deletes: the main session
/// of the Owner's Agent, in the main checkout. "It triages, edits and
/// commits issue files (in the issues directory), merges and pushes, all
/// there."
fn main_session(by: Role) -> Result<(), Refusal> {
    match by {
        Role::OwnersAgent => Ok(()),
        Role::Subagent => Err(rule(
            "a subagent works in its worktree, on the issue's branch: the main session \
             merges and pushes",
        )),
        Role::Owner | Role::OtherPerson => {
            Err(rule("the Owner's Agent does it: a person asks for it, in the issue"))
        }
        Role::OtherPersonsAgent => {
            Err(rule("nobody works on an issue that isn't assigned to them"))
        }
    }
}

// ---------------------------------------------------------------- work

/// `Create`: `SKILL.md`, "Branches and worktrees" ("One branch per issue",
/// and "A branch that needs another issue's unmerged work").
fn create(branch: &Branch, by: Role, from: Base, config: &Config) -> Outcome {
    works_on_branch(by, config)?;
    match branch.phase {
        Phase::NoBranch => {}
        Phase::InProgress | Phase::Checked | Phase::MergeRequested | Phase::Merged => {
            return Err(script("the branch exists already"))
        }
        // An issue's name is unique, open and closed, so its branch's name
        // is not used again.
        Phase::Deleted => return Err(rule("the issue is closed: its branch is not made again")),
    }
    let effect = match config.worktrees {
        // In the subagent's worktree: `git switch -c issue/<issue>
        // <development branch>`, or from the other issue's branch.
        Worktrees::Temporary => Effect::Run(Command::GitSwitchCreate),
        Worktrees::PerIssue => Effect::Run(Command::GitWorktreeAdd),
    };
    let made = Branch { phase: Phase::InProgress, base: from, on_remote: OnRemote::Absent };
    Ok((made, vec![effect]))
}

/// `Commit`: `SKILL.md`, "Branches and worktrees" (a subagent's brief:
/// "never rebase, and never amend", "commit work in progress often").
fn commit(branch: &Branch, by: Role, config: &Config) -> Outcome {
    works_on_branch(by, config)?;
    match branch.phase {
        // Any new commit is one that the checks haven't run on, and a
        // "Merge request" was for the commit before it. After a merge, the
        // issue may go on: the branch is in progress again.
        Phase::InProgress | Phase::Checked | Phase::MergeRequested | Phase::Merged => {}
        Phase::NoBranch => return Err(script("there is no branch: it is made first")),
        Phase::Deleted => return Err(script("the branch is deleted")),
    }
    let worked =
        Branch { phase: Phase::InProgress, on_remote: left_behind(branch.on_remote), ..*branch };
    Ok((worked, with_switch_back(vec![Effect::Run(Command::GitCommitOnIssueBranch)], config)))
}

/// `MergeDevelopmentIn`: `SKILL.md`, "Branches and worktrees" ("the
/// development branch is merged into it"), "Merging into the development
/// branch" ("A conflict").
fn merge_development_in(branch: &Branch, by: Role, conflict: Conflict, config: &Config) -> Outcome {
    works_on_branch(by, config)?;
    match branch.phase {
        Phase::InProgress | Phase::Checked | Phase::MergeRequested | Phase::Merged => {}
        Phase::NoBranch => return Err(script("there is no branch: it is made first")),
        Phase::Deleted => return Err(script("the branch is deleted")),
    }
    match conflict {
        // The merge makes a commit, which the checks haven't run on: "the
        // full checks run again".
        Conflict::None | Conflict::Mechanical => {
            let merged_in = Branch {
                phase: Phase::InProgress,
                on_remote: left_behind(branch.on_remote),
                ..*branch
            };
            Ok((
                merged_in,
                with_switch_back(vec![Effect::Run(Command::GitMergeDevelopmentIn)], config),
            ))
        }
        // Not resolved by guessing: the branch stays as it was.
        Conflict::NeedsDecision => Ok((
            *branch,
            with_switch_back(
                vec![
                    Effect::Run(Command::GitMergeDevelopmentIn),
                    Effect::Run(Command::GitMergeAbort),
                    Effect::ByHand(
                        "the Agent writes the conflict up in the issue, with both sides \
                         shown, for the Owner, or for the other person in a block for them",
                    ),
                ],
                config,
            ),
        )),
    }
}

/// The remote, after a new commit on the branch: it no longer has the last
/// one.
fn left_behind(on_remote: OnRemote) -> OnRemote {
    match on_remote {
        OnRemote::Absent => OnRemote::Absent,
        OnRemote::Behind | OnRemote::Current => OnRemote::Behind,
    }
}

/// A subagent in a temporary worktree ends with `git switch -`, "so that
/// Claude Code removes the worktree".
fn with_switch_back(mut effects: Vec<Effect>, config: &Config) -> Vec<Effect> {
    match config.worktrees {
        Worktrees::Temporary => effects.push(Effect::Run(Command::GitSwitchBack)),
        Worktrees::PerIssue => {}
    }
    effects
}

// ---------------------------------------------------------------- the checks

/// `RunFullChecks`: `SKILL.md`, "Branches and worktrees" ("The full checks
/// run in the issue's checks checkout"; the steps are the `checks` of the
/// project's `config.yaml`), "Merging into the development
/// branch" ("the checks have always run on exactly the commit that the
/// development branch becomes").
fn run_full_checks(branch: &Branch, by: Role, passed: bool, config: &Config) -> Outcome {
    main_session(by)?;
    // FINDING 7: `full-checks.sh` checks out the branch as it is when it
    // starts. Nothing says that no subagent may commit meanwhile, and
    // nothing records which commit passed, but the Agent's words in the
    // issue.
    match (config.checks, passed) {
        (Checks::Steps, true | false) => {}
        // FINDING 7: with no steps, the script checks the branch out, runs
        // nothing, and passes: the branch is "checked" all the same.
        (Checks::NoSteps, true) => {}
        (Checks::NoSteps, false) => {
            return Err(script("the project's checks have no steps: there is nothing to fail"))
        }
    }
    let effects = vec![Effect::Run(Command::FullChecks)];
    let phase = match (branch.phase, passed) {
        (Phase::InProgress | Phase::Checked, true) => Phase::Checked,
        (Phase::MergeRequested, true) => Phase::MergeRequested,
        // Run again on a merged branch, they change nothing.
        (Phase::Merged, true | false) => Phase::Merged,
        (Phase::InProgress | Phase::Checked | Phase::MergeRequested, false) => Phase::InProgress,
        (Phase::NoBranch | Phase::Deleted, true | false) => {
            return Err(script("there is no branch to check out"))
        }
    };
    Ok((Branch { phase, ..*branch }, effects))
}

// ---------------------------------------------------------------- the remote

/// `Push`: `SKILL.md`, "Branches and worktrees" ("An issue's branch is
/// pushed at each hand-off that has new commits on it"), "A round", step 6.
/// With `development.remote: none`, it is skipped.
fn push(branch: &Branch, by: Role, config: &Config) -> Outcome {
    main_session(by)?;
    match branch.phase {
        Phase::InProgress | Phase::Checked | Phase::MergeRequested | Phase::Merged => {}
        Phase::NoBranch | Phase::Deleted => return Err(script("there is no branch to push")),
    }
    let on_remote = match config.development.remote {
        Remote::Named(_) => OnRemote::Current,
        Remote::None => OnRemote::Absent,
    };
    Ok((Branch { on_remote, ..*branch }, vec![push_issue_branch(config)]))
}

// ---------------------------------------------------------------- merging

/// `RequestMerge`: `SKILL.md`, "Merging into the development branch" ("The
/// request to merge comes when the issue's work looks finished"). Nothing
/// checks it.
fn request_merge(
    branch: &Branch,
    by: Role,
    work_looks_finished: bool,
    contains_development: bool,
    config: &Config,
) -> Outcome {
    main_session(by)?;
    if !work_looks_finished {
        return Err(rule(
            "a hand-off before the work looks finished has no \"Merge request\", and \
             doesn't ask about merging",
        ));
    }
    if !contains_development {
        return Err(rule("a subagent merges the development branch into the issue's branch first"));
    }
    match branch.phase {
        Phase::Checked => {}
        Phase::InProgress => {
            return Err(rule("the full checks are run on the result first, and pass"))
        }
        Phase::MergeRequested => return Err(rule("the merge is requested already")),
        Phase::NoBranch | Phase::Merged | Phase::Deleted => {
            return Err(rule("there is nothing to merge"))
        }
    }
    // "the branch is pushed, and the hand-off ends with a section headed
    // "Merge request"".
    match (branch.on_remote, config.development.remote) {
        (OnRemote::Current, Remote::Named(_)) => {}
        (OnRemote::Absent | OnRemote::Behind, Remote::Named(_)) => {
            return Err(rule("the branch is pushed first"))
        }
        (OnRemote::Absent | OnRemote::Behind | OnRemote::Current, Remote::None) => {}
    }
    Ok((
        Branch { phase: Phase::MergeRequested, ..*branch },
        vec![Effect::ByHand(
            "a section headed \"Merge request\" in the issue: what the branch changes, the \
             full checks' results and the commit they ran on, how to read it, and the \
             response block for the person who approves",
        )],
    ))
}

/// `Merge`: `SKILL.md`, "Merging into the development branch" ("Merging, in
/// the next round"), and its first sentence: "An Agent merges into the
/// development branch only when a person has asked for that merge, in the
/// issue." Nothing checks it but git's `--ff-only`.
fn merge(
    branch: &Branch,
    by: Role,
    person_wrote_merge: bool,
    contains_development: bool,
    base_has_merged: bool,
    config: &Config,
) -> Outcome {
    main_session(by)?;
    // FINDING 16: whose "merge" it must be, and whether it still stands
    // once the branch has commits that its writer never saw.
    if !person_wrote_merge {
        return Err(rule("a person asks for the merge, in the issue: \"merge\", or \"close\""));
    }
    // "It merges after that issue has merged, with the development branch
    // merged into it then."
    match (branch.base, base_has_merged) {
        (Base::Development, true | false) => {}
        (Base::AnotherIssuesBranch, true) => {}
        (Base::AnotherIssuesBranch, false) => {
            return Err(rule("a stacked branch merges after the issue it was made from"))
        }
    }
    // Step 2: "If the development branch has commits that the issue's
    // branch lacks [...], a subagent merges the development branch into the
    // issue's branch, and the full checks run again."
    if !contains_development {
        return Err(script(
            "the development branch has commits that the issue's branch lacks: `git merge \
             --ff-only` fails, and the development branch is merged into the issue's first",
        ));
    }
    match branch.phase {
        // "So the checks have always run on exactly the commit that the
        // development branch becomes."
        Phase::Checked | Phase::MergeRequested => {}
        Phase::InProgress => {
            return Err(rule("the full checks haven't passed on the branch's last commit"))
        }
        Phase::NoBranch | Phase::Merged | Phase::Deleted => {
            return Err(rule("there is nothing to merge"))
        }
    }
    let on_remote = match config.development.remote {
        Remote::Named(_) => OnRemote::Current,
        Remote::None => OnRemote::Absent,
    };
    Ok((
        Branch { phase: Phase::Merged, on_remote, ..*branch },
        vec![
            // Step 1.
            pull_development(config),
            // Step 3. (What a refused push does is machine 3's, and
            // FINDING 1.)
            Effect::Run(Command::GitMergeIssueBranch),
            push_development(config),
            // Step 4.
            push_issue_branch(config),
            Effect::ByHand("a section in the issue that says what was merged, by its commit"),
        ],
    ))
}

// ---------------------------------------------------------------- deleting

/// `Delete`: `SKILL.md`, "Closing an issue", step 3. `issues.py close`
/// prints the commands, and doesn't run them.
fn delete(branch: &Branch, by: Role, issue_is_closed: bool, config: &Config) -> Outcome {
    main_session(by)?;
    if !issue_is_closed {
        return Err(rule("an issue's branch is deleted when the issue closes"));
    }
    match branch.phase {
        Phase::Merged => {}
        // `git branch -d` refuses a branch that isn't merged. (FINDING 13:
        // so nothing deletes a branch whose work is not to be merged.)
        Phase::InProgress | Phase::Checked | Phase::MergeRequested => {
            return Err(script("the branch is not merged: `git branch -d` refuses it"))
        }
        Phase::NoBranch | Phase::Deleted => return Err(script("there is no branch to delete")),
    }
    let mut effects = Vec::new();
    match config.worktrees {
        Worktrees::Temporary => {}
        Worktrees::PerIssue => effects.push(Effect::Run(Command::GitWorktreeRemove)),
    }
    effects.push(Effect::Run(Command::GitDeleteIssueBranch));
    // "and on the remote, if it was pushed there".
    match branch.on_remote {
        OnRemote::Behind | OnRemote::Current => effects.push(delete_issue_branch_on_remote(config)),
        OnRemote::Absent => {}
    }
    match config.worktrees {
        Worktrees::Temporary => effects.push(Effect::Run(Command::RemoveChecksCheckout)),
        Worktrees::PerIssue => {}
    }
    Ok((Branch { phase: Phase::Deleted, on_remote: OnRemote::Absent, ..*branch }, effects))
}

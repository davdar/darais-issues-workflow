//! Machine 5: a round, "make progress on issues".
//!
//! `PROTOCOL.md`, "5. A round". The rules are `SKILL.md`'s "A round" and
//! "Keeping this skill current".
//!
//! The other four machines say what may happen to an issue, a branch, a
//! checkout and a release. This one says when: it is the order in which an
//! Agent's main session makes their transitions, from its person's "make
//! progress on issues" to its report. Every transition here is the Agent's
//! main session's, so none carries a `by`.

use crate::checkout::Pull;
use crate::config::{Config, SkillKind, UpdatedBy};
use crate::effects::{first_step, publish_issue_file, pull_issues, push_development};
use crate::effects::{push_issue_branch, rule, Command, Effect, Refusal};

// ---------------------------------------------------------------- states

/// Where a round is.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Round {
    /// Its person has asked for it.
    Start,
    /// Step 1, first half: the skill's checkout is current, and the
    /// project's settings are read.
    SkillChecked,
    /// Step 1, second half: its person's changes are committed, the issues
    /// pulled and pushed, the code pulled.
    Synced,
    /// Step 2: the Agent knows what is ready, and holds nothing.
    Triaged,
    /// Steps 3 to 7: the Agent holds an issue (or `TODO.md`), or several,
    /// and works on them.
    Working,
    /// A look found nothing ready.
    NothingReady,
    /// The Agent has reported, once: the round is over.
    Reported,
    /// The round stopped before its work: its person must do something
    /// first.
    Stopped,
}

// ---------------------------------------------------------------- transitions

/// What a round does next.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Transition {
    /// The checkout has no issues directory, or one with no `.git` of its
    /// own.
    FindNoIssuesDirectory,
    /// "Check this skill is current". `first_round_of_session`: the skill
    /// is checked once per session. `hook_line_in_context`: the line that
    /// `update.sh` prints is in the session's context.
    CheckSkill { first_round_of_session: bool, hook_line_in_context: bool, versions: Versions },
    /// "Then commit its person's changes, pull twice, and push".
    Synchronize { issues_pull: Pull },
    /// "Triage with `issues.py list --mine`".
    Triage { found: Found },
    /// "Lock it before anything else". `todo_is_ready`: `TODO.md` is "Ready
    /// for Agent" and not taken yet. `another_asks_for_a_merge`: a ready
    /// issue that isn't this one has a response that asks for a merge.
    TakeNext { what: Next, todo_is_ready: bool, another_asks_for_a_merge: bool },
    /// The Agent releases what it holds, and publishes it. `holds_another`:
    /// it still holds another issue.
    HandOff { what: Held, holds_another: bool },
    /// "Before it reports, the round looks again": step 1's commands, once
    /// more. `ready_issues_left`: the last triage showed an issue that
    /// isn't taken yet. `only_waiting_for_a_subagent`: the Agent has
    /// nothing to do but wait for one.
    LookAgain { issues_pull: Pull, ready_issues_left: bool, only_waiting_for_a_subagent: bool },
    /// "The Agent reports once, at the end".
    Report,
}

/// The skill's version, at the top of `SKILL.md`, against the project's
/// `workflow-version`.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Versions {
    /// The project has applied this version.
    Same,
    /// The skill's is newer: the project applies it.
    SkillNewer(NewVersion),
    /// The project's is newer: someone else migrated the project, and this
    /// checkout of the skill is behind.
    ProjectNewer { skill_can_be_updated: bool },
}

/// What a newer version of the skill asks of a project.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum NewVersion {
    /// A new major version: the issues directory needs migrating.
    Major { its_person_said_yes: bool },
    /// It changes files on the development branch: the collaboration
    /// guide's part one, the `Makefile`'s targets.
    ChangesDevelopmentBranch { its_person_said_yes: bool },
    /// It changes nothing on the development branch.
    ChangesIssuesDirectoryOnly,
}

/// What a triage shows.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Found {
    /// `TODO.md` or an issue of its person's is "Ready for Agent" (or a
    /// stale "Agent Working"), and not "awaiting response".
    SomethingReady,
    /// Nothing is.
    NothingReady,
}

/// What the Agent takes next.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Next {
    /// `TODO.md`: `issues.py take TODO`.
    Todo,
    /// An issue of its person's that the triage showed as ready: `issues.py
    /// take <issue>`.
    Issue { its_response_asks_for_a_merge: bool },
    /// A new issue, from an item of `TODO.md` or from work found along the
    /// way: `issues.py new <issue> --status working [--parent <issue>]`.
    NewIssue,
}

/// What the Agent hands off.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Held {
    /// `TODO.md`, empty: `issues.py release TODO owner`.
    Todo,
    /// An issue. `branch_has_new_commits`: its branch has commits that
    /// aren't pushed.
    Issue { branch_has_new_commits: bool },
}

/// The next state of a round, with what was run, or why not.
pub type Outcome = Result<(Round, Vec<Effect>), Refusal>;

/// Machine 5's transition function.
pub fn step(round: &Round, transition: &Transition, config: &Config) -> Outcome {
    match *transition {
        Transition::FindNoIssuesDirectory => find_no_issues_directory(round),
        Transition::CheckSkill { first_round_of_session, hook_line_in_context, versions } => {
            check_skill(round, first_round_of_session, hook_line_in_context, versions, config)
        }
        Transition::Synchronize { issues_pull } => synchronize(round, issues_pull, config),
        Transition::Triage { found } => triage(round, found),
        Transition::TakeNext { what, todo_is_ready, another_asks_for_a_merge } => {
            take_next(round, what, todo_is_ready, another_asks_for_a_merge)
        }
        Transition::HandOff { what, holds_another } => hand_off(round, what, holds_another, config),
        Transition::LookAgain { issues_pull, ready_issues_left, only_waiting_for_a_subagent } => {
            look_again(round, issues_pull, ready_issues_left, only_waiting_for_a_subagent, config)
        }
        Transition::Report => report(round),
    }
}

/// What a transition out of order is refused with. Nothing checks a round's
/// order: it is the Agent's to keep.
fn out_of_order(why: &'static str) -> Outcome {
    Err(rule(why))
}

// ---------------------------------------------------------------- step 1

/// `FindNoIssuesDirectory`: `SKILL.md`, "Where the issues live": "An Agent
/// that finds no issues directory, or one with no `.git` of its own, asks
/// its person to run it, and does nothing else."
fn find_no_issues_directory(round: &Round) -> Outcome {
    match round {
        Round::Start => Ok((
            Round::Stopped,
            vec![Effect::ByHand(
                "the Agent asks its person to run `sh <checkout>/issues-setup.sh` in their \
                 own terminal: a sandbox may not create a repository",
            )],
        )),
        Round::SkillChecked
        | Round::Synced
        | Round::Triaged
        | Round::Working
        | Round::NothingReady
        | Round::Reported
        | Round::Stopped => out_of_order("the round is past its start"),
    }
}

/// `CheckSkill`: `SKILL.md`, "Keeping this skill current", and "A round",
/// step 1.
fn check_skill(
    round: &Round,
    first_round_of_session: bool,
    hook_line_in_context: bool,
    versions: Versions,
    config: &Config,
) -> Outcome {
    match round {
        Round::Start => {}
        Round::SkillChecked
        | Round::Synced
        | Round::Triaged
        | Round::Working
        | Round::NothingReady
        | Round::Reported
        | Round::Stopped => return out_of_order("the skill is checked first in a round, and once"),
    }
    let mut effects = update_skill(first_round_of_session, hook_line_in_context, config);
    match versions {
        Versions::Same => Ok((Round::SkillChecked, effects)),
        Versions::SkillNewer(NewVersion::Major { its_person_said_yes }) => {
            // "The Agent shows its person the migration before applying it,
            // and does nothing else in that round."
            if its_person_said_yes {
                effects.push(Effect::ByHand(
                    "the Agent migrates the issues directory as `CHANGELOG.md` says, once the \
                     others have pushed their changes to issues",
                ));
            } else {
                effects.push(Effect::ByHand("the Agent shows its person the migration"));
            }
            Ok((Round::Stopped, effects))
        }
        Versions::SkillNewer(NewVersion::ChangesDevelopmentBranch { its_person_said_yes }) => {
            if its_person_said_yes {
                // "The development branch's part, the issues directory's
                // part and the project's workflow version together".
                effects.push(Effect::ByHand(
                    "the Agent applies `CHANGELOG.md`, from the project's version to this one, \
                     and sets the project's workflow version",
                ));
                effects.push(Effect::Run(Command::GitCommitWorkflowFiles));
                effects.push(push_development(config));
                effects.extend(publish_issue_file(config));
            } else {
                // "Until then the round goes on with the project as it is."
                effects.push(Effect::ByHand(
                    "the Agent shows its person, in its reply, what the version changes on \
                     the development branch",
                ));
            }
            Ok((Round::SkillChecked, effects))
        }
        // "A version that changes nothing on the development branch is
        // applied without asking."
        Versions::SkillNewer(NewVersion::ChangesIssuesDirectoryOnly) => {
            effects.push(Effect::ByHand(
                "the Agent applies `CHANGELOG.md`, from the project's version to this one, and \
                 sets the project's workflow version",
            ));
            effects.extend(publish_issue_file(config));
            Ok((Round::SkillChecked, effects))
        }
        // "The Agent updates the skill before doing anything else, and
        // stops if it can't."
        Versions::ProjectNewer { skill_can_be_updated } => {
            effects.extend(update_by_agent(config));
            if skill_can_be_updated {
                Ok((Round::SkillChecked, effects))
            } else {
                Ok((Round::Stopped, effects))
            }
        }
    }
}

/// How the skill's checkout is made current, by `skill.updated-by`.
fn update_skill(
    first_round_of_session: bool,
    hook_line_in_context: bool,
    config: &Config,
) -> Vec<Effect> {
    // "Nothing to run [...] after the session's first round": the skill's
    // text is loaded once per session.
    if !first_round_of_session {
        return vec![];
    }
    match (config.skill.updated_by, hook_line_in_context) {
        // `update.sh` ran when the session started, outside the sandbox:
        // "When that line is in context, the Agent runs nothing".
        (UpdatedBy::Hook, true) => vec![],
        // "If the line is missing, the hook isn't set up [...]: the Agent
        // updates the clone itself".
        (UpdatedBy::Hook, false) => update_by_agent(config),
        (UpdatedBy::Agent, true | false) => update_by_agent(config),
    }
}

/// The Agent's own update of the skill's checkout, by `skill.kind`.
fn update_by_agent(config: &Config) -> Vec<Effect> {
    match config.skill.kind {
        // `cd <checkout>`, `git pull --ff-only`, `cd` back: "There's
        // nothing to commit in the project".
        SkillKind::Clone | SkillKind::Link => vec![Effect::Run(Command::GitPullSkill)],
        // "If the checkout moved, the Agent commits it on the development
        // branch". FINDING 15: nothing says that this commit waits for a
        // yes, nor that it is pushed.
        SkillKind::Submodule => vec![
            Effect::Run(Command::GitSubmoduleUpdate),
            Effect::Run(Command::GitCommitWorkflowFiles),
        ],
    }
}

/// `Synchronize`: `SKILL.md`, "A round", step 1.
fn synchronize(round: &Round, issues_pull: Pull, config: &Config) -> Outcome {
    match round {
        Round::SkillChecked => synchronized(issues_pull, Round::Synced, config),
        Round::Start => out_of_order("the skill is checked first"),
        Round::Synced | Round::Triaged | Round::Working | Round::NothingReady => {
            out_of_order("step 1 is run again by a look, once the round's work is handed off")
        }
        Round::Reported | Round::Stopped => out_of_order("the round is over"),
    }
}

/// Step 1's commands, and where the round is after them.
fn synchronized(issues_pull: Pull, next: Round, config: &Config) -> Outcome {
    match issues_pull {
        Pull::Done => Ok((next, first_step(config))),
        // "If a pull or the push fails for want of a network, the Agent
        // says so and goes on."
        Pull::NoNetwork => {
            let mut effects = first_step(config);
            effects.push(Effect::ByHand("the Agent says that the network failed, and goes on"));
            Ok((next, effects))
        }
        // "The Agent puts the folder back as it was [...], changes nothing
        // more, and tells its person which file it is." FINDING 11: the
        // text doesn't say that the round stops. The model stops it: its
        // hand-offs couldn't be pushed.
        Pull::Conflict => Ok((
            Round::Stopped,
            vec![
                Effect::Run(Command::IssuesCommit),
                pull_issues(config),
                Effect::Run(Command::GitRebaseAbort),
                Effect::ByHand("the Agent tells its person which file the conflict is in"),
            ],
        )),
    }
}

// ---------------------------------------------------------------- steps 2 to 7

/// `Triage`: `SKILL.md`, "A round", step 2: "only the files it shows as
/// "Ready for Agent" (or an "Agent Working" that may be stale [...]), and
/// not marked "awaiting response", are this round's work, and only they are
/// read further."
fn triage(round: &Round, found: Found) -> Outcome {
    match round {
        Round::Synced => {}
        Round::Start | Round::SkillChecked => {
            return out_of_order("its person's changes are committed, and the issues pulled, first")
        }
        Round::Triaged | Round::Working | Round::NothingReady => {
            return out_of_order("a triage follows step 1's commands")
        }
        Round::Reported | Round::Stopped => return out_of_order("the round is over"),
    }
    // The triage also shows each "Agent Blocked" issue's blockers; one
    // whose blockers have all closed is unblocked (machine 1's `Unblock`).
    let next = match found {
        Found::SomethingReady => Round::Triaged,
        Found::NothingReady => Round::NothingReady,
    };
    Ok((next, vec![Effect::Run(Command::IssuesListMine)]))
}

/// `TakeNext`: `SKILL.md`, "A round", steps 3, 4, 5 and 7.
fn take_next(
    round: &Round,
    what: Next,
    todo_is_ready: bool,
    another_asks_for_a_merge: bool,
) -> Outcome {
    match round {
        // "An issue is taken when its work starts, not all of a round's
        // issues at once"; but an Agent may hold several: `TODO.md` and
        // the new issue it is writing, or issues whose subagents work side
        // by side.
        Round::Triaged | Round::Working => {}
        Round::Start | Round::SkillChecked | Round::Synced => {
            return out_of_order("triage comes before reading any issue")
        }
        Round::NothingReady => return out_of_order("the triage found nothing ready"),
        Round::Reported | Round::Stopped => return out_of_order("the round is over"),
    }
    match what {
        // "`TODO.md` first, if it's "Ready for Agent"."
        Next::Todo => {
            if !todo_is_ready {
                return out_of_order("`TODO.md` is not \"Ready for Agent\"");
            }
            Ok((Round::Working, vec![Effect::Run(Command::IssuesTake)]))
        }
        Next::Issue { its_response_asks_for_a_merge } => {
            if todo_is_ready {
                return out_of_order("`TODO.md` comes first");
            }
            // "Among the issues of step 4, one whose response asks for a
            // merge comes first".
            if another_asks_for_a_merge && !its_response_asks_for_a_merge {
                return out_of_order("an issue whose response asks for a merge comes first");
            }
            Ok((Round::Working, vec![Effect::Run(Command::IssuesTake)]))
        }
        // Written while "Agent Working", then released: so the Agent holds
        // `TODO.md`, or the issue the work was found in, as it makes it.
        Next::NewIssue => match round {
            Round::Working => Ok((Round::Working, vec![Effect::Run(Command::IssuesNew)])),
            Round::Triaged => out_of_order(
                "a new issue comes from `TODO.md` or from an issue that the Agent holds",
            ),
            Round::Start
            | Round::SkillChecked
            | Round::Synced
            | Round::NothingReady
            | Round::Reported
            | Round::Stopped => out_of_order("triage comes before reading any issue"),
        },
    }
}

/// `HandOff`: `SKILL.md`, "A round", steps 5 and 6 ("Every hand-off is
/// pushed"), and "Copies for review". It is machine 1's `Release`, then
/// machine 2's `Push`.
fn hand_off(round: &Round, what: Held, holds_another: bool, config: &Config) -> Outcome {
    match round {
        Round::Working => {}
        Round::Start
        | Round::SkillChecked
        | Round::Synced
        | Round::Triaged
        | Round::NothingReady
        | Round::Reported
        | Round::Stopped => return out_of_order("the Agent holds nothing to hand off"),
    }
    let effects = match what {
        // git ignores `TODO.md`: its release is the whole of it.
        Held::Todo => vec![Effect::Run(Command::IssuesRelease)],
        Held::Issue { branch_has_new_commits } => {
            let mut effects = vec![
                // What the Owner will want to look at, from the branch's
                // commits, in `mocks/<issue>/`.
                Effect::Run(Command::CopyForReview),
                Effect::Run(Command::IssuesRelease),
            ];
            effects.extend(publish_issue_file(config));
            // "If the issue's branch has new commits, that branch is pushed
            // too".
            if branch_has_new_commits {
                effects.push(push_issue_branch(config));
            }
            effects
        }
    };
    let next = if holds_another { Round::Working } else { Round::Triaged };
    Ok((next, effects))
}

// ---------------------------------------------------------------- step 8

/// `LookAgain`: `SKILL.md`, "A round", step 8.
fn look_again(
    round: &Round,
    issues_pull: Pull,
    ready_issues_left: bool,
    only_waiting_for_a_subagent: bool,
    config: &Config,
) -> Outcome {
    match round {
        // "When everything the round took is handed off, and none of its
        // subagents is still working, the Agent runs step 1's commands
        // again [...] and the triage of step 2."
        Round::Triaged => {
            if ready_issues_left {
                return out_of_order("the last triage's ready issues are worked on first");
            }
            synchronized(issues_pull, Round::Synced, config)
        }
        // "A look is also due when the Agent has nothing to do but wait for
        // a subagent: an issue that became ready is taken then, if its work
        // can go on beside the subagent's."
        Round::Working => {
            if !only_waiting_for_a_subagent {
                return out_of_order("the Agent doesn't poll: it looks when its work is done");
            }
            let mut effects = first_step(config);
            effects.push(Effect::Run(Command::IssuesListMine));
            match issues_pull {
                Pull::Done | Pull::NoNetwork => Ok((Round::Working, effects)),
                // FINDING 11, as in `synchronized`. The issues it holds
                // stay held.
                Pull::Conflict => Ok((
                    Round::Working,
                    vec![
                        Effect::Run(Command::IssuesCommit),
                        pull_issues(config),
                        Effect::Run(Command::GitRebaseAbort),
                        Effect::ByHand("the Agent tells its person which file the conflict is in"),
                    ],
                )),
            }
        }
        Round::Start | Round::SkillChecked | Round::Synced => {
            out_of_order("the round hasn't done its first look yet")
        }
        // "The round ends when a look finds nothing ready."
        Round::NothingReady => out_of_order("the last look found nothing ready: the round reports"),
        Round::Reported | Round::Stopped => out_of_order("the round is over"),
    }
}

/// `Report`: `SKILL.md`, "A round", step 8: "The Agent reports once, at the
/// end, on all that the round did, and says in a line what it picked up
/// along the way."
fn report(round: &Round) -> Outcome {
    match round {
        Round::NothingReady => Ok((
            Round::Reported,
            vec![Effect::ByHand("the Agent's report to its person, on all that the round did")],
        )),
        Round::Triaged | Round::Working => {
            out_of_order("the round ends when a look finds nothing ready")
        }
        Round::Start | Round::SkillChecked | Round::Synced => {
            out_of_order("the round hasn't looked yet")
        }
        Round::Reported => out_of_order("the Agent reports once"),
        Round::Stopped => out_of_order("the round stopped: the Agent has told its person why"),
    }
}

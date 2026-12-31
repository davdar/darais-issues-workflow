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
//!
//! A round starts with the skill itself: its checkout is updated
//! ([`Transition::UpdateSkill`], the one place that says how), and its
//! version is checked against the session's text and the project's
//! ([`Transition::CheckSkill`]).

use crate::checkout::Pull;
use crate::config::{Config, SkillKind};
use crate::effects::{publish_hand_off, publish_issue_file, pull_issues, push_development};
use crate::effects::{push_issue_branch, rule, sync_commands, Command, Effect, Refusal};

// ---------------------------------------------------------------- states

/// Where a round is.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Round {
    /// Its person has asked for it.
    Start,
    /// Step 1, first: the skill's checkout is updated, or the Agent has
    /// found that it can't be, and goes on with it as it is.
    SkillUpdated,
    /// Step 1, then: the project's settings are read, the round goes by the
    /// skill's text as the checkout has it, and the project has applied its
    /// version (or its person is asked about it).
    SkillChecked,
    /// Step 1, last: its person's changes are committed, the issues pulled
    /// and pushed, the mocks brought in, the code pulled.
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
    /// "Update this skill's checkout, in every round". `went`: how the
    /// update went.
    UpdateSkill { went: SkillUpdate },
    /// "A session may have this skill's old text", and the comparison with
    /// the project's `workflow-version`.
    /// `file_is_newer_than_the_text_last_read`: the version at the top of
    /// `SKILL.md`, in the checkout, is newer than that of the text that the
    /// Agent last read in the session.
    CheckSkill { file_is_newer_than_the_text_last_read: bool, versions: Versions },
    /// "Then commit its person's changes, pull twice, push, and bring in the
    /// mocks".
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
    /// more, but for the update of the skill's checkout.
    /// `ready_issues_left`: the last triage showed an issue that isn't taken
    /// yet. `only_waiting_for_a_subagent`: the Agent has nothing to do but
    /// wait for one.
    LookAgain { issues_pull: Pull, ready_issues_left: bool, only_waiting_for_a_subagent: bool },
    /// "The Agent reports once, at the end".
    Report,
}

/// How the update of the skill's checkout went.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum SkillUpdate {
    /// The update ran: the checkout is current. "That the clone is up to
    /// date already is the usual result". `checkout_moved`: it has a new
    /// commit, which matters for a submodule.
    Updated { checkout_moved: bool },
    /// `pwd` didn't print the checkout's path: the `cd` didn't carry over,
    /// and the shell is still in the project, "whose own branch the pull
    /// would move".
    CdDidNotCarryOver,
    /// The command was blocked, or it failed (offline, say).
    Failed,
}

/// The skill's version, at the top of `SKILL.md` as it is in the checkout,
/// against the project's `workflow-version`.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Versions {
    /// The project has applied this version.
    Same,
    /// The skill's is newer: the project applies it.
    SkillNewer(NewVersion),
    /// The project's is newer: someone else migrated the project, and this
    /// checkout of the skill is behind, after the round's update of it.
    ProjectNewer,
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
    /// aren't pushed. (Whether its mocks are pushed is `issues.py mocks`'s
    /// to say: `effects::publish_hand_off`.)
    Issue { branch_has_new_commits: bool },
}

/// The next state of a round, with what was run, or why not.
pub type Outcome = Result<(Round, Vec<Effect>), Refusal>;

/// Machine 5's transition function.
pub fn step(round: &Round, transition: &Transition, config: &Config) -> Outcome {
    match *transition {
        Transition::FindNoIssuesDirectory => find_no_issues_directory(round),
        Transition::UpdateSkill { went } => update_skill(round, went, config),
        Transition::CheckSkill { file_is_newer_than_the_text_last_read, versions } => {
            check_skill(round, file_is_newer_than_the_text_last_read, versions, config)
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
        // Before the settings are read: they are in the issues directory.
        Round::Start | Round::SkillUpdated => Ok((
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
        | Round::Stopped => out_of_order("the round has read the settings: it is past its start"),
    }
}

/// `UpdateSkill`: `SKILL.md`, "Keeping this skill current" ("The Agent
/// updates the checkout at the start of every round"), and "A round", step
/// 1. This function is the one place where the model says how the skill's
/// checkout is made current: nothing else in a round updates it, and a look
/// doesn't repeat it.
///
/// `skill.updated-by` is not read here: "The Agent pulls at the start of a
/// round whether or not the hook's line is in context."
fn update_skill(round: &Round, went: SkillUpdate, config: &Config) -> Outcome {
    match round {
        Round::Start => {}
        Round::SkillUpdated
        | Round::SkillChecked
        | Round::Synced
        | Round::Triaged
        | Round::Working
        | Round::NothingReady
        | Round::Reported
        | Round::Stopped => {
            return out_of_order("the skill's checkout is updated first in a round, and once")
        }
    }
    // FINDING 20: the update goes by `skill.kind` (and `skill.checkout`),
    // which are in `config.yaml`, and step 1 has it "before the project's
    // settings are read". The model gives it the settings as the checkout
    // has them, before the pull of the issues.
    let effects = match config.skill.kind {
        SkillKind::Clone | SkillKind::Link => update_clone(went),
        SkillKind::Submodule => update_submodule(went)?,
    };
    Ok((Round::SkillUpdated, effects))
}

/// What the Agent does when the update can't be run, or fails: "Where the
/// pull can't be run [...] or fails [...], the Agent goes on with the
/// checkout as it is, and says so in its report, once in a session, with
/// the setting that would allow it [...]. It doesn't try another form."
fn goes_on() -> Effect {
    Effect::ByHand(
        "the Agent goes on with the checkout as it is, and says so in its report, once in a \
         session, with the setting that would allow the update",
    )
}

/// The update of a clone, or of a link to one: four calls, each a plain
/// command of its own. "The Agent pulls only if `pwd` prints the checkout's
/// path". "There's nothing to commit in the project".
fn update_clone(went: SkillUpdate) -> Vec<Effect> {
    let cd = Effect::Run(Command::CdToSkillCheckout);
    let pwd = Effect::Run(Command::Pwd);
    let pull = Effect::Run(Command::GitPullSkill);
    let back = Effect::Run(Command::CdBackToProject);
    match went {
        SkillUpdate::Updated { checkout_moved: true | false } => vec![cd, pwd, pull, back],
        // The shell is still in the project: no pull, and no `cd` back.
        SkillUpdate::CdDidNotCarryOver => vec![cd, pwd, goes_on()],
        SkillUpdate::Failed => vec![cd, pwd, pull, back, goes_on()],
    }
}

/// The update of a submodule of the project: one command, from the
/// project's root.
fn update_submodule(went: SkillUpdate) -> Result<Vec<Effect>, Refusal> {
    let update = Effect::Run(Command::GitSubmoduleUpdate);
    match went {
        SkillUpdate::Updated { checkout_moved: false } => Ok(vec![update]),
        // "If the checkout moved, the Agent commits it on the development
        // branch". FINDING 15: nothing says that this commit waits for a
        // yes, nor that it is pushed.
        SkillUpdate::Updated { checkout_moved: true } => {
            Ok(vec![update, Effect::Run(Command::GitCommitWorkflowFiles)])
        }
        SkillUpdate::CdDidNotCarryOver => Err(rule(
            "a submodule is updated from the project's root: there is no `cd` to carry over",
        )),
        // The text has a failure under the clone only. The model treats a
        // submodule's the same.
        SkillUpdate::Failed => Ok(vec![update, goes_on()]),
    }
}

/// `CheckSkill`: `SKILL.md`, "Keeping this skill current" ("A session may
/// have this skill's old text", and the comparison that follows it), and "A
/// round", step 1 ("then read the project's `config.yaml`").
fn check_skill(
    round: &Round,
    file_is_newer_than_the_text_last_read: bool,
    versions: Versions,
    config: &Config,
) -> Outcome {
    match round {
        Round::SkillUpdated => {}
        Round::Start => return out_of_order("the skill's checkout is updated first"),
        Round::SkillChecked
        | Round::Synced
        | Round::Triaged
        | Round::Working
        | Round::NothingReady
        | Round::Reported
        | Round::Stopped => return out_of_order("the skill is checked once in a round"),
    }
    let mut effects = Vec::new();
    // "A session loads the text of this file once, and the update may have
    // brought a newer one." So the file is read again once for each new
    // version, and not once a round.
    if file_is_newer_than_the_text_last_read {
        effects.push(Effect::ByHand(
            "the Agent reads the whole of `SKILL.md` again, from the file in the checkout, \
             before anything else in the round: the round goes by the file",
        ));
    }
    effects.push(Effect::ByHand(
        "the Agent reads the project's `config.yaml` and, if there is one, the issues \
         directory's `README.md`",
    ));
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
                // part and the project's `workflow-version` together".
                effects.push(Effect::ByHand(
                    "the Agent applies `CHANGELOG.md`, from the project's version to this one, \
                     and sets the project's `workflow-version`",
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
                 sets the project's `workflow-version`",
            ));
            effects.extend(publish_issue_file(config));
            Ok((Round::SkillChecked, effects))
        }
        // "The Agent updates the skill before doing anything else, and
        // stops if it can't." The round has updated it already, or found
        // that it can't: the update is `UpdateSkill`'s, and is not run
        // again here.
        Versions::ProjectNewer => {
            effects.push(Effect::ByHand(
                "the Agent tells its person that this checkout of the skill is behind the \
                 project's version, and stops",
            ));
            Ok((Round::Stopped, effects))
        }
    }
}

/// `Synchronize`: `SKILL.md`, "A round", step 1.
fn synchronize(round: &Round, issues_pull: Pull, config: &Config) -> Outcome {
    match round {
        Round::SkillChecked => synchronized(issues_pull, Round::Synced, config),
        Round::Start | Round::SkillUpdated => out_of_order("the skill is checked first"),
        Round::Synced | Round::Triaged | Round::Working | Round::NothingReady => {
            out_of_order("step 1 is run again by a look, once the round's work is handed off")
        }
        Round::Reported | Round::Stopped => out_of_order("the round is over"),
    }
}

/// Step 1's commands, but for the update of the skill's checkout, and where
/// the round is after them.
fn synchronized(issues_pull: Pull, next: Round, config: &Config) -> Outcome {
    match issues_pull {
        Pull::Done => Ok((next, sync_commands(config))),
        // "If a pull, the fetch or a push fails for want of a network, the
        // Agent says so and goes on."
        Pull::NoNetwork => {
            let mut effects = sync_commands(config);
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
        Round::Start | Round::SkillUpdated | Round::SkillChecked => {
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
        Round::Start | Round::SkillUpdated | Round::SkillChecked | Round::Synced => {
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
            | Round::SkillUpdated
            | Round::SkillChecked
            | Round::Synced
            | Round::NothingReady
            | Round::Reported
            | Round::Stopped => out_of_order("triage comes before reading any issue"),
        },
    }
}

/// `HandOff`: `SKILL.md`, "A round", steps 5 and 6 ("Every hand-off is
/// pushed"), and "Copies for review". It is machine 1's `Release`, machine
/// 3's `CommitIssueFile`, `ReconcileMocks`, `PushIssues` and `PushMocks`,
/// then machine 2's `Push`.
fn hand_off(round: &Round, what: Held, holds_another: bool, config: &Config) -> Outcome {
    match round {
        Round::Working => {}
        Round::Start
        | Round::SkillUpdated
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
            // The file, and the copies, "once they are made".
            effects.extend(publish_hand_off(config));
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
        // again ([...] and not the update of this skill's checkout, which
        // is done once in a round) and the triage of step 2."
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
            let mut effects = sync_commands(config);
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
        Round::Start | Round::SkillUpdated | Round::SkillChecked | Round::Synced => {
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
        Round::Start | Round::SkillUpdated | Round::SkillChecked | Round::Synced => {
            out_of_order("the round hasn't looked yet")
        }
        Round::Reported => out_of_order("the Agent reports once"),
        Round::Stopped => out_of_order("the round stopped: the Agent has told its person why"),
    }
}

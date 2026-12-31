//! Machine 1: an issue.
//!
//! `PROTOCOL.md`, "1. An issue". The rules are `SKILL.md`'s "An issue",
//! "Assignment", "Passing an issue between people", "The script, and locks"
//! and "Closing an issue".
//!
//! An issue's state has four parts that change on their own: its status
//! box, whom it is assigned to, its last response block, and its lock. So
//! an open issue is a struct of four enums, and each transition says which
//! of them it reads and which it changes. `TODO.md` runs the same machine,
//! with fewer transitions ([`Kind::Todo`]).

use crate::actors::{person_of, role, Actor, Person, Role};
use crate::branch;
use crate::config::{Config, IssuesRemote};
use crate::effects::{delete_mocks_on_remote, publish_hand_off, publish_issue_file};
use crate::effects::{pull_issues, push_issues, rule, script, Command, Effect, Refusal};

// ---------------------------------------------------------------- states

/// An issue, by its bare name, which is unique among the open and the
/// closed issues.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Issue {
    /// No file has the name, in `open/` or in `closed/`.
    NoIssue,
    /// `open/<folder>/<issue>.md` (or `TODO.md`).
    Open(OpenIssue),
    /// `closed/<issue>.md`: its status boxes and its `... Blocked On:` lines
    /// are gone, and `Assigned:` stays, as the record of whose it was.
    Closed,
}

/// An open issue: its four parts, and which kind of file it is.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct OpenIssue {
    /// An issue, or `TODO.md`. It never changes.
    pub kind: Kind,
    /// The box that is ticked in its status block.
    pub status: Status,
    /// Whose it is: its folder of `open/`, and its `Assigned:` line.
    pub assignment: Assignment,
    /// Its last response block.
    pub response: Response,
    /// Its lock, in this checkout, and whether its file can be written.
    pub lock: Lock,
}

/// Which kind of file an open issue is.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Kind {
    /// `open/<folder>/<issue>.md`.
    Issue,
    /// `TODO.md`: a person's new requests. It has the six boxes and no
    /// header line, git ignores it, and it is its checkout's person's: in
    /// this model, always [`Assignment::Assigned`] to them. It is never
    /// assigned, asked about, answered or closed, and has no response
    /// blocks (`SKILL.md`, "An issue").
    Todo,
}

/// The status box (`SKILL.md`, "An issue": "The six statuses"), in the
/// status block's order.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Status {
    /// "Ready for Owner": waiting for the Owner. The Agent never changes an
    /// issue in this state.
    ReadyForOwner,
    /// "Ready for Agent": the Owner's Agent may work on it, unless its last
    /// response block is empty.
    ReadyForAgent,
    /// "Agent Working": the Agent is working on it, and holds its lock.
    /// With no lock, it is stale, and means "Ready for Agent".
    AgentWorking,
    /// "Owner Blocked": the Owner can't go on until what its `Owner Blocked
    /// On:` line describes: another person's answer, or something that
    /// isn't a person.
    OwnerBlocked,
    /// "Agent Blocked": the Agent can't go on until the issues named in its
    /// `Agent Blocked On:` line are closed.
    AgentBlocked,
    /// "Paused": put down for a while, by its Owner.
    Paused,
}

/// Whom an issue is assigned to (`SKILL.md`, "Assignment").
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Assignment {
    /// `open/unassigned/`: no one's. Nobody works on it.
    Unassigned,
    /// `open/<folder>/`: that person's, who is its Owner.
    Assigned(Person),
}

/// An issue's last response block (`SKILL.md`, "An issue"). "An issue whose
/// last response block is empty is waiting for the person the block names,
/// whatever its status box says."
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Response {
    /// The file has no response block, or its Owner deleted the last one:
    /// nobody is waited for.
    NoBlock,
    /// The last block is empty: the issue waits for the person it names.
    /// (A block marked `REVIEWER RESPONSE`, from before version 2.0.0,
    /// names the issue's Owner.)
    Empty(Person),
    /// The last block has text, by the person it names.
    Written(Person),
}

/// An issue's lock, `locks/<issue>.lock`, and with it whether the issue's
/// file can be written (`SKILL.md`, "The script, and locks"). A lock is
/// local to one checkout: it keeps one person's Agents apart, on one
/// machine.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Lock {
    /// No Agent holds it. The file is writable.
    Free,
    /// An Agent holds it, and the file is read-only, so that an editor
    /// warns the Owner before they change it.
    HeldReadOnly,
    /// An Agent holds it, and has made the file writable, to append to it.
    HeldWritable,
}

/// The Owner of an open issue, if it has one.
pub fn owner(issue: &OpenIssue) -> Option<Person> {
    match issue.assignment {
        Assignment::Unassigned => None,
        Assignment::Assigned(person) => Some(person),
    }
}

/// Whom, or what, an open issue waits for: whose turn it is.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum WaitsFor {
    /// A person: the one its last, empty response block names.
    Person(Person),
    /// Its Owner.
    Owner,
    /// Its Owner's Agent, at its next round.
    OwnersAgent,
    /// The Agent that holds its lock, which is working on it.
    AgentHoldingIt,
    /// What its `Owner Blocked On:` line describes.
    WhatOwnerIsBlockedOn,
    /// The issues that its `Agent Blocked On:` line names, to close.
    IssuesAgentIsBlockedOn,
    /// Nothing: it is paused, until its Owner ticks another box.
    Nothing,
}

/// Whose turn it is (`SKILL.md`, "An issue", and "A round", step 2: "The
/// status box alone says what an Agent works on (with the response block)").
pub fn waits_for(issue: &OpenIssue) -> WaitsFor {
    match issue.response {
        // The block is the signal, and not the box.
        Response::Empty(named) => WaitsFor::Person(named),
        Response::NoBlock | Response::Written(_) => match issue.status {
            Status::ReadyForOwner => WaitsFor::Owner,
            Status::ReadyForAgent => WaitsFor::OwnersAgent,
            Status::AgentWorking => match issue.lock {
                Lock::HeldReadOnly | Lock::HeldWritable => WaitsFor::AgentHoldingIt,
                // Stale work: it means "Ready for Agent".
                Lock::Free => WaitsFor::OwnersAgent,
            },
            Status::OwnerBlocked => WaitsFor::WhatOwnerIsBlockedOn,
            Status::AgentBlocked => WaitsFor::IssuesAgentIsBlockedOn,
            Status::Paused => WaitsFor::Nothing,
        },
    }
}

// ---------------------------------------------------------------- transitions

/// What can happen to an issue. `by` is who does it. A `bool` is a fact
/// from outside the machine, which a guard needs: what a person said, what
/// a file has in it.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Transition {
    /// An issue is made: `issues.py new`, or a file written by hand.
    New { by: Actor, whose: Whose, status: NewStatus },
    /// The Owner ticks another box, by hand.
    Tick { by: Actor, to: Status },
    /// A section is appended: by the Agent that holds the issue, or by its
    /// Owner, headed with their name.
    Append { by: Actor },
    /// The Agent ends what it wrote with a response block that names its
    /// person, to hand the issue to them.
    LeaveBlock { by: Actor },
    /// The person a response block names writes in it.
    WriteAnswer { by: Actor },
    /// The Owner deletes the empty block left for them, for the Agent to go
    /// on without an answer.
    DeleteBlock { by: Actor },
    /// `issues.py take <issue>`
    Take { by: Actor },
    /// `issues.py open <issue>`
    Open { by: Actor },
    /// `issues.py shut <issue>`
    Shut { by: Actor },
    /// `issues.py release <issue> owner|agent|blocked|working`
    Release { by: Actor, to: ReleaseAs },
    /// `issues.py unblock <issue>`
    Unblock { by: Actor, blockers_all_closed: bool },
    /// `issues.py drop <issue>`. `lock_is_stale`: the lock is older than a
    /// day and the issue's branch has no recent commits.
    Drop { by: Actor, lock_is_stale: bool },
    /// `issues.py assign <issue> [<person>]`. `its_person_said_so` is for
    /// an Agent. `file_has_uncommitted_changes`: in the issues directory's
    /// git.
    Assign {
        by: Actor,
        to: Assignment,
        its_person_said_so: bool,
        file_has_uncommitted_changes: bool,
    },
    /// `issues.py ask <issue> <person> <what for>`
    Ask { by: Actor, whom: Person, its_person_said_so: bool },
    /// `issues.py answer <issue>`
    Answer { by: Actor, its_person_said_so: bool },
    /// `issues.py close <issue>`. `owner_asked`: the Owner asked for it to
    /// be closed, or said in a response that it is ready. `branch`: where
    /// the issue's branch is (machine 2).
    Close { by: Actor, owner_asked: bool, branch: branch::Phase },
}

/// Whose a new issue is.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Whose {
    /// Its maker's (an Agent's person's): no option.
    Mine,
    /// `--for <person>`: someone else's.
    Someone(Person),
    /// `--unassigned`: no one's.
    NoOnes,
}

/// The status a new issue starts in.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum NewStatus {
    /// "Ready for Owner": the default.
    Owner,
    /// `--status agent`: "Ready for Agent".
    Agent,
    /// `--status working`: "Agent Working", locked and read-only, "as if
    /// `take` had been run on it in the same instant".
    Working,
}

/// The status `release` leaves an issue in.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum ReleaseAs {
    /// `owner`: "Ready for Owner". A hand-off.
    Owner { text: Text },
    /// `agent`: "Ready for Agent", when work is left that an Agent can do
    /// without the Owner (as when a session ends mid-issue).
    Agent,
    /// `blocked`: "Agent Blocked".
    Blocked { agent_blocked_on: Line },
    /// `working`: "Agent Working", with no lock. (FINDING 8.)
    Working,
}

/// What the Agent wrote, as `release <issue> owner` checks it: the text
/// after the last response block that was answered.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Text {
    /// No line of it is over 100 characters.
    Wrapped,
    /// A line of it is over 100 characters.
    LongLines,
    /// A line of it is, and the release is made with `--long-lines`.
    LongLinesAllowed,
}

/// A header line's value.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Line {
    /// Nothing after the colon.
    Empty,
    /// A value.
    Filled,
}

/// The next state of an issue, with what was run, or why not.
pub type Outcome = Result<(Issue, Vec<Effect>), Refusal>;

/// Machine 1's transition function.
pub fn step(issue: &Issue, transition: &Transition, config: &Config) -> Outcome {
    match issue {
        Issue::NoIssue => match *transition {
            Transition::New { by, whose, status } => new(by, whose, status),
            Transition::Tick { .. }
            | Transition::Append { .. }
            | Transition::LeaveBlock { .. }
            | Transition::WriteAnswer { .. }
            | Transition::DeleteBlock { .. }
            | Transition::Take { .. }
            | Transition::Open { .. }
            | Transition::Shut { .. }
            | Transition::Release { .. }
            | Transition::Unblock { .. }
            | Transition::Drop { .. }
            | Transition::Assign { .. }
            | Transition::Ask { .. }
            | Transition::Answer { .. }
            | Transition::Close { .. } => Err(script("no open issue has that name")),
        },
        Issue::Open(open) => match *transition {
            Transition::New { .. } => {
                Err(script("the name exists already: an issue's name is unique, open and closed"))
            }
            Transition::Tick { by, to } => tick(open, by, to),
            Transition::Append { by } => append(open, by),
            Transition::LeaveBlock { by } => leave_block(open, by),
            Transition::WriteAnswer { by } => write_answer(open, by),
            Transition::DeleteBlock { by } => delete_block(open, by),
            Transition::Take { by } => take(open, by),
            Transition::Open { by } => open_file(open, by),
            Transition::Shut { by } => shut_file(open, by),
            Transition::Release { by, to } => release(open, by, to, config),
            Transition::Unblock { by, blockers_all_closed } => {
                unblock(open, by, blockers_all_closed)
            }
            Transition::Drop { by, lock_is_stale } => drop_lock(open, by, lock_is_stale),
            Transition::Assign { by, to, its_person_said_so, file_has_uncommitted_changes } => {
                assign(open, by, to, its_person_said_so, file_has_uncommitted_changes, config)
            }
            Transition::Ask { by, whom, its_person_said_so } => {
                ask(open, by, whom, its_person_said_so, config)
            }
            Transition::Answer { by, its_person_said_so } => {
                answer(open, by, its_person_said_so, config)
            }
            Transition::Close { by, owner_asked, branch } => {
                close(open, by, owner_asked, branch, config)
            }
        },
        Issue::Closed => match *transition {
            Transition::New { .. } => {
                Err(script("the name exists already: an issue's name is unique, open and closed"))
            }
            // A lock left behind, as by an issue closed by hand: `drop`
            // removes it. (`issues.py close` removes the lock itself.)
            Transition::Drop { .. } => Ok((Issue::Closed, vec![Effect::Run(Command::IssuesDrop)])),
            // FINDING 13: `issues.py log` knows an issue that "goes back to
            // `open/`", and nothing says who may reopen one, or how.
            Transition::Tick { .. }
            | Transition::Append { .. }
            | Transition::LeaveBlock { .. }
            | Transition::WriteAnswer { .. }
            | Transition::DeleteBlock { .. }
            | Transition::Take { .. }
            | Transition::Open { .. }
            | Transition::Shut { .. }
            | Transition::Release { .. }
            | Transition::Unblock { .. }
            | Transition::Assign { .. }
            | Transition::Ask { .. }
            | Transition::Answer { .. }
            | Transition::Close { .. } => {
                Err(script("the issue is closed: no open issue has that name"))
            }
        },
    }
}

// ---------------------------------------------------------------- making an issue

/// `New`: `SKILL.md`, "The script, and locks" (`issues.py new`),
/// "Assignment" ("An issue can be made for someone else"), and "A round",
/// steps 3 and 7.
fn new(by: Actor, whose: Whose, status: NewStatus) -> Outcome {
    // Who makes it, and how.
    match (by, whose) {
        // A person makes an issue for themselves, for someone else, or for
        // no one. `--status working` is not for a person: it leaves a lock.
        (Actor::Person(_), Whose::Mine | Whose::Someone(_) | Whose::NoOnes) => match status {
            NewStatus::Owner | NewStatus::Agent => {}
            NewStatus::Working => {
                return Err(rule("`--status working` is how an Agent makes an issue"))
            }
        },
        // "An Agent's new issue starts "Agent Working", and is released when
        // its first section is complete."
        (Actor::Agent(_), Whose::Mine) => match status {
            NewStatus::Working => {}
            NewStatus::Owner | NewStatus::Agent => {
                return Err(rule(
                    "an Agent's new issue is never \"Ready for Owner\" while it is being \
                     written, nor \"Ready for Agent\" while it waits for its first section",
                ))
            }
        },
        // FINDING 3: nothing says whether an Agent may make an issue for
        // someone else, or for no one. The model lets it, as its person's
        // hand ("An Agent leaves another person's issue alone unless its
        // person tells it otherwise").
        (Actor::Agent(_), Whose::Someone(_) | Whose::NoOnes) => {}
        (Actor::Subagent(_), Whose::Mine | Whose::Someone(_) | Whose::NoOnes) => {
            return Err(rule("a subagent has no issue files: its Agent writes what it reports"))
        }
    }
    // Which status it may start in, by whose it is.
    match (whose, status) {
        (Whose::Mine, NewStatus::Owner | NewStatus::Agent | NewStatus::Working) => {}
        (Whose::Someone(_) | Whose::NoOnes, NewStatus::Owner) => {}
        (Whose::Someone(_), NewStatus::Agent | NewStatus::Working) => {
            return Err(script(
                "someone else decides when theirs is ready for their Agent: an issue made \
                 for someone else starts \"Ready for Owner\"",
            ))
        }
        (Whose::NoOnes, NewStatus::Working) => {
            return Err(script("nobody's Agent works on an unassigned issue"))
        }
        // FINDING 12: `issues.py new --unassigned --status agent` is not
        // refused, and "Assignment" says "never "Ready for Agent"".
        (Whose::NoOnes, NewStatus::Agent) => {
            return Err(rule(
                "an issue made in `open/unassigned/` is \"Ready for Owner\", and never \
                 \"Ready for Agent\"",
            ))
        }
    }
    let assignment = match whose {
        Whose::Mine => Assignment::Assigned(person_of(by)),
        Whose::Someone(person) => Assignment::Assigned(person),
        Whose::NoOnes => Assignment::Unassigned,
    };
    let (box_ticked, lock) = match status {
        NewStatus::Owner => (Status::ReadyForOwner, Lock::Free),
        NewStatus::Agent => (Status::ReadyForAgent, Lock::Free),
        NewStatus::Working => (Status::AgentWorking, Lock::HeldReadOnly),
    };
    let made = OpenIssue {
        kind: Kind::Issue,
        status: box_ticked,
        assignment,
        response: Response::NoBlock,
        lock,
    };
    // Nothing is committed here. A person's new issue is published by the
    // next round's `issues.py commit`, or by `make issues-push`; an Agent's
    // by its release.
    Ok((Issue::Open(made), vec![Effect::Run(Command::IssuesNew)]))
}

// ---------------------------------------------------------------- by hand

/// `Tick`: `SKILL.md`, "An issue" (the six statuses), "Assignment" ("Who
/// writes in an issue"), "Passing an issue between people" (step 4), and "A
/// round", step 2 ("A person hands an issue to their Agent by ticking "Ready
/// for Agent""). Nothing checks any of it: a box "can be set by anyone at
/// any time".
fn tick(issue: &OpenIssue, by: Actor, to: Status) -> Outcome {
    match role(by, owner(issue)) {
        Role::Owner => {}
        Role::OwnersAgent => {
            return Err(rule(
                "an Agent sets a status with `take`, `release`, `unblock` and `ask`, and \
                 never by hand",
            ))
        }
        Role::OtherPerson | Role::OtherPersonsAgent => {
            return Err(rule(
                "its Owner and their Agent write in an issue; anyone else only in the \
                 response block left for them",
            ))
        }
        Role::Subagent => return Err(rule("a subagent has no issue files")),
    }
    match issue.lock {
        Lock::Free => {}
        Lock::HeldReadOnly | Lock::HeldWritable => {
            return Err(rule(
                "an Agent holds it: \"Agent Working\" says that the issue is no longer its \
                 Owner's to change",
            ))
        }
    }
    // From which box. FINDING 4: the text names the Owner's moves out of
    // "Ready for Owner" and "Paused" only. The model lets the Owner tick
    // from every box that no Agent holds.
    match issue.status {
        Status::ReadyForOwner | Status::ReadyForAgent | Status::OwnerBlocked | Status::Paused => {}
        Status::AgentBlocked => {}
        // With no lock (checked above): stale work.
        Status::AgentWorking => {}
    }
    // To which box.
    match to {
        Status::ReadyForOwner | Status::ReadyForAgent | Status::Paused => {}
        // By hand for what `ask` doesn't do: the Owner waits for something
        // that isn't a person, and writes the `Owner Blocked On:` line too.
        Status::OwnerBlocked => {}
        Status::AgentWorking => {
            return Err(rule("\"Agent Working\" is set by `take`, with the lock"))
        }
        Status::AgentBlocked => return Err(rule("only the Agent sets \"Agent Blocked\"")),
    }
    let ticked = OpenIssue { status: to, ..*issue };
    Ok((
        Issue::Open(ticked),
        vec![Effect::ByHand(
            "the Owner ticks the box in the file; the next round's `issues.py commit` \
             publishes it, or `make issues-push`",
        )],
    ))
}

/// `Append`: `SKILL.md`, "An issue" ("append only"), "Assignment" ("Who
/// writes in an issue"), "A round", step 5.
fn append(issue: &OpenIssue, by: Actor) -> Outcome {
    match role(by, owner(issue)) {
        // The Agent writes while it holds the issue, and only then.
        Role::OwnersAgent => match issue.lock {
            Lock::HeldWritable => {}
            Lock::HeldReadOnly => {
                return Err(script("the file is read-only: `issues.py open` comes before editing"))
            }
            Lock::Free => {
                return Err(rule(
                    "the Agent locks an issue before anything else, and never changes one \
                     that it has released",
                ))
            }
        },
        // The Owner writes a section of their own, headed with their name,
        // in an issue that no Agent holds.
        Role::Owner => match issue.lock {
            Lock::Free => {}
            Lock::HeldReadOnly | Lock::HeldWritable => {
                return Err(rule("an Agent holds it: it is no longer its Owner's to change"))
            }
        },
        Role::OtherPerson | Role::OtherPersonsAgent => {
            return Err(rule(
                "anyone else writes in an issue only when asked, in the response block left \
                 for them",
            ))
        }
        Role::Subagent => {
            return Err(rule("a subagent has no issue files: its Agent writes what it reports"))
        }
    }
    Ok((Issue::Open(*issue), vec![Effect::ByHand("a section, appended at the end of the file")]))
}

/// `LeaveBlock`: `SKILL.md`, "An issue": "The Agent leaves that block,
/// naming its person, only when it hands the issue to them." A block for
/// another person is `Ask`'s.
fn leave_block(issue: &OpenIssue, by: Actor) -> Outcome {
    match issue.kind {
        Kind::Issue => {}
        Kind::Todo => return Err(rule("`TODO.md` has no response blocks")),
    }
    let person = match (role(by, owner(issue)), owner(issue)) {
        (Role::OwnersAgent, Some(person)) => person,
        // An unassigned issue has no Owner, and so no Owner's Agent.
        (Role::OwnersAgent, None) => return Err(rule("an unassigned issue has no Owner to ask")),
        (Role::Owner | Role::OtherPerson | Role::OtherPersonsAgent | Role::Subagent, _) => {
            return Err(rule(
                "the Agent leaves a response block for its person; an Owner leaves one for \
                 another person with `issues.py ask`",
            ))
        }
    };
    match issue.lock {
        Lock::HeldWritable => {}
        Lock::HeldReadOnly => {
            return Err(script("the file is read-only: `issues.py open` comes before editing"))
        }
        Lock::Free => return Err(rule("the Agent writes in an issue only while it holds it")),
    }
    let asked = OpenIssue { response: Response::Empty(person), ..*issue };
    Ok((
        Issue::Open(asked),
        vec![Effect::ByHand("a response block that names the Owner, at the end of the file")],
    ))
}

/// `WriteAnswer`: `SKILL.md`, "An issue" ("only the person it names fills
/// it"), "Passing an issue between people" (step 2).
fn write_answer(issue: &OpenIssue, by: Actor) -> Outcome {
    // Writing more in a block that has text is the same: an answer is
    // published half written, at every round.
    let named = match issue.response {
        Response::Empty(named) | Response::Written(named) => named,
        Response::NoBlock => return Err(rule("there is no response block to write in")),
    };
    match by {
        Actor::Person(person) => {
            if person != named {
                return Err(rule("only the person a response block names fills it"));
            }
        }
        // FINDING 3: "An Agent leaves another person's issue alone unless
        // its person tells it otherwise" doesn't say whether an Agent may
        // write its person's answer for them. The model says no: the block
        // is for the person's own words.
        Actor::Agent(_) => {
            return Err(rule("only the person a response block names fills it: not their Agent"))
        }
        Actor::Subagent(_) => return Err(rule("a subagent has no issue files")),
    }
    match issue.lock {
        Lock::Free => {}
        Lock::HeldReadOnly | Lock::HeldWritable => {
            return Err(rule("an Agent holds it: the block is filled once it is released"))
        }
    }
    let answered = OpenIssue { response: Response::Written(named), ..*issue };
    Ok((
        Issue::Open(answered),
        vec![Effect::ByHand(
            "the person writes between the block's two lines of dashes; the next round's \
             `issues.py commit` publishes it, finished or not",
        )],
    ))
}

/// `DeleteBlock`: `SKILL.md`, "An issue": "An Owner who wants the Agent to
/// go on without answering writes so in the block ("go ahead"), or deletes
/// it."
fn delete_block(issue: &OpenIssue, by: Actor) -> Outcome {
    match role(by, owner(issue)) {
        Role::Owner => {}
        Role::OwnersAgent | Role::OtherPerson | Role::OtherPersonsAgent | Role::Subagent => {
            return Err(rule("only its Owner deletes the block left for them"))
        }
    }
    match issue.response {
        Response::Empty(named) => {
            // FINDING 4: an Owner who deletes a block that names someone
            // else takes their question back. Nothing says that they may.
            if Some(named) != owner(issue) {
                return Err(rule(
                    "the block is another person's: the text has only the Owner's own",
                ));
            }
        }
        Response::NoBlock | Response::Written(_) => {
            return Err(rule("there is no empty block to delete"))
        }
    }
    match issue.lock {
        Lock::Free => {}
        Lock::HeldReadOnly | Lock::HeldWritable => {
            return Err(rule("an Agent holds it: it is no longer its Owner's to change"))
        }
    }
    // The last block is now the one before, which was answered, or none:
    // either way nobody is waited for.
    let freed = OpenIssue { response: Response::NoBlock, ..*issue };
    Ok((Issue::Open(freed), vec![Effect::ByHand("the Owner deletes the block from the file")]))
}

// ---------------------------------------------------------------- the lock

/// `Take`: `SKILL.md`, "The script, and locks" (`issues.py take`), "A
/// round", step 5 ("lock it before anything else"), "Assignment" ("Nobody
/// works on an issue that isn't assigned to them"). `issues.py take` checks
/// all of it but that an Agent runs it.
fn take(issue: &OpenIssue, by: Actor) -> Outcome {
    match role(by, owner(issue)) {
        Role::OwnersAgent => {}
        Role::Owner => {
            return Err(rule("the lock is an Agent's: a person changes their issue by hand"))
        }
        Role::OtherPerson | Role::OtherPersonsAgent => {
            return Err(script("the issue is not assigned to this checkout's person"))
        }
        Role::Subagent => return Err(rule("a subagent has no issue files")),
    }
    // The lock is made first, atomically: with it held, no other Agent
    // changes the issue while the rest is checked.
    match issue.lock {
        Lock::Free => {}
        Lock::HeldReadOnly | Lock::HeldWritable => {
            return Err(script("it is locked: another Agent holds it"))
        }
    }
    match issue.status {
        Status::ReadyForAgent => {}
        // With no lock (checked above), "Agent Working" is stale work,
        // which "means "Ready for Agent"".
        Status::AgentWorking => {}
        Status::ReadyForOwner | Status::OwnerBlocked | Status::AgentBlocked | Status::Paused => {
            return Err(script("it is not ready for the Agent"))
        }
    }
    match issue.response {
        Response::NoBlock | Response::Written(_) => {}
        Response::Empty(_) => {
            return Err(script(
                "its last response block is empty, so it is waiting for the person the \
                 block names, whatever its status says",
            ))
        }
    }
    let taken = OpenIssue { status: Status::AgentWorking, lock: Lock::HeldReadOnly, ..*issue };
    // Nothing is committed: `issues.py commit` leaves out a locked issue's
    // file, so "Agent Working" is seen in this checkout only.
    Ok((Issue::Open(taken), vec![Effect::Run(Command::IssuesTake)]))
}

/// `Open`: `SKILL.md`, "The script, and locks" (`issues.py open`).
fn open_file(issue: &OpenIssue, by: Actor) -> Outcome {
    holder(issue, by)?;
    let lock = match issue.lock {
        Lock::HeldReadOnly | Lock::HeldWritable => Lock::HeldWritable,
        Lock::Free => return Err(rule("`open` is for an issue that the Agent holds")),
    };
    Ok((Issue::Open(OpenIssue { lock, ..*issue }), vec![Effect::Run(Command::IssuesOpen)]))
}

/// `Shut`: `SKILL.md`, "The script, and locks" (`issues.py shut`).
fn shut_file(issue: &OpenIssue, by: Actor) -> Outcome {
    holder(issue, by)?;
    let lock = match issue.lock {
        Lock::HeldReadOnly | Lock::HeldWritable => Lock::HeldReadOnly,
        Lock::Free => return Err(rule("`shut` is for an issue that the Agent holds")),
    };
    Ok((Issue::Open(OpenIssue { lock, ..*issue }), vec![Effect::Run(Command::IssuesShut)]))
}

/// The guard that `open`, `shut` and `release` share: the one who runs them
/// is the Owner's Agent. FINDING 2: `issues.py` checks neither who runs
/// them, nor (which the model can't say: a lock is held or not) that it is
/// the session that took the issue.
fn holder(issue: &OpenIssue, by: Actor) -> Result<(), Refusal> {
    match role(by, owner(issue)) {
        Role::OwnersAgent => Ok(()),
        Role::Owner | Role::OtherPerson => {
            Err(rule("the lock is an Agent's: a person changes their issue by hand"))
        }
        Role::OtherPersonsAgent => Err(rule("an Agent leaves another person's issue alone")),
        Role::Subagent => Err(rule("a subagent has no issue files")),
    }
}

/// `Release`: `SKILL.md`, "The script, and locks" (`issues.py release`), "A
/// round", steps 5 and 6, "An issue" (the empty block).
fn release(issue: &OpenIssue, by: Actor, to: ReleaseAs, config: &Config) -> Outcome {
    holder(issue, by)?;
    match issue.lock {
        Lock::HeldReadOnly | Lock::HeldWritable => {}
        // FINDING 2: `issues.py release` sets the status of an issue that
        // isn't locked all the same, and says that it wasn't.
        Lock::Free => {
            return Err(rule(
                "the Agent releases what it holds: it never changes an issue that is its \
                 Owner's",
            ))
        }
    }
    let status = match to {
        ReleaseAs::Owner { text } => {
            match (text, issue.kind) {
                (Text::Wrapped | Text::LongLinesAllowed, Kind::Issue | Kind::Todo) => {}
                // `TODO.md`'s text is its Owner's, and isn't checked.
                (Text::LongLines, Kind::Todo) => {}
                (Text::LongLines, Kind::Issue) => {
                    return Err(script(
                        "a line of what the Agent wrote is over 100 characters: rewrap, then \
                         release (or `--long-lines`, for a line that can't be shorter)",
                    ))
                }
            }
            Status::ReadyForOwner
        }
        ReleaseAs::Agent => {
            match issue.response {
                Response::NoBlock | Response::Written(_) => {}
                Response::Empty(_) => {
                    return Err(script(
                        "its last response block is empty, so it is waiting for the person \
                         the block names: release it as `owner`",
                    ))
                }
            }
            Status::ReadyForAgent
        }
        ReleaseAs::Blocked { agent_blocked_on } => {
            match (agent_blocked_on, issue.kind) {
                (Line::Filled, Kind::Issue | Kind::Todo) => {}
                (Line::Empty, Kind::Issue) => {
                    return Err(script(
                        "its `Agent Blocked On:` line is empty: the issues it waits for are \
                         written there first",
                    ))
                }
                // `TODO.md` has no such line, and `issues.py` doesn't look.
                (Line::Empty, Kind::Todo) => {}
            }
            // FINDING 5: an empty response block doesn't refuse this, so an
            // issue can be "Agent Blocked" and waiting for a person at once.
            Status::AgentBlocked
        }
        // FINDING 8: "Agent Working" with no lock is what "Stale work"
        // describes, and nothing says what this is for.
        ReleaseAs::Working => Status::AgentWorking,
    };
    let mut effects = vec![Effect::Run(Command::IssuesRelease)];
    match (to, issue.kind) {
        // A hand-off: "Once an issue is released to its Owner, its file is
        // committed in the issues directory, its copies for review by
        // `issues.py mocks` [...], and both are pushed, the `issues` branch
        // and the issue's mocks". (Its branch's push is machine 2's `Push`.)
        (ReleaseAs::Owner { .. }, Kind::Issue) => effects.extend(publish_hand_off(config)),
        // git ignores `TODO.md`: there is nothing to commit.
        (ReleaseAs::Owner { .. }, Kind::Todo) => {}
        // FINDING 8: the text commits and pushes "an issue [that] is
        // released to its Owner", and says nothing of the other releases.
        // The model does only what is said: the file stays uncommitted,
        // and the next `issues.py commit` takes it as its person's.
        (
            ReleaseAs::Agent | ReleaseAs::Blocked { .. } | ReleaseAs::Working,
            Kind::Issue | Kind::Todo,
        ) => {}
    }
    let released = OpenIssue { status, lock: Lock::Free, ..*issue };
    Ok((Issue::Open(released), effects))
}

/// `Unblock`: `SKILL.md`, "The script, and locks" (`issues.py unblock`), "An
/// issue" ("Agent Blocked"), "Closing an issue" (step 4).
fn unblock(issue: &OpenIssue, by: Actor, blockers_all_closed: bool) -> Outcome {
    match role(by, owner(issue)) {
        Role::OwnersAgent => {}
        Role::Owner | Role::OtherPerson => {
            return Err(rule("\"Agent Blocked\" is the Agent's: \"the Agent unblocks it\""))
        }
        // FINDING 6: "Closing an issue", step 4, has the Agent that closed
        // a blocker unblock what waited for it, whoever's it is, and
        // `issues.py close` prints the command for other people's issues
        // too. The model keeps to "Assignment".
        Role::OtherPersonsAgent => {
            return Err(rule("an Agent leaves another person's issue alone"))
        }
        Role::Subagent => return Err(rule("a subagent has no issue files")),
    }
    match issue.status {
        Status::AgentBlocked => {}
        Status::ReadyForOwner
        | Status::ReadyForAgent
        | Status::AgentWorking
        | Status::OwnerBlocked
        | Status::Paused => return Err(script("it isn't blocked for the Agent")),
    }
    // FINDING 6: `issues.py unblock` doesn't look at the blockers.
    if !blockers_all_closed {
        return Err(rule("an issue named in its `Agent Blocked On:` line is still open"));
    }
    // An issue that was also waiting for someone still is, and its box
    // says for whom.
    let status = match issue.response {
        Response::NoBlock | Response::Written(_) => Status::ReadyForAgent,
        Response::Empty(named) => {
            if Some(named) == owner(issue) {
                Status::ReadyForOwner
            } else {
                // With `Owner Blocked On: an answer from <Name>`, if that
                // line is empty.
                Status::OwnerBlocked
            }
        }
    };
    // FINDING 8: nothing says that the file is then committed and pushed.
    Ok((Issue::Open(OpenIssue { status, ..*issue }), vec![Effect::Run(Command::IssuesUnblock)]))
}

/// `Drop`: `SKILL.md`, "The script, and locks" (`issues.py drop`, and "Stale
/// work").
fn drop_lock(issue: &OpenIssue, by: Actor, lock_is_stale: bool) -> Outcome {
    // FINDING 9: nothing says who may break a lock, and `issues.py drop`
    // checks neither who runs it nor the lock's age. The model lets the
    // Owner's Agent, which is who finds stale work, in its triage.
    match role(by, owner(issue)) {
        Role::OwnersAgent => {}
        Role::Owner | Role::OtherPerson => {
            return Err(rule("the text has an Agent break a stale lock, and no one else"))
        }
        Role::OtherPersonsAgent => {
            return Err(rule("an Agent leaves another person's issue alone"))
        }
        Role::Subagent => return Err(rule("a subagent has no issue files")),
    }
    match issue.lock {
        // Nothing to remove: `drop` says that it wasn't locked.
        Lock::Free => {}
        Lock::HeldReadOnly | Lock::HeldWritable => {
            if !lock_is_stale {
                return Err(rule(
                    "the lock may be a live session's: it is broken only when it is older \
                     than a day and its branch has no recent commits",
                ));
            }
        }
    }
    // The status stays: "Agent Working" with no lock, which `take` takes.
    // The Agent that takes it says in the issue that the lock was broken.
    let dropped = OpenIssue { lock: Lock::Free, ..*issue };
    Ok((Issue::Open(dropped), vec![Effect::Run(Command::IssuesDrop)]))
}

// ---------------------------------------------------------------- between people

/// `Assign`: `SKILL.md`, "Assignment", and "The script, and locks"
/// (`issues.py assign`).
fn assign(
    issue: &OpenIssue,
    by: Actor,
    to: Assignment,
    its_person_said_so: bool,
    file_has_uncommitted_changes: bool,
    config: &Config,
) -> Outcome {
    match issue.kind {
        Kind::Issue => {}
        Kind::Todo => return Err(script("`TODO.md` is no one's: it can't be assigned")),
    }
    match issue.lock {
        Lock::Free => {}
        Lock::HeldReadOnly | Lock::HeldWritable => {
            return Err(script("it is locked: `assign` waits until it is released"))
        }
    }
    if file_has_uncommitted_changes {
        return Err(script(
            "its file has uncommitted changes: `issues.py commit` commits them first, so \
             that nobody's text is committed under the move's name",
        ));
    }
    match by {
        Actor::Person(_) => {}
        Actor::Agent(_) => {
            if !its_person_said_so {
                return Err(rule("an Agent doesn't assign on its own initiative"));
            }
        }
        Actor::Subagent(_) => return Err(rule("a subagent has no issue files")),
    }
    // FINDING 12: `issues.py assign` moves any issue to anyone, whoever
    // runs it. The text has two moves: taking an unassigned issue, and
    // giving one up. The model adds an Owner passing their own issue on,
    // and refuses a move of someone else's.
    match role(by, owner(issue)) {
        Role::Owner | Role::OwnersAgent => {}
        Role::OtherPerson | Role::OtherPersonsAgent => match issue.assignment {
            Assignment::Unassigned => {}
            Assignment::Assigned(_) => {
                return Err(rule("the issue is someone else's: its Owner gives it up first"))
            }
        },
        Role::Subagent => return Err(rule("a subagent has no issue files")),
    }
    // "Assigning is pull, assign, push, and only then work." The move is a
    // commit of its own. With `issues.remote: none`, it is `issues.py
    // assign` alone: with one copy, no two people can take one issue.
    let effects = match by {
        // A person does all three with `--sync`.
        Actor::Person(_) => match config.issues.remote {
            IssuesRemote::Origin => vec![Effect::Run(Command::IssuesAssignSync)],
            IssuesRemote::None => vec![Effect::Run(Command::IssuesAssign)],
        },
        // An Agent in a sandbox runs each as a plain command of its own.
        Actor::Agent(_) | Actor::Subagent(_) => {
            vec![pull_issues(config), Effect::Run(Command::IssuesAssign), push_issues(config)]
        }
    };
    // FINDING 12: the status box travels with the issue. One that is
    // "Ready for Agent" is so for its new Owner's Agent, though "an issue
    // that comes from someone else reaches an Agent only once its Owner has
    // read it and ticked "Ready for Agent" themselves".
    let moved = OpenIssue { assignment: to, ..*issue };
    Ok((Issue::Open(moved), effects))
}

/// `Ask`: `SKILL.md`, "Passing an issue between people", step 1.
/// `issues.py ask` checks all of it but an Agent's "when told to".
fn ask(
    issue: &OpenIssue,
    by: Actor,
    whom: Person,
    its_person_said_so: bool,
    config: &Config,
) -> Outcome {
    match issue.kind {
        Kind::Issue => {}
        Kind::Todo => return Err(script("`TODO.md` is no one's: ask in an issue")),
    }
    match issue.lock {
        Lock::Free => {}
        // "An Agent that holds the issue's lock releases it first, as
        // `owner`." (FINDING 14: the Agent then changes an issue that is
        // "Ready for Owner".)
        Lock::HeldReadOnly | Lock::HeldWritable => {
            return Err(script("it is locked: `ask` waits until it is released"))
        }
    }
    match role(by, owner(issue)) {
        Role::Owner => {}
        Role::OwnersAgent => {
            if !its_person_said_so {
                return Err(rule("the Owner asks, or their Agent when told to"));
            }
        }
        Role::OtherPerson | Role::OtherPersonsAgent => {
            return Err(script("the issue is not this checkout's person's: its Owner asks"))
        }
        Role::Subagent => return Err(rule("a subagent has no issue files")),
    }
    if Some(whom) == owner(issue) {
        return Err(script("the person asked is the Owner: ask someone else"));
    }
    // With one person in `people`, there is no one to ask.
    if !config.people.contains(&whom) {
        return Err(script("the settings' `people` has no such person"));
    }
    match issue.response {
        Response::NoBlock | Response::Written(_) => {}
        Response::Empty(_) => {
            return Err(script("its last response block is empty already: it is waiting"))
        }
    }
    // Whatever its box was: "Owner Blocked", `Owner Blocked On: <what for>
    // from <Name>`, and a response block that names the person.
    let asked =
        OpenIssue { status: Status::OwnerBlocked, response: Response::Empty(whom), ..*issue };
    let mut effects = vec![Effect::Run(Command::IssuesAsk)];
    effects.extend(published(by, config));
    Ok((Issue::Open(asked), effects))
}

/// `Answer`: `SKILL.md`, "Passing an issue between people", step 3, and
/// what follows it ("`issues.py answer` also works on a person's own
/// issue").
fn answer(issue: &OpenIssue, by: Actor, its_person_said_so: bool, config: &Config) -> Outcome {
    match issue.kind {
        Kind::Issue => {}
        Kind::Todo => return Err(script("`TODO.md` has no response blocks")),
    }
    match issue.lock {
        Lock::Free => {}
        Lock::HeldReadOnly | Lock::HeldWritable => {
            return Err(script("it is locked: `answer` waits until it is released"))
        }
    }
    match by {
        Actor::Person(_) => {}
        // FINDING 3: the text has "the person asked" run it. `issues.py`
        // goes by the checkout's `ME.md`, so their Agent can.
        Actor::Agent(_) => {
            if !its_person_said_so {
                return Err(rule(
                    "an Agent leaves another person's issue alone unless its person tells \
                     it otherwise; in its person's own, the person hands the issue over",
                ));
            }
        }
        Actor::Subagent(_) => return Err(rule("a subagent has no issue files")),
    }
    let named = match issue.response {
        Response::Written(named) => named,
        Response::Empty(named) => {
            if person_of(by) != named {
                return Err(script("its last response block is for someone else"));
            }
            return Err(script("its last response block is empty: write in it first"));
        }
        Response::NoBlock => return Err(script("it has no response block: nobody was asked")),
    };
    if person_of(by) != named {
        return Err(script("its last response block is for someone else"));
    }
    // "My own issue goes on to my agent. Someone else's goes back to them."
    // Either way its `Owner Blocked On:` line is emptied.
    let status =
        if Some(named) == owner(issue) { Status::ReadyForAgent } else { Status::ReadyForOwner };
    let mut effects = vec![Effect::Run(Command::IssuesAnswer)];
    effects.extend(published(by, config));
    Ok((Issue::Open(OpenIssue { status, ..*issue }), effects))
}

/// How the file is committed and pushed after an `ask` or an `answer`
/// ("Then the file is committed and pushed").
fn published(by: Actor, config: &Config) -> Vec<Effect> {
    match by {
        // `make issues-push` (which, with `issues.remote: none`, commits
        // and says that there is nothing to push); or it is left to their
        // Agent's next round, whose first step publishes everything.
        Actor::Person(_) => vec![Effect::Run(Command::MakeIssuesPush)],
        Actor::Agent(_) | Actor::Subagent(_) => publish_issue_file(config),
    }
}

// ---------------------------------------------------------------- closing

/// `Close`: `SKILL.md`, "Closing an issue", and "The script, and locks"
/// (`issues.py close`). `issues.py close` refuses `TODO.md` and a name that
/// is no open issue; it looks at neither the status, nor who runs it, nor
/// the branch.
fn close(
    issue: &OpenIssue,
    by: Actor,
    owner_asked: bool,
    branch: branch::Phase,
    config: &Config,
) -> Outcome {
    match issue.kind {
        Kind::Issue => {}
        Kind::Todo => return Err(script("`TODO.md` is no one's issue: it is never closed")),
    }
    match role(by, owner(issue)) {
        // "Only when the Owner asks". FINDING 13: "Splitting" has the Agent
        // close an issue that it split, with no word of the Owner's.
        Role::OwnersAgent => {
            if !owner_asked {
                return Err(rule("an issue is closed only when its Owner asks"));
            }
        }
        // FINDING 13: the text knows "an issue closed by hand", and has no
        // rule for an Owner who closes their own. The model lets them: the
        // decision is theirs.
        Role::Owner => {}
        Role::OtherPerson | Role::OtherPersonsAgent => {
            return Err(rule("only its Owner says when an issue may be closed"))
        }
        Role::Subagent => return Err(rule("a subagent has no issue files")),
    }
    // "If the issue's branch has work that the development branch lacks,
    // merge it first": "close" asks for that too.
    match branch {
        branch::Phase::NoBranch | branch::Phase::Merged | branch::Phase::Deleted => {}
        // FINDING 13: so an issue whose branch is not to be merged can't
        // be closed.
        branch::Phase::InProgress | branch::Phase::Checked | branch::Phase::MergeRequested => {
            return Err(rule(
                "its branch has work that the development branch lacks: it is merged first",
            ))
        }
    }
    // FINDING 13: nothing says which box a closing issue has ticked. An
    // Agent that closes one has taken it ("Agent Working"), to read its
    // Owner's word and append the final notes; `close` removes the lock.
    Ok((
        Issue::Closed,
        vec![
            Effect::ByHand("the final notes, appended to the issue"),
            // It removes the boxes and the `... Blocked On:` lines, moves
            // the file to `closed/`, commits just that file, and removes
            // the issue's lock, its `mocks/<issue>/` and its
            // `refs/mocks/<issue>`.
            Effect::Run(Command::IssuesClose),
            // "The branch goes first, so that whoever pulls in between finds
            // the issue closed, and doesn't publish its mocks again."
            push_issues(config),
            // "If it had any": machine 3's `DeleteMocks`.
            delete_mocks_on_remote(config),
        ],
    ))
}

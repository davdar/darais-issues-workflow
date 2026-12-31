//! Who acts.
//!
//! `SKILL.md`, "Roles": an Owner is the person an issue is assigned to, and
//! an Agent does the work for one person, the one whose checkout it runs in.
//! So who someone *is* doesn't change (an [`Actor`]), and what they are *to
//! an issue* does, with whom the issue is assigned to (a [`Role`]). The
//! guards of the machines are written on roles.

/// A person of the project: a row of the settings' `people`, by their
/// folder name, which is "the name the scripts know a person by" (`SKILL.md`,
/// "The people").
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Person(pub &'static str);

/// Someone who acts in the workflow.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Actor {
    /// A person: writing in a file by hand, or running a command in their
    /// own terminal.
    Person(Person),
    /// A person's Agent: the main session of an AI agent in that person's
    /// checkout. One person may have several at once, which locks keep
    /// apart.
    Agent(Person),
    /// A subagent that a person's Agent started, in a worktree of its own.
    /// It has no issue files: it works on an issue's branch, and reports to
    /// the Agent.
    Subagent(Person),
}

/// What an actor is to one issue.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Role {
    /// The person the issue is assigned to.
    Owner,
    /// The Agent of the issue's Owner.
    OwnersAgent,
    /// A person the issue is not assigned to. For an unassigned issue,
    /// everyone.
    OtherPerson,
    /// The Agent of such a person.
    OtherPersonsAgent,
    /// A subagent, whoever's Agent started it.
    Subagent,
}

/// What an actor is to an issue that is assigned to `owner` (`None`: the
/// issue is unassigned, and has no Owner).
pub fn role(actor: Actor, owner: Option<Person>) -> Role {
    match actor {
        Actor::Person(person) => {
            if owner == Some(person) {
                Role::Owner
            } else {
                Role::OtherPerson
            }
        }
        Actor::Agent(person) => {
            if owner == Some(person) {
                Role::OwnersAgent
            } else {
                Role::OtherPersonsAgent
            }
        }
        Actor::Subagent(_) => Role::Subagent,
    }
}

/// The person an actor is, or acts for.
pub fn person_of(actor: Actor) -> Person {
    match actor {
        Actor::Person(person) => person,
        Actor::Agent(person) => person,
        Actor::Subagent(person) => person,
    }
}

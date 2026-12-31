//! Machine 4: a release.
//!
//! `PROTOCOL.md`, "4. A release". The rules are `SKILL.md`'s "The
//! development branch and the release branch": "How a release is cut is the
//! project's own [...]. This workflow has only these rules for it". So the
//! machine is small: a person asks, the project's steps are carried out,
//! and what they made is pushed. In a project with no release branch apart
//! from its development branch, it has no transitions at all.

use crate::actors::Actor;
use crate::config::{release_is_apart, Config};
use crate::effects::{push_release, rule, Command, Effect, Refusal};

/// A project's release branch, between two releases.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Release {
    /// No release is asked for. The release branch has the latest one, and
    /// the development branch gathers what the next will have.
    Idle,
    /// A person has asked for a release.
    Asked,
    /// The project's steps are done in the checkout: the release exists
    /// there, and isn't pushed.
    Cut,
}

/// What can happen to a release. `by` is who does it.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Transition {
    /// A person asks for a release.
    Ask { by: Actor },
    /// The project's release procedure is carried out.
    Cut { by: Actor },
    /// What the procedure made is pushed: the release branch, a tag.
    Push { by: Actor },
}

/// The next state of a release, with what was run, or why not.
pub type Outcome = Result<(Release, Vec<Effect>), Refusal>;

/// Machine 4's transition function.
pub fn step(release: &Release, transition: &Transition, config: &Config) -> Outcome {
    // "As one branch [...]: the project cuts no releases, or marks them
    // with tags where they are. [...] nothing here about a release branch
    // applies."
    if !release_is_apart(config) {
        return Err(rule(
            "the project has no release branch apart from its development branch: this \
             workflow has no release for it",
        ));
    }
    match *transition {
        Transition::Ask { by } => ask(release, by),
        Transition::Cut { by } => cut(release, by),
        Transition::Push { by } => push(release, by, config),
    }
}

/// `Ask`: "A release is cut only when a person asks for that release.
/// "Merge" in an issue asks for the merge into the development branch, and
/// never for more." Which person may ask is the project's own.
fn ask(release: &Release, by: Actor) -> Outcome {
    match by {
        Actor::Person(_) => {}
        Actor::Agent(_) | Actor::Subagent(_) => {
            return Err(rule("a release is cut only when a person asks for that release"))
        }
    }
    match release {
        Release::Idle => {
            Ok((Release::Asked, vec![Effect::ByHand("a person asks for the release")]))
        }
        Release::Asked | Release::Cut => Err(rule("a release is under way already")),
    }
}

/// `Cut`: the project's own steps. "The main checkout doesn't leave the
/// development branch for it. What a release changes on the release branch
/// is done by a subagent in a temporary worktree [...], and the main
/// session pushes it." And: "No issue's branch is made from the release
/// branch, nor merged into it."
fn cut(release: &Release, by: Actor) -> Outcome {
    match by {
        // The Agent's main session, for the steps that stay on the
        // development branch; a subagent of it, in a temporary worktree,
        // for what changes on the release branch.
        Actor::Agent(_) | Actor::Subagent(_) => {}
        Actor::Person(_) => {
            return Err(rule("the workflow has the Agent cut the release that a person asked for"))
        }
    }
    match release {
        Release::Asked => Ok((Release::Cut, vec![Effect::Run(Command::ProjectsReleaseSteps)])),
        Release::Idle => Err(rule("a release is cut only when a person asks for that release")),
        Release::Cut => Err(rule("the release is cut already: it is pushed next")),
    }
}

/// `Push`: "a release branch only by a release that a person asked for" (`A
/// round`, step 6). With `release.remote: none`, it is skipped.
fn push(release: &Release, by: Actor, config: &Config) -> Outcome {
    match by {
        Actor::Agent(_) => {}
        Actor::Subagent(_) => {
            return Err(rule("the main session pushes what a subagent made on the release branch"))
        }
        Actor::Person(_) => {
            return Err(rule("the workflow has the Agent's main session push the release"))
        }
    }
    match release {
        Release::Cut => Ok((Release::Idle, vec![push_release(config)])),
        Release::Idle | Release::Asked => Err(rule("there is no release to push")),
    }
}

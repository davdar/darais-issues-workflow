//! The Darais Issues Workflow, as state machines.
//!
//! `SKILL.md` is the workflow in prose, and stays its specification.
//! `PROTOCOL.md` is the same as a protocol: who may do what, in which
//! state, and what happens. This crate is `PROTOCOL.md` again, in a form
//! that a compiler checks for completeness: each machine has an enum of
//! states, an enum of transitions, and a function `step` from a state, a
//! transition and the project's settings to the next state, with what is
//! run, or to a refusal that says why. Every `match` on a state or on a
//! transition is exhaustive, with no `_` arm: a state or a transition that
//! is forgotten doesn't compile.
//!
//! The crate is read, not run. It models the workflow as it is today, and
//! decides nothing: where `SKILL.md` is silent, or disagrees with itself or
//! with `issues.py`, the model does what the text supports best, and a
//! comment `FINDING <n>` names the numbered finding in `PROTOCOL.md`'s last
//! section.
//!
//! In reading order:
//!
//! - [`config`]: the project's settings, the keys of its `config.yaml`,
//!   which are the model's parameters;
//! - [`actors`]: who acts (a person, a person's Agent, a subagent), and what
//!   they are to an issue (its Owner, the Owner's Agent, someone else);
//! - [`effects`]: what a transition runs (the commands, as they are run
//!   today), what a setting makes it skip, and how a refusal is said;
//! - [`issue`]: machine 1, an issue (and `TODO.md`);
//! - [`branch`]: machine 2, an issue's branch;
//! - [`checkout`]: machine 3, a checkout against its remotes: the issues,
//!   an issue's mocks, the development branch;
//! - [`release`]: machine 4, a release;
//! - [`round`]: machine 5, a round ("make progress on issues"), which says
//!   when the others' transitions are made.

pub mod actors;
pub mod config;
pub mod effects;

pub mod issue;

pub mod branch;

pub mod checkout;

pub mod release;

pub mod round;

# The project's full checks, one step per line (full-checks.sh runs them):
#   step <name> <directory> <command ...>
step tests . python3 test_issues.py
# The protocol's Rust model, on a branch that has it: type-checked, with no warning let
# through, and never run (`workflow-protocol`, David, 2026-12-31).
step model . sh -c 'test ! -d protocol || RUSTFLAGS="-D warnings" cargo check --manifest-path protocol/Cargo.toml'

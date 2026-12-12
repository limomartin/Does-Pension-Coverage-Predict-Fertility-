# Task workflow

Install Beads (initial setup used bd 1.4.0). Run `bd prime` and `bd ready`.
On a fresh clone, use `bd init -p pension --skip-agents --skip-hooks` if
the database is missing. If the team has published Dolt data, run
`bd dolt pull` before claiming work. For recovery only, import a nonempty
snapshot with `bd import -i .beads/issues.jsonl` into an empty database.
Never import over local work.

Inspect a ready issue with `bd show <id>` and claim it with
`bd update <id> --claim`. Record decisions, blockers and check results
with `bd update <id> --notes "..."`. Close completed work with
`bd close <id> --reason "..."`. Export with `bd export -o .beads/issues.jsonl`
and include the snapshot in the task PR. Sync live data separately with
`bd dolt push` when authorized. Report any sync failure at handover.

Check the integration with `bd setup codex --check` and staged changes
with `git diff --cached --check`.

## Selecting work by complexity

Use `bd ready -t task -l sol-ok` or `bd ready -t task -l terra-ok`.
These labels estimate suitability from task scope and testability. The
coordinating agent must follow the labels when assigning an implementation
model, as specified in [AGENTS.md](../AGENTS.md). When both `sol-ok` and
`terra-ok` apply, choose either model based on the task's needs.

- `complexity-low` covers bounded changes with direct checks. Either
  named model can work independently, subject to normal PR review.
- `complexity-medium` covers integration across tools or data formats.
  Tasks marked `expert-review` can go to either named model with a
  domain or tooling expert checking assumptions and results.
- `complexity-high` covers unresolved source, statistical or equivalence
  decisions. Keep `expert-led` work with a stronger reasoning model or
  domain expert. Split off routine implementation once decisions are fixed.

Epic labels describe overall coordination risk. Use each child's own
labels for assignment. Reassess when new evidence changes the scope.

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

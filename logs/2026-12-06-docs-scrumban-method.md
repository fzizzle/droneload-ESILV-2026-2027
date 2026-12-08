# docs/scrumban-method

**Agent:** Claude Code (Opus 5.5)
**Status:** ready for review

## Goal
Choose a named project method for the team (Scrumban) and write how it uses the board.

## Steps
- 2026-12-06: Lead picked Scrumban over Scrum and Stage-Gate; agreed roles and that team leads decide within their area. Design written in `docs/superpowers/specs/2026-12-06-scrumban-method-design.md`. 2026-12-08: lead approved it for merge.

## Decisions
- Scrumban, with a go/no-go check at each milestone review borrowed from Stage-Gate.
- Team leads decide within their area; the product owner keeps cross-team, safety, "Stop and Ask" items and purchases over a limit (€50 placeholder).

## Verification
- `./scripts/check.sh` passes (run on the Pi 5). Docs only; the board itself is not changed yet.

## Next Steps
- Write and carry out the plan: re-sort the `needs-lead` cards, the `AGENTS.md` line, the Doing limit in the browser.

# docs/project-management

**Agent:** Claude Code (Opus 5.5)
**Status:** ready for review

## Goal
Design a team task board and a light working method that non-coding teammates will use.

## Steps
- 2026-11-29: Design agreed with the project lead and builder-checked. Built project #1, team repo with bilingual guide and forms, 6 milestones in both repos; moved 50 open items (36 here, 14 in the team repo); retired `TODO.md`.

## Decisions
- GitHub Projects over Trello and Notion; team tasks in a private repo because the code repo is public.
- Milestones replace a Phase field; auto-add on the team repo only.

## Verification
- `./scripts/check.sh` all OK. Rerunning the migration created 0 issues; no team item is in this repo.

## Next Steps
- Lead: set up the board views and workflows in the web UI, then invite teammates.

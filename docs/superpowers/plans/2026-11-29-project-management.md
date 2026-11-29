# Team Board Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Set up the "Droneload 2027" GitHub Project, the private `droneload-team` repo and its bilingual guide, move every open `TODO.md` item onto the board, and retire `TODO.md`.

**Architecture:** Mostly GitHub configuration done with `gh` (REST and GraphQL). A one-off migration script lives in the session scratchpad, not in the repo, because it runs once and the repo's rules forbid dead code. The only repo changes are docs, an issue form and the removal of `TODO.md`.

**Tech Stack:** `gh` 2.106, GitHub Projects (v2) GraphQL API, GitHub issue forms (YAML), Python 3 standard library for the migration script.

**Spec:** `docs/superpowers/specs/2026-11-29-project-management-design.md`

## Global Constraints

- Owner account `fzizzle`. Code repo `fzizzle/droneload-ESILV-2026-2027` (public). Team repo `fzizzle/droneload-team` (**private**). Project title `Droneload 2027` (private, user-owned).
- Status options, in order: `Backlog`, `This week`, `Doing`, `Waiting`, `Done`.
- Area options: `Software`, `Hardware`, `Report`, `Admin`. Priority options: `Must`, `Should`, `Could`. Date field: `Target date`.
- Milestones, identical in both repos (title, due date): `Registration` 2026-12-30, `RCE2` 2027-01-23, `Phase 2` 2027-02-28, `RCE3` 2027-04-24, `Report` 2027-05-11, `Final` 2027-05-18.
- Label `needs-lead` in both repos, for items that need the project lead's decision.
- Never put a "Hardware to get" item, budget or purchase in the public repo.
- Team guide and team issue forms in English and French. Everything in the code repo stays English only, except `README.fr.md`.
- `README.md` and `README.fr.md` of the code repo change together. UTF-8, LF. Stage files by name.
- Before any `gh project` command, the lead must have run `gh auth refresh -s project` (interactive; the agent cannot do it). Check with `gh auth status` that the token scopes include `project`.

## Review Focus

1. **Rerunning the migration**: a second run must not create duplicates. The script skips any item whose title already exists as an issue in its target repo (Task 4, Step 3).
2. **Item bodies with nested bullets, tables and code spans**: they must arrive intact and readable. The script removes the list indent from continuation lines so tables render (Task 4, Step 2 dry-run check).
3. **A hardware item leaking into the public repo**: after migration, a search of the public repo for each "Hardware to get" title returns nothing (Task 4, Step 5).
4. **Milestone names differing between repos**: the board then shows two milestones instead of one. Verify that both repos list the same six titles and dates (Task 1, Step 4).
5. **Teammates landing on a board that has no views or automations yet**: the API cannot create views or built-in workflows, so the lead's manual checklist must be finished before the invites go out (Task 3, Step 5).

---

### Task 1: Team repo, labels and milestones

**Files:** none in this repo.

**Interfaces:**
- Produces: repo `fzizzle/droneload-team`; milestones and label `needs-lead` in both repos, named as in Global Constraints.

- [ ] **Step 1: Check the token scope.** Run `gh auth status`. Expected: the scopes include `project`. If not, stop and ask the lead to run `gh auth refresh -s project`.
- [ ] **Step 2: Create the repo.** Run `gh repo create fzizzle/droneload-team --private --description "Droneload 2027 team tasks"`. Expected: the repo URL is printed, and `gh repo view fzizzle/droneload-team --json visibility -q .visibility` prints `PRIVATE`.
- [ ] **Step 3: Create the label and milestones in both repos.** For each repo, run `gh label create needs-lead --color D93F0B --description "Needs the project lead's decision"`. Then create each milestone with `gh api repos/<repo>/milestones -f title=<t> -f due_on=<date>T23:59:59Z`.
- [ ] **Step 4: Verify.** Run `gh api repos/<repo>/milestones -q '.[] | .title+" "+.due_on'` for both repos. Expected: the same six lines in both.

### Task 2: Team guide and issue forms

**Files:**
- In `droneload-team`, create `README.md`, `README.fr.md`, `.github/ISSUE_TEMPLATE/task.yml`, `.github/ISSUE_TEMPLATE/purchase.yml` and `.github/ISSUE_TEMPLATE/config.yml` (`blank_issues_enabled: true`).
- In the code repo, create `.github/ISSUE_TEMPLATE/software-task.yml`.

Work in a clone of `droneload-team` in the scratchpad.

- [ ] **Step 1: Write `README.md` (English), one screen long.** Use the six rules from the spec's "The method" section, in that order. Then add the five-step first-time guide: make a GitHub account, accept the invite, open the board (link to the project URL from Task 3), move a card, comment on a card. Add a link to `README.fr.md` at the top.
- [ ] **Step 2: Write `README.fr.md`.** It is the same content in French, with a link to `README.md` at the top. Every rule and step in one file has a match in the other.
- [ ] **Step 3: Write the forms.**
  - `task.yml`: title prefix none; fields **What / Quoi**, **Why / Pourquoi**, **Done when / Terminé quand** (textarea, prefilled `- [ ] `), **Area / Domaine** (dropdown: Software, Hardware, Report, Admin).
  - `purchase.yml`: fields **Item / Article**, **Link / Lien**, **Price / Prix**, **Why needed / Pourquoi**, **Who orders it / Qui commande**. It applies the label `purchase`; create that label in `droneload-team` first.
  - `software-task.yml` (English only): **Problem**, **Done when**, **Unverified claims** (optional).
  - Leave the milestone out of the forms. Issue forms cannot set one, so it is set on the board.
- [ ] **Step 4: Validate the YAML.** Run `python3 -c "import sys,yaml;[yaml.safe_load(open(f)) for f in sys.argv[1:]]" <files>`, or the standard-library fallback `ruby -ryaml` if PyYAML is missing. Expected: no error.
- [ ] **Step 5: Commit and push the team repo to `main`.** This is a new repo with no shared branch, so committing straight to `main` is fine. Commit the code repo's `software-task.yml` on the branch `docs/project-management`.
- [ ] **Step 6: Verify.** Run `gh api repos/fzizzle/droneload-team/contents/.github/ISSUE_TEMPLATE -q '.[].name'`. Expected: `config.yml`, `purchase.yml`, `task.yml`.

### Task 3: The project

**Interfaces:**
- Consumes: both repos from Task 1.
- Produces: project number `N` (record it in the branch log), with fields named exactly as in Global Constraints.

- [ ] **Step 1: Create the project.** Run `gh project create --owner fzizzle --title "Droneload 2027" --format json`, and record `number` and `url`. Projects are private by default; confirm with `gh project view N --owner fzizzle --format json -q .public`, which should print `false`.
- [ ] **Step 2: Add the fields.**
  - `gh project field-create N --owner fzizzle --name Area --data-type SINGLE_SELECT --single-select-options "Software,Hardware,Report,Admin"`. Do the same for Priority (`Must,Should,Could`).
  - `gh project field-create N --owner fzizzle --name "Target date" --data-type DATE`.
  - Replace the built-in Status options with the five in Global Constraints, using the GraphQL mutation `updateProjectV2Field` with `singleSelectOptions`. Get the field ID from `gh project field-list N --owner fzizzle --format json`.
- [ ] **Step 3: Link both repos.** Run `gh project link N --owner fzizzle --repo <repo>` for each.
- [ ] **Step 4: Verify.** Run `gh project field-list N --owner fzizzle`. Expected: Status (with the five options in order), Area, Priority, Target date, and the built-in Milestone and Assignees.
- [ ] **Step 5: Hand the web-only steps to the lead.** `gh` and the API cannot create views or built-in workflows. Send the lead this checklist and wait for them to confirm it is done:
  1. Board view, columns by Status, named "Board".
  2. "My tasks" board with filter `assignee:@me`.
  3. "Roadmap" view by Target date, with milestone markers on.
  4. "Table" view showing all fields.
  5. Workflows: turn on "Item closed → Done" and "Item reopened → Backlog". Add an auto-add workflow for `droneload-team` with filter `is:issue`.

### Task 4: Move `TODO.md` onto the board

**Files:**
- Create (scratchpad only, not committed): `migrate_todo.py`, `todo_map.json`.

**Interfaces:**
- Consumes: project `N` and field IDs from Task 3, milestones from Task 1.
- `todo_map.json` holds one entry per open item: `{"title": str, "repo": "code"|"team", "area": str, "milestone": str, "priority": str, "needs_lead": bool}`.

- [ ] **Step 1: Write the map.** Make one entry for each of the 50 open `- [ ]` items in `TODO.md`. Routing follows the spec's table:
  - Every "Hardware to get" item goes to `team` with area Hardware.
  - "Questions for the organisers" goes to `team` with area Admin.
  - "Project lead's decisions" goes to `team` with area Admin and `needs_lead`.
  - Everything else goes to `code` with area Software.

  Take the milestone from the roadmap's Order and Dates table:
  - Phase 0 and 1 work and the hardware needed to fly: RCE2.
  - Plans 6 and 7 on the drone, 9, 10 and 11: Phase 2.
  - Plans 12, 13 and 14: RCE3.
  - Anything that maps to no plan: Final with priority Could.

  Set `needs_lead` where the item says it needs a person's or the lead's decision, OK or approval.
- [ ] **Step 2: Write `migrate_todo.py` and dry-run it.** The script parses the open items, using the bold text as the title, with the `**` markers and any trailing period removed. The body is the rest of the item, with the list indent taken off continuation lines, and ends with the footer `_Moved from TODO.md section "<section>" on 2026-11-29._`. The script joins each item to `todo_map.json` by title. With `--dry-run`, it prints `repo | milestone | title` for each item, and exits non-zero if any item has no map entry or the map has entries with no item. Expected: 50 lines, exit 0. Spot-check that the body of "To consider: keep confirmed markers through short gaps" renders as a table: `gh markdown`, or paste it into a draft.
- [ ] **Step 3: Run it for real.** For each item, it skips the item if `gh issue list --repo <repo> --search "<title> in:title" --state all` already finds an exact title match. Otherwise it runs `gh issue create --repo <repo> --title ... --body-file - --milestone <m> --project "Droneload 2027"`, adding `--label needs-lead` where set. Then it sets Area, Priority and Target date (the milestone's due date) with `gh project item-edit`, and Status Backlog. It sleeps 1 s between items.
- [ ] **Step 4: Verify the counts.** Run `gh project item-list N --owner fzizzle --limit 200 --format json -q '.items|length'`. Expected: 50. Rerun the script without `--dry-run`. Expected: 50 skipped, 0 created.
- [ ] **Step 5: Verify that nothing private leaked.** For each "Hardware to get" title, run `gh issue list --repo fzizzle/droneload-ESILV-2026-2027 --search "<title> in:title" --state all`. Expected: no results.

### Task 5: Retire `TODO.md` and update the rules

**Files:**
- Delete: `TODO.md`
- Modify: `AGENTS.md:16`, `AGENTS.md:27`, `AGENTS.md:81`; `README.md:38,159,305`; `README.fr.md:38,159,305`; `logs/DECISIONS.md` (append); `logs/2026-11-29-docs-project-management.md`

- [ ] **Step 1: Make the edits.**
  - `AGENTS.md:16`: replace `TODO.md` with "the issue you are working on (`gh issue view`)".
  - `AGENTS.md:27`: "Put unrelated problems in a new issue in this repo (`gh issue create --project \"Droneload 2027\"`)."
  - Add under Workflow step 5: "Link the pull request to its issue with `Closes #n`."
  - `AGENTS.md:81`: "Log, board issues and both READMEs are up to date".
  - READMEs: remove the `TODO.md` line from the file tree, and point the other two mentions to this repo's Issues page, `https://github.com/fzizzle/droneload-ESILV-2026-2027/issues`. The board itself is private.
  - `DECISIONS.md`: add `- 2026-11-29: Tasks live on the private GitHub Project "Droneload 2027"; software issues in this repo, team tasks in the private droneload-team repo. TODO.md is retired. Approved by the project lead.`
- [ ] **Step 2: Check for leftover references.** Run `grep -rn "TODO.md" --exclude-dir=logs --exclude-dir=.git --exclude-dir=docs .`. Expected: no output. Mentions in old logs and plans are history, so leave them.
- [ ] **Step 3: Run the checks.** Run `source .venv/bin/activate && ./scripts/check.sh`. Expected: every line `[OK]`.
- [ ] **Step 4: Commit, push and open the pull request.** Stage by name, including the deletion: `git rm TODO.md`. Run `gh repo set-default --view` and confirm it prints `fzizzle/droneload-ESILV-2026-2027`. Push to `origin` and open the pull request against `fzizzle` `main`. The pull request body says what changed, how it was verified, and what remains: inviting teammates, and the lead's walkthrough.

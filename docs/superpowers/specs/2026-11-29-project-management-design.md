# Project Management: Board and Method

Written 2026-11-29 with the project lead.

## Why

The project lead needs one way to manage their own work and their teammates' work up to the final on 18 May 2027, and to see at any time whether the team is on track for the next contest deadline. Today the work is tracked in `TODO.md`, a single list of about 50 open items that only the lead reads. Right now the lead is the whole software team and the only active member. The hardware teammates join when the loan kit arrives. They are not coders and do not know GitHub well. The board must be easy to use and easy to open, or they will not use it.

## Goals

- One shared task board for the whole team: software, hardware, report and admin.
- Every task visible with its owner, its area and the deadline it serves.
- A light routine that keeps the team on track for the contest dates.
- All open `TODO.md` items moved to the board, so there is one place for tasks.
- Agents (Claude Code and others) file and read tasks on the board instead of `TODO.md`.

## Non-goals

- Time tracking, story points, burndown charts or any estimation ritual.
- Replacing `logs/DECISIONS.md`, the branch logs or the roadmap and plans in `docs/plans/`. Those stay as they are.
- A full Scrum process with sprints, roles and ceremonies.

## Anti-goals

- A board that only the lead updates. If teammates stop opening it, the work has failed even if every card is correct.
- Private team details (budget, purchases, notes about organisers) appearing in the public code repo.
- More process than a small student team will keep up.

## Constraints

- The code repo `fzizzle/droneload-ESILV-2026-2027` is **public**. Issues in it are public.
- Teammates need free GitHub accounts and must be invited.
- The lead's `gh` token lacks the `project` scope. The lead must run `gh auth refresh -s project` (interactive) before anyone can create the board from the command line.
- `AGENTS.md` rules apply to this repo: work on a branch, keep a log, open a pull request, and keep `README.md` and `README.fr.md` in step.
- Contest dates (from `docs/contest-rules.md` and the roadmap): registration with progress sheet 30 Dec 2026; RCE2 23 Jan 2027 (registration 15 Jan); end of Phase 2 end of Feb 2027; RCE3 24 Apr 2027; written report about 11 May 2027; final 18-20 May 2027.

## Approaches

1. **Trello.** The easiest for non-coders, with a good phone app. But the timeline view is paid, it does not link to the code, and Claude cannot read or update it from here.
2. **Notion.** Board, calendar and pages in one place. Harder to learn, and non-technical teams often drift away from it.
3. **GitHub Projects with a separate private repo for team tasks. Chosen by the lead.** Free timeline (Roadmap) view, custom fields, pull requests close cards automatically, and Claude can maintain it with `gh`. The private repo keeps team details out of the public code repo. The cost is a busier interface than Trello and a GitHub account for each teammate, so the team gets a short walkthrough.

## What the Lead Decided

- **Tool:** GitHub Projects.
- **Team tasks:** a separate **private** repo, so hardware, report and admin tasks are not public.
- **`TODO.md`:** move every open item to the board and retire the file. One central place for all tasks.
- **Language:** the team guide and the team repo's issue forms are in both English and French.
- **Approved calls:** milestones replace a Phase field and every card gets one; auto-add goes on the team repo only.

## Design

### Repos and board

- New private repo **`fzizzle/droneload-team`** (my call on the name), holding hardware, report and admin issues and the team guide (`README.md`). The team needs no code in it.
- One **user-owned GitHub Project** named **"Droneload 2027"**, private, that holds issues from both repos. Software issues stay in the public code repo; everything else goes in `droneload-team`.
- My call: keep both under the lead's personal account for now. Moving to a free GitHub organisation later would make handing over to next year's team easier; that is out of scope here.

### Fields

| Field | Type | Values |
|---|---|---|
| Status | single select (built in) | Backlog, This week, Doing, Waiting, Done |
| Owner | assignees (built in) | team members |
| Area | single select | Software, Hardware, Report, Admin |
| Milestone | milestone (built in) | Registration (30 Dec), RCE2 (23 Jan), Phase 2 (28 Feb), RCE3 (24 Apr), Report (11 May), Final (18 May) |
| Target date | date | defaults to the milestone's due date; set earlier when a card has its own deadline |
| Priority | single select | Must, Should, Could. Must = needed for the next milestone |

Milestones are per repo in GitHub, so the same six milestones, with the same names and due dates, are created in **both** repos; the project matches them by name. My call: milestones replace a separate Phase field, so the six dates are recorded once. Every card gets a milestone and a Target date, so the Roadmap view shows every card, not only the few with hard deadlines.

### Views

1. **Board**: columns by Status, grouped or filterable by Area. This is the default view and the one teammates use.
2. **My tasks**: board filtered to `assignee:@me`.
3. **Roadmap**: timeline by Target date, with milestone markers, for the weekly "are we on track" look.
4. **Table**: all fields, for the lead's planning.

### Automations (built-in project workflows)

- New issues in `droneload-team` are added to the project automatically (Backlog). Teammates create their issues there.
- Software issues in the code repo are added at creation with `gh issue create --project "Droneload 2027"` (agents) or the issue page's Projects box (the lead). My call: the free plan is believed to allow only one auto-add workflow per project (unverified), so it goes on the repo that non-coders use, and no GitHub Action or project token is stored in the public repo.
- An issue closed (including by a merged pull request that says `Closes #n`) moves to Done.
- An issue reopened moves back to Backlog.

### Issue templates

In `droneload-team`, two simple issue forms so non-coders fill in the right things:
- **Task**: what, why, done-when (checklist), area, milestone.
- **Purchase**: item, link, price, why needed, who orders it.

In the code repo, one **Software task** template mirroring the current `TODO.md` style: problem, what done looks like, and "unverified" notes where they apply.

### Moving `TODO.md`

- Each **open** item (`- [ ]`) becomes one issue. Closed items (`- [x]`) are not moved; git history keeps them.
- The item's bold line becomes the issue title; the rest becomes the body, unchanged, including tables and "unverified" notes.
- Where each section goes:

| `TODO.md` section | Repo | Area |
|---|---|---|
| Roadmap | code repo; plus team repo for "Questions for the organisers" and "Project lead's decisions" | Software, Admin |
| Bugs, Raspberry Pi 5, Can be built before hardware, Possible features | code repo | Software |
| Hardware to get | `droneload-team` (purchases are private) | Hardware |

- Milestone is set from the roadmap's Order and Dates table where the item maps to a plan. Items that map to no plan go to the Final milestone with Priority "Could", for the lead to re-triage at the first check-in. Target date follows the milestone.
- Items that need the project lead's decision get a `needs-lead` label.
- After the move, `TODO.md` is deleted. `README.md` and `README.fr.md` point to the board instead (lines 38, 159 and 305 of each).

### Agent rules (`AGENTS.md`)

- Line 16: read the relevant board issues (`gh issue list`) instead of `TODO.md`.
- Line 27: put unrelated problems in a new issue in the code repo, not `TODO.md`.
- Line 81, "Done Means": replace `TODO.md` with "board issues".
- Add one line: create software issues with `--project "Droneload 2027"`, and link the pull request to its issue with `Closes #n`.
- Add a line to `logs/DECISIONS.md` recording the move.

### The method (team guide)

The team guide lives in `droneload-team/README.md`, where teammates will see it. It fits on one screen:

1. **Every task is a card**, with an owner, an area and a milestone. No owner means nobody is doing it.
2. **Weekly check-in, 20 minutes, same day each week.** Each person says what they finished, what they're doing next and what blocks them, then moves their cards. Then everyone looks at the Roadmap view: are we on track for the next milestone? Cards for the coming week move to "This week".
3. **At most two cards in Doing per person.** Finish before starting more.
4. **Done means shown.** Software: merged. Hardware: tested, with a photo or short video on the card. These double as evidence for the report and the RCE videos.
5. **Milestone review, 30 minutes, after each contest date.** What worked, what to change, and pull the next phase's cards out of Backlog.
6. **Waiting on someone** (organisers, a delivery, a decision) goes in Waiting, with a comment saying who and since when.

It is written in English (`README.md`) and French (`README.fr.md`), kept in step, as the lead decided. The issue forms in `droneload-team` are bilingual, with each label in English then French. The code repo's software template stays English only, as its rules require.

It also includes a five-step first-time guide: make a GitHub account, accept the invite, open the board, move a card, comment on a card.

## Left to the Builder

- Exact wording of issue templates and the team guide, within the points above.
- Splitting a `TODO.md` item into several issues where one bullet clearly holds two tasks.
- Label colours.
- How the board is created (`gh project` commands or the web UI), provided the result matches this design.

## Open

- Teammates' GitHub usernames: the lead invites them when they have accounts.

# Project Method: Scrumban

Written 2026-12-06 with the project lead. It keeps the board from `2026-11-29-project-management-design.md` and replaces that design's "The method" section.

## Why

When the board was designed on 29 November, the lead was the only active member. The team now has 7 people and three team leads, and the board holds 161 cards across five team views, with fixed contest dates (`docs/contest-rules.md`). The working method in the team guide is close to Kanban but has no name. It also does not say who decides what: 39 open cards carry `needs-lead`, so every one of them waits on the project lead.

The lead wants a recognised, industry-standard method. My assumption, which the lead did not correct: the name matters partly for the oral, where team organisation is 25% of the grade, and for the RCE2 presentation of "organisation".

## Goals

- A named method, **Scrumban**, that every teammate can follow and the team can explain at RCE2 and at the oral.
- Decisions made by the person closest to the work, so cards do not queue on the project lead.
- At each milestone, a clear answer to "are we on track for the next one?", and a rule for what to drop if not.
- Light enough for part-time students: one short meeting a week.

## Non-goals

- Sprints, story points, estimates, burndown charts or velocity.
- Replacing `logs/DECISIONS.md`, the branch logs or the plans in `docs/plans/`.
- Assigning owners to cards in this change. Owners are set at the first weekly planning; the lead asked not to assign anyone yet.
- Changing the board's columns, fields or views, which were just built.

## Anti-goals

- Meetings nobody attends, or a board that only the lead updates.
- A method that costs more time than it saves before RCE2 (23 Jan 2027).
- Budget or private details in the public code repo.

## Constraints

- The board is the GitHub Project "Droneload 2027" (user fzizzle, number 1): columns Backlog, This week, Doing, Waiting, Done; fields Area (Software, Mechanics, Electronics, Pilots, Report, Admin), Priority (Must, Should, Could), Milestone, Target date; views Overall, one per team, Admin & purchases, Roadmap. Team tasks live in the private `fzizzle/droneload-team`, software tasks in this public repo.
- The API cannot change views, column limits or workflows; those are browser steps for the lead.
- The team guide and team repo files are in English and French, kept in step. Other docs in this repo are English only.
- The 7 weeks to RCE2 include the end-of-year holidays.
- `AGENTS.md` "Stop and Ask" still applies to agents.

## Approaches

1. **Scrumban. Chosen by the lead.** Kanban's pull board and work-in-progress limits with Scrum's planning and retrospective, without fixed sprints. It matches the board and routine already in place, copes with hardware work that waits on deliveries, organisers and decisions, and is a well-known name. It has no fixed roles, so the team names its own.
2. **Scrum, with 2-week sprints.** The best-known name, and it suits the software work. But hardware rarely fits two-week blocks, the ceremonies are heavy for part-time students, only about three sprints fit before RCE2, and every card would need a sprint field. The 29 November design already ruled it out.
3. **Stage-Gate, with Kanban inside each stage.** Standard for hardware and aerospace product development, and the contest milestones are already gates. Less familiar to a student jury, and it adds formal gate reviews. **One idea is borrowed:** a go/no-go check at each milestone review.

## The Method

### Roles

| Role | Who | Does |
|---|---|---|
| Product owner | Fred, the project lead | Orders priorities across teams and owns the Roadmap view. Decides anything that crosses teams, flight safety, anything on the `AGENTS.md` "Stop and Ask" list, and purchases over the spending limit. |
| Team lead | Software: Fred. Mechanics: Othman. Electronics: Franck. Pilots: Marc (my call: the roles document names him pilot; Othman is flight technician) | Keeps their team's view tidy, decides within their area, and brings their team's cards to weekly planning. |
| Flow manager | One member of the coordination group, rotating each milestone (my call) | Runs the meetings, keeps the board tidy (fields set, Waiting cards have a comment, stale cards raised), and posts the stand-up reminder. This is Scrumban's facilitator, close to Scrum's scrum master. |
| Card owner | Whoever is assigned | Moves their card, comments when blocked, and shows the result when done. |

### Decisions

- A team lead decides anything that stays inside their area: for example, Franck picks the 5 V regulator and Othman picks the camera damping. They record it as a comment on the card. A lasting decision that affects code also goes in `logs/DECISIONS.md`.
- The product owner decides what crosses teams, flight safety, the `AGENTS.md` "Stop and Ask" items (hardware beyond the loan kit, new dependencies, code that commands the drone, marker IDs or CSV format) and purchases over the limit.
- The `needs-lead` label now means "needs the product owner". When this method is adopted, the 39 open `needs-lead` cards are re-sorted: cards that a team lead can decide lose the label and get a comment naming that lead.
- **Spending limit: €50 per purchase**, a placeholder the lead may change. Up to the limit, the team lead approves on the purchase card. Over it, the product owner approves. The coordination group tracks every purchase (the "Set up purchase tracking" card).

### The Board, Read as Scrumban

- **Pull, don't push.** A card enters Doing only when its owner has room. At most two cards per person in Doing.
- **This week** holds the cards the team commits to at weekly planning.
- **Ready to plan** means a card has an owner, Area, Priority, milestone, a `**Goal:**` line and a "Done when" list, and nothing it depends on is still open and blocking it.
- **Done means shown**, unchanged: software merged; hardware tested, with a photo or short video on the card.
- **Waiting** cards carry a comment saying who or what they wait on, and since when.
- **New work** enters Backlog with a short title (verb + object) and a `**Goal:**` line; the team lead sets its fields at the next planning.

### Cadence

| Event | When | Length | What happens |
|---|---|---|---|
| Weekly planning | Same day each week | 20-30 min | Each team lead walks their view: done, blocked, next. Blocked items get an owner and a date. Cards move into This week. Then the Roadmap view: is the next milestone on track? |
| Written stand-up | Twice a week, in the team chat | 2 min each | Each person posts three lines: done, next, blocked. Replaces Scrum's daily stand-up. |
| Milestone review | After each contest date, and on 28 Feb for Phase 2 | 30-45 min | Retrospective: what worked, what to change, one change agreed. Then the go/no-go check for the next milestone. |

**Go/no-go check.** For the next milestone, list its Must cards. Each must have an owner and be on track. If one is not, the product owner chooses: cut its scope, move it to a later milestone, or move people onto it. The choice is recorded on the card.

**Metric.** One number, read from the Done column at each milestone review: cards finished per week (Scrumban's throughput). No other tracking.

### What Changes When the Method Is Adopted

- The team guide (`droneload-team` `README.md` and `README.fr.md`) replaces "How We Work" with this method: roles, decisions, board rules, cadence and the go/no-go check, still about one screen.
- The 39 `needs-lead` cards are re-sorted as above.
- In the browser, the lead sets a column limit on Doing in each board view, as a visual reminder of the two-per-person rule.
- `AGENTS.md` gains one line: new cards get a short verb-plus-object title, a `**Goal:**` line and their board fields.
- The RCE2 presentation card ("Present at RCE2") uses this method for its organisation part.

## Left to the Builder

- Exact wording of the guide, the meeting agendas and the stand-up template, within the points above.
- Which team chat carries the stand-up, and the planning day: the team picks these at the first planning.
- Who in the coordination group is the first flow manager: the team picks at the first planning.
- How the 39 `needs-lead` cards are re-sorted, following the decision rules above. Any card the builder cannot place stays with the product owner.
- The Doing column limit number, since GitHub sets one limit per column, not per person.

# The planned-features file: where an idea lives before it is an epic

A project keeps its very high-level future plans in one short file, `.meta/planned-features.md`.
Each row is a feature the project means to build some day. When work on a feature is about to
start, the row graduates: someone files a GitHub epic for it and writes the epic's number back
into the row. From then on the epic and its sub-issues carry the scope, the acceptance and the
build order, and the row is only a pointer.

This file replaced the stage, version and milestone roadmap in project-flow 0.7.0 (the
README's migration note says how to move a project over). It deliberately holds less: no sequence of versions, no acceptance, no stages. Those were a second plan that
drifted from the issues. Here there is one plan, and it lives in GitHub.

## Where it sits

| Altitude | Lives in | Holds |
|---|---|---|
| Idea | `.meta/planned-features.md` | A name, one line of why, a horizon, a status |
| Outcome | A GitHub epic (github-ops' `/epic`) | Problem, outcome, ordered sub-issues, acceptance |
| Unit of work | A sub-issue | Goal, scope, acceptance for one PR |
| In flight | `.meta/version` | The label and goals of the one unit being built now (ship-version) |

Nothing below the idea altitude is written into this file, and nothing in this file is copied
into an epic except the name and the why that seed it.

## The template

```markdown
# Planned features

<!-- One row per feature. Horizons: now, next, later. Statuses: idea, epic #N, shipped #N.
     Graduate a row by filing an epic and writing its number into Status.
     Rules: project-flow's references/planned-features.md -->

| Feature | Why | Horizon | Status |
|---|---|---|---|
| <name> | <one line: the problem it solves or the outcome it buys> | later | idea |
```

An optional paragraph of up to three lines may sit between the heading and the table, stating
the project's objective. Nothing else goes in the file.

## Columns

| Column | Holds | Limit |
|---|---|---|
| **Feature** | A short name for the capability, in the user's words, not the code's | About 60 characters |
| **Why** | One line: the problem it solves or what it lets someone do. Not a design | About 100 characters, no line breaks |
| **Horizon** | `now`, `next` or `later` (below) | Exactly one of the three |
| **Status** | `idea`, `epic #N` or `shipped #N` (below) | Exactly one of the three forms |

The header row is exactly `| Feature | Why | Horizon | Status |`. Tools that read the file find
the table by that header, so keep it as written and keep one table per file.

## Horizons

- **`now`**: being built, or the next thing to start. A `now` row should already have an epic.
- **`next`**: planned to follow the current work. Worth thinking about, not yet worth an epic.
- **`later`**: wanted some day. A parking place, with no promise of order.

Order the rows `now`, then `next`, then `later`, and by priority within each horizon. The order
is the only sequencing the file carries.

## Statuses

- **`idea`**: no epic yet. The row is the whole record of the feature.
- **`epic #N`**: the feature has graduated. Epic `#N` (or `owner/repo#N` for an epic filed in
  another repository) holds everything about it now.
- **`shipped #N`**: epic `#N` has closed. The row stays until the next tidy (below), so a reader
  can see what has just landed.

A feature that is dropped is deleted, not given a status. If the reason matters, say it in the
commit that deletes the row, or close its epic as "not planned" with a comment.

## The graduation rule

A row graduates when someone is about to start work on it, not before.

1. File an epic from the row with github-ops' `/epic`, seeded with the row's Feature and Why.
2. `/epic` writes the epic's number into Status (`idea` becomes `epic #N`) and changes nothing
   else in the file. Set Horizon to `now` in the change that starts the work, if it isn't
   already.
3. When the epic closes, set Status to `shipped #N`.

After step 1 the epic is the source of truth. Do not edit scope or acceptance into the row, and
do not rename the row to track the epic's title. If the epic's scope moves so far that the row's
name is wrong, fix the name once and leave it.

A feature small enough for one issue is not a planned feature: file it with `/issue` and leave it
out of this file. A row is for something big enough to need an epic.

## Keeping it short

- **About 15 rows.** The file is read whole at the start of a session, so it costs context every
  time. Past about 15 rows, prune `later` or merge rows that are one feature.
- **Tidy when a release ships.** Delete the `shipped #N` rows then. The epic and the release
  notes are the history; this file is the plan.
- **Drift to fix when you see it.** A `now` row still at `idea` means work is starting without an
  epic, so file one. An `epic #N` whose epic has closed should say `shipped #N`. An open epic
  for a planned feature with no row here is fine only if the feature was small enough to skip
  the file; otherwise add the row.

## A filled example

The `examples/consumer` project (a VSTO Excel add-in with Python tooling) carries this file as
`.meta/planned-features.md`. The epic numbers are illustrative.

```markdown
# Planned features

Ship a VSTO Excel add-in, backed by Python tooling and docs, that the desk can install and use
under the corporate ClickOnce and no-admin constraints.

| Feature | Why | Horizon | Status |
|---|---|---|---|
| Ribbon and task pane over the analytics | The desk runs pricing and risk from inside Excel instead of a script | now | epic #41 |
| Pricing and risk analytics layer | One verified quant surface the add-in can call with no Office in the loop | now | shipped #27 |
| Error handling and diagnostics | A failed calculation tells the user why, and support can read a log | next | idea |
| Signed ClickOnce release with user docs | v1.0 installs on a managed machine without an admin | next | idea |
| Live market data feed | Prices refresh without a manual paste from the terminal | later | idea |
| Scenario comparison view | Two risk runs side by side, to answer "what changed" | later | idea |
```

Read it top down: one feature is being built under epic #41, two are queued behind it with no
epic yet, two are parked, and the analytics layer has just shipped and will be deleted at the
next release.

## Why a reference, and not a skill or a command

Decided for RorySullivan1/claudebrain#93, 2026-12-19. Every skill and model-invocable command
shares one listing budget per session (8,000 characters on a 200k-token model), so a new home
has to earn its characters.

| Option | Listing cost | Verdict |
|---|---|---|
| A skill (`planned-features`) | 185 characters, measured with a draft skill whose description is about 150 characters (the repo's norm) | No. The file is a four-column table with five rules; nothing in it needs judgment loaded on a trigger |
| A model-invocable command | The same as a skill, because commands are listed too | No, for the same reason |
| A user-invoked command (`disable-model-invocation: true`) | 0 characters | Not now. Editing a row needs no saved prompt, and graduating one belongs to `/epic` |
| **This reference only** | **0 characters** | **Chosen.** The assets that read or write the file name it, so it loads only when one of them runs |

Measured with claudebrain's `hooks/listing_budget.py report --project examples/consumer
--marketplace .` on 2026-12-19, with no personal skills in the set: the consumer's nine plugins
list 7,340 characters (92% of 8,000), of which project-flow's roadmap skill was 193. Adding
the draft skill took it to 7,525 (94%); adding a user-invoked command instead left it at 7,340.
Retiring the roadmap skill in 0.7.0 freed its 193.

The assets that name this file are the session-start summary hook (`hooks/planning_status.py`),
`/epic`'s graduation step, the `status-reporter` and `scope-reviewer` agents, and `init-project`,
which seeds it; the first two were added under the same epic (RorySullivan1/claudebrain#92). If a project later wants a
command that adds or graduates rows, make it user-invoked so it stays at zero listing cost.

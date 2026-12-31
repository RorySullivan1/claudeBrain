---
name: github-issues
description: >-
  Write, triage, link and close GitHub issues and epics with sub-issues and templates. Use on
  "file a bug", "open an issue", "plan this as an epic".
---

# GitHub Issues Skill

A good issue is a unit of work someone can pick up cold: it states the problem, the
evidence, and what "done" looks like. Your job is to make issues precise, findable, and
non-duplicative — and to close the loop when work lands.

## Before filing — search first
**Always check for an existing issue before opening a new one.** Use `search_issues` /
its `gh api` form (`${CLAUDE_PLUGIN_ROOT}/references/gh-api.md`) on the key terms and error text. Duplicates fragment
discussion and annoy maintainers. If you find one, comment/upvote there (see
github-comments) instead of filing again; if filing a genuine near-duplicate, link it
("Related to #45").

## Templates — one source for GitHub and for Claude
This skill's templates in `references/templates/` are **also valid GitHub markdown issue
templates**. `installs.json` installs them verbatim at `.github/ISSUE_TEMPLATE/`, so a
human clicking "New issue" and Claude filing through the API produce the same shape. The
`asset_integrity` hook flags an installed copy that drifts. In a project without that hook,
`probes/probe_issue_body.py` runs the same byte-compare on whatever is installed.

Check `.github/ISSUE_TEMPLATE/` first:
- **Our installed copies** (identical to `references/templates/`): they're the same form, so
  render from the skill's copy as usual.
- **A template that isn't ours**, a YAML form (`*.yml`) or a markdown template: the repo's
  wins. Fill it, matching its headings, because they're the maintainer's expected shape.
- **None:** use the skill's own.

If the repo uses **issue types** or a required-fields config, set them.

| Kind | Template | Use for |
|---|---|---|
| `epic` | `epic.md` | A parent: Problem, Outcome, ordered Sub-issues, Acceptance, Non-goals |
| `task` | `task.md` | A unit of work, the default sub-issue: Goal, Context, Scope in/out, Acceptance, Depends on |
| `bug` | `bug.md` | What happened, Steps, Expected, Environment, Evidence, regression Acceptance |
| `feature` | `feature.md` | Problem before Proposal, Acceptance, Non-goals |

Each section holds a **slot**, a guidance comment that names its field
(`<!-- goal: … -->`). A human sees the guidance in GitHub's editor, and the script fills
the field. Every non-epic template ends in **Done when** with a `Closes #N` line that becomes
the real number after filing. Fill templates through `scripts/issue_body.py`
(`render` → `check --allow-self` → file → `fill-self` → `check`), never by hand. The
script refuses missing or misspelled fields, leftover slots, left-in frontmatter, and
empty sections. `lint-templates` confirms that every template still works as a GitHub
template. Call order, the `gh`
fallback, and the traps are in `references/mechanics.md`.

## Writing a bug report
Lead with what's broken and how to see it (`references/templates/bug.md` is the shape).

- **Title = the symptom**, specific and searchable: "Upload retries forever on 503",
  not "bug in uploader".
- One bug per issue. Reproduction steps and expected-vs-actual are the parts
  maintainers most often have to ask for — include them up front.

## Writing a feature request
State the problem before the solution: **who** needs **what** and **why**, then a
proposed approach (clearly marked as a proposal), acceptance criteria, and scope/non-goals.
A feature framed as a problem invites better solutions than one framed as a demand.

## Triage — make the backlog navigable
- **Labels:** apply the repo's existing taxonomy (`bug`, `enhancement`,
  `good first issue`, area/priority labels). Read the label list first; don't invent
  labels that overlap existing ones. Use `get_label` (or `gh api .../labels`).
- **Type / milestone / assignee:** set where the project uses them.
- **Deduplicate:** close duplicates with a pointer to the canonical issue.
- **Clarify:** if an issue is unactionable, ask the one question that unblocks it
  rather than letting it rot.
- **A whole backlog** goes to the read-only `backlog-triager` agent (`/triage`): it returns a
  table of proposals to approve, and `github-operator` applies the approved rows.
- **New issues:** `assets/issue-triage.yml` labels each unlabelled one `needs-triage`, so it
  reaches `/triage`, and welcomes a first-time author once. `/install-workflow issue-triage`.
- **Stale items:** `assets/stale-sweeper.yml` warns on issues and PRs idle 60 days and closes
  them as not planned 14 days later, skipping epics, sub-issues and assigned work.
  `/install-workflow stale-sweeper` installs it.

## Break big work into sub-issues
An epic is a parent issue whose children are real sub-issues. Each child should be
independently shippable and pass the same "can someone pick this up cold?" bar.
- **Plan before filing.** Settle the breakdown and its dependency order first, then file
  the children **in that order** so each `Depends on #M` already exists.
- **Parent at creation.** `issue_write` with `parent_issue_number` creates and links in
  one call. The standalone link (`sub_issue_write`) takes the child's **id, not its
  number** — the most common way to link the wrong issue.
- **The epic body records order and dependencies**; GitHub's sub-issue panel records
  progress. Keep both: the panel can't say "#50 depends on #49".
- **Limits:** 100 sub-issues per parent, 8 levels deep. An epic nearing either is two
  epics.
- Where sub-issues aren't available, fall back to a list of `#N` lines in the body.

## Linking and closing
- **Link to the PR that fixes it:** the PR body's `Closes #N` (see
  github-pull-requests) auto-closes the issue on merge — prefer that over manual closing.
  It fires only for a PR into the **default branch**; one keyword per issue.
- **PRs into other branches:** install `assets/linked-issues-on-merge.yml` as
  `.github/workflows/linked-issues-on-merge.yml`. On merge it closes each issue the PR body
  names with a keyword, with a comment pointing at the PR. Its opt-in `delete` mode deletes
  only issues labelled `delete-on-merge`, needs an admin token secret (the built-in token
  can't delete), and never deletes an epic or a sub-issue. Deleting erases the trail, so
  recommend closing, and offer delete only when the user asks for it. Setup is in the
  file's header.
- **Epics close from their children, not from a PR.** Never put the epic's number in a
  child's closing line (the first merge would close the epic). Install
  `assets/epic-autoclose.yml` as `.github/workflows/epic-autoclose.yml` to close the
  parent when its last child closes and reopen it when a child reopens; without it,
  close the epic by hand with a pointer to the last PR.
- **Close with a reason and a pointer:** "Fixed in #210" or "Closing as won't-fix
  because …". Never close silently — the next person needs the trail.
- **Reopen** rather than file a fresh issue when a regression recurs.

## Watch Out
1. **Search before you file.** A duplicate is worse than no issue — it splits the
   conversation.
2. **No reproduction = no bug report.** Steps + expected-vs-actual + evidence are the
   difference between an actionable issue and a help-desk message.
3. **Don't invent labels.** Match the repo's taxonomy; overlapping labels make triage
   harder, not easier.
4. **Close the loop.** An issue fixed by a merged PR but left open, or closed with no
   explanation, both erode trust in the tracker.
5. **Be frugal.** File issues that capture real, actionable work — not every passing
   thought.

# project-flow

Plan with epics and issues: planned features, an issue-driven build loop, the .meta/version cursor, ship-version, verification surfaces, goal auditing, and read-only status and scope reviews.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install project-flow@claudebrain
```

**Always-on context cost:** ~495 tokens per session (`claude plugin details project-flow@claudebrain`). Skills and agents add more only when they fire.

A project plans in one place. High-level ideas live in `.meta/planned-features.md`
(`references/planned-features.md` is its format); each one graduates to a GitHub epic with
github-ops' `/epic`, and the epic's sub-issues drive the build loop (`workflows/advance-issue.md`),
which builds one at a time against its Acceptance. `.meta/version` is the one cursor: the unit of
work in flight and the issue it closes. The project's `.claude/context/verification-surface.md`
(`references/verification-surface.md` is its template and tier rules) says what that loop can
check. `/init-project` is the adoption path for a new project: it enables plugins by selection.

## Migrating from the roadmap (0.7.0)

0.7.0 removes the roadmap: the `development-mapping` skill, `/roadmap-set`, `/roadmap-status`,
the `advance-roadmap-step` workflow and the `roadmap_status` and `roadmap_guard` hooks
(RorySullivan1/claudebrain#92). A project that used them keeps working but loses the
`.meta/roadmap/` summary at session start and the drift nudge at push. To move over: turn each
planned stage or version of `.meta/roadmap/INDEX.md` you still mean to build into a row of
`.meta/planned-features.md`, graduate the next one with `/epic`, then delete `.meta/roadmap/`.
Shipped versions need no row; the merged PRs are their history. Nothing converts a roadmap
automatically.

## Agents

- `project-flow:goal-auditor` (model: `haiku`) — Checks a finished change against its contract (a GitHub issue's Acceptance list, or the goals and acceptance in .meta/version), with evidence for each, and returns PASS or FAIL with the gaps
- `project-flow:scope-reviewer` (model: `haiku`) — Read-only scope check before planning: rules each part of a proposal, issue or epic draft In scope, Defer or Out against CLAUDE.md, planned features and open epics, citing the line each verdict rests on
- `project-flow:software-architect` (model: `haiku`) — Designs a project's structure to fit its objective: module boundaries, layering, where each kind of file lives, naming and file conventions; writes the implementation plan before a hard redesign
- `project-flow:status-reporter` (model: `haiku`) — Read-only project status: Shipped, In flight, At risk and Next from planned features, .meta/version, epics with sub-issue progress, open PRs and their checks; reports from local files when GitHub is out of reach

## Commands

- `/init-project` — Adopt a new project from a brief: enable plugins by selection, write CLAUDE.md, establish verification, seed planned features and offer a first epic. Runs `workflows/init-project.md`; user-invoked only (`disable-model-invocation`), so it costs no listing budget.
- `/status` — Report where the project stands: Shipped, In flight, At risk and Next. Runs the `status-reporter` agent; user-invoked only (`disable-model-invocation`)
- `/version-set` — Define or update the current version in .meta/version: a semver label plus the goals and acceptance of this unit of work, typed or taken from a GitHub issue
- `/version-ship` — Name and ship the PR from .meta/version — branch, commit, push, and open the PR with a title/body derived from the version's goals

## Workflows (prose, run by name)

- `workflows/advance-issue.md` (the issue-driven build loop; `scripts/pick_next.py` picks the next sub-issue; a hard redesign gets a plan from `software-architect` before the build)
- `workflows/establish-verification.md`
- `workflows/init-project.md` (run by `/init-project`)
- `workflows/ship-version.md`

## Hooks

Every hook is advisory, fails safe (exit 0, no output, on any error) and is opt-in by
presence. Each runs through `hooks/py`, a small `sh` launcher that picks `python3` (macOS,
Linux) or `python` (Windows, skipping the Microsoft Store `python3` stub) and exits 0 if Python
or the script is missing, so a moved script never blocks a Bash call. `hooks/meta.py` is
the one parser the hooks share for `.meta/version`, the planned-features table and git commands.
No hook makes a network call: epics and PRs are `/status`'s job.

| Event (matcher) | Script | Effect | Opt-in marker |
|---|---|---|---|
| `SessionStart` | `hooks/planning_status.py` | Prints `.meta/planned-features.md` without its comments (cut at 40 lines or 3,000 chars, with a pointer to the file), the `.meta/version` cursor with its `issue:`, and a drift line for a `now` row still at `idea`. | `.meta/planned-features.md` or `.meta/version` |
| `PreToolUse` (Bash) | `hooks/git_guards.py` → `version_guard` | On a real `git push` (also `git -C dir push`, `FOO=1 git push`; not `echo "git push"`), nudges when `.meta/version` lacks a label or goals. | `.meta/version` |

`hooks/probes/probe_fixes.py` runs both hooks as `hooks.json` wires them and checks each of
these behaviours; `probe_parallel_state.py` covers two versions in flight (`PROBES.md`).

## References

- `references/planned-features.md` — the `.meta/planned-features.md` format: columns, statuses, the graduation rule, a filled example, and why it is a reference rather than a skill (0 listing characters)
- `references/verification-surface.md`

## Evals

`evals/triggers.jsonl` holds 18 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 5 planted-defect case(s): `goal-auditor-unmet-criterion` and `goal-auditor-issue-acceptance` (goal-auditor), `scope-reviewer-payment-creep` (scope-reviewer), `software-architect-cycle-and-grab-bag` (software-architect), `status-reporter-at-risk` (status-reporter). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 5 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

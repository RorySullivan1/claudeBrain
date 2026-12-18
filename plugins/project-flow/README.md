# project-flow

Version and roadmap discipline: development maps, the .meta/version cursor, ship-version, verification surfaces, and goal auditing.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install project-flow@claudebrain
```

**Always-on context cost:** ~1,167 tokens per session (`claude plugin details project-flow@claudebrain`). Skills and agents add more only when they fire.

State lives in the project, not the plugin: `.meta/version` (the one cursor),
`.meta/roadmap/` (the map), and the project's `.claude/context/verification-surface.md`
(`references/verification-surface.md` is its template and tier rules). `init-project` is the
adoption path for a new project: it enables plugins by selection.

## Skills

- `development-mapping` — Expert at turning a whole-project objective into a **development map** — an ordered plan of stages → versions → milestones that drives iterative delivery

## Agents

- `project-flow:goal-auditor` — Acceptance/goal auditor — judges whether an implemented change actually achieves the goals and meets the acceptance criteria of its version, at the project a…
- `project-flow:software-architect` — Objective software-architecture brain — designs how a project is structured to serve its objective, and defines the conventions that keep it coherent: compon…

## Commands

- `/roadmap-set` — Author or update the development map in .meta/roadmap/ — decompose the project objective into ordered stages, versions, and milestones
- `/roadmap-status` — Show where the project is on its development map — the cursor version, what's shipped, and what's next
- `/version-set` — Define or update the current version in .meta/version — a semver label plus the goals/objectives of this unit of work
- `/version-ship` — Name and ship the PR from .meta/version — branch, commit, push, and open the PR with a title/body derived from the version's goals

## Workflows (prose, run by name)

- `workflows/advance-roadmap-step.md`
- `workflows/establish-verification.md`
- `workflows/init-project.md`
- `workflows/ship-version.md`

## Hooks

Roadmap status at session start; version and roadmap drift guards on git commit/push.

## References

- `references/verification-surface.md`

## Claim ledger

`reviews/ledger.jsonl` holds 4 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

<!--
  This is the example consumer from the claudeBrain marketplace.
  It plays the part of a real downstream repo so you can see a project that has
  adopted claudeBrain's plugins. Its .claude/settings.json enables plugins by
  selection; its .claude/memory/, .claude/context/ and .meta/ are the per-project
  state those plugins read. Copy the shape into your own project and replace the
  contents with your real specifics. Keep CLAUDE.md short — it
  loads on EVERY session, so it should hold only what's true every time, and point
  into .claude/context/ for detail.
-->

# examples/consumer

A demonstration project that ships an Office productivity tool: a **VSTO Excel
add-in** (C#) backed by a set of **Python** data and packaging scripts, with
end-user and developer **documentation**. It exists to show what a real consumer
of the `claudeBrain` factory looks like once the assets are in place.

## Architecture
- **Add-in** (`src/AddIn/`): VSTO Excel add-in, C# — Ribbon UI + task panes.
- **Tooling** (`tools/`): Python scripts for data prep and build/packaging.
- **Docs** (`docs/`): developer docs (contributors) and user guides (the desk).

## Constraints
- Corporate-managed Windows; no admin rights on end-user machines.
- Office is Click-to-Run (Microsoft 365); add-in deploys via ClickOnce.
- Python tooling targets the pinned interpreter in `tools/.python-version`.

## Capabilities
Capabilities come from **claudeBrain plugins**, enabled by selection in `.claude/settings.json`.
Their skills and agents auto-load by `description:`, so Claude picks the right one; you don't
invoke them by hand. Enabled: `claudebrain` (memory, knowledge, tokens and spend, delegation),
`project-flow` (roadmap and version cursor), `code-quality`, `github-ops`, and the domain plugins
for this stack: `vsto-office`, `python-dev`, `quant-finance`, `tech-docs`, `brand-publishing`.
Deliberately not enabled: `vba-office` (no VBA here), `power-platform`, `outlook-email`,
`print-pdf`, `asset-forge` (this project consumes assets; it doesn't author them).

`claude plugin details <name>@claudebrain` lists a plugin's assets and its always-on token cost.
Don't enumerate assets here: the harness already surfaces each skill and agent.

## Reference Docs
- **Verification surface** — `.claude/context/verification-surface.md` (written by
  project-flow's `establish-verification` workflow): per surface, the check the agent can run
  or the reason a human must gate it. Read it before claiming any work is confirmed. (This
  example's worked table ships as project-flow's `references/verification-surface.md`.)
- VSTO teaching/management brief — vsto-office's `references/vsto-project-instructions.md`
  (dev/deploy live in the `vsto-*` skills).
- **Reference notes** — small declarative cards in `.claude/context/notes/`, catalogued in the
  always-loaded `.claude/context/INDEX.md` (managed by claudebrain's `knowledge-router`).

## Memory & decisions
State and decisions carry across sessions via claudebrain's `session-memory` skill:
`.claude/memory/INDEX.md` (auto-loaded) plus append-only `sessions/*.md` logs.

## Roadmap & versioning
Two altitudes of prospective state under `.meta/`:
- **Roadmap** (`.meta/roadmap/`) — the whole-project plan: an `INDEX.md` dashboard plus
  `stages/` of version cards (objective → stages → versions → milestones). Authored with
  `/roadmap-set` (the `development-mapping` skill supplies the thinking) and surfaced each
  session by the `roadmap_status` hook. It's the route.
- **Version** (`.meta/version`) — the single unit of work currently in flight (the cursor):
  a semver label + its goals. `/version-set` records it; `/version-ship` (the `ship-version`
  workflow) derives the branch + PR title/body from its goals.

The `advance-roadmap-step` workflow connects them: it graduates the cursor card into
`.meta/version`, drives implement → review → reiterate → `goal-auditor` assessment, stops
for approval, then ships. The `roadmap_guard` hook warns at push time when the two drift
(a version shipped but still `planned`/`in-progress` on the map). Both files are prospective
and complement memory's retrospective log.

## Conventions
- Branch per change; conventional-commit-style messages.
- Python formatted with the project's configured formatter/linter before commit.
- Skill folder name always equals the skill's `name:` frontmatter.

## Compact Instructions
On compaction, preserve: the ClickOnce deployment constraint, the no-admin-rights
limit, the pinned Python version, and which skills cover VSTO vs. Python vs. docs.

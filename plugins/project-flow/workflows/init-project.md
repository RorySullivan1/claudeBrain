# init-project

Take a fresh project from a **one-paragraph brief** to **seeded planned features** with no step
improvised: enable its plugins by selection, choose its domain plugins deliberately, establish
what can actually be verified, and offer the first epic. This is the factory's adoption
path — the thing that used to be a one-off init document written from memory each time.

**Inputs:** a brief (what the project is, its stack(s), its constraints) and a target directory.
**Output:** a `.claude/settings.json` in the target that enables exactly the selected plugins, a
`CLAUDE.md` written from the brief, a `.claude/context/verification-surface.md`, a seeded
`.meta/planned-features.md`, optionally a first epic on GitHub, and a green run of
`asset_integrity` + `catalog.py`.

## Steps

1. **Brief → objective.** Read the brief and extract four things: the **objective** (what the
   project is for), the **stacks**, the **constraints** that shape how work is done (managed
   machines, no admin rights, an air gap, a pinned runtime, a compliance bar), and the
   **surfaces** work will land on. Write them down; every later step consumes one of them. →
   hand-off: the four lists.

2. **Enable the core — by selection, not by stripping.** Create `<target>/.claude/settings.json`
   that registers the claudeBrain marketplace (`extraKnownMarketplaces`) and enables, in
   `enabledPlugins`, only the project-agnostic layer:

   - **`claudebrain`** — always. Memory, the context index, claim grounding, the token and spend
     economy, delegation, and the hooks that drive them.
   - **`project-flow`** — when the project will plan in epics and keep a version cursor (most will).
   - **`code-quality`** — when the project writes code. Its prose budget stays silent until a
     `.claude/prose-budget.json` opts in.
   - **`github-ops`** — when the remote is GitHub.

   Seed an empty `.claude/memory/INDEX.md` with the four sections from claudebrain's `session-memory`. Memory's
   machinery is core, but its *content* never is.

   Enabling everything and then disabling is the wrong direction, and this step deliberately
   inverts it. Disabling fails *open*: whatever you forget to turn off loads as if it were chosen
   and costs context every session (`claude plugin details <name>` shows each plugin's always-on
   token cost). Enabling fails *closed*: a missing plugin announces itself the first time it is
   wanted. → hand-off: a `.claude/` with no domain plugin enabled.

3. **Select the domain plugins.** Read the marketplace inventory
   (`.claude-plugin/marketplace.json`, or `claude plugin details <name>@claudebrain` per plugin)
   and match the brief's stacks to plugins. Enable the ones you select, and **record the
   exclusions with their reasons** in the adoption note alongside the selections. The exclusions
   are the part nobody can reconstruct later: "we don't have the VBA plugin" is
   indistinguishable from "we decided against it" a month on. A stack with no plugin is a branch,
   not a shrug — see *Control flow*. Dependencies install themselves (enabling `quant-finance`
   brings `python-dev`). → hand-off: the enabled set plus the selection/exclusion record.

4. **Write `CLAUDE.md` from the brief.** Author it fresh against the shape in
   `examples/consumer/CLAUDE.md`: architecture, constraints, capabilities by plugin (not by
   asset), reference docs, memory, planning and versioning, conventions, compact instructions. Never adapt the
   example's copy: its architecture is fictional, and an edited fiction reads exactly like a
   fact. → hand-off: the session contract.

5. **Establish verification.** Run the **`establish-verification`** workflow (project-flow)
   against the surfaces from step 1. `.claude/context/verification-surface.md` is a *per-project*
   record like `settings.json`: it is produced here, never copied from the template. The
   workflow writes it and proves that each `agent-runnable` check can fail. → hand-off: the
   surface doc, and the standing `unverified` debt.

6. **Seed the planned features and offer a first epic.** Write `.meta/planned-features.md` from
   the template in `references/planned-features.md`: the objective as its paragraph, and one
   row per feature the brief names (about 15 at most), each `idea` with a horizon. Then offer
   to graduate the first `now` row into an epic with github-ops' **`/epic`** (it writes the
   epic's number back into the row). That is outward-facing, so it needs the user's yes; without
   github-ops or a GitHub remote, leave the rows at `idea` and say so. Don't write
   `.meta/version` yet: the build loop (`advance-issue`) sets it when the first sub-issue
   starts. **One cursor:** `.meta/version` and `memory/INDEX.md` § State each name a single
   unit of work. This is a settled constraint, not an oversight (2026-09-10 decision; probe:
   this plugin's `hooks/probes/`). → hand-off: a planned-features file, and an epic if the user
   said yes.

7. **Green the tree.** Run `claude plugin list` in the target and confirm every selected plugin
   is enabled and no other is. Then run claudebrain's `/reindex` to generate `CATALOG.md` for any project-local
   assets, and the asset-forge plugin's `hooks/asset_integrity.py` to check asset shape. All
   three must come back clean before the tree is handed over. → hand-off: three green checks.

8. **Record the adoption.** Write the selection/exclusion record and the surface summary into the
   new project's memory via claudebrain's **`session-memory`** — its first Log entry and, for any consequential
   exclusion, a Decision. → done.

## Control flow / stop conditions

- **Bail (no objective):** the brief names a stack but not what the project is *for* → **stop and
  ask.** Every downstream step reads the objective; inventing one seeds a plan toward the
  wrong place, and plans are believed.
- **Branch (uncovered stack):** step 3 finds a stack with no plugin in the marketplace → either
  author it now via asset-forge's **`author-asset`** workflow (as a new plugin), or record the gap
  explicitly in the exclusion list. Never substitute an adjacent plugin — a Python plugin aimed
  at a Go project is worse than none, because it looks like coverage.
- **Gate (establish-verification bails):** step 5 stops on a surface nobody can classify → the
  adoption is **not** complete. Resolve the surface or record it `unverified` with an owner;
  don't proceed to planning over a tree whose checkability is unknown.
- **Bail (target not empty):** `<target>/.claude/settings.json` already enables plugins → **stop.**
  This workflow creates; it does not merge into a configured tree. Adopting into an existing
  `.claude/` is a different job and should be done plugin by plugin.
- **Idempotence:** steps 5–7 are safe to re-run and are the normal way to refresh an adopted
  tree. Steps 2–4 are not — they create.
- **Success:** `asset_integrity` and `catalog.py` clean, `verification-surface.md` populated,
  `.meta/planned-features.md` seeded, only the selected plugins enabled → done; report the
  plugins selected, the plugins excluded and why, the first epic (or that none was filed), and
  the `unverified` surfaces as the project's opening debt.

## Invokes

- Workflows: `establish-verification` (step 5), the asset-forge plugin's `author-asset` (the
  uncovered-stack branch).
- Commands: github-ops' `/epic` (step 6, if enabled), the claudebrain plugin's `/reindex`
  (step 7's catalog).
- References: `references/planned-features.md` (step 6's template and rules).
- Skills: claudebrain's `session-memory` (step 8), asset-forge's
  `context-vs-skill` (when step 3 turns up knowledge that needs placing rather than a plugin to enable).
- Hooks / scripts: the asset-forge plugin's `hooks/asset_integrity.py`.
- Source of truth for what to enable: `.claude-plugin/marketplace.json` (the inventory) and
  `examples/consumer/` (a project with plugins enabled).

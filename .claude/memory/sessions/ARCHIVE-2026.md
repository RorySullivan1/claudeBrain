# ARCHIVE 2026 — lines folded out of INDEX.md

Moved verbatim during index compactions; the session logs named in each line remain the full detail.

## Decisions folded 2026-08-29 (were INDEX lines, verbatim)

- [2026-06-21] Slimmed `example-project/CLAUDE.md` to a category-level **Capabilities** section + added a **capability-catalog** system. `catalog.py` (bare generator in hooks/, NOT a skill — a SKILL.md would auto-inject a description every session, the cost we're cutting) scans skills/agents/commands/workflows → per-tree `.claude/CATALOG.md` (generated, not symlinked, like settings.json). On-demand (referenced by path, never auto-printed); kept fresh by PostToolUse `--on-edit` + SessionStart `--warn-if-stale` + `/reindex`. Self-contained frontmatter parser duplicated from agents.py on purpose (no cross-bundle import); symlink-safe via `iterdir`/`is_file` + `os.path.samefile`. Symlinked into factory; both settings.json rebuilt. User chose on-demand + bare-script + full-collapse + `/reindex` via AskUserQuestion (switched from skill→bare-script when told skills load every session) — sessions/2026-06-21-1313-capability-catalog.md
- [2026-06-21] Built `report-builder` skill — fifth member of the format-specific build tier: long-form multi-page documents (reports/whitepapers/annual reports/proposals/manuals). Owns long-doc machinery: generated ToC/numbering/cross-refs/index, headers/footers/pagination/section-breaks/widow-orphan, footnotes + citations/bibliography; tools = Word/python-docx, LaTeX, Typst, Quarto/Pandoc, HTML→PDF, Google Docs. **Agent vs skill → skill** (symmetry; renders upstream content so not inherently context-flooding; per-job verbosity → delegate to `token-manager`, an orthogonal placement decision, not a reason to make it an agent). User first named it `long-form-report-building`, then asked to rename → `report-builder` for `*-builder` consistency. Branch off main (branch name still `claude/long-form-report-building`); PR #18 — sessions/2026-06-21-1224-report-builder.md
- [2026-06-21] Built `branding` skill — the durable, reusable identity layer **upstream** of the whole presentation pipeline (feeds all channels: decks/print/web/social/email). **One** skill (not fragmented into logo/color/voice — pillars are tightly coupled), and **standalone** (not folded into presentation-design — a brand outlives any one artifact). Four pillars: strategy / verbal / visual / governance. Boundary wired: `presentation-design`'s design-system step now *inherits* the brand (ad-hoc fallback when none); voice/tone set here, applied by presentation-design's copy craft. User chose name `branding`. PR #17 (branch off main; PR #16 already merged) — sessions/2026-06-21-1206-branding-skill.md
- [2026-06-20] Built the **format-specific build tier** below `presentation-design`: `one-pager-builder` (flat single page; page geometry/bleed/print-vs-screen), `brochure-builder` (folded single sheet; fold imposition — panels print in fold-position order, tuck-in panel narrower), `pamphlet-builder` (multi-page booklet/leaflet; booklet imposition — pages ×4, author in reader order + let tool impose, gutter/creep). User chose **three separate skills** (over one consolidated `print-document-builder` or a two-way folded/flat split) via AskUserQuestion — accepted the trigger/tool overlap for max specificity. Differentiated each by its genuine format-specific build concern; generalized `presentation-design` downstream refs + agent hand-off to the whole builder family. All in PR #16 — sessions/2026-06-20-1905-presentation-architect-agent.md
- [2026-06-20] Built the two executor skills below `presentation-architect`, completing a three-tier presentation pipeline: `presentation-design` (subjective visual + copy *how* — hierarchy/layout/type/color/data-viz/composition + final copy; format-spanning, tool-agnostic; emits a design spec) → `deck-builder` (execution tier — assemble a real deck file in a tool: pptx/python-pptx, Google Slides, Beamer, Marp/reveal.js; reproducible + verified). Clean no-overlap split: architect=flow, design=look/words, builder=file. Both consumer skills (real, not symlinked); registered in example-project CLAUDE.md; agent hand-off points at them. Shipped in PR #16 (title/body widened to cover agent + both skills) — sessions/2026-06-20-1905-presentation-architect-agent.md
- [2026-06-20] Built `presentation-architect` agent — third objective/conceptual agent (sibling of data-analyst + software-architect). Owns the **objective** flow of communication artifacts (decks/brochures/one-pagers/reports): audience+goal, narrative arc, message hierarchy, ordered per-unit content spec, reading path, CTA placement. Format- and tool-agnostic; defers the subjective *how* (visual design, final copy, authoring tool) to a design/content executor or skill (read-only `plan`, opus). User chose name `presentation-architect` + defer-the-how scope via AskUserQuestion. Consumer showcase agent (real, not symlinked). No companion executor skill exists yet — natural follow-up — sessions/2026-06-20-1905-presentation-architect-agent.md
- [2026-06-19] Built `software-architect` agent — second objective/conceptual agent (sibling of data-analyst). Owns the **objective** design of project STRUCTURE in service of the objective: architecture/boundaries, placement (where things live), naming conventions, file/module organization. Objective/subjective boundary: designs structure+conventions (read-only `plan`, opus) and defers the subjective code/framework AND the product scope (objective is an input). Consumer showcase agent (real, not symlinked); could be symlinked to let the factory dogfood it — sessions/2026-06-19-2123-software-architect-agent.md
- [2026-06-19] Built `data-analyst` agent — a conceptual, language/tool-agnostic agent owning the **objective** analysis method (frame→explore→visualize→conclude→hand off) with an explicit objective/subjective boundary: it specifies the analysis + concludes (read-only `plan`, opus) and defers the subjective *how* (language/library/code) to a developer agent or language skill. Consumer showcase agent (real in example-project, NOT symlinked — factory doesn't analyze data); objective counterpart to `finance-quantitative-developer` — sessions/2026-06-19-2108-data-analyst-agent.md
- [2026-06-19] Added version-labeling flow (`.meta/version` + `ship-version` workflow + `/version-set`/`/version-ship` + `version_guard.py`). Semver labels; single-sourced via symlink (first single-sourced workflow+commands). PR named/shipped from the version's goals. Guard is opt-in-by-presence + warn-only (silent when `.meta/version` absent, so the factory is unaffected). `.meta/version` = per-project state like memory/; sample committed in example-project — sessions/2026-06-19-0011-version-labeling.md
- [2026-06-18] Added `skill-distiller` operational skill (from uploads): the "should this become a skill?" gate (significance + lexical redundancy via `scripts/skills.py`, prefers extending) + a PostToolUse·ExitPlanMode plan-nudge. Single-sourced via symlink; exec-form hook. Closed the loop — repointed knowledge-router's procedure bullet back to skill-distiller (PR #10 had diverted it since the skill didn't exist). Adapted `skill-creator`→`/add-skill`/`author-asset`; fixed `skills.py` to `os.walk(followlinks=True)` so the factory's symlinked skills are visible to dedupe — sessions/2026-06-18-2254-skill-distiller.md
- [2026-06-18] Added token/context-economy tooling (from uploads): `token-optimizer` skill (+`tokens.py`), `token-manager` agent (first operational agent), and two fail-safe guard hooks — `post_bash_filter.py` (elide long Bash output) + `pre_read_guard.py` (cap huge unpaged reads, first PreToolUse hook). Single-sourced via symlink; both settings.json rebuilt (9 fragments). Bundle was internally consistent → no taxonomy rewrites (only `python3`→`python` in SKILL examples) — sessions/2026-06-18-2239-token-economy-tooling.md
- [2026-06-18] Added `knowledge-router` operational skill + `.claude/context/` reference-notes tier (model contextualization, from user uploads): `context.py` manages `INDEX.md` + `notes/`; SessionStart surfaces the index via exec-form hook + new `context.py index` (mirrors memory.py). Single-sourced via symlink per PR #9. Adapted the SKILL's references (`skill-distiller`→`author-asset`/`add-skill`; `.claude/rules/`→`CLAUDE.md`/context note) to claudeBrain's real taxonomy — sessions/2026-06-18-2227-knowledge-router-context-tier.md
- [2026-06-18] Single-sourced the operational assets: canonical copies in `example-project/.claude/`, factory holds 9 relative symlinks (`skills/session-memory`, `skills/agent-finder`, `hooks/build-hooks.py` + 6 shared fragments). Kills factory↔consumer drift (caught `example-project` `memory.py` stale — missing the PR #7 Stop-hook dedupe). Liftability preserved (example-project files are real; `cp -rL` works). **Supersedes** the [2026-06-18] "left example-project script dup as intentional" stance for these specific assets. `settings.json` + per-layer READMEs stay independent — sessions/2026-06-18-2200-single-source-operational-assets.md
- [2026-06-18] Second efficiency pass: de-duped the agent-authoring family to base+delta (siblings now point to the base's *Is an agent the right tool?* + checklist instead of restating; "Start with agent-authoring" intro compressed) and trimmed all 4 eager descriptions (kept every trigger list). Deliberately left example-project script dup (intentional showcase), hook micro-perf, and command placement boilerplate alone. −37 lines, settings.json unchanged — sessions/2026-06-18-2140-optimize-agent-authoring-family.md
- [2026-06-18] Factory-efficiency pass: Stop hook deduped to once/session (temp marker keyed by session_id, supersedes block-every-Stop); new `author-asset` workflow + `add-agent`/`add-skill` guardrails ban re-deriving formats via Explore agents — sessions/2026-06-18-2059-optimize-factory-model.md
- [2026-06-17] First consumer agent + quant skill layer: `finance-quantitative-developer` (Python/numpy/scipy/pandas, verification-gated) + 4 skills in example-project; stack=Python (not C#/VSTO), built on `developer-agent-authoring` — sessions/2026-06-17-1753-finance-quant-dev-agent.md
- [2026-06-17] Permissions: `defaultMode: acceptEdits` (no edit prompts) + leading-slash `Edit(/.claude/**)`; Bash **scoped** to session-used families (supersedes the broad-Bash grant) — sessions/2026-06-17-permission-tuning.md
- [2026-06-17] Added `agent-finder` operational skill (subagent selection) + `agents.py`; granted broad `Bash` permission in committed settings.json per user request — sessions/2026-06-17-agent-finder.md
- [2026-06-17] Hook drift guard — PostToolUse auto-rebuilds settings.json on fragment edit + SessionStart warns if stale; `is_fragment` uses `os.path.samefile` for path-format robustness — sessions/2026-06-17-hook-guard-and-csharp.md
- [2026-06-17] example-project `coding-standards` skill uses Python + C# (its real VSTO/.NET stack); dropped TypeScript — sessions/2026-06-17-hook-guard-and-csharp.md
- [2026-06-17] Hooks stored as per-hook `*.json` fragments compiled into settings.json by `build-hooks.py` — Claude Code has no native external-hook loading; plugins (the only alternative) add install friction — sessions/2026-06-17-hook-fragments.md
- [2026-06-17] Adopt `session-memory`, retire `DECISIONS.md` — bounded decay + append-only logs beat a rewrite-in-place log — sessions/2026-06-17-adopt-session-memory.md
- [2026-06-17] Factory authoring commands: the `add-*` family — one-shot scaffolders per layer, delegate depth to meta-skills/READMEs — sessions/2026-archive-decisions.md
- [2026-06-17] Fourth meta-skill `knowledge-agent-authoring` — curator/retriever agents; spans read-only + curation modes — sessions/2026-archive-decisions.md
- [2026-06-16] Third meta-skill `product-manager-agent-authoring` — read-only project-altitude assessor sibling — sessions/2026-archive-decisions.md
- [2026-06-16] Second meta-skill `developer-agent-authoring` — language/stack code-writer with verification gate — sessions/2026-archive-decisions.md
- [2026-06-12] First meta-skill `agent-authoring` — grounded in durable agent fields, defers volatile long tail to docs — sessions/2026-archive-decisions.md
- [2026-06-11] Split into factory (`.claude/`) + mock consumer (`example-project/`) — design env vs. its output — sessions/2026-archive-decisions.md
- [2026-06-11] Adopt the typed `.claude/` layout; empty layers scaffolded, not fabricated — sessions/2026-archive-decisions.md

## Log entries folded 2026-08-29 (verbatim)

- 2026-06-21 | README architecture update (root + consumer .claude/README; PR #20) | sessions/2026-06-21-1320-readme-architecture-update.md
- 2026-06-21 | capability-catalog: slim CLAUDE.md + catalog.py/CATALOG.md/reindex + 2 hooks | sessions/2026-06-21-1313-capability-catalog.md
- 2026-06-21 | report-builder skill (long-form document build tier; PR #18) | sessions/2026-06-21-1224-report-builder.md
- 2026-06-21 | branding skill (upstream identity layer; presentation-design inherits it; PR #17) | sessions/2026-06-21-1206-branding-skill.md
- 2026-06-20 | one-pager/brochure/pamphlet-builder skills (format-specific build tier; PR #16) | sessions/2026-06-20-1905-presentation-architect-agent.md
- 2026-06-20 | presentation-design + deck-builder skills (executor tiers below the architect; PR #16) | sessions/2026-06-20-1905-presentation-architect-agent.md
- 2026-06-20 | presentation-architect agent (objective communication-artifact flow; defers subjective how) | sessions/2026-06-20-1905-presentation-architect-agent.md
- 2026-06-19 | software-architect agent (objective project structure/placement/naming/conventions) | sessions/2026-06-19-2123-software-architect-agent.md
- 2026-06-19 | data-analyst agent (objective explore/visualize/conclude; defers subjective how) | sessions/2026-06-19-2108-data-analyst-agent.md
- 2026-06-19 | version-labeling flow: .meta/version + ship-version workflow + commands + guard hook | sessions/2026-06-19-0011-version-labeling.md
- 2026-06-18 | skill-distiller skill (when to create/extend a skill) + plan-nudge hook | sessions/2026-06-18-2254-skill-distiller.md
- 2026-06-18 | token-economy tooling: token-optimizer skill + token-manager agent + guard hooks | sessions/2026-06-18-2239-token-economy-tooling.md
- 2026-06-18 | knowledge-router skill + .claude/context/ reference-notes tier | sessions/2026-06-18-2227-knowledge-router-context-tier.md
- 2026-06-18 | Single-source operational assets via symlink (kill factory↔consumer drift) | sessions/2026-06-18-2200-single-source-operational-assets.md
- 2026-06-18 | Dedupe agent-authoring family to base+delta + trim eager descriptions | sessions/2026-06-18-2140-optimize-agent-authoring-family.md
- 2026-06-18 | Factory efficiency: Stop-hook dedupe + author-asset workflow | sessions/2026-06-18-2059-optimize-factory-model.md
- 2026-06-17 | finance-quantitative-developer agent + 4 quant skills (consumer) | sessions/2026-06-17-1753-finance-quant-dev-agent.md
- 2026-06-17 | Permission tuning: acceptEdits + scoped Bash | sessions/2026-06-17-permission-tuning.md
- 2026-06-17 | Add agent-finder skill + grant Bash permission | sessions/2026-06-17-agent-finder.md
- 2026-06-17 | Hook drift guard + coding-standards → Python/C# | sessions/2026-06-17-hook-guard-and-csharp.md
- 2026-06-17 | Hooks as fragments + build-hooks.py generator | sessions/2026-06-17-hook-fragments.md
- 2026-06-17 | Adopt session-memory; migrate DECISIONS.md | sessions/2026-06-17-adopt-session-memory.md
- (pre-2026-06-17) | Full prior decision history (8 entries) | sessions/2026-archive-decisions.md

## Threads closed by 2026-08-29

- `claude/optimize-factory-model`: PR #8 merged its work; branch deleted on origin. Thread had gone stale claiming a second-pass PR was awaited.
- DONE markers folded: the verifying-agent posture rule (in agent-authoring, see Decisions) and the VBA family gap closure (vba-excel-object-model + vba-data-access, gated at authoring, ledger 69→78; detail in sessions/2026-08-15-0100-* addendum 6).

## Decisions relocated from INDEX.md on 2026-09-15 (budget pressure; all still binding)

- [2026-08-15] **A verifying agent must not carry `permissionMode: plan`** — its value is running the real check; read-only comes from omitting Edit/Write. Codified in agent-authoring; all 12 agents
  swept clean — sessions/2026-08-15-0100-xlflow-verification-layer-and-review.md
- [2026-08-15] One-way air-gap doctrine wins the freshness conflict: pre-paste-review grounds against the repo's records, never demands a freshness pull; canvas workflows name project state by ROLE
  — sessions/2026-08-15-0100-xlflow-verification-layer-and-review.md
- [2026-08-05] powerapp_taskmaster assimilated via plain clone (public repo; no scope needed). Most of its `.claude/` was claudeBrain's own output; only self-grown assets were net-new (7 skills, 2
  agents, 3 workflows, air-gap brief) — sessions/2026-08-05-0231-powerapp-taskmaster-assimilation.md
- [2026-07-24] 8-skill Power Platform family, clustered for a future per-use-case plugin split; reference tables as in-folder sidecars for portability; authored by 8 parallel agents + independent
  doc-verification — sessions/2026-07-24-1338-power-platform-skill-family.md

## Decisions relocated from INDEX.md on 2026-09-22 (budget pressure; all still binding)

- [2026-09-02] **First live-probe REFUTATION** (PR #47, #43's Excel kit): `UsedRange` DOES shrink after
  `.Clear`/`.ClearContents`, incl. across save/reopen — it over-reports only while FORMATTING outlives
  data. Fixed at source. Proof the probe discipline yields corrections, not just confirmations —
  sessions/2026-09-10-epic-48-doctrine-vs-enforcement.md
- [2026-09-03] **WCAG 2.2 Level AA is the library's accessibility bar** (#44): 4.5:1 normal, 3:1 large
  and UI/graphics; AAA is the stricter tier. `branding` is canonical and ships boundary-controlled
  `references/contrast.py`, so the bar is COMPUTED and consumers point at it. Naming numbers here does
  not contradict #39's "no line counts in a standard" — a published external standard travels, a
  per-codebase cap does not — sessions/2026-09-03-wcag-aa-contrast-bar.md

## Decisions relocated from INDEX.md on 2026-12-18 (budget pressure; all still binding)

- [2026-09-15] **Print-to-PDF pair built** (`weasyprint-print-html` + `factsheet-template`): engine
  skill + branded layer, split by change cadence. Renderer SWAPPABLE — `render_worker.py` is the only
  file importing WeasyPrint. Three lessons generalize: (1) **a doc that IS a rule set must be
  probe-backed and drift-checked**; (2) **a security flag that only warns is not a gate** —
  `--strict-fetch` contained the fetch but the render finished, so `--fail-on-fetch-error` was added;
  (3) **a realistic render is a good SCRATCH artifact and a poor repo fixture** — it found 3 defects
  the small fixtures missed, but invented returns inside a factsheet template are the hazard the
  compliance slots exist to prevent; trimmed 2026-09-16 to a same-footprint stand-in, round figures,
  `_sample` marker. `print-qa` NOT built (phase 2) — sessions/2026-09-15-weasyprint-print-skills.md
- [2026-08-29] PR #39 (prose-discipline port) merged; issues #40–#44 filed from findings —
  sessions/2026-08-29-pr39-review-merge-issues.md
- [2026-09-10] **Single-cursor state stays; the constraint is stated, not engineered away** (#51,
  shipped in PR #53). Probed first (`example-project/.claude/hooks/probes/`, 4 controls PASSed) and the
  filing was 2/3 wrong: `roadmap_guard` is ALREADY per-version (its `cursor` was dead code — removed),
  worktrees have their own checkouts, and "append-only sections merge" is false — git has no notion of
  append-only. Nothing is silently corrupted; collisions are LOUD merges preserving both sides. The real
  constraint: the two hunks need OPPOSITE resolutions — append-only keep both; State rewrite from both,
  NEVER take a side — sessions/2026-09-10-1131-epic-48-build.md

## Log entries folded 2026-12-18 (verbatim)

- 2026-09-10 | Epic #48 built (#49–#51, ledger 86→90) + shipped in PR #53; #52 stays open (human-gated) | sessions/2026-09-10-1131-epic-48-build.md
- 2026-09-10 | Epic #48 filed; #47 UsedRange REFUTED | sessions/2026-09-10-epic-48-doctrine-vs-enforcement.md
- 2026-09-03 | WCAG 2.2 AA contrast bar (#44, PR #46) | sessions/2026-09-03-wcag-aa-contrast-bar.md
- 2026-08-29 | PR #39 merged; #40–#44 filed; #40 fixes + #41 INDEX compaction | sessions/2026-08-29-pr39-review-merge-issues.md
- 2026-08-20 | Outlook HTML skill + designer agent; ledger 78→83 | sessions/2026-08-20-outlook-html-asset-pair.md
- 2026-08-05 → 08-15 | taskmaster assimilation; xlflow → verification layer (PR #31) | sessions/2026-08-15-0100-xlflow-verification-layer-and-review.md

## Threads closed by 2026-12-18

- Plugin split: "CI untested" closed; plugins-validate.yml runs green on GitHub runners (main and every PR, #77–#80).
- AI-spend epics: #66 closed with #67–#69; its two open questions moved to token-optimizer `references/usage-sources.md`.
- Epic #48: shipped (PR #53; #48–#51 closed); the two unbuilt follow-ups stay as one thread line.

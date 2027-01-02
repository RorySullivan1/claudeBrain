# claudeBrain

A marketplace of **Claude Code plugins**. One core plugin, `claudebrain`, makes Claude better at
its own context: durable memory across sessions, knowledge routed to the right home, facts
grounded before they ship, work delegated so bulk output stays out of the main thread, and
token spend measured and cut. Around it sit small, focused domain plugins, so a project loads
only the expertise it uses.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install claudebrain@claudebrain        # the core
claude plugin install python-dev@claudebrain         # then whatever your stack needs
```

## Plugins

Always-on cost is what each plugin adds to *every* session (its skill and agent descriptions),
measured with `claude plugin details <name>@claudebrain` (Claude Code 2.1.358). Skills and agents
cost more only when they fire. *Listing chars* is what the plugin adds to Claude Code's skill
listing, one `- plugin:skill: description` line per skill and command. The listing gets 1% of the
context window, roughly 8,000 characters on a 200k-token model at ~4 per token, and past it the
least-used skills drop to bare names. That budget is shared by every plugin a project enables:
see [Skill listing budget](#skill-listing-budget) before picking a set.

| Plugin | Always-on tokens | Listing chars | What it is |
|---|---|---|---|
| `claudebrain` | ~553 | 1,586 | Core context engine for Claude Code: durable session memory, knowledge routing, claim grounding, token and spend economy, and delegation to the right subagent. |
| `asset-forge` | ~509 | 1,919 | Authoring kit for Claude Code assets: meta-skills for writing skills, agents and workflows, the /add-* scaffolders, and an asset-integrity guard. |
| `project-flow` | ~495 | 238 | Plan with epics and issues: planned features, an issue-driven build loop, the .meta/version cursor, ship-version, verification surfaces, goal auditing, and read-only status and scope reviews. |
| `github-ops` | ~573 | 948 | GitHub issues, epics, pull requests, reviews and releases done well, with templates, /epic and /issue, and an operator agent. |
| `code-quality` | ~349 | 319 | Cross-language coding standards and comment/docstring scope discipline, with a prose auditor and an opt-in prose budget hook. |
| `python-dev` | ~368 | 837 | Python development, review, maintenance and deployment skills plus a senior Python developer agent. |
| `quant-finance` | ~366 | 722 | Quantitative-finance Python: financial maths conventions, time-series hygiene, backtest validation, quant code review, and analyst agents. |
| `vba-office` | ~470 | 1,534 | VBA for Excel, Word, Outlook and PowerPoint: development, object model, UserForms, data access, tests, add-ins, review and distribution. |
| `vsto-office` | ~264 | 677 | VSTO Office add-ins in C#/VB.NET: development, review, maintenance and ClickOnce/MSI distribution, plus a VSTO developer agent. |
| `power-platform` | ~876 | 2,848 | Power Apps canvas apps (pa-yaml, Power Fx, controls, design), SharePoint lists, Power BI DAX, Power Query M and Graph API, with developer and pre-paste review agents. |
| `outlook-email` | ~134 | 174 | HTML email that renders in classic Outlook: the rendering contract and an Outlook-safe email designer agent. |
| `brand-publishing` | ~406 | 1,251 | Brand identity to finished communication: branding, presentation design, and deck, one-pager, brochure, pamphlet and report builders. |
| `print-pdf` | ~87 | 356 | Print-first HTML/CSS rendered to PDF with WeasyPrint, and a branded product factsheet template built on it. |
| `tech-docs` | ~88 | 359 | Developer-facing technical documentation and end-user guides. |
| `ui-quality` | ~290 | 159 | Accessibility audits to WCAG 2.2 AA and UX reviews for web, Power Apps, HTML email, PDF and deck surfaces, plus front-end component design and a React developer agent. |
| `ios-dev` | ~299 | 881 | iOS app development without a Mac: choose the stack and plan the app, write it in SwiftUI or Expo, build and test it on a GitHub Mac runner, then read back the errors, test results and simulator screenshots. Includes an agent that builds a feature and returns the result. |

All sixteen together come to about 6,123 always-on tokens (13,498 before descriptions were cut
to about 150 characters to fit the shared listing, 20,906 before the first trim), the same
descriptions a project loaded every session when it took the whole asset set as one `.claude/`
folder, as the old example project did. The core alone is about 553. That difference is the
point of the split.

## Skill listing budget

Claude Code lists every enabled skill and command in one listing with one budget, so plugins that
fit one by one can overflow together. Measured with claudebrain's `hooks/listing_budget.py report`
(Claude Code's own bundled skills come on top):

| Set | Entries | Listing chars | Of the 8,000 on a 200k model |
|---|---|---|---|
| This repo's `.claude/settings.json` (4 plugins) | 30 | 4,694 | 59% |
| `examples/consumer` (9 plugins) | 40 | 6,945 | 87% |
| All 16 plugins | 85 | 14,823 | 185% |

Both shipped sets fit; they did not before descriptions were cut to about 150 characters (they
listed 12,571 and 22,647). All 16 at once still overflow a 200k model, so enable the plugins a
project uses, not the marketplace. Claude Code's bundled skills share the same budget, so the
consumer's 13% headroom is about all a nine-plugin set has; on a 1M-token model the budget is
40,000 characters and every set fits. Keep new descriptions to identity plus two or three
trigger phrases (asset-forge's `guides/skills.md`).

Two hooks report an overflow. claudebrain's SessionStart hook warns the user when a project's
enabled set (user, project and local settings) passes its budget, and honours
`skillListingBudgetFraction` and `SLASH_COMMAND_TOOL_CHAR_BUDGET`. asset-forge's asset-integrity
hook reports any `.claude/settings.json` in a marketplace repo whose set overflows, on commit.

## Layout

- `.claude-plugin/marketplace.json` — the inventory.
- `plugins/<name>/` — one plugin each, with its own `README.md`.
- `briefs/` — whole-stack project-instruction briefs (C/C#, C++) to paste into a `CLAUDE.md`.
- `examples/consumer/` — a project that has adopted the plugins: its `settings.json` enables
  them by selection, and its `.claude/memory/`, `.claude/context/` and `.meta/` are the
  per-project state they read.
- `examples/ios-sample/` — a one-screen iOS app that a GitHub Mac runner builds and tests, so iOS
  work needs no Mac.
- `CLAUDE.md` — how assets are placed, named and authored here.

## Adopting in a project

Enable plugins in the project's `.claude/settings.json`; see `examples/consumer/.claude/settings.json`.
project-flow's `/init-project` command (the `init-project` workflow) walks a new project through it: enable the core, select
domain plugins and record the exclusions, establish verification, seed planned features and offer a first epic.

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
measured with `claude plugin details <name>@claudebrain` (Claude Code 2.1.352). Skills and agents
cost more only when they fire. *Listing chars* is what the plugin adds to Claude Code's skill
listing, one `- plugin:skill: description` line per skill and command. The listing gets 1% of the
context window, roughly 8,000 characters on a 200k-token model at ~4 per token, and past it the
least-used skills drop to bare names. That budget is shared by every plugin a project enables:
see [Skill listing budget](#skill-listing-budget) before picking a set.

| Plugin | Always-on tokens | Listing chars | What it is |
|---|---|---|---|
| `claudebrain` | ~1,290 | 4,101 | Core context engine for Claude Code: durable session memory, knowledge routing, claim grounding, token and spend economy, and delegation to the right subagent. |
| `asset-forge` | ~1,131 | 4,543 | Authoring kit for Claude Code assets: meta-skills for writing skills, agents and workflows, the /add-* scaffolders, and an asset-integrity guard. |
| `project-flow` | ~820 | 1,225 | Version and roadmap discipline: development maps, the .meta/version cursor, ship-version, verification surfaces, and goal auditing. |
| `github-ops` | ~871 | 2,699 | GitHub issues, epics, pull requests, reviews and releases done well, with templates, /epic and /issue, and an operator agent. |
| `code-quality` | ~436 | 773 | Cross-language coding standards and comment/docstring scope discipline, with a prose auditor and an opt-in prose budget hook. |
| `python-dev` | ~775 | 2,686 | Python development, review, maintenance and deployment skills plus a senior Python developer agent. |
| `quant-finance` | ~1,038 | 2,728 | Quantitative-finance Python: financial maths conventions, time-series hygiene, backtest validation, quant code review, and analyst agents. |
| `vba-office` | ~1,511 | 5,525 | VBA for Excel, Word, Outlook and PowerPoint: development, object model, UserForms, data access, tests, add-ins, review and distribution. |
| `vsto-office` | ~859 | 2,950 | VSTO Office add-ins in C#/VB.NET: development, review, maintenance and ClickOnce/MSI distribution, plus a VSTO developer agent. |
| `power-platform` | ~2,311 | 7,512 | Power Apps canvas apps (pa-yaml, Power Fx, controls, design), SharePoint lists, Power BI DAX, Power Query M and Graph API, with developer and pre-paste review agents. |
| `outlook-email` | ~413 | 755 | HTML email that renders in classic Outlook: the rendering contract and an Outlook-safe email designer agent. |
| `brand-publishing` | ~1,396 | 4,223 | Brand identity to finished communication: branding, presentation design, and deck, one-pager, brochure, pamphlet and report builders. |
| `print-pdf` | ~335 | 1,345 | Print-first HTML/CSS rendered to PDF with WeasyPrint, and a branded product factsheet template built on it. |
| `tech-docs` | ~312 | 1,254 | Developer-facing technical documentation and end-user guides. |

All fourteen together come to about 13,498 always-on tokens (20,906 before the descriptions
were trimmed to fit the listing), the same descriptions a project loaded every session when it
took the whole asset set as one `.claude/` folder, as the old example project did. The core
alone is about 1,290. That difference is the point of the split.

## Skill listing budget

Claude Code lists every enabled skill and command in one listing with one budget, so plugins that
fit one by one can overflow together. Measured with claudebrain's `hooks/listing_budget.py report`
(Claude Code's own bundled skills come on top):

| Set | Entries | Listing chars | Of the 8,000 on a 200k model |
|---|---|---|---|
| This repo's `.claude/settings.json` (4 plugins) | 32 | 12,571 | 157% |
| `examples/consumer` (9 plugins) | 42 | 22,647 | 283% |
| All 14 plugins | 82 | 42,319 | 529% |

Over budget, Claude Code keeps the descriptions of the skills invoked most and lists the rest by
name: 8 to 21 of this repo's 32 entries, 23 to 33 of the consumer's 42. On a 1M-token model the
budget is 40,000 characters and every set but all 14 fits. On a 200k model, `claudebrain` uses half
the budget by itself, and a set fits only with about one or two small plugins beside it, such as
`claudebrain` + `python-dev` + `code-quality` (7,562). Keeping nine plugins' descriptions whole
would take descriptions of about 160 characters on average; today's average is about 500.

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
- `CLAUDE.md` — how assets are placed, named and authored here.

## Adopting in a project

Enable plugins in the project's `.claude/settings.json`; see `examples/consumer/.claude/settings.json`.
project-flow's `init-project` workflow walks a new project through it: enable the core, select
domain plugins and record the exclusions, establish verification, seed a roadmap.

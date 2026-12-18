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
cost more only when they fire. *Listing chars* is the skill and command description text the
plugin adds to Claude Code's skill listing. The listing gets 1% of the context window, roughly
8,000 characters on a 200k-token model at ~4 per token, and past it the least-used skills drop
to bare names. asset-forge's asset-integrity hook keeps each plugin under that line.

| Plugin | Always-on tokens | Listing chars | What it is |
|---|---|---|---|
| `claudebrain` | ~1,290 | 3,966 | Core context engine for Claude Code: durable session memory, knowledge routing, claim grounding, token and spend economy, and delegation to the right subagent. |
| `asset-forge` | ~1,131 | 4,323 | Authoring kit for Claude Code assets: meta-skills for writing skills, agents and workflows, the /add-* scaffolders, and an asset-integrity guard. |
| `project-flow` | ~820 | 1,136 | Version and roadmap discipline: development maps, the .meta/version cursor, ship-version, verification surfaces, and goal auditing. |
| `github-ops` | ~871 | 2,604 | GitHub issues, epics, pull requests, reviews and releases done well, with templates, /epic and /issue, and an operator agent. |
| `code-quality` | ~436 | 738 | Cross-language coding standards and comment/docstring scope discipline, with a prose auditor and an opt-in prose budget hook. |
| `python-dev` | ~775 | 2,623 | Python development, review, maintenance and deployment skills plus a senior Python developer agent. |
| `quant-finance` | ~1,038 | 2,653 | Quantitative-finance Python: financial maths conventions, time-series hygiene, backtest validation, quant code review, and analyst agents. |
| `vba-office` | ~1,511 | 5,382 | VBA for Excel, Word, Outlook and PowerPoint: development, object model, UserForms, data access, tests, add-ins, review and distribution. |
| `vsto-office` | ~859 | 2,883 | VSTO Office add-ins in C#/VB.NET: development, review, maintenance and ClickOnce/MSI distribution, plus a VSTO developer agent. |
| `power-platform` | ~2,311 | 7,213 | Power Apps canvas apps (pa-yaml, Power Fx, controls, design), SharePoint lists, Power BI DAX, Power Query M and Graph API, with developer and pre-paste review agents. |
| `outlook-email` | ~413 | 737 | HTML email that renders in classic Outlook: the rendering contract and an Outlook-safe email designer agent. |
| `brand-publishing` | ~1,396 | 4,070 | Brand identity to finished communication: branding, presentation design, and deck, one-pager, brochure, pamphlet and report builders. |
| `print-pdf` | ~335 | 1,316 | Print-first HTML/CSS rendered to PDF with WeasyPrint, and a branded product factsheet template built on it. |
| `tech-docs` | ~312 | 1,225 | Developer-facing technical documentation and end-user guides. |

All fourteen together come to about 13,498 always-on tokens (20,906 before the descriptions
were trimmed to fit the listing), the same descriptions a project loaded every session when it
took the whole asset set as one `.claude/` folder, as the old example project did. The core
alone is about 1,290. That difference is the point of the split.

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

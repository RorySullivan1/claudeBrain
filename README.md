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
measured with `claude plugin details <name>@claudebrain`. Skills and agents cost more only when
they fire.

| Plugin | Always-on tokens | What it is |
|---|---|---|
| `claudebrain` | ~1,737 | Core context engine for Claude Code: durable session memory, knowledge routing, claim grounding, token and spend economy, and delegation to the right subagent. |
| `asset-forge` | ~2,351 | Authoring kit for Claude Code assets: meta-skills for writing skills, agents and workflows, the /add-* scaffolders, and an asset-integrity guard. |
| `project-flow` | ~1,167 | Version and roadmap discipline: development maps, the .meta/version cursor, ship-version, verification surfaces, and goal auditing. |
| `github-ops` | ~1,869 | GitHub issues, epics, pull requests, reviews and releases done well, with templates, /epic and /issue, and an operator agent. |
| `code-quality` | ~669 | Cross-language coding standards and comment/docstring scope discipline, with a prose auditor and an opt-in prose budget hook. |
| `python-dev` | ~1,166 | Python development, review, maintenance and deployment skills plus a senior Python developer agent. |
| `quant-finance` | ~1,639 | Quantitative-finance Python: financial maths conventions, time-series hygiene, backtest validation, quant code review, and analyst agents. |
| `vba-office` | ~3,825 | VBA for Excel, Word, Outlook and PowerPoint: development, object model, UserForms, data access, tests, add-ins, review and distribution. |
| `vsto-office` | ~1,228 | VSTO Office add-ins in C#/VB.NET: development, review, maintenance and ClickOnce/MSI distribution, plus a VSTO developer agent. |
| `power-platform` | ~7,233 | Power Apps canvas apps (pa-yaml, Power Fx, controls, design), SharePoint lists, Power BI DAX, Power Query M and Graph API, with developer and pre-paste review agents. |
| `outlook-email` | ~771 | HTML email that renders in classic Outlook: the rendering contract and an Outlook-safe email designer agent. |
| `brand-publishing` | ~3,421 | Brand identity to finished communication: branding, presentation design, and deck, one-pager, brochure, pamphlet and report builders. |
| `print-pdf` | ~805 | Print-first HTML/CSS rendered to PDF with WeasyPrint, and a branded product factsheet template built on it. |
| `tech-docs` | ~702 | Developer-facing technical documentation and end-user guides. |

All fourteen together come to about 28,583 always-on tokens, the same
descriptions a project loaded every session when it took the whole asset set as one `.claude/`
folder, as the old example project did. The core alone is about
1,737. That difference is the point of the split.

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

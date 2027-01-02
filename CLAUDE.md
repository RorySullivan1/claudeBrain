# claudeBrain

A **marketplace of Claude Code plugins**, authored in one repo. The core plugin,
**`claudebrain`**, optimizes Claude's contextual functionality: what it remembers, what it
loads and when, where knowledge lives, what it delegates, whether its facts are grounded, and
what all of that costs. Smaller **domain plugins** carry the expertise for one stack or job
each, so a project enables only what it uses. This is not an application and has no `src/`.

```
.claude-plugin/marketplace.json   ← the inventory: every plugin, its source and description
plugins/<name>/                   ← one plugin each (see the table below)
  .claude-plugin/plugin.json      ← manifest: name, version, description, dependencies
  skills/ agents/ commands/       ← loaded components
  hooks/hooks.json (+ scripts)    ← lifecycle hooks, paths via ${CLAUDE_PLUGIN_ROOT}
  workflows/*.md                  ← prose workflows (reference docs, run by name)
  references/  reviews/ledger.jsonl  README.md
  evals/triggers.jsonl  evals/agents/<case>/   ← trigger and agent-quality tests (asset-forge's guides/testing.md)
briefs/                           ← paste-in project-instruction briefs with no plugin home
examples/consumer/                ← a project that has adopted plugins (settings + state)
examples/ios-sample/              ← a small iOS app, built and tested on a Mac runner by ios-sample.yml
.claude/                          ← this repo's own settings (enables its plugins) and memory
```

## The plugins

| Plugin | Job |
|---|---|
| `claudebrain` | **Core.** Session memory, knowledge routing, claim grounding, token and spend economy, delegation; the hooks that drive them. |
| `asset-forge` | Authoring kit: *-authoring meta-skills, `/add-*` scaffolders, `guides/`, asset-integrity guard. |
| `project-flow` | Planned features, the issue-driven build loop, `.meta/version` cursor, ship-version, verification surfaces, goal audit, `init-project`. |
| `github-ops` | Issues, epics, PRs, reviews, releases; `/epic`, `/issue`. |
| `code-quality` | Coding standards, prose discipline, prose budget. |
| `python-dev`, `quant-finance` | Python; quantitative finance (depends on python-dev). |
| `vba-office`, `vsto-office`, `outlook-email` | Office automation: VBA, VSTO add-ins, Outlook-safe HTML email. |
| `power-platform` | Canvas apps, Power Fx, SharePoint, Power BI, Power Query, Graph. |
| `brand-publishing`, `print-pdf`, `tech-docs` | Branding → decks/documents; WeasyPrint PDF + factsheet; technical docs. |
| `ui-quality` | Accessibility audits (WCAG 2.2 AA), UX reviews, front-end component design, a React developer agent. |
| `ios-dev` | iOS apps without a Mac: choose the stack, write SwiftUI or Expo, build and test on a GitHub Mac runner, read the results back; an iOS developer agent. |

Each plugin's `README.md` lists its assets and its measured always-on context cost.

## Pick the layer, then the plugin

```
hooks      ← enforcement floor, run by the harness (the model cannot skip them)
─────────────────────────────────────────────────────────────────────────
workflows  ▸  commands  ▸  agents  ▸  skills
(orchestrate)  (one-shot)  (isolated)  (expertise)
```

- **skill** teaches Claude how to think for a recurring task type; loaded by trigger.
- **agent** is an isolated subagent that does focused work and returns a summary.
- **command** is a saved single-shot prompt, `/<name>`.
- **workflow** is a multi-step orchestration (prose here; a plugin's `workflows/` component
  loads only `.js` Workflow scripts, so a prose workflow is named by the command that runs it).
- **hook** is a deterministic script on a lifecycle event, wired in a plugin's `hooks.json`.
- **context** is per-project reference; a plugin ships its own as `references/`.

Then the plugin: a domain asset joins its domain plugin, an authoring asset joins
`asset-forge`, and only core context functionality joins `claudebrain`. A domain with no plugin
gets a new plugin, never a home in an adjacent one.

| Element | Lives in | Naming | Author with |
|---|---|---|---|
| Skill | `plugins/<p>/skills/<name>/SKILL.md` | folder == `name:` | `skill-authoring` |
| Agent | `plugins/<p>/agents/<name>.md` | file == `name:` | `agent-authoring` |
| Command | `plugins/<p>/commands/<name>.md` | file == command | asset-forge `guides/commands.md` |
| Workflow | `plugins/<p>/workflows/<name>.md` | kebab-case | `workflow-authoring` |
| Hook | `plugins/<p>/hooks/` + `hooks.json` | one script per hook | asset-forge `guides/hooks.md` |
| Context | project `.claude/context/`, or `plugins/<p>/references/` | kebab-case, no frontmatter | asset-forge `guides/context.md` |

## Conventions

- **Skill folder = `name:` frontmatter.** Renaming a skill means renaming both.
- **Plugins are self-contained.** An installed plugin is copied on its own, so never reach into
  a sibling plugin by relative path: name it ("claudebrain's `claim-grounding` skill") in the same
  paragraph, list item or table row, or declare it in `dependencies`; asset-forge's
  `asset_integrity.py` reports a reference that does neither. In loaded components (SKILL.md, agents, commands, hooks.json) refer to the
  plugin's own files as `${CLAUDE_PLUGIN_ROOT}/...`.
- **Hooks opt in by presence.** A plugin hook fires in every project that enables the plugin;
  it stays silent until the project has adopted what it guards. Scripts resolve the project from
  `$CLAUDE_PROJECT_DIR`, never from their own location.
- **State lives in the project, not the plugin:** `.claude/memory/`, `.claude/context/`,
  `.claude/spend/`, `.meta/version`, `.meta/planned-features.md`. `${CLAUDE_PLUGIN_ROOT}` changes on update.
- **Claim ledgers travel with their assets:** `plugins/<p>/reviews/ledger.jsonl`, `source`
  relative to the plugin root.
- **Validate before committing:** `claude plugin validate --strict .` (marketplace) and
  `claude plugin validate --strict plugins/<p>`. Bump a plugin's `version` when it changes, or
  installed copies keep the old one.
- **Version labeling.** A unit of work is named in `.meta/version` (semver + goals); project-flow's
  `ship-version` workflow (`/version-set` + `/version-ship`) names and ships the PR from it.

## Using the plugins

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install claudebrain@claudebrain
```

A project selects plugins in its `.claude/settings.json` (`extraKnownMarketplaces` +
`enabledPlugins`); `examples/consumer/` shows one. This repo enables `claudebrain`,
`asset-forge`, `project-flow` and `github-ops` for itself the same way. To run this working tree
in place instead of the published copy, register it once per machine:

```bash
claude plugin marketplace add ./ --scope local
```

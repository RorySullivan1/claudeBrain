# asset-forge

Authoring kit for Claude Code assets: meta-skills for writing skills, agents and workflows, the /add-* scaffolders, and an asset-integrity guard.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install asset-forge@claudebrain
```

**Always-on context cost:** ~2,351 tokens per session (`claude plugin details asset-forge@claudebrain`). Skills and agents add more only when they fire.

The format rules for each asset layer are in `guides/` (`skills.md`, `agents.md`, `commands.md`,
`workflows.md`, `hooks.md`, `context.md`); the meta-skills teach the craft in depth. New assets
go into the plugin they are about (see `guides/skills.md`, *Which plugin*).

## Skills

- `agent-authoring` — Expert guidance for authoring Claude Code subagents — the agent definitions that live in a project's .claude/agents/<name>.md
- `context-vs-skill` — Decide WHERE a piece of durable knowledge belongs: a triggered skill, a passive context doc, CLAUDE.md, or a reference note
- `developer-agent-authoring` — Expert guidance for designing **developer agents** — Claude Code subagents specialized at writing and maintaining code in a specific language or stack
- `knowledge-agent-authoring` — Expert guidance for designing **knowledge agents** — Claude Code subagents focused on maintaining context and knowledge bases and on the optimal retrieval of…
- `product-manager-agent-authoring` — Expert guidance for designing **product-manager agents** — Claude Code subagents that review and assess code *in the context of the whole project's scope and…
- `skill-authoring` — Expert guidance for authoring Claude Code skills — the skill bundles that live in a project's .claude/skills/<name>/SKILL.md
- `workflow-authoring` — Expert guidance for authoring Claude Code workflows — the multi-step orchestration recipes that live in a project's .claude/workflows/<name>.md

## Commands

- `/add-agent` — Scaffold a new subagent (.claude/agents/<name>.md) following the agent-authoring conventions
- `/add-command` — Scaffold a new slash command (.claude/commands/<name>.md)
- `/add-context` — Scaffold a new context doc (.claude/context/<name>.md) — a whole-stack brief or a reference note
- `/add-hook` — Scaffold a new lifecycle hook script and wire it into a plugin's hooks.json (or a project's settings.json)
- `/add-skill` — Scaffold a new skill bundle (.claude/skills/<name>/SKILL.md) with correct frontmatter and structure
- `/add-workflow` — Scaffold a new multi-step workflow (.claude/workflows/<name>.md)

## Workflows (prose, run by name)

- `workflows/author-asset.md`

## Hooks

| Event | Script | What it does |
|---|---|---|
| PreToolUse (Bash) | `hooks/asset_integrity.py` | On a real `git commit` or `git push`, reports asset defects: skill folder != `name:`, missing or empty `name:`/`description:`, missing cited `references/` files, broken symlinks, drifted installed copies, `**Routes to:**` drift, and `${CLAUDE_PLUGIN_ROOT}/...` paths a plugin's skills, agents, commands or `hooks.json` cite that don't exist. Advisory only; never vetoes. |

Hooks run through `hooks/py`, which uses `python3` or `python` and exits 0 if the script is
missing. `python3 plugins/asset-forge/hooks/probes/probe_fixes.py` runs the hook as
`hooks.json` wires it; CI runs it on every pull request.

## Claim ledger

`reviews/ledger.jsonl` holds 2 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

# asset-forge

Authoring kit for Claude Code assets: meta-skills for writing skills, agents and workflows, the /add-* scaffolders, and an asset-integrity guard.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install asset-forge@claudebrain
```

**Always-on context cost:** ~1,131 tokens per session (`claude plugin details asset-forge@claudebrain`). Skills and agents add more only when they fire.

The format rules for each asset layer are in `guides/` (`skills.md`, `agents.md`, `commands.md`,
`workflows.md`, `hooks.md`, `context.md`); the meta-skills teach the craft in depth. New assets
go into the plugin they are about (see `guides/skills.md`, *Which plugin*).

## Skills

- `agent-authoring` — Author Claude Code subagents (.claude/agents/[name].md): whether a task warrants an agent, a description that triggers reliable delegation, the tools allowli…
- `context-vs-skill` — Decide WHERE a piece of durable knowledge belongs: a triggered skill, a passive context doc, CLAUDE.md, or a reference note
- `developer-agent-authoring` — Design developer agents: Claude Code subagents that write and maintain code in one language or stack, follow the codebase's conventions, keep changes organiz…
- `knowledge-agent-authoring` — Design knowledge agents: Claude Code subagents that curate a corpus (docs, notes, memory, a vector store) and answer queries from it with grounded, well-rank…
- `product-manager-agent-authoring` — Design product-manager agents: Claude Code subagents that judge changes against the whole project's scope and design rather than line by line, for fit with g…
- `skill-authoring` — Author Claude Code skills (.claude/skills/[name]/SKILL.md): whether a task warrants a skill rather than an agent, command, context brief or hook, a descripti…
- `workflow-authoring` — Author Claude Code workflows (.claude/workflows/[name].md): whether a task warrants a workflow rather than a command, agent or skill, ordered steps that invo…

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
| PreToolUse (Bash) | `hooks/asset_integrity.py` | On a real `git commit` or `git push`, reports asset defects: skill folder != `name:`, missing or empty `name:`/`description:`, missing cited `references/` files, broken symlinks, drifted installed copies, `**Routes to:**` drift, `${CLAUDE_PLUGIN_ROOT}/...` paths a plugin's skills, agents, commands or `hooks.json` cite that don't exist, and descriptions that overflow the skill listing (an entry over 1,536 chars, a `description` over 1,024, a plugin listing over 8,000, and a `.claude/settings.json` whose enabled plugins list over 8,000 together, with how many lose their descriptions). Advisory only; never vetoes. |

Hooks run through `hooks/py`, which uses `python3` or `python` and exits 0 if the script is
missing. `python3 plugins/asset-forge/hooks/probes/probe_fixes.py` runs the hook as
`hooks.json` wires it; CI runs it on every pull request.

## Claim ledger

`reviews/ledger.jsonl` holds 3 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

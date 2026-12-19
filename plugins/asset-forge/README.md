# asset-forge

Authoring kit for Claude Code assets: meta-skills for writing skills, agents and workflows, the /add-* scaffolders, and an asset-integrity guard.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install asset-forge@claudebrain
```

**Always-on context cost:** ~509 tokens per session (`claude plugin details asset-forge@claudebrain`). Skills and agents add more only when they fire.

The format rules for each asset layer are in `guides/` (`skills.md`, `agents.md`, `commands.md`,
`workflows.md`, `hooks.md`, `context.md`); the meta-skills teach the craft in depth. New assets
go into the plugin they are about (see `guides/skills.md`, *Which plugin*).

## Skills

- `agent-authoring` — Author Claude Code subagents (.claude/agents/*.md): whether to use one, description, tools, model and prompt
- `context-vs-skill` — Decide whether guidance belongs in a skill, a context doc, CLAUDE.md or a reference note, and fix duplicates
- `developer-agent-authoring` — Design developer agents that write and maintain code in one language or stack
- `knowledge-agent-authoring` — Design knowledge agents that curate a corpus and answer from it (RAG, librarian, docs Q&A)
- `product-manager-agent-authoring` — Design product-manager agents that judge changes against project scope and system design
- `skill-authoring` — Author Claude Code skills (SKILL.md): whether to use one, a description that triggers, naming and body
- `workflow-authoring` — Author multi-step workflows: ordered steps over existing assets, stop conditions and approval gates

## Commands

- `/add-agent` — Scaffold a new subagent (.claude/agents/<name>.md) following the agent-authoring conventions
- `/add-command` — Scaffold a new slash command (.claude/commands/<name>.md)
- `/add-context` — Scaffold a new context doc (.claude/context/<name>.md) — a whole-stack brief or a reference note
- `/add-hook` — Scaffold a new lifecycle hook script and wire it into a plugin's hooks.json (or a project's settings.json)
- `/add-skill` — Scaffold a new skill bundle (.claude/skills/<name>/SKILL.md) with correct frontmatter and structure
- `/add-workflow` — Scaffold a new multi-step workflow (.claude/workflows/<name>.md)
- `/test-assets` — Run the trigger and agent-quality tests (user-invoked only; not in the skill listing)

## Testing skills and agents

`guides/testing.md` is the method. The cases live in each plugin's `evals/` and the runners in
`scripts/`:

- `scripts/trigger_eval.py` — trigger tests: does each skill and agent fire on the prompts it
  should, and stay quiet on its neighbours'? It runs simulated (one subagent per batch scores
  the real listing, which works in a cloud container) or headless (`claude -p` with the plugins
  loaded).
- `scripts/agent_eval.py` — planted-defect fixtures for each agent, judged by declarative
  checks, with pass rates for each model tier beside the shipped `model`.
- `scripts/test_local.py` — the two tests above, in one command against your own signed-in
  `claude`, with spend caps and one report (`--dry-run` first).

CI runs `selfcheck` for both scripts on every pull request. It checks that the case files are
well formed and that every check passes its pass sample and fails its fail sample.
`scripts/probes/probe_local.py` drives the local path end to end against a stand-in CLI. No
model runs in CI.

## Workflows (prose, run by name)

- `workflows/author-asset.md`

## Hooks

| Event | Script | What it does |
|---|---|---|
| PreToolUse (Bash) | `hooks/asset_integrity.py` | On a real `git commit` or `git push`, reports asset defects: skill folder != `name:`, missing or empty `name:`/`description:`, missing cited `references/` files, broken symlinks, drifted installed copies, `**Routes to:**` drift, `${CLAUDE_PLUGIN_ROOT}/...` paths a plugin's skills, agents, commands or `hooks.json` cite that don't exist, a sibling plugin's skill, agent, command or workflow named without naming its plugin or declaring a dependency, a plugin README line whose skill, agent or command name or agent model disagrees with the assets (or a shipped asset it doesn't list), and descriptions that overflow the skill listing (an entry over 1,536 chars, a `description` over 1,024, a plugin listing over 8,000, and a `.claude/settings.json` whose enabled plugins list over 8,000 together, with how many lose their descriptions), and an agent `description` over 400 chars. Advisory only; never vetoes. |

Hooks run through `hooks/py`, which uses `python3` or `python` and exits 0 if the script is
missing. `python3 plugins/asset-forge/hooks/probes/probe_fixes.py` runs the hook as
`hooks.json` wires it; CI runs it on every pull request.

## Evals

`evals/triggers.jsonl` holds 18 trigger cases: prompts that should, or should not, load this plugin's skills and agents. asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 4 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

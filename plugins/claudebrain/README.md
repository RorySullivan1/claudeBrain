# claudebrain

Core context engine for Claude Code: durable session memory, knowledge routing, claim grounding, token and spend economy, and delegation to the right subagent.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install claudebrain@claudebrain
```

**Always-on context cost:** ~1,290 tokens per session (`claude plugin details claudebrain@claudebrain`). Skills and agents add more only when they fire.

The core of the marketplace: what Claude remembers across sessions, what it loads into
context and when, which agent it delegates to, whether the facts it writes are grounded, and
what all of that costs. Every hook is opt-in by presence, so enabling it in a project that has
adopted nothing adds no output; `.claude/memory/`, `.claude/context/INDEX.md`,
`.claude/CATALOG.md` and `.claude/spend/` each switch one part on.

## Skills

- `agent-finder` — Find and delegate to the optimal Claude Code subagent(s) for a task instead of defaulting to general-purpose or doing everything in the main thread
- `claim-grounding` — Establish whether a factual claim is true and record the judgment so it isn't re-litigated or eroded
- `knowledge-router` — When durable, reusable knowledge surfaces in a conversation — a concept, a key fact, a domain or system model, a decision, a procedure, a hard-won codebase i…
- `session-memory` — Persist and recall project state across Claude Code sessions via a .claude/memory/ directory — a small auto-loaded INDEX.md plus append-only timestamped logs…
- `skill-distiller` — Spot reusable know-how produced during a plan or conversation and decide whether to promote it into a new skill
- `token-optimizer` — Keep a Claude Code session token-efficient by deciding where work runs before it floods the main context, and by triaging context when a session gets heavy

## Agents

- `claudebrain:spend-auditor` — Reviews what Claude Code sessions actually spent and returns a short, ranked list of the changes that would cut it, each tied to measured numbers and a groun…
- `claudebrain:token-manager` — Delegate verbose or high-volume operations here so the bulk stays out of the main conversation and only a tight summary returns

## Commands

- `/reindex` — Regenerate .claude/CATALOG.md — the on-demand inventory of this project's own skills, agents, commands, and workflows
- `/spend-audit` — Review what Claude Code sessions spent and get a ranked list of changes that would cut it — dispatches the read-only spend-auditor agent and relays its cappe…

## Workflows (prose, run by name)

- `workflows/optimize-spend.md`
- `workflows/verify-claims.md`

## Hooks

Memory lifecycle, context index, catalog freshness, skill listing budget, read guard, bash-output filter, plan nudge and spend recording. Details: `hooks/README.md`.

Measured impact (`python3 benchmarks/impact.py`): about 190 ms of hooks at session start (about 50 of it the listing-budget check), about 100 ms per prompt, and 20–35 ms per tool call. The Bash filter cuts a 5,000-line output from about 26k tokens to under 700, and the Read guard keeps a 370 KB log to its first 1,500 lines.

## Claim ledger

`reviews/ledger.jsonl` holds 47 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

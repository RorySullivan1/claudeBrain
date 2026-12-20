# claudebrain

Core context engine for Claude Code: durable session memory, knowledge routing, claim grounding, token and spend economy, and delegation to the right subagent.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install claudebrain@claudebrain
```

**Always-on context cost:** ~553 tokens per session (`claude plugin details claudebrain@claudebrain`). Skills and agents add more only when they fire.

The core of the marketplace: what Claude remembers across sessions, what it loads into
context and when, which agent it delegates to, whether the facts it writes are grounded, and
what all of that costs. Every hook is opt-in by presence, so enabling it in a project that has
adopted nothing adds no output; `.claude/memory/`, `.claude/context/INDEX.md`,
`.claude/CATALOG.md` and `.claude/spend/` each switch one part on.

## Skills

- `agent-finder` — Pick and delegate to the right subagent instead of general-purpose or the main thread
- `claim-grounding` — Check whether a factual claim about an external system is true and record the verdict
- `knowledge-router` — Decide where durable knowledge lives: skill, memory, CLAUDE.md, reference note or docstring
- `session-memory` — Project memory across sessions in .claude/memory/ (INDEX.md plus session logs)
- `skill-distiller` — Decide whether a reusable procedure from a plan or conversation should become a skill, after a significance and redundancy check
- `token-optimizer` — Keep a session token-efficient: route bulk reads, logs and test runs off the main context, slice reads, triage a heavy session

## Agents

- `claudebrain:spend-auditor` (model: `haiku`) — Reviews what Claude Code sessions actually spent and returns a short ranked list of the changes that would cut it, each tied to measured numbers
- `claudebrain:token-manager` (model: `haiku`) — Delegate verbose or high-volume work here so only a tight, capped summary returns: running test suites, processing logs or large command output, analyzing larg…

## Commands

- `/reindex` — Regenerate .claude/CATALOG.md — the on-demand inventory of this project's own skills, agents, commands, and workflows
- `/spend-audit` — Review what Claude Code sessions spent and get a ranked list of changes that would cut it — dispatches the read-only spend-auditor agent and relays its cappe…
- `/verify-claims` — Check an asset's factual claims about external systems before shipping: tier, cite and correct each, and record the verdicts in its ledger. Runs `workflows/verify-claims.md`.

## Workflows (prose, run by name)

- `workflows/optimize-spend.md`
- `workflows/verify-claims.md` (run by `/verify-claims`)

## Hooks

Memory lifecycle, context index, catalog freshness, skill listing budget, read guard, bash-output filter, plan nudge and spend recording. Details: `hooks/README.md`.

Measured impact (`python3 benchmarks/impact.py`): about 190 ms of hooks at session start (about 50 of it the listing-budget check), about 100 ms per prompt, and 20–35 ms per tool call. The Bash filter cuts a 5,000-line output from about 26k tokens to under 700, and the Read guard keeps a 370 KB log to its first 1,500 lines.

## Evals

`evals/triggers.jsonl` holds 33 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 2 planted-defect case(s): `spend-auditor-idle-and-switch` (spend-auditor), `token-manager-bulk-triage` (token-manager). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 48 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

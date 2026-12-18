---
name: token-optimizer
description: >-
  Keep a Claude Code session token-efficient by deciding where work runs before it floods
  the main context, and by triaging context when a session gets heavy. Use before a
  high-volume operation (reading large/many files, running test suites, processing logs,
  fetching docs), when the conversation is getting long or approaching compaction, or
  when the user asks to save tokens / reduce context / speed things up. Routes bulk work
  to the token-manager agent or Explore, slices large reads, and flushes state to memory.
  Trigger even if "tokens" isn't said: any heavy operation is a placement decision.
---

# Token Optimizer

This decides *where* work happens so volume stays out of the permanent main context. It
doesn't filter output itself (the `PostToolUse` Bash hook does that) — it's the judgment
layer that runs before an action and when context is getting heavy. Keep three distinct
costs in mind, because they don't move together: **main-thread growth** (the transcript,
reloaded every turn, degrades quality as it fills), **total tokens processed**, and
**dollars** (which model). Isolation shrinks the first; cheaper models cut the third; a
wide fan-out can raise the second.

## Before a high-volume operation

Estimate first, then place it. The helper is a rough estimator (no real tokenizer):

```bash
python ${CLAUDE_PLUGIN_ROOT}/skills/token-optimizer/scripts/tokens.py estimate path/to/file
python ${CLAUDE_PLUGIN_ROOT}/skills/token-optimizer/scripts/tokens.py estimate src/   # whole dir
```

Then route by what the work is:

- **Bulk search / "where is X" / "how does Y work"** → delegate to **Explore** (Haiku,
  read-only, isolated, and it skips CLAUDE.md/git). Cheapest tokens *and* the churn never
  enters main context.
- **Verbose operation you don't need verbatim** — test suite, log processing, large/many
  file analysis, doc fetch → delegate to the **token-manager** agent. It does the volume
  in its own context and returns a capped summary.
- **A large file you do need to read directly** → read a slice with `offset`/`limit`, not
  the whole thing. (The `PreToolUse` read guard backstops this on very large files, but
  decide deliberately rather than relying on the cap.)
- **Small, self-contained, needs iteration** → just do it in the main thread. Delegation
  has a floor: a fresh agent re-gathers context, so shipping a trivial task out is
  net-negative.

The return contract is the catch with delegation: every agent's *summary* lands back in
main, so a wide parallel fan-out of detailed returns can cost more than it saved. Cap the
fan-out and tell each worker what to return.

## Measuring what a session actually spent

`tokens.py` *estimates* tokens before work runs. For "how much did this cost?", run `usage.py`
afterwards. Don't hand-sum the logs:

```bash
python ${CLAUDE_PLUGIN_ROOT}/skills/token-optimizer/scripts/usage.py report            # all sessions
python ${CLAUDE_PLUGIN_ROOT}/skills/token-optimizer/scripts/usage.py report --price --last 5
python ${CLAUDE_PLUGIN_ROOT}/skills/token-optimizer/scripts/usage.py report --command /goal --json
python ${CLAUDE_PLUGIN_ROOT}/skills/token-optimizer/scripts/usage.py reconcile         # check against the harness
```

It reports tokens by model, session, command, subagent type and prompt, plus the cache-read
share and the largest tool results that fed the context. It follows
`references/usage-sources.md`, because the obvious reading is wrong in four ways:
- one call spans several lines, so it deduplicates by `message.id`;
- a continued session's file repeats its predecessor's calls, so it attributes by `sessionId`;
- subagent usage lives only under `subagents/`, and its output counts are placeholders;
- background requests appear in no log, so it reports them as harness minus log.

Lead with tokens. `--price` adds dollars from `references/pricing.json` (sourced and dated),
labelled "estimate (API list price)". On a subscription the real limit is usage, not dollars,
and billing truth is the Console. An unknown model shows as UNPRICED, never as $0.
`reconcile` checks that the price table reproduces the harness's own `costUSD`, and that the
log never exceeds the harness.

If the project keeps a `.claude/spend/` directory, the `spend_record` hook writes one line per
session and per subagent run to `.claude/spend/log.jsonl`, so the history outlives the container.

Re-check the rules after a Claude Code upgrade: `probes/probe_usage_sources.py` against your
logs, and `probes/probe_usage.py --selftest` / `--real` for the parser and the prices.

## Reviewing spend: which change would cut it

Measuring says where the tokens went; `scripts/audit.py` says what to change. It matches the
`usage.py` profile against `references/spend-levers.md`, a catalog of 13 levers. Each lever
gives the report field it reads, the mechanism and its doc source, the trade-off, and where to
apply it. The audit then ranks the material findings by estimated saving. Run it through
`/spend-audit` or the `spend-auditor` agent, so the profile stays out of the main context:

```bash
python ${CLAUDE_PLUGIN_ROOT}/skills/token-optimizer/scripts/audit.py --session current
python ${CLAUDE_PLUGIN_ROOT}/skills/token-optimizer/scripts/audit.py --last 50 --json
```

What the levers turned up on this factory's own logs, for a sense of scale:
- **Long sessions** carry their whole context on every call: hundreds of thousands of tokens
  re-read per request.
- **A break past the cache TTL** rewrites the whole context at the write rate on the next
  turn. `/compact` before stepping away, or `/clear` when the next task is unrelated.
- **Editing `CLAUDE.md` mid-session costs nothing** (the docs say so, and the logs agree). It
  also doesn't apply until `/clear`, `/compact` or a restart.

Savings are estimates at API list price, and an assumption behind one is stated in its
finding. Below 3% of the profile's spend (and $0.50) the audit reports "no material finding"
rather than inventing one. It proposes and never applies.

## Proving a saving: the optimize-spend loop

An audit finding is a hypothesis. Spend varies from run to run, so one before-and-after pair
can show a "saving" that is only noise. The `optimize-spend` workflow
(`../../workflows/optimize-spend.md`) turns a finding into a measured outcome:

1. `scripts/optimize.py plan` picks the top finding that has a machine edit and a benchmark
   task that exercises it.
2. Get the user's approval.
3. `scripts/benchmark.py run` runs a baseline at least twice per task. The spread of those runs
   is the **noise floor**.
4. Apply the edit, then run the same tasks again as the candidate.
5. `benchmark.py decide` keeps the change only if the saving beats the floor and every task's
   own check still passes. Cheaper and worse is not a saving.
6. `optimize.py` keeps or reverts the file (byte for byte), then records the outcome under the
   lever's **Measured** field. `audit.py` ranks by that from then on.

```bash
python ${CLAUDE_PLUGIN_ROOT}/skills/token-optimizer/scripts/benchmark.py probe       # can claude -p run here?
python ${CLAUDE_PLUGIN_ROOT}/skills/token-optimizer/scripts/benchmark.py selfcheck   # each task's check can fail
```

Each benchmark run is set up the same way:

- **A throwaway copy of the project, loaded normally:** CLAUDE.md, skills, agents and hooks.
  `--bare` would skip the very assets a lever lives in.
- **Read-only:** Edit and Write are denied.
- **No session log** (`--no-session-persistence`), and the parent's session id is scrubbed.
- **Spend is capped** twice: the CLI's `--max-budget-usd` on each run, and a total that the
  runner won't start a run past.

A run's cost is the CLI's `total_cost_usd`, reconciled against `pricing.json` through
`usage.py`. The first real run kept `python-developer` on Haiku: it cut the benchmark task by 82%
against a noise floor that was 76% of the baseline mean, and every check held.

## Search economy: narrow semantically, confirm exactly

Search is where context quietly bleeds — a broad grep returns a large candidate set, and
reading it *is* the cost. Two kinds of search answer two kinds of question, and using the
wrong one is what makes a search expensive:

- **You know the exact string** — a symbol name, a CLI flag, an error message, a config
  key, a test name → **exact search** (`Grep`). Precise and cheap; go straight there.
- **You're describing behavior** — "where does auth get refreshed", "how does this module
  talk to the queue", unfamiliar territory spanning several packages → **semantic search
  first** (delegate to `Explore`) to narrow the space, *then* confirm the handful of real
  hits with exact search before reading anything.

The discipline that keeps this honest: **semantic results are candidates, not ground
truth.** Confirm before you edit. Anything derived from an index can be stale — after a
branch switch especially, a hit may name a symbol that doesn't exist on the current
worktree. Re-confirm with an exact search rather than trusting the recall.

Then read only what survived confirmation. Skipping the confirm step is what turns a
20-candidate search into 20 file reads, most of them wasted.

## When the session is getting heavy

Before context fills (or before a compaction you can see coming):

- **Flush durable state to memory**, then stop carrying it in-thread. If the project has
  the session-memory skill, update its `INDEX.md` so the conversation can shed detail
  safely instead of holding it defensively.
- **Move remaining verbose work to subagents** rather than doing it inline.
- **Stop re-reading** files already in context; reference them instead of re-loading.

## Standing-cost hygiene (small but every turn)

These sit in context on *every* turn, so trimming them compounds over a long session:
keep `CLAUDE.md` lean (static rules only; dynamic state belongs in memory); keep installed
skill descriptions tight and prune unused skills (each description is a permanent tax);
and scope a niche MCP server into the subagent that needs it (frontmatter `mcpServers`)
rather than the main session, so its tool schemas don't sit in the main window.

## Anti-patterns

- Slurping a large file whole when a slice would do.
- Fanning out many agents that each return large summaries — the returns flood the
  context the fan-out was meant to protect.
- Delegating a one-line task and paying agent startup for it.
- Reading every hit a broad search returned instead of confirming which ones are real first.
- Reaching for semantic search when you already know the exact symbol — or editing off a
  semantic hit that exact search would have shown doesn't exist on this branch.
- Bloating `CLAUDE.md` with things that change, or with context that belongs in memory.

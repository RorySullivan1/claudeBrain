# code-quality

Cross-language coding standards and comment/docstring scope discipline, with prose, tech-debt and test-gap auditors and an opt-in prose budget hook.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install code-quality@claudebrain
```

**Always-on context cost:** ~168 tokens per session (`claude plugin details code-quality@claudebrain`). Skills and agents add more only when they fire.

## The prose budget

`prose_budget.py` is also a **library**, and that is the point of its shape: `scan_source()` and `scan_tree()` return `Finding`s, so a project's CI gate measures with the same code the edit-time note uses. An advisory hook cannot be a gate — it must never block — and a second measurer written for the gate is how the two come to disagree about what the rule is.

`hooks/prose_budget.py` reads `.claude/prose-budget.json`, and **that file is the adoption marker**: absent, every entry point returns nothing, so a project that vendors this and adopts nothing sees no output. Keys are `module`, `class`, `function`, `attribute` and `comment_run` (line caps), `claude_md` (`{"lines": N, "chars": N}` — whole-file caps on `CLAUDE.md`, the other always-loaded prose; the memory INDEX has its own check in `memory.py`, and a whole-file cap is deliberate: scope tables are for code, and a markdown "scope" would be a guess), `include` (roots to scan), and `baseline` (a path to a location-to-reason mapping whose entries are exempt — a `CLAUDE.md` entry exempts both its line and char findings, since a whole-file scope has one location). Baseline keys are qualified names rather than line numbers — a comment run, which has no name, is keyed by a short content hash of its own text — so an edit above a docstring does not invalidate an entry and fail the gate for an unrelated reason; a comment-run key churns only when that comment is rewritten.

A `#:` run before an assignment is measured as **`attribute`**, not as a comment block: that is
Sphinx's way of documenting a module constant, so scoring it as inline prose would force correct
API documentation to be deleted. It is keyed by the constant's name, which survives a line move.

Python only, via `ast` and `tokenize`. `_SCANNERS` is the extension point; a language with no
entry is skipped rather than guessed at.

## Skills

- `coding-standards` — Cross-language coding conventions: naming, readability, error handling, types, code smells

## Agents

- `code-quality:prose-auditor` (model: `haiku`) — Audits comments and docstrings against coding-standards' budgets by scope: runs the prose_budget measurer, then judges contract vs history, misplaced reasoning and missing docs
- `code-quality:tech-debt-auditor` (model: `haiku`) — Read-only debt register for a whole repo: ranks hotspots (git churn × size), year-old TODO and FIXME markers from git blame, duplicate blocks and dead modules, each row ready for `/issue`
- `code-quality:test-gap-auditor` (model: `haiku`) — Read-only test-gap ranking: coverage where it is set up, else a static map of public functions and CLI entry points to their tests, with untested error paths and branches ranked first

## Commands

- `/prose-review` — Audit comments and docstrings against the prose scope discipline — dispatches the prose-auditor agent over the named paths (default — the branch's changed fi…

## Hooks

| Event (matcher) | Script | What it does | Opt-in marker |
|---|---|---|---|
| `PostToolUse` (Edit, Write, MultiEdit) | `hooks/prose_budget.py` | Measures the edited Python file or `CLAUDE.md` and hands Claude any scope over budget as `additionalContext` (plain stdout from a PostToolUse hook never reaches Claude). Reports only what `scan_tree` would measure: nothing outside `include` or under `venv/`, `build/` and the other skipped folders. Advisory; never blocks or edits. | `.claude/prose-budget.json` |

The hook runs through `hooks/py`, which uses `python3` or `python` and exits 0 if the script
is missing. `python3 plugins/code-quality/hooks/probes/probe_fixes.py` runs the hook as
`hooks.json` wires it (`hooks/probes/PROBES.md`); CI runs it on every pull request.

## Evals

`evals/triggers.jsonl` holds 15 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 3 planted-defect case(s): `prose-auditor-planted-prose` (prose-auditor), `tech-debt-auditor-hotspot-and-old-todo` (tech-debt-auditor), `test-gap-auditor-overdraft` (test-gap-auditor). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 8 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

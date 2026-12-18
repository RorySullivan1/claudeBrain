# code-quality

Cross-language coding standards and comment/docstring scope discipline, with a prose auditor and an opt-in prose budget hook.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install code-quality@claudebrain
```

**Always-on context cost:** ~669 tokens per session (`claude plugin details code-quality@claudebrain`). Skills and agents add more only when they fire.

## The prose budget

`prose_budget.py` is also a **library**, and that is the point of its shape: `scan_source()` and `scan_tree()` return `Finding`s, so a project's CI gate measures with the same code the edit-time note uses. An advisory hook cannot be a gate — it must never block — and a second measurer written for the gate is how the two come to disagree about what the rule is.

`hooks/prose_budget.py` reads `.claude/prose-budget.json`, and **that file is the adoption marker**: absent, every entry point returns nothing, so a project that vendors this and adopts nothing sees no output. Keys are `module`, `class`, `function`, `attribute` and `comment_run` (line caps), `claude_md` (`{"lines": N, "chars": N}` — whole-file caps on `CLAUDE.md`, the other always-loaded prose; the memory INDEX has its own check in `memory.py`, and a whole-file cap is deliberate: scope tables are for code, and a markdown "scope" would be a guess), `include` (roots to scan), and `baseline` (a path to a location-to-reason mapping whose entries are exempt — a `CLAUDE.md` entry exempts both its line and char findings, since a whole-file scope has one location). Baseline keys are qualified names rather than line numbers — a comment run, which has no name, is keyed by a short content hash of its own text — so an edit above a docstring does not invalidate an entry and fail the gate for an unrelated reason; a comment-run key churns only when that comment is rewritten.

A `#:` run before an assignment is measured as **`attribute`**, not as a comment block: that is
Sphinx's way of documenting a module constant, so scoring it as inline prose would force correct
API documentation to be deleted. It is keyed by the constant's name, which survives a line move.

Python only, via `ast` and `tokenize`. `_SCANNERS` is the extension point; a language with no
entry is skipped rather than guessed at.

## Skills

- `coding-standards` — Baseline cross-project coding conventions — descriptive naming, readability, immutability, error handling, type safety, and code-quality / code-smell review …

## Agents

- `code-quality:prose-auditor` — Comment-and-docstring auditor — reviews code prose against the agreed scope discipline (`coding-standards` § How much, by scope) and reports what to trim, wh…

## Commands

- `/prose-review` — Audit comments and docstrings against the prose scope discipline — dispatches the prose-auditor agent over the named paths (default — the branch's changed fi…

## Hooks

Opt-in prose budget on edits (silent without .claude/prose-budget.json).

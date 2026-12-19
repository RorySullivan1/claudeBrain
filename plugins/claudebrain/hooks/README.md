# claudebrain hooks

Wired by `hooks.json` in this folder. Every hook is advisory, fails safe (exit 0, no output, on
any error), and is opt-in by presence, so enabling the plugin in a project that has adopted
nothing adds no output. Authoring rules for hooks: asset-forge's `guides/hooks.md`.

Each hook runs through `hooks/py`, a small `sh` launcher that picks `python3` (macOS, Linux) or
`python` (Windows, skipping the Microsoft Store `python3` stub). Shell-form hooks run under
`/bin/sh`, or Git Bash on Windows. With no Python at all, or a hook script that has moved, the
launcher exits 0 with a note: Python's own exit 2 would block a Read or keep a turn from ending.

| Event (matcher) | Script | Effect | Opt-in marker |
|---|---|---|---|
| `SessionStart` | `skills/session-memory/scripts/memory.py index` | Prints `.claude/memory/INDEX.md` into context. | `.claude/memory/` |
| `SessionStart` | `skills/knowledge-router/scripts/context.py index` | Prints the `.claude/context/INDEX.md` notes catalog. | `.claude/context/INDEX.md` |
| `SessionStart` | `hooks/catalog.py --warn-if-stale` | Warns if `.claude/CATALOG.md` no longer matches the project's own assets. | `.claude/CATALOG.md` |
| `SessionStart` (startup) | `hooks/listing_budget.py --session-start` | Warns the user (a `systemMessage`, nothing in Claude's context) when the skills and commands of every enabled plugin, the project and the user's own folders overflow Claude Code's shared skill listing budget together, with how many lose their descriptions and the largest plugins. | — (silent while the set fits) |
| `UserPromptSubmit` | `memory.py prompt-hook` | On "continue"/"last time" prompts, points at the INDEX and `memory.py search`. | `.claude/memory/INDEX.md` |
| `PreToolUse` (Read) | `hooks/pre_read_guard.py` | Caps an unpaged read of a large text file to its first lines. Skips images, PDFs, notebooks and binary files, and the project's exempt directories. | — (always on; tune in `.claude/claudebrain.json`) |
| `PostToolUse` (Bash) | `hooks/post_bash_filter.py` | ANSI-strips and head/tail-elides long stdout and stderr, keeping the Bash result's shape (the harness ignores any other). | — (always on) |
| `PostToolUse` (Edit/Write/MultiEdit) | `hooks/catalog.py --on-edit` | Rebuilds `CATALOG.md` when a project asset changes. | `.claude/CATALOG.md` |
| `PostToolUse` (ExitPlanMode) | `skills/skill-distiller/scripts/plan_nudge.py` | After a plan is approved, asks whether it holds a reusable skill. | — (always on) |
| `PreCompact` | `memory.py precompact-hook` | Reminds the model to persist state before compaction. | `.claude/memory/` |
| `Stop` | `memory.py stop-hook` | Reminds the model to log the session once 3 edits have piled up since the last reminder; reads only the transcript's new tail. | `.claude/memory/` |
| `Stop`, `SubagentStop`, `SessionEnd` | `hooks/spend_record.py` | Upserts one line per session and per subagent run into `.claude/spend/log.jsonl` (tokens by model, a labelled USD estimate, no prompt text), measured with this plugin's `token-optimizer`. Commit the log to keep the history past an ephemeral container; gitignore it to keep spend local. | `.claude/spend/` |

**Why `Stop` and not just `SessionEnd`:** a cloud container is reclaimed after inactivity, and
whether `SessionEnd` fires then is untested, so `Stop` keeps the record fresh. Measuring re-reads
the whole transcript, so a `Stop` re-measures only once the transcript has grown 10% since the
last record: the session's total cost stays linear and the line is at most ~10% stale.
`SubagentStop` and `SessionEnd` always record.

## Project settings: `.claude/claudebrain.json`

The installed plugin is replaced on update, so per-project tuning lives in the project:

```json
{"read_guard": {"exempt_dirs": ["src", "lib"], "threshold_bytes": 60000, "max_lines": 1500}}
```

Every key is optional. `exempt_dirs` (default `["src", "schema"]`) names the top-level
directories holding the authoritative source, which the Read guard never caps.

## Skill listing budget

Claude Code lists every enabled skill and command, one `- plugin:name: description` line each, in a
listing whose budget is 1% of the context window: 8,000 characters on a 200k-token model, 40,000
on a 1M one. Past it, the descriptions of the skills invoked least drop to bare names and stop
triggering. The budget is shared, so `listing_budget.py` measures the whole enabled set, not one
plugin. To see the full breakdown, or measure a set before installing it:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/hooks/listing_budget.py report
python3 plugins/claudebrain/hooks/listing_budget.py report --settings examples/consumer/.claude/settings.json --marketplace .
```

Which skills lose their descriptions depends on how often each is invoked, which only Claude Code
knows (`/skill-doctor`), so the warning gives a range: the fewest if the largest go first, the most
if the smallest do. To fix it, disable plugins the project doesn't use, raise
`skillListingBudgetFraction` in settings, or shorten descriptions.

## probes/

`probe_spend_record.py` runs `spend_record.py` the way the harness does (payload on stdin,
`CLAUDE_PROJECT_DIR` set) from a throwaway plugin root, against fixture logs. It covers silence
without `.claude/spend/` and without the skill, exactly one line per key across
`Stop`/`SubagentStop`/`SessionEnd`, a malformed log, failing inputs, and a crash mid-write. Its
first run caught a total failure the fail-safe was hiding: a dataclass module loaded by file
path must be in `sys.modules` before it runs, or the hook exits 0 having done nothing. **A
silent fail-safe hook needs a probe that asserts it did its job, not just that it stayed quiet.**

`probe_fixes.py` covers the Stop nudge's edit threshold, non-UTF-8 context notes, the session-log
folder name, plugin-aware skill and agent discovery, the `py` launcher, and the listing-budget
hook (two plugins that each fit but overflow together, and every setting that changes the set or
the budget), and the ExitPlanMode plan nudge (wired through `hooks/py`, answering as PostToolUse
`additionalContext` naming `skill-distiller` on any payload). Each fix case fails on the code
before its fix; the plan-nudge cases guard behaviour that already worked.

```bash
python3 plugins/claudebrain/hooks/probes/probe_spend_record.py
python3 plugins/claudebrain/hooks/probes/probe_fixes.py
```

## Measuring the plugin: `benchmarks/impact.py`

`python3 plugins/claudebrain/benchmarks/impact.py` runs every hook from `hooks.json` the way the
harness does and reports, per hook: latency (bare and adopted project), the tokens it adds to
context, the tokens the Bash filter and Read guard save, and spend_record's time per `Stop` as
the transcript grows. `--check` exits 1 if an effect regresses (CI runs it); `--json` for data.

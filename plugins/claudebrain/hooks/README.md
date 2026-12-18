# claudebrain hooks

Wired by `hooks.json` in this folder. Every hook is advisory, fails safe (exit 0, no output, on
any error), and is opt-in by presence, so enabling the plugin in a project that has adopted
nothing adds no output. Authoring rules for hooks: asset-forge's `guides/hooks.md`.

| Event (matcher) | Script | Effect | Opt-in marker |
|---|---|---|---|
| `SessionStart` | `skills/session-memory/scripts/memory.py index` | Prints `.claude/memory/INDEX.md` into context. | `.claude/memory/` |
| `SessionStart` | `skills/knowledge-router/scripts/context.py index` | Prints the `.claude/context/INDEX.md` notes catalog. | `.claude/context/INDEX.md` |
| `SessionStart` | `hooks/catalog.py --warn-if-stale` | Warns if `.claude/CATALOG.md` no longer matches the project's own assets. | `.claude/CATALOG.md` |
| `UserPromptSubmit` | `memory.py prompt-hook` | On "continue"/"last time" prompts, points at the INDEX and `memory.py search`. | `.claude/memory/INDEX.md` |
| `PreToolUse` (Read) | `hooks/pre_read_guard.py` | Stops an unpaged whole-file read of a very large file. | — (always on) |
| `PostToolUse` (Bash) | `hooks/post_bash_filter.py` | ANSI-strips and head/tail-elides long command output. | — (always on) |
| `PostToolUse` (Edit/Write/MultiEdit) | `hooks/catalog.py --on-edit` | Rebuilds `CATALOG.md` when a project asset changes. | `.claude/CATALOG.md` |
| `PostToolUse` (ExitPlanMode) | `skills/skill-distiller/scripts/plan_nudge.py` | After a plan is approved, asks whether it holds a reusable skill. | — (always on) |
| `PreCompact` | `memory.py precompact-hook` | Reminds the model to persist state before compaction. | `.claude/memory/` |
| `Stop` | `memory.py stop-hook` | Once-guarded reminder to log a substantial session. | `.claude/memory/` |
| `Stop`, `SubagentStop`, `SessionEnd` | `hooks/spend_record.py` | Upserts one line per session and per subagent run into `.claude/spend/log.jsonl` (tokens by model, a labelled USD estimate, no prompt text), measured with this plugin's `token-optimizer`. | `.claude/spend/` |

**Why `Stop` and not just `SessionEnd`:** a cloud container is reclaimed after inactivity, and
whether `SessionEnd` fires then is untested. `Stop` fires every turn, so the record is at most
one turn stale.

## probes/

`probe_spend_record.py` runs `spend_record.py` the way the harness does (payload on stdin,
`CLAUDE_PROJECT_DIR` set) from a throwaway plugin root, against fixture logs. It covers silence
without `.claude/spend/` and without the skill, exactly one line per key across
`Stop`/`SubagentStop`/`SessionEnd`, a malformed log, failing inputs, and a crash mid-write. Its
first run caught a total failure the fail-safe was hiding: a dataclass module loaded by file
path must be in `sys.modules` before it runs, or the hook exits 0 having done nothing. **A
silent fail-safe hook needs a probe that asserts it did its job, not just that it stayed quiet.**

```bash
python3 plugins/claudebrain/hooks/probes/probe_spend_record.py
```

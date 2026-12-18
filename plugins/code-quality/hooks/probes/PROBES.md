# Probe kits

`probe_fixes.py` runs `prose_budget.py` the way `hooks.json` wires it (launcher, an Edit payload
on stdin, `CLAUDE_PROJECT_DIR` set) against planted projects and checks how the note is
delivered, how the edited path is resolved, that the hook and the gate agree on scope, config
parsing, and the launcher. Every case not marked (control) failed on the 0.1.0 hook. CI runs it.

## Run log — 2026-12-18 (0.1.0 → 0.2.0)

Against 0.1.0: 11 of 17 cases failed, all 6 controls passed.

| Defect in 0.1.0 | Effect |
|---|---|
| Plain `print` from a PostToolUse hook | The note went only to the transcript; Claude never saw a finding. |
| `"command": "python"` (exec form) | No hook at all on stock macOS (no `python`); a moved script exited 2, an error on every edit. |
| `read_text(encoding="utf-8")` | A file saved with a byte-order mark failed `ast.parse` and was skipped silently. |
| `path.relative_to(root)` only | A project dir spelled through a symlink (macOS `/tmp`) never matched; a relative `file_path` was read from the hook's cwd. |
| Hook ignored `include` and `SKIP_DIRS` | It reported files the gate never measures (`scripts/`, `venv/`), so the two disagreed about the rule. |
| `SKIP_DIRS` matched absolute path parts | `scan_tree` returned nothing for a project under any `build/`, `dist/` or `venv/` folder, so the gate passed silently. |
| `isinstance(value, int)` | `"function": true` became a cap of 1. |
| prose-auditor imported from `.claude/hooks` | The pre-plugin location; an installed plugin's measurer lives at `${CLAUDE_PLUGIN_ROOT}/hooks`. |

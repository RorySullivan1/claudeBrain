---
description: Scaffold a new lifecycle hook script and wire it into a plugin's hooks.json (or a project's settings.json).
argument-hint: <hook-name> [PreToolUse|PostToolUse|SessionStart|Stop|…] [plugin name or project path]
---

You are scaffolding a **hook** named `$1` on event `$2`.

## Conventions
Follow `${CLAUDE_PLUGIN_ROOT}/guides/hooks.md`: one executable script per hook, a Python hook
wired through the plugin's `hooks/py` launcher (never a bare `python`), opt-in by presence, fail
safe (exit 0, no output, on any error), advisory rather than veto. A guard keyed to a command
(`git push`) tokenizes the command rather than matching a regex over its text.

## Where it goes
Determine the target from `$ARGUMENTS`. If it isn't given, ask:
- a **plugin** hook (the normal case): `plugins/<plugin>/hooks/$1.<ext>`, wired in
  `plugins/<plugin>/hooks/hooks.json` as `sh "${CLAUDE_PLUGIN_ROOT}/hooks/py" hooks/$1.py` for
  Python (if the plugin has no `hooks/py`, copy `${CLAUDE_PLUGIN_ROOT}/hooks/py` and change
  the `asset-forge:` prefix in its messages); or
- a **project-only** hook: `<project>/.claude/hooks/$1.<ext>`, wired inline in
  `<project>/.claude/settings.json` under `hooks` with `${CLAUDE_PROJECT_DIR}/.claude/hooks/$1.<ext>`.

If the plugin already runs a dispatcher for the same event and matcher (project-flow's
`git_guards.py` for git-triggered Bash guards), add a `check(command, root)` and register it
there instead of a new entry.

## Steps
- Create the script with a shebang. Read the hook payload from stdin as JSON, resolve the
  project from `$CLAUDE_PROJECT_DIR` (fallback: cwd), and stay silent unless the project has
  adopted what the hook guards.
- Register it under the chosen event (and matcher, if the event takes one).
- For a plugin, run `claude plugin validate --strict plugins/<plugin>`.
- Run the script once by hand with a representative payload, and once in a project that has
  not adopted it, and show that the second run is silent.

Show both the script and the wiring entry, and confirm the event/matcher are what was intended.

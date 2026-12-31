# hooks — authoring guide

Hooks are the **enforcement layer**: deterministic scripts the harness runs on lifecycle events.
The model cannot skip them, and they sit underneath the whole prompt stack. Use a hook for what
must *always* run, and a skill or command for everything that needs judgment.

## Where a hook lives

- **In a plugin** (the normal case here). The plugin's `hooks/hooks.json` wires it, and the script
  sits beside it in `hooks/` (or inside the skill it serves, such as `session-memory`'s
  `scripts/memory.py`). Paths use `${CLAUDE_PLUGIN_ROOT}`, which the harness substitutes in
  `command`/`args`. The script itself still resolves the *project* from `$CLAUDE_PROJECT_DIR`
  (fallback: cwd): the plugin is installed outside any project, so the script's own location
  says nothing about which project to act on.
- **In one project only.** Wire it inline in that project's `.claude/settings.json` under `hooks`,
  with the script in `.claude/hooks/`.

The shape is the same either way. A `hooks.json` wraps the event map in a top-level `"hooks"` key
(plus an optional `"description"`); `settings.json` holds the same map under its own `"hooks"`
key. Run a Python hook through the plugin's `hooks/py` launcher, never a bare `python`:

```json
{
  "description": "What these hooks do, in one line.",
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash",
        "hooks": [ { "type": "command",
                     "command": "sh \"${CLAUDE_PLUGIN_ROOT}/hooks/py\" hooks/my_guard.py",
                     "timeout": 15 } ] }
    ]
  }
}
```

Stock macOS has no `python`, and on Windows `python3` is often the Microsoft Store stub, so
neither name works everywhere. `hooks/py` is a short `sh` script (hook commands run under
`/bin/sh`, or Git Bash on Windows) that picks `python3`, falls back to `python`, and exits 0
when it finds neither or when the script it was given is missing. Copy asset-forge's into the
new plugin's `hooks/` and change the plugin name in its messages: plugins can't share files.

`claude plugin validate --strict <plugin-dir>` checks the file, and `claude plugin details
<name>` lists the events a plugin wires.

## Design rules

**Opt in by presence.** This matters more for a plugin than it ever did for a vendored hook:
the hook fires in *every* project that enables the plugin. Detect whether the project has
adopted the thing you guard (a `.meta/version`, a `.claude/spend/`, a `.claude/CATALOG.md`, a
`.claude/prose-budget.json`) and stay silent when it hasn't.

**Keep checks non-mutating.** A hook that fires on a commit or push may read, judge, and report.
It must not rewrite files: the diff that was reviewed must be the diff that ships. Run
formatters as an explicit, reviewable step instead. A generator hook (such as `catalog.py
--on-edit`) may rewrite only its own generated file, and only once the project has opted in.

**Fail safe and stay quiet.** On an unexpected payload, a missing file, or any error, print
nothing and exit 0. A guard that breaks the session it was meant to protect is worse than no
guard. Remember that on `PreToolUse`, exit code **2 vetoes** the tool call, and Python exits 2
when it cannot open the script, so a hook pointed at a moved file blocks every call it matches.
The launcher checks for the script first, and `asset_integrity.py` reports a `hooks.json` that
names a script which isn't there.

**Match the command, not the text.** A guard for `git push` must not fire on `echo "git push"`,
`git log --grep 'git push'` or a PR body that mentions one, and must fire on `git -C dir push`
and `FOO=1 git push`. Tokenize the command with `shlex` and look at the word that starts each
segment, as `asset_integrity.py` and project-flow's `meta.py` do; a regex over the raw text
gets both cases wrong.

**Prefer advisory to veto.** Emit only `additionalContext`, with no `permissionDecision`.
Never emit `"allow"` from an advisory hook: it skips the user's permission prompt for the whole
tool call (a chained `git push --force` included). Reserve `deny` for what must be stopped.

**Cap the output.** Hook output lands in context every time it fires. Truncate lists and say
how many were omitted.

**One spawn per event where you can.** Every hook is an interpreter start on every matching
call. Several git-triggered guards in one plugin share a dispatcher (project-flow's
`git_guards.py` runs each guard it lists, `version_guard` today, in one process). Give a new
guard in that plugin a `check(command, root)` and register it there rather than adding a hook
entry.

**A silent fail-safe needs a probe.** A hook that exits 0 on any error can fail completely and
look healthy. Ship a probe (`hooks/probes/`) that asserts the hook *did its job*, not only that
it stayed quiet: claudebrain's `probe_spend_record.py` caught exactly that failure on its first
run.

## What `asset_integrity.py` checks

On every real `git commit` or `git push`, in each `.claude/` tree and each plugin root: skill
folder equals `name:`, skills and agents have a non-empty `name:` and `description:`, cited
`references/` files exist, no broken symlinks, installed copies match their source, `**Routes
to:**` lines match the skills they name, and in a plugin, every `${CLAUDE_PLUGIN_ROOT}/...` path
a skill, agent, command or `hooks.json` cites exists. `hooks/probes/probe_fixes.py` runs it the
way `hooks.json` wires it.

## Installed copies (drift-checked by `asset_integrity.py`)

Some produced assets must live where a host reads them, such as GitHub's `.github/`. They are
copies there rather than symlinks, because the host may not follow a link. A skill declares
each one in `installs.json` (`{skill-relative source: project-relative target}`). At every
`git commit`/`push`, asset-forge's `asset_integrity.py` compares every target that exists
against its source and reports drift. It stays silent when the target isn't installed. Today
these are `.github/workflows/epic-autoclose.yml` and `.github/ISSUE_TEMPLATE/{epic,task,bug,
feature}.md` (`github-issues`), and `.github/pull_request_template.md` (`github-pull-requests`).

The same pass checks a skill's **`**Routes to:**`** line, if it has one. Every declared sibling
must be installed, so a partial pull is told what else to take. And every installed skill the
SKILL.md names must be declared, so the line can't drift from the text. Skills without the line
aren't checked.

## Hooks shipped in this marketplace

| Plugin | Hooks |
|---|---|
| `claudebrain` | memory lifecycle (SessionStart/UserPromptSubmit/PreCompact/Stop), context-notes index, catalog freshness, Read guard, Bash-output filter, plan-approval nudge, spend record. See `plugins/claudebrain/hooks/README.md`. |
| `project-flow` | planned features and the version cursor at SessionStart; a `.meta/version` completeness guard on git push. |
| `asset-forge` | asset integrity on git commit/push. |
| `code-quality` | prose budget on edits (opt-in by `.claude/prose-budget.json`). |

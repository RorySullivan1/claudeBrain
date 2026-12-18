# 2026-12-18 18:06 · plugin-marketplace-split

**Goal:** Split claudeBrain into a plugin marketplace: core claudebrain plugin + 13 focused domain plugins

## What happened
- User chose (all four recommended options): one-repo marketplace (`.claude-plugin/marketplace.json`
  + `plugins/<name>/`), retire `example-project/` to a tiny `examples/consumer/`, authoring tools in
  a separate `asset-forge` plugin, fine granularity (14 plugins).
- 125 assets moved by scripted `git mv` (history kept); 42 factory symlinks dropped; hook fragments
  + `build-hooks.py` retired in favour of per-plugin `hooks/hooks.json` (`${CLAUDE_PLUGIN_ROOT}`).
- `git_guards.py` split: project-flow keeps version+roadmap guards; `asset_integrity.py` is
  asset-forge's own PreToolUse hook and now also scans plugin roots (dirs holding `.claude-plugin/`).
- Claim ledger (154 rows) split per plugin into `plugins/<p>/reviews/ledger.jsonl`, `source` made
  plugin-relative; all 154 kept. optimize.py writes claudebrain's.
- Context briefs: verification-surface → project-flow `references/` (template; the per-project doc
  stays `.claude/context/`), air-gap + powerapps-docs-source → power-platform, vsto brief →
  vsto-office; C/C# and C++ briefs → root `briefs/` (C++ brief restored after an accidental delete).
- Docs rewritten: CLAUDE.md, README (measured always-on cost table), asset-forge `guides/`,
  `init-project` (enable plugins by selection), add-* commands, per-plugin READMEs (generated).
- Added `.github/workflows/plugins-validate.yml` (validate --strict + offline probe self-tests).

## Gotchas & dead ends
- **Moving hook scripts mid-session broke this session's own hooks**: a PreToolUse hook whose script
  is missing makes Python exit 2, which VETOES every Bash call. Worked around with uncommitted
  forwarding shims at the old paths. Lesson recorded in asset-forge `guides/hooks.md`.
- Plugin `workflows/` loads only `.js` Workflow scripts; prose `.md` there is ignored (no error,
  not listed by `claude plugin details`). Prose workflows stay as reference docs named by commands.
- Relative symlinks across plugins break once installed (copied/dereferenced). Plugins must be
  self-contained; cross-plugin references are by name or `dependencies`.
- Once a plugin hook fires in EVERY project, opt-in-by-presence becomes mandatory: `catalog.py`
  warned in every project without a CATALOG.md until fixed. All hooks verified silent in an empty repo.
- Two probes encoded the old layout (default root = scripts' location; factory symlink). Rewritten;
  the root check now runs a subprocess from inside the plugin with CLAUDE_PROJECT_DIR set.
- Could NOT verify a relative `directory` marketplace path (`"path": "."`) in project settings:
  headless runs ignore untrusted workspaces. Committed the `github` source instead; in-place dev is
  `claude plugin marketplace add ./ --scope local` (absolute path, gitignored settings.local.json).

## State at end
- `claude plugin validate --strict` passes for the marketplace and all 14 plugins; install from the
  local marketplace works (quant-finance pulls python-dev). Probes: spend_record 14/14, audit 39/39,
  usage 26/26, usage_sources 8/8, optimize 45/45, benchmark selfcheck 13/13, issue_body 47/47,
  epic_autoclose 17/17, parallel_state reproduces its recorded findings.
- Always-on cost: claudebrain ~1.7k tokens; all 14 ~28.6k.

## Open threads
- Domain agents still describe the old fictional example project (`tools/`, `src/AddIn/`): rewrite
  their mandates to be project-agnostic now that they ship as plugins.
- Factory dogfooding runs the PUBLISHED plugins (github source) until this branch merges; check
  plugin hooks fire in a real interactive session after merge.
- CI workflow is untested on GitHub runners (commands verified locally).

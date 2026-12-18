---
description: >-
  Adopt a new project from a brief: enable plugins by selection, write CLAUDE.md, establish
  verification, seed the roadmap and one cursor.
argument-hint: "[target dir] [— one-paragraph brief]"
disable-model-invocation: true
---

You are adopting a new project. The procedure is the `init-project` workflow:
`${CLAUDE_PLUGIN_ROOT}/workflows/init-project.md`. Read it now and follow its steps and stop
conditions as written. This command only gathers its two inputs and runs it.

The request: $ARGUMENTS

## 1. Settle the inputs

- **Target.** `$1` if it is a path, else the current project root (`$CLAUDE_PROJECT_DIR`).
- **Brief.** The rest of the arguments, else the conversation. If neither says what the
  project is *for*, stop and ask: that is the workflow's first bail condition, and an invented
  objective seeds a roadmap toward the wrong place.

Before step 2 of the workflow, check its target bail: if `<target>/.claude/settings.json`
already enables plugins, stop. This command creates; it does not merge into a configured tree.

## 2. Run the workflow

Work through steps 1 to 8 in order, carrying each step's hand-off into the next. Steps 5 and 6
run `establish-verification` and `/version-set` from this plugin; step 7 runs claudebrain's
`/reindex` and asset-forge's `hooks/asset_integrity.py` when those plugins are installed, and
reports either as not run when they are not.

## 3. Report

End with the workflow's success report: the plugins selected, the plugins excluded and why,
the three step-7 checks, and the `unverified` surfaces as the project's opening debt.

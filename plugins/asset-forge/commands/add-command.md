---
description: >-
  Scaffold a new slash command (.claude/commands/<name>.md).
argument-hint: <command-name> [plugin name or project path] [— what it does]
---

You are scaffolding a new **command** `/$1`.

## 1. Conventions

Follow `${CLAUDE_PLUGIN_ROOT}/guides/commands.md`: one markdown file per command, filename equals the
command name; the body is the prompt; use `$ARGUMENTS` (or `$1`, `$2`, …) for
parameters. Keep each command focused on one repeatable action.

## 2. Confirm placement

Determine the target from `$ARGUMENTS`. If it isn't given, ask which plugin it belongs to,
or whether it is project-only. Place it in `plugins/<plugin>/commands/$1.md` in this marketplace (invoked as `/<plugin>:$1`, or `/$1` when unambiguous), or `<project>/.claude/commands/$1.md` for a command only one project uses.
Pick the plugin by what the asset is *about*: a domain asset joins its domain plugin, an
authoring asset joins `asset-forge`, and only core context functionality (memory,
knowledge routing, tokens and spend, delegation, claim grounding) joins `claudebrain`.
A domain with no plugin yet gets a new one (`plugins/<name>/.claude-plugin/plugin.json` plus
an entry in `.claude-plugin/marketplace.json`) rather than a home in an adjacent plugin.

## 3. Scaffold

Create `<target>/.claude/commands/$1.md` with:

- **optional frontmatter** — a `description` and an `argument-hint` so the command is
  self-documenting.
- **body** — a focused prompt for one repeatable action, parameterized with
  `$ARGUMENTS` / `$1`…. State the goal, the steps, and the expected output.

## 4. Verify

If it went into a plugin, run `claude plugin validate --strict plugins/<plugin>` first.
Confirm it does one thing well. Report the path created and how to invoke it (`/$1`).

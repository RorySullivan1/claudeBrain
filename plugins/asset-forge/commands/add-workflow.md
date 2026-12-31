---
description: >-
  Scaffold a new multi-step workflow (.claude/workflows/<name>.md).
argument-hint: <workflow-name> [plugin name or project path] [— what it orchestrates]
---

You are scaffolding a new **workflow** named `$1`.

## 1. Conventions

Follow `${CLAUDE_PLUGIN_ROOT}/guides/workflows.md`: one markdown file per workflow; the body lays out
the ordered steps, the agents/commands each step invokes, the inputs and outputs, and
the success/stop conditions. Reference `../agents/` and `../commands/` rather than
re-describing them.

## 2. Confirm placement

Determine the target from `$ARGUMENTS`. If it isn't given, ask which plugin it belongs to,
or whether it is project-only. Place it in `plugins/<plugin>/workflows/$1.md` in this marketplace, or `<project>/.claude/workflows/$1.md`. A prose workflow in a plugin is a reference document, not a loaded component: the plugin `workflows/` component loads only `.js` Workflow scripts, so a command or agent that runs it must name it.
Pick the plugin by what the asset is *about*: a domain asset joins its domain plugin, an
authoring asset joins `asset-forge`, and only core context functionality (memory,
knowledge routing, tokens and spend, delegation, claim grounding) joins `claudebrain`.
A domain with no plugin yet gets a new one (`plugins/<name>/.claude-plugin/plugin.json` plus
an entry in `.claude-plugin/marketplace.json`) rather than a home in an adjacent plugin.

## 3. Scaffold

Create `<target>/.claude/workflows/$1.md` describing:

- **purpose and inputs** — what it produces and what it needs to start.
- **ordered steps** — each naming the agent or command it invokes and the output it
  passes on.
- **control flow** — any branch/loop logic, and explicit **stop / success conditions**.

## 4. Verify

If it went into a plugin, run `claude plugin validate --strict plugins/<plugin>` first.
Confirm every referenced agent and command exists (or is flagged as still to be
created). Report the path created.

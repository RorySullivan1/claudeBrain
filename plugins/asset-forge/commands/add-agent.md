---
description: Scaffold a new subagent (.claude/agents/<name>.md) following the agent-authoring conventions.
argument-hint: <agent-name> [plugin name or project path] [— one-line purpose]
---

You are scaffolding a new **subagent** named `$1`.

## 1. Load the authoring expertise

Invoke the **agent-authoring** skill — it owns the rules for the triggering
`description`, the least-privilege `tools` allowlist, `permissionMode`, `model`, and
the system-prompt mandate. If `$1` is a specialized flavor, also use the matching
meta-skill:

- a language/stack code-writing agent → **developer-agent-authoring**
- a project-scope / system-design assessor → **product-manager-agent-authoring**
- a knowledge-base curator / retriever → **knowledge-agent-authoring**

The meta-skill (plus any built agent as a model) is the format spec — do **not**
spawn Explore/research agents to re-derive conventions or re-read example bundles.
For a request that needs several assets, follow the `author-asset` workflow and
batch them.

## 2. Confirm placement

Determine the target from `$ARGUMENTS`. If it isn't given, ask which plugin it belongs to,
or whether it is project-only. Place it in `plugins/<plugin>/agents/$1.md` in this marketplace (the normal case; the plugin namespaces it as `<plugin>:$1`), or `<project>/.claude/agents/$1.md` for an agent only one project uses.
Pick the plugin by what the asset is *about*: a domain asset joins its domain plugin, an
authoring asset joins `asset-forge`, and only core context functionality (memory,
knowledge routing, tokens and spend, delegation, claim grounding) joins `claudebrain`.
A domain with no plugin yet gets a new one (`plugins/<name>/.claude-plugin/plugin.json` plus
an entry in `.claude-plugin/marketplace.json`) rather than a home in an adjacent plugin.

## 3. Decide before writing

Settle the six questions from agent-authoring — mandate, trigger, tools, permissions,
model, return value. Ask the user only for what you can't infer from `$ARGUMENTS`.

## 4. Scaffold

Create `<target>/.claude/agents/$1.md` with:

- **frontmatter** — `name: $1`, a triggering `description`, a least-privilege `tools`
  allowlist, the weakest workable `permissionMode`, and a fitting `model`.
- **body** — the agent's complete system prompt: a role line, a numbered workflow, and
  an explicit *concise-summary* output format (the agent starts fresh, so restate any
  constraint it must know).

## 5. Verify

If it went into a plugin, run `claude plugin validate --strict plugins/<plugin>` first.
Run the agent-authoring checklist. Report the path created and how to invoke it
(`@agent-$1`).

---
description: Scaffold a new skill bundle (.claude/skills/<name>/SKILL.md) with correct frontmatter and structure.
argument-hint: <skill-name> [plugin name or project path] [— one-line purpose]
---

You are scaffolding a new **skill** named `$1`.

## 1. Load the authoring conventions

If a **skill-authoring** meta-skill exists, use it. Until then, follow the conventions
in `${CLAUDE_PLUGIN_ROOT}/guides/skills.md` and model the structure on a built skill such as
`${CLAUDE_PLUGIN_ROOT}/skills/agent-authoring/SKILL.md` (YAML frontmatter + a sectioned markdown body).

That README plus a built skill is the format spec — do **not** spawn
Explore/research agents to re-derive conventions or re-read example bundles. For a
request that needs several assets, follow the `author-asset` workflow and batch them.

## 2. Confirm placement

Determine the target from `$ARGUMENTS`. If it isn't given, ask which plugin it belongs to,
or whether it is project-only. Place it in `plugins/<plugin>/skills/$1/` in this marketplace (the normal case), or `<project>/.claude/skills/$1/` for a skill only one project uses.
Pick the plugin by what the asset is *about*: a domain asset joins its domain plugin, an
authoring asset joins `asset-forge`, and only core context functionality (memory,
knowledge routing, tokens and spend, delegation, claim grounding) joins `claudebrain`.
A domain with no plugin yet gets a new one (`plugins/<name>/.claude-plugin/plugin.json` plus
an entry in `.claude-plugin/marketplace.json`) rather than a home in an adjacent plugin.

## 3. Scaffold (folder name MUST equal `name:`)

Create `<target>/.claude/skills/$1/SKILL.md` with:

- **frontmatter** — `name: $1` and a `description:` that leads with the use case and
  lists concrete trigger phrases. This field drives auto-invocation, so make it
  specific; a vague description means the skill never triggers.
- **body** — a title, then the sections the task warrants: core principles, the
  workflow / how-to, a checklist, anti-patterns, and an out-of-scope section.

## 4. Verify

If it went into a plugin, run `claude plugin validate --strict plugins/<plugin>` first.
Confirm the folder name equals the `name:` value and the description names real
triggers. Report the path created and how to invoke it (`/$1`), then offer to fill in
the body.

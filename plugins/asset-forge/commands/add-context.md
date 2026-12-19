---
description: >-
  Scaffold a new context doc (.claude/context/<name>.md): a brief or a reference note.
argument-hint: <context-name|topic> [plugin name or project path] [— what it documents]
---

You are scaffolding a new **context doc** for `$1`.

## 1. Load the authoring conventions

If a **context-vs-skill** meta-skill exists, use it first to confirm this knowledge
belongs in **context** (reference Claude deep-reads on demand) and not in a **skill**
(how Claude should *think/behave*). Until then, follow `${CLAUDE_PLUGIN_ROOT}/guides/context.md`
and the Context row of the taxonomy table in `CLAUDE.md`: context docs are kebab-case
plain markdown with **no YAML frontmatter** (unlike skills/agents), listed in the
context manifest.

That README plus an existing brief is the format spec — do **not** spawn
Explore/research agents to re-derive conventions. For a request that needs several
assets, follow the `author-asset` workflow and batch them.

## 2. Pick the tier

`context/` has two tiers — decide which `$1` is:

- a whole-stack/topic **brief** — a longer operating doc, one per language/stack
  (`context/<kebab-name>.md`); continue here.
- a small **reference note** — a declarative card (a concept, an external-system fact,
  a schema, a system map) catalogued in `context/INDEX.md`. **Don't hand-write notes** —
  defer to claudebrain's **knowledge-router** skill / its `context.py` engine, which creates
  the note and regenerates the catalog so it can't drift. Hand off and stop. (Without
  claudebrain, write the note and its `context/INDEX.md` row by hand.)

## 3. Confirm placement

Determine the target from `$ARGUMENTS`. If it isn't given, ask which plugin it belongs to,
or whether it is project-only. Place it in a project's `.claude/context/` (a whole-stack brief or a `notes/` card: context is per-project, so plugins have no context layer), or, for a reference that ships with a plugin, that plugin's `references/` (or its skill's `references/`).
Pick the plugin by what the asset is *about*: a domain asset joins its domain plugin, an
authoring asset joins `asset-forge`, and only core context functionality (memory,
knowledge routing, tokens and spend, delegation, claim grounding) joins `claudebrain`.
A domain with no plugin yet gets a new one (`plugins/<name>/.claude-plugin/plugin.json` plus
an entry in `.claude-plugin/marketplace.json`) rather than a home in an adjacent plugin.

## 4. Scaffold (kebab-case, NO frontmatter)

Create `<target>/.claude/context/<kebab-name>.md` as plain markdown — **no YAML
frontmatter**. Give it a starter skeleton: a top `# <Title>` heading, then the sections
the brief warrants (purpose/scope, the stack/architecture, conventions and constraints,
key workflows, gotchas). Mirror an existing brief like
`plugins/vsto-office/references/vsto-project-instructions.md` for depth and tone —
and note its shape: it carries only what no skill does (persona, teaching, management
stances) and defers the rest to the skills, per the skill-wins rule in `${CLAUDE_PLUGIN_ROOT}/guides/context.md`.

## 5. Register and verify

Add the new file to the context manifest — the **Manifest** table in
`<target>/.claude/context/README.md` — with a one-line "what it's for" (a note instead
goes to `context/INDEX.md` via claudebrain's knowledge-router flow). Confirm the filename is
kebab-case and the doc carries no frontmatter. Report the path created and that the
manifest was updated.

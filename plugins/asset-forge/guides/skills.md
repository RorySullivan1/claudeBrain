# skills — authoring guide

A skill teaches Claude *how to think and behave* for a recurring task type. It loads by trigger,
in the main conversation, from its `description:`.

## Format

A folder `skills/<name>/` holding `SKILL.md` (YAML frontmatter `name` + `description`, then a
markdown body), plus optional `scripts/`, `references/`, `assets/` and `probes/`. **The folder
name must equal `name:`**; renaming a skill means renaming both. In a plugin, `${CLAUDE_PLUGIN_ROOT}`
in the body is substituted with the plugin's installed path, so a skill names its own scripts as
`${CLAUDE_PLUGIN_ROOT}/skills/<name>/scripts/<script>`.

## Description budget

Every enabled skill's `description` (plus `when_to_use`) sits in a listing that loads in every
session, and the listing has a fixed share of the context window (1%). Past it, Claude Code drops
the least-used skills' descriptions to bare names, so they stop triggering. Keep each description
to identity, the concrete triggers users say, and one boundary clause; aim for 400 to 650
characters. The asset-integrity hook reports an entry over 1,536 characters (Claude Code cuts it
there), a `description` over 1,024 (the Agent Skills spec limit), a plugin whose skills and
commands list more than 8,000 characters (a 200k-token model's whole listing), and a
`.claude/settings.json` whose enabled plugins pass 8,000 together.

The budget is shared by every plugin a project enables, so a plugin's share matters more than
its own total: at today's ~500 characters an entry, 8,000 holds about 15 entries in all. Each
entry costs its `plugin:name` prefix too. Before adding a skill to a plugin that projects enable
alongside others, check the sets in the root README's "Skill listing budget".

Author with the `skill-authoring` skill; decide skill vs. context first with `context-vs-skill`;
scaffold with `/add-skill`.

## Which plugin

A domain skill joins its domain plugin. An authoring skill joins `asset-forge`. Only core context
functionality (memory, knowledge routing, tokens and spend, delegation, claim grounding) joins
`claudebrain`. A domain with no plugin yet gets a new plugin rather than a home in an adjacent
one: an adjacent plugin looks like coverage and isn't.

## The meta-skills in this plugin

- `agent-authoring`, and the role layers on top of it: `developer-agent-authoring`,
  `knowledge-agent-authoring`, `product-manager-agent-authoring`.
- `skill-authoring`, `workflow-authoring`.
- `context-vs-skill`: where a piece of durable knowledge belongs.

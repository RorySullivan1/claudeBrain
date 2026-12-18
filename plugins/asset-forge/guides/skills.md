# skills — authoring guide

A skill teaches Claude *how to think and behave* for a recurring task type. It loads by trigger,
in the main conversation, from its `description:`.

## Format

A folder `skills/<name>/` holding `SKILL.md` (YAML frontmatter `name` + `description`, then a
markdown body), plus optional `scripts/`, `references/`, `assets/` and `probes/`. **The folder
name must equal `name:`**; renaming a skill means renaming both. In a plugin, `${CLAUDE_PLUGIN_ROOT}`
in the body is substituted with the plugin's installed path, so a skill names its own scripts as
`${CLAUDE_PLUGIN_ROOT}/skills/<name>/scripts/<script>`.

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

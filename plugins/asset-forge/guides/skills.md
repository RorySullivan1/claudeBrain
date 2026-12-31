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
to identity and two or three phrasings users say, about 150 characters; boundaries against
sibling skills go in the body. The asset-integrity hook reports an entry over 1,536 characters (Claude Code cuts it
there), a `description` over 1,024 (the Agent Skills spec limit), a plugin whose skills and
commands list more than 8,000 characters (a 200k-token model's whole listing), and a
`.claude/settings.json` whose enabled plugins pass 8,000 together.

The budget is shared by every plugin a project enables, so a plugin's share matters more than
its own total: at ~170 characters an entry (description plus `- plugin:name: `), 8,000 holds
about 45 entries in all. Before adding a skill to a plugin that projects enable
alongside others, check the sets in the root README's "Skill listing budget".

Author with the `skill-authoring` skill; decide skill vs. context first with `context-vs-skill`;
scaffold with `/add-skill`.

## Which plugin

A domain skill joins its domain plugin. An authoring skill joins `asset-forge`. Only core context
functionality (memory, knowledge routing, tokens and spend, delegation, claim grounding) joins
`claudebrain`. A domain with no plugin yet gets a new plugin rather than a home in an adjacent
one: an adjacent plugin looks like coverage and isn't.

A plugin is installed on its own, so name the owner whenever an asset points at another plugin's
skill, agent, command or workflow: "python-dev's `python-development`", or `vsto-review` (vsto-office)
in a list or a `**Routes to:**` line. Where the step depends on it, add what to do
without it ("or the WCAG formula if brand-publishing isn't enabled"). Declare a `dependencies`
entry only when the plugin can't work without the other, since it adds that plugin's listing to
every project. `hooks/asset_integrity.py` reports an unnamed reference on commit.

## The meta-skills in this plugin

- `agent-authoring`, and the role layers on top of it: `developer-agent-authoring`,
  `knowledge-agent-authoring`, `product-manager-agent-authoring`.
- `skill-authoring`, `workflow-authoring`.
- `context-vs-skill`: where a piece of durable knowledge belongs.

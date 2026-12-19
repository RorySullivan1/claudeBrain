# agents — authoring guide

An agent is an isolated subagent with clean context: it does focused work and returns only a
summary. Use one for noisy or narrowly scoped jobs; use a skill when the work should happen in
the main conversation.

## Format

One markdown file per agent: `<name>.md`, in `plugins/<plugin>/agents/` (or a project's
`.claude/agents/`). Frontmatter: `name` (equal to the filename), `description` (the delegation
trigger), and optionally `tools`, `model`; the body is the agent's mandate. A plugin agent is
addressed as `<plugin>:<name>`.

Author with the `agent-authoring` skill, plus `developer-agent-authoring`,
`knowledge-agent-authoring` or `product-manager-agent-authoring` for those roles. Scaffold with
`/add-agent`.

## Description budget

The Agent tool lists every enabled agent's `description` in every session, so each one is paid
for whether the agent runs or not. Keep it to identity, the "Use proactively" cue and three or
four phrasings users say, about 300 characters; boundaries against sibling agents and skills go
in the body. The asset-integrity hook reports a `description` over 400 characters.

## Where to look for a finished one

Every plugin's `agents/` folder holds worked examples, such as claudebrain's `token-manager` (a
context-economy worker) and `spend-auditor` (read-only, on Haiku), python-dev's
`python-developer` (on Sonnet), and project-flow's `software-architect` and `goal-auditor`
(read-only, on Haiku). `claude plugin
details <name>@claudebrain` lists a plugin's agents with their always-on token cost.

## Ideas not built

A `draft-skill` agent (task description in, first-pass `SKILL.md` out) and an `asset-auditor`
agent (reports convention violations without bleeding the whole file into context).

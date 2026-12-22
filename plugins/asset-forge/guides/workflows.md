# workflows — authoring guide

A workflow is a multi-step orchestration: ordered steps, the agents and commands it invokes,
inputs and outputs, and stop conditions. Here it is **prose markdown**, run by Claude following
the steps.

## Format and placement

One markdown file per workflow: `<name>.md`, in `plugins/<plugin>/workflows/` (or a project's
`.claude/workflows/`). The body lays out *Inputs*, *Output*, *Steps* (each ending in a hand-off),
*Control flow / stop conditions*, and *Invokes*. Author with the `workflow-authoring` skill;
scaffold with `/add-workflow`.

**A prose workflow in a plugin is a reference document, not a loaded component.** The plugin
`workflows/` component loads only `.js` Workflow-tool scripts (`export const meta = {...}`) and
ignores markdown, so `claude plugin details` does not list these. A command, agent or skill that
runs one must name it, as `/version-ship` names `ship-version`.

## Built workflows

| Plugin | Workflow | What it does |
|---|---|---|
| asset-forge | `author-asset` | Classify → load conventions once → scaffold via `add-*` → batch the wiring → verify structurally. |
| project-flow | `init-project` | Adopt a project: brief → objective, enable plugins by selection, establish verification, seed planned features and offer a first epic (`/init-project`). |
| project-flow | `ship-version` | Label a unit of work in `.meta/version`, then name and ship the PR from its goals (`/version-set` + `/version-ship`). |
| project-flow | `advance-issue` | Pick an epic's next unblocked sub-issue, implement → review → goal-audit against its Acceptance, stop for approval, ship a PR that closes it. |
| project-flow | `establish-verification` | Per surface: can the agent confirm it, or must a human? Prove each check can fail; write `.claude/context/verification-surface.md`. |
| claudebrain | `verify-claims` | The truth gate for an asset that asserts facts about an external system; engine: `claim-grounding` (`/verify-claims`). |
| claudebrain | `optimize-spend` | Audit, stop for approval, benchmark a baseline with its noise floor, apply, re-measure, keep or revert. |
| power-platform | `screen-build`, `change-end-to-end`, `control-grounding` | Canvas-app delivery across the one-way air gap. |

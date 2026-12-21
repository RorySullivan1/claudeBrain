# python-dev

Python development, review, maintenance and deployment skills plus a senior Python developer agent.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install python-dev@claudebrain
```

**Always-on context cost:** ~276 tokens per session (`claude plugin details python-dev@claudebrain`). Skills and agents add more only when they fire.

## Skills

- `python-deployment` — Ship Python to production: pyproject, Docker, pinning, config, logging, CI/CD, Lambda or Kubernetes. The core loads on trigger; containers, config and observability, CI/CD and each platform are in `skills/python-deployment/references/`, read only when the task needs them
- `python-development` — Write new Python: functions, classes, modules, scripts, CLIs, APIs, features
- `python-maintenance` — Change Python that runs: debug, fix bugs, refactor, upgrade versions, fix slowness or deprecations
- `python-review` — Review Python for bugs, security, performance and design

## Agents

- `python-dev:python-developer` (model: `sonnet`) — Senior Python engineer for a project's general-purpose Python: scripts, CLI helpers, build utilities, modules and their tests

## Evals

`evals/triggers.jsonl` holds 27 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 1 planted-defect case(s): `python-developer-dedupe-command` (python-developer). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 11 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

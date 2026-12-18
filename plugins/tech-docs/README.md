# tech-docs

Developer-facing technical documentation and end-user guides.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install tech-docs@claudebrain
```

**Always-on context cost:** ~90 tokens per session (`claude plugin details tech-docs@claudebrain`). Skills and agents add more only when they fire.

## Skills

- `technical-documentation-drafter` — Write developer docs: architecture, setup, conventions, CONTRIBUTING, API references, runbooks
- `user-guide-drafter` — Write end-user guides for a tool, app, macro or dashboard

## Claim ledger

`reviews/ledger.jsonl` holds 1 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

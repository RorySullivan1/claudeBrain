# outlook-email

HTML email that renders in classic Outlook: the rendering contract and an Outlook-safe email designer agent.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install outlook-email@claudebrain
```

**Always-on context cost:** ~140 tokens per session (`claude plugin details outlook-email@claudebrain`). Skills and agents add more only when they fire.

## Skills

- `outlook-html-specifications` — Make HTML email render in classic Outlook: safe CSS, MSO conditionals, VML buttons, spacing, dark mode

## Agents

- `outlook-email:outlook-html-designer` (model: `sonnet`) — Designs, builds or repairs complete HTML emails (newsletters, notifications, report mailers, OFT templates) that survive classic Outlook's Word rendering engine

## Evals

`evals/triggers.jsonl` holds 7 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 1 planted-defect case(s): `outlook-designer-broken-notification` (outlook-html-designer). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 7 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

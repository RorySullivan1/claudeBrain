# outlook-email

HTML email that renders in classic Outlook: the rendering contract and an Outlook-safe email designer agent.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install outlook-email@claudebrain
```

**Always-on context cost:** ~771 tokens per session (`claude plugin details outlook-email@claudebrain`). Skills and agents add more only when they fire.

## Skills

- `outlook-html-specifications` — The rendering contract for HTML email in Microsoft Outlook — what classic Outlook's Word-based engine supports, strips, and mangles, and the MSO/VML dialect …

## Agents

- `outlook-email:outlook-html-designer` — HTML email designer-builder specialized for Microsoft Outlook — produces complete, Outlook-safe HTML emails (newsletters, notifications, report mailers, OFT-…

## Claim ledger

`reviews/ledger.jsonl` holds 7 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

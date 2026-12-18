# print-pdf

Print-first HTML/CSS rendered to PDF with WeasyPrint, and a branded product factsheet template built on it.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install print-pdf@claudebrain
```

**Always-on context cost:** ~805 tokens per session (`claude plugin details print-pdf@claudebrain`). Skills and agents add more only when they fire.

**Depends on:** `brand-publishing` (installed automatically).

## Skills

- `factsheet-template` — Building a branded, standardized product factsheet as a PDF — the layout, the brand tokens, the data contract, and the mandatory compliance blocks
- `weasyprint-print-html` — Authoring HTML and CSS that is rendered to PDF by WeasyPrint — print-first markup, paged-media CSS, and the render → rasterize → inspect → fix loop

## Claim ledger

`reviews/ledger.jsonl` holds 5 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

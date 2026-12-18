# print-pdf

Print-first HTML/CSS rendered to PDF with WeasyPrint, and a branded product factsheet template built on it.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install print-pdf@claudebrain
```

**Always-on context cost:** ~87 tokens per session (`claude plugin details print-pdf@claudebrain`). Skills and agents add more only when they fire.

**Depends on:** `brand-publishing` (installed automatically).

## Skills

- `factsheet-template` — Build a branded product factsheet PDF: layout, brand tokens, data contract, compliance blocks
- `weasyprint-print-html` — Author HTML and CSS that WeasyPrint renders to PDF: @page, print CSS, page breaks, fonts, the render-inspect loop

## Claim ledger

`reviews/ledger.jsonl` holds 5 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

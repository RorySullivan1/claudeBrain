# print-pdf

Print-first HTML/CSS rendered to PDF with WeasyPrint, and a branded product factsheet template built on it.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install print-pdf@claudebrain
```

**Always-on context cost:** ~335 tokens per session (`claude plugin details print-pdf@claudebrain`). Skills and agents add more only when they fire.

**Depends on:** `brand-publishing` (installed automatically).

## Skills

- `factsheet-template` — Build a branded, standardized product factsheet as a PDF: layout, brand tokens, data contract and mandatory compliance blocks
- `weasyprint-print-html` — Author HTML and CSS that WeasyPrint renders to PDF: print-first markup, paged-media CSS, and the render → rasterize → inspect → fix loop, for factsheets, rep…

## Claim ledger

`reviews/ledger.jsonl` holds 5 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

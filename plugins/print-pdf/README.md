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

## Probes

The two stdlib gates run in CI on every pull request, each as the skill runs it (a subprocess,
read by exit code):

| Probe | Covers |
|---|---|
| `skills/weasyprint-print-html/probes/probe_lint.py` | `lint_print_html.py` against its negative control (`flawed.html` must trip exactly the recorded rules and exit 2) and positive controls (exit 0), comment blanking, `@import` following, remote `@import "https://…"`, `font-family … !important`. |
| `skills/factsheet-template/probes/probe_validate.py` | `validate_context.py` against the sample context with one defect injected per case (each must exit 2), the sample itself (exit 1, warnings only), a byte-order mark, and the factsheet template staged as `SKILL.md` step 2 stages it (lint exit 0). |

WeasyPrint and poppler are not installed in CI, so `render.py`, `snapshot.py` and
`probe_css_support.py` stay manual (`PROBES.md` in each skill holds the run logs).

## Evals

`evals/triggers.jsonl` holds 6 trigger cases: prompts that should, or should not, load this plugin's skills and agents. asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 5 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

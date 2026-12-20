# brand-publishing

Brand identity to finished communication: branding, presentation design, and deck, one-pager, brochure, pamphlet and report builders.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install brand-publishing@claudebrain
```

**Always-on context cost:** ~413 tokens per session (`claude plugin details brand-publishing@claudebrain`). Skills and agents add more only when they fire.

## Skills

- `branding` — Define and apply a brand identity: positioning, voice, palette, type, logo rules, guidelines
- `brochure-builder` — Build a print-ready folded brochure (tri-fold, bi-fold, z-fold) with correct panels and imposition
- `deck-builder` — Build a slide deck file from a design spec: .pptx via python-pptx, Google Slides, Beamer, Marp, reveal.js
- `one-pager-builder` — Build a one-page file: sell sheet, fact sheet, flyer, executive summary, resume, poster
- `pamphlet-builder` — Build a print-ready multi-page booklet or pamphlet, saddle-stitch imposition in multiples of 4
- `presentation-design` — Visual design and copy for one artifact: hierarchy, layout, type, colour, chart style, headlines
- `report-builder` — Build a long-form document file: report, whitepaper, proposal, manual, with ToC, figures, footnotes, pagination

`skills/branding/references/contrast.py` measures WCAG contrast; `skills/branding/probes/probe_contrast.py`
runs it as the skill does (boundary pairs, near-miss display, bad input, a self-test that must
fail on a broken luminance curve), and CI runs it on every pull request.

## Agents

- `brand-publishing:presentation-architect` (model: `haiku`) — Designs how a deck, brochure, one-pager or report is structured to land its message: audience and goal, narrative arc, message hierarchy, what each slide or se…

## Evals

`evals/triggers.jsonl` holds 20 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 1 planted-defect case(s): `presentation-architect-buried-ask` (presentation-architect). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 7 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

# vsto-office

VSTO Office add-ins in C#/VB.NET: development, review, maintenance and ClickOnce/MSI distribution, plus a VSTO developer agent.

```bash
claude plugin marketplace add RorySullivan1/claudeBrain
claude plugin install vsto-office@claudebrain
```

**Always-on context cost:** ~249 tokens per session (`claude plugin details vsto-office@claudebrain`). Skills and agents add more only when they fire.

`references/vsto-project-instructions.md` is the whole-stack VSTO teaching and management
brief: paste it into a VSTO project's `CLAUDE.md` or copy it to its `.claude/context/`.

## Skills

- `vsto-development` — Write and debug VSTO Office add-ins in C# or VB.NET: Ribbon, task panes, object model, COM interop, events
- `vsto-distribution` — Deploy VSTO add-ins: ClickOnce, MSI/WiX, signing, prerequisites, registry, Group Policy, 32/64-bit
- `vsto-maintenance` — Fix VSTO add-ins that broke or got disabled: LoadBehavior, Event Viewer, Office updates, migrations
- `vsto-review` — Review VSTO C# or VB.NET add-in code for COM release, event hygiene and threading first

## Agents

- `vsto-office:vsto-developer` (model: `sonnet`) — Senior C#/.NET engineer for a project's VSTO Office add-in (Excel, Word, Outlook or PowerPoint): Ribbon UI, custom task panes, Office interop, `ThisAddIn` and event handlers

## References

- `references/vsto-project-instructions.md`

## Evals

`evals/triggers.jsonl` holds 13 trigger cases: prompts that should, or should not, load this plugin's skills and agents. `evals/agents/` holds 1 planted-defect case(s): `vsto-developer-hidden-sheet-audit` (vsto-developer). asset-forge's `/test-assets` command runs them; its `guides/testing.md` describes the method.

## Claim ledger

`reviews/ledger.jsonl` holds 21 recorded judgment(s) about this plugin's factual claims (schema: claudebrain's `claim-grounding` skill).

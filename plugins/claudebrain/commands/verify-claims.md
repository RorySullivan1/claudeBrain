---
description: >-
  Check an asset's factual claims about external systems before shipping: tier, cite and
  correct each, and record the verdicts in its ledger.
argument-hint: "<path to SKILL.md, context doc or bundle>"
---

You are running the truth gate on one asset. The procedure is the `verify-claims` workflow:
`${CLAUDE_PLUGIN_ROOT}/workflows/verify-claims.md`, and its engine is the `claim-grounding`
skill. Read both now and follow the workflow's steps and stop conditions as written.

The asset: $ARGUMENTS

## 1. Settle the target

`$1` must name one file or bundle that exists. If it is missing or doesn't exist, say which
forms are accepted (a `SKILL.md`, a context doc, a skill folder) and stop. If the asset makes
no falsifiable claim about an external system, say so and stop: that is the workflow's first
stop condition, and a skill that only teaches judgment needs no grounding pass.

## 2. Run the workflow

Work through steps 1 to 8. Ground what a reader will act on first. When sources disagree or
a probe's controls fail, stop and report it rather than pick a side.

## 3. Report

Lead with the counts: verified, corrected, labeled experience-settled, and **still
unverified**. Then list each change made to the asset and each ledger row written, with the
ledger's path.

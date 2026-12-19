---
description: >-
  Test skills and agents: trigger cases (does the right asset fire?) and planted-defect agent
  cases per model tier.
argument-hint: "[triggers|agents|all] [plugin,...] [--model haiku|sonnet|opus]"
disable-model-invocation: true
---

You are running the asset tests. The method and its limits are in
`${CLAUDE_PLUGIN_ROOT}/guides/testing.md`; the runners are
`${CLAUDE_PLUGIN_ROOT}/scripts/trigger_eval.py` and `${CLAUDE_PLUGIN_ROOT}/scripts/agent_eval.py`.
Run them from the marketplace root (the directory holding `.claude-plugin/marketplace.json`).

The request: $ARGUMENTS

Defaults: `all`, every plugin, triggers on `sonnet`, and agents on each case agent's shipped
`model`.

## 1. Static checks first

Run `trigger_eval.py selfcheck` and `agent_eval.py selfcheck`. If either fails, report the
failures and stop. A model run against broken cases measures nothing.

## 2. Pick the mode

Check whether `claude -p` can run here. If it is signed in, run
`${CLAUDE_PLUGIN_ROOT}/scripts/test_local.py`, which uses the real router and agents. Run it
with `--dry-run` first, and show the user the plan and the caps before you spend anything. Not signed in, which is the case in a cloud container, use the in-session steps below
and say that the trigger results are simulated.

## 3. Triggers (in-session)

1. `trigger_eval.py prepare --out /tmp/asset-evals/triggers-<model> [--cases <plugins>]`.
2. For each `batch-NN.prompt.md` it prints, start one general-purpose subagent with
   `model: <model>` and the prompt "Read <file> and follow its instructions exactly." Start
   all the batches in one message.
3. `trigger_eval.py judge /tmp/asset-evals/triggers-<model> --model <model>`.

## 4. Agents (in-session)

For each case (`agent_eval.py coverage` lists them), and for each tier under test:

1. `agent_eval.py prepare <case> --model <tier> --n <k>`. It prints the run directory and the
   prompt.
2. Start a general-purpose subagent with `model: <tier>` and the prompt "Read
   <run dir>/prompt.md and follow its instructions exactly." To test the installed agent
   itself, use `--as native`, start that agent type, and save its reply as `report.md`.
3. `agent_eval.py judge <run dir>`.

To compare tiers, run at least two passes per tier. Then run `agent_eval.py summary`.

## 5. Report

Report the pass counts. Then list each failed case with its reason: which asset fired
instead, or which check failed. Then give the tier table. Name the asset to fix for each
failure. Do not edit descriptions or `model:` lines unless the user asks. When the user
asks for a fix, rerun only the failed cases.

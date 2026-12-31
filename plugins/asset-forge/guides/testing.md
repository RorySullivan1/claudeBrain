# Testing skills and agents

Two tests, each with its cases kept in the plugin that owns the asset and its runner in
asset-forge's `scripts/`:

| Test | Question | Cases | Runner |
|---|---|---|---|
| Trigger | Does the right skill or agent fire for a prompt, and stay quiet on its neighbours' prompts? | `plugins/<p>/evals/triggers.jsonl` | `scripts/trigger_eval.py` |
| Agent quality | Given a fixture with planted defects, does the agent find them (or build the thing) on a given model tier? | `plugins/<p>/evals/agents/<case>/` | `scripts/agent_eval.py` |

Each script's docstring is the full format reference. This guide covers when to use each,
how to run them, and what the results do and do not prove.

## Trigger cases

One JSON object per line:

```json
{"id": "github-issues-1", "prompt": "File a bug for the login crash on Safari.", "expect": ["skill:github-issues"]}
{"id": "github-issues-neg", "prompt": "Open a PR for this branch.", "expect": ["skill:github-pull-requests"], "reject": ["skill:github-issues"]}
```

- `expect` must all fire and `reject` must all stay quiet. Anything else that fires is reported
  as "fired unasked", not failed.
- `accept` (optional) lists assets that may stand in for `expect`: the case also passes when one
  of them fires instead. Use it where the plugin offers two right answers, such as its /issue
  command for a bug the `github-issues` skill was asked to file. It is not for a wrong asset
  that happens to fire.
- An asset is `skill:<name>`, `agent:<name>` or `command:<name>` in the file's own plugin, or
  `skill:<plugin>:<name>` for another plugin's.
- For each skill and agent, write two should-fire prompts: one in the words of its description,
  and one paraphrase that avoids them. The paraphrase is the real test. Add one near miss: a
  neighbour's prompt that `reject`s it.
- Write prompts the way a user opens a session. Don't write prompts that quote the description.

## Agent cases

```
evals/agents/<case>/
  case.json        agent, task (the caller's words), readonly, setup, note, checks
  project/         the fixture, copied fresh for every run
  setup.py         optional: builds what can't be committed (a git history, a 1.4 MB log)
  hidden/          optional: tests a `cmd` check injects; the agent never sees them
  (node_modules/ is left out of the changed-file snapshot, so a JS fixture can install packages in setup.py)
  samples/pass/    report.md (+ project/ overlay) that every check passes
  samples/fail/    a plausible weak answer, and fails.json naming the checks it must fail
```

Plant defects that a careless pass misses, and give the agent one trap that a careless pass
falls for. Examples are a docstring that must be kept, or a delegable query that must not be
flagged. Write one check per defect. Checks are declarative: report regexes, line citations,
file contents, changed-path scope, a command's exit code, or a small `script` for anything
else. The two samples test the checks themselves. A check that the fail sample passes has
nothing to catch, and `selfcheck` reports it.

## Running

| Mode | What it is | Where it runs | Cost |
|---|---|---|---|
| `lint`, `selfcheck` | Case files are well formed. The checks pass their pass sample and fail their fail sample. The stream parser is tested on canned input. | Anywhere, CI included | none |
| simulated triggers | `prepare` writes the listing Claude Code would show and batches of prompts. One subagent per batch, on the model under test, answers what it would invoke. `judge` scores the answers. | Any session that can start subagents, a cloud container included | one subagent per 25 cases |
| in-session agent run | `prepare CASE --model M` copies the fixture and prints a prompt. A subagent on model M plays the agent from its file (`--as native` gives the prompt for the real agent type). Then `judge RUN_DIR`. | Same | one subagent per run |
| headless | `run` drives `claude -p`. For triggers, it uses the real listing (`--plugin-dir`) and reads the first Skill or Agent call. For agents, it uses the agent's body as the system prompt and its `tools:` as the allowed tools. | A machine with a signed-in `claude` | `--cap-usd`, default $2 |

`/test-assets` runs the in-session modes and summarises.

## On your own machine

`scripts/test_local.py` is the headless mode as one command. Run it from the repo root on a
machine where `claude` is installed and signed in:

```bash
python3 plugins/asset-forge/scripts/test_local.py --dry-run     # preflight and plan
python3 plugins/asset-forge/scripts/test_local.py               # triggers on sonnet, agents on their shipped model
python3 plugins/asset-forge/scripts/test_local.py --skip-triggers --tiers haiku,sonnet --repeat 2
python3 plugins/asset-forge/scripts/test_local.py --cases github-ops --agents prose-auditor-planted-prose
python3 plugins/asset-forge/scripts/test_local.py --skip-agents --match 'session-memory|-para'   # rerun some cases
```

The script runs four steps:

1. **Preflight.** It finds the CLI and makes one tiny sign-in probe. It also lists any missing
   tools that checks use: pytest, numpy, pandas, ruff, pyyaml. To install them, run
   `python3 -m pip install pytest numpy pandas ruff pyyaml`.
2. **Self-checks.** It stops if any check fails.
3. **Triggers and agents.** Each phase has its own cap: `--trigger-cap-usd` (default $2) and
   `--agent-cap-usd` (default $6).
4. **Report.** It writes `local-report.md` in the run directory and prints the path.

The exit code is non-zero when any case failed.

- A routing run stops as soon as the first Skill or Agent call shows what was picked, before
  that skill or subagent runs. So the CLI never reports that run's cost. The runner estimates
  it from the message's token usage at the highest list price in the model's family, so the
  cap triggers early rather than late. Each run also passes `--max-budget-usd` to the CLI.
- Runs use `--setting-sources project --strict-mcp-config --no-session-persistence` in a
  scratch directory. Your user-level skills, plugins and MCP servers stay out, so results
  are reproducible across machines, and no run is saved where the spend audit would count it.
  The CLI's own built-in skills, agents and auto memory stay in: they are part of the real router.
- Every run gets a dummy `GH_TOKEN` and `GIT_TERMINAL_PROMPT=0`, so no agent can act on GitHub
  as you, and the calling session's id and effort are scrubbed from its environment.
- `pip`, `uv` and `npm` are set offline in every run, so an agent can't install software. A case
  whose checks need a missing package is reported as not run.
- Each trigger run's raw events are kept in `OUT/triggers/streams/`. Read one to see what a
  misrouted case did instead (often a Glob or Read before any Skill call).
- A case the cap kept from running is reported as "no answer", not as a misroute.
- An agent run gets its `tools:` allowlist, Bash included, inside a scratch copy of the
  fixture. Only run it on a machine where that is acceptable.
- On Windows, use `python` or `py` for `python3`, and the native `claude.exe` install. An npm
  `claude.cmd` shim can mangle multi-line prompts. `--claude` (or `$CLAUDE_BIN`) points at
  another CLI, as a path or a command line.

`scripts/probes/probe_local.py` tests all of this in CI against `fake_claude.py`, a stand-in
CLI. It checks the argv each runner builds, the stop on a signed-out CLI, the early stop and
cost estimate, the judging of returned reports and of a writer's edits, and the report and
exit code of `test_local.py`. It cannot test a real model's behaviour. `agent_eval.py summary` lists the
pass rate for each tier beside the shipped `model`. It says "could move down" only when a
cheaper tier passed at least two runs with no failures.

## What a result proves, and what it doesn't

- **Simulated routing is a proxy.** It tests the descriptions against each other. It doesn't
  test built-in skills, other installed plugins, the real system prompt, or the session's
  model. Use headless runs for the real router.
- **Names carry signal.** In a mutation test, the eval caught a vague `github-issues`
  description: 0/2 cases fired, and `/issue` and `/epic` took them. A vague `session-memory`
  description still passed, because its name matched "what did we decide last time". A pass
  shows that the name and the description work together. It does not show that the
  description works alone.
- **Seed cases are a regression baseline, not a stress test.** Most are phrased close to the
  description. Add paraphrases and near misses when a description changes or a misroute is
  reported.
- **Agent runs vary.** One pass is one sample. Before moving an agent's `model`, get two passes
  on the new tier.
- **CI cannot run a model.** CI has no signed-in CLI and no API key. It runs the self-checks
  and `probe_local.py` against a stand-in CLI. Model runs happen in a session, or with
  `test_local.py` on a machine where `claude` is signed in.
- **The stream-json shape was observed on CLI 2.1.292 (2026-12-20).** The CLI streams one
  content block per `assistant` event, blocks of one reply share `message.id`, and a reply opens
  with a `thinking` block. The first live run read that block as a text answer, so every case
  showed "nothing fired". `routed()` now groups blocks by message and skips thinking, and
  `selfcheck` pins that shape. If every case shows "nothing fired" again, open a file in
  `streams/` before trusting the result.
- **Trigger runs start in a stub project.** `scripts/trigger_project/` holds the files the prompts
  name. The model may look around (Glob, Grep, Read) for up to four turns before it picks; any
  other tool first is a miss. When a new prompt names a file, add a stub for it: in an empty
  directory the model stops to say the file is missing, which looks like a skill that didn't fire.
  Each run also gets a git history built on the spot (`_git_history` in `trigger_eval.py`): tag
  v1.9 on `main`, two merged changes, and the branch `feature/retry-worker` checked out with one
  commit and a GitHub `origin` it can't reach. Without it, PR, review and release prompts stopped
  to say there was no repository (4 of 20 github-ops cases, 2026-12-21).
- **Live routing is far below simulated routing.** On 2026-12-20, sonnet passed 19 of 32 cases live
  (one run each): 13 of 19 direct prompts, 4 of 10 paraphrases, 2 of 3 near misses. In every miss
  the model did the work itself; no wrong asset fired. For "remember this" paraphrases it used the
  CLI's built-in memory. Simulated runs ask "which asset would you use?", and that question
  prompts a pick.
- **Compare two descriptions with repeats, on both versions.** Nine agent cases scored 4, then 2,
  on near-identical text. To compare, copy the old version out with `git archive`, then run the
  same `--match` with `--repeat 2` or more against each `--root`. Run the neighbouring cases too,
  to see whether the new text fires where it shouldn't. Seven agents rewritten this way went from
  8 to 28 of 40 runs, with no unasked firing in 70 neighbouring cases.
  Twenty-two skills rewritten the same way went from 23 to 39 of 53 cases, one run each, with no
  case lost.
- **If "Load before" isn't enough, name the excuse.** `python-review` and `vba-development` still
  missed, because the model read a short file or knew the macro and answered by itself. Adding "even
  one narrow check on a short file you just read" and "answer you know by heart" took them from 7
  of 18 runs to 33 of 33 on the same prompts (sonnet, 2026-12-20), with no unasked firing in 36
  neighbouring runs. Reruns of the same text later that day got 1 of 8 on `python-review-1`, so
  treat even a clean score as a sample.
- **If it reads the file first, put the load before the read.** Once the model has read the file it
  answers or edits and never goes back for a skill. `python-maintenance` still scored 0 of 6 on two crash
  prompts with "even a one-line fix you can already see", then 6 of 6 with "Load before opening the
  file when Python crashes". `python-development` needed "before checking the project layout or
  writing the file": 0 of 6 runs became 9 of 9. `python-review` went from 7 of 14 runs on its two
  weakest cases to 6 of 6 (sonnet, 2026-12-20). "Review the Flask view for SQL injection" still
  missed in 0 of 4 runs until the description said "review" and "security holes such as
  injection": then 3 of 3. Use the user's verb, and name the risk a narrow request asks about.
- **Give every prompt what it refers to.** Half the skill misses in one run were prompts like "the
  spec below" with nothing below. Name a file that is in the stub project.
- **Read a failed agent run before blaming the agent.** Two of the first four live failures were
  checks that rejected a correct answer (the VBA and deck cases). Judge the saved run again after
  fixing a check: `agent_eval.py judge RUN_DIR`.

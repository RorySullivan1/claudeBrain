#!/usr/bin/env python3
"""Run the skill and agent tests on your own machine against the real CLI, and write one report.

Needs Claude Code installed and signed in (`claude` on PATH, or --claude / $CLAUDE_BIN), Python
3.10+, and git. pytest, numpy, pandas, ruff and pyyaml are needed only by the cases whose checks
use them; preflight names any that are missing and those checks are marked skipped.

  python3 plugins/asset-forge/scripts/test_local.py --dry-run         # preflight + plan (a one-line sign-in probe)
  python3 plugins/asset-forge/scripts/test_local.py                   # triggers on sonnet, agents on their shipped model
  python3 plugins/asset-forge/scripts/test_local.py --tiers haiku,sonnet --repeat 2 --skip-triggers
  python3 plugins/asset-forge/scripts/test_local.py --cases github-ops --agents prose-auditor-planted-prose

Steps: preflight (CLI found and signed in, tools present), the offline self-checks (stop on any
failure), trigger cases through `claude -p` with every plugin loaded, agent cases through
`claude -p` with each agent's body as the system prompt, once per tier and repeat. Spend is
capped separately for triggers and agents. The CLI enforces each run's budget, and the runner
starts no run once a cap is spent. The report goes to OUT/local-report.md; run directories
stay under OUT for inspection.

Headless agent runs allow each agent its `tools:`, Bash included, inside a scratch copy of the
fixture. Run this on a machine where that is acceptable.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evalkit as ek  # noqa: E402

CHECK_DEPS = ("pytest", "numpy", "pandas", "ruff", "yaml")
TRIGGER_RUN_USD = 0.05          # rough cost of one routing decision, for the dry-run estimate
AGENT_RUN_USD = {"haiku": 0.10, "sonnet": 0.40, "opus": 1.50}


def preflight(exe: list[str] | None) -> tuple[list[str], bool]:
    lines, ok = [f"- Python {platform.python_version()} on {platform.system()} {platform.machine()}"], True
    if sys.version_info < (3, 10):
        lines.append("- **Python 3.10 or newer is required.**")
        ok = False
    lines.append(f"- git: {shutil.which('git') or '**missing** (the goal-auditor case builds a git history)'}")
    missing = [d for d in CHECK_DEPS if shutil.which(d) is None and importlib.util.find_spec(d) is None]
    lines.append("- check tools: " + ("all present" if not missing else
                                      f"missing {', '.join(missing)}; their checks are skipped "
                                      f"(`python3 -m pip install {' '.join('pyyaml' if m == 'yaml' else m for m in missing)}`)"))
    if exe is None:
        lines.append("- claude: **not found** (install Claude Code, or pass --claude)")
        return lines, False
    try:
        ver = subprocess.run([*exe, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
                             stdin=subprocess.DEVNULL).stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        ver = f"did not start ({e})"
    lines.append(f"- claude: `{' '.join(exe)}` ({ver or 'no version'})")
    signed, why = ek.signed_in(exe)
    lines.append(f"- signed in: {'yes, ' + why if signed else '**no**: ' + why}")
    return lines, ok and signed


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path)
    ap.add_argument("--out", type=Path, help="results directory (default: <tmp>/asset-evals/local-<time>)")
    ap.add_argument("--claude", help="the CLI to run: a path or a command line (default: claude on PATH)")
    ap.add_argument("--triggers-model", default="sonnet", help="model that makes the routing decision")
    ap.add_argument("--trigger-repeat", type=int, default=1)
    ap.add_argument("--cases", help="plugins whose trigger cases run (default: all)")
    ap.add_argument("--match", help="regex over trigger case ids (`plugin/id`), to rerun only some")
    ap.add_argument("--tiers", default="shipped",
                    help="agent tiers: 'shipped' (each agent's own model) or a list such as haiku,sonnet")
    ap.add_argument("--repeat", type=int, default=1, help="runs per agent case per tier (2 to compare tiers)")
    ap.add_argument("--agents", help="agent cases to run (default: all)")
    ap.add_argument("--trigger-cap-usd", type=float, default=2.0)
    ap.add_argument("--agent-cap-usd", type=float, default=6.0)
    ap.add_argument("--skip-triggers", action="store_true")
    ap.add_argument("--skip-agents", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="preflight, self-checks and the plan; only the sign-in probe calls a model")
    a = ap.parse_args()

    out = (a.out or ek.SCRATCH / f"local-{time.strftime('%Y%m%d-%H%M%S')}").resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.environ["ASSET_EVAL_DIR"] = str(out)
    ek.SCRATCH = out
    import agent_eval as ae     # after ASSET_EVAL_DIR is set, so its run directories land in OUT
    import trigger_eval as te
    ae.RUNS = out / "agents"

    root = a.root.resolve() if a.root else ek.repo_root()
    try:
        exe = ek.find_claude(a.claude)
    except SystemExit:
        exe = None
    split = lambda s: [x.strip() for x in s.split(",") if x.strip()] if s else None  # noqa: E731
    report = [f"# Local asset tests: {time.strftime('%Y-%m-%d %H:%M')}", "", f"Repo: `{root}`", "",
              "## Preflight", ""]
    pre, ready = preflight(exe)
    report += pre + [""]
    print("\n".join(pre))

    # Offline self-checks: a model run against broken cases measures nothing.
    t_fail = te.selfcheck(root)
    a_fail, a_skip = ae.selfcheck(root)
    report += ["## Self-checks", "", f"- triggers: {len(t_fail)} problem(s)",
               f"- agent cases: {len(a_fail)} failure(s), {len(a_skip)} skipped check(s)", ""]
    report += [f"  - {f}" for f in t_fail + a_fail]
    if t_fail or a_fail:
        print("\n".join(t_fail + a_fail))
        return finish(out, report, "Self-checks failed; fix the cases before a model run.", 1)

    cases, _ = ae.load_cases(root)
    chosen = [ae.find_case(cases, c) for c in split(a.agents)] if a.agents else list(cases.values())
    plan = []
    for case in chosen:
        shipped = (case["asset"] or {}).get("model") or "sonnet"
        tiers = [shipped if shipped in ae.TIERS else "sonnet"] if a.tiers == "shipped" else split(a.tiers)
        plan += [(case, t) for t in tiers]
    n_trig = sum(not a.match or bool(re.search(a.match, c["id"])) for c in te.load_cases(root, split(a.cases))[0])
    est_t = 0 if a.skip_triggers else n_trig * a.trigger_repeat * TRIGGER_RUN_USD
    est_a = 0 if a.skip_agents else sum(AGENT_RUN_USD.get(t, 1.0) * a.repeat for _, t in plan)
    report += ["## Plan", "",
               f"- triggers: {'skipped' if a.skip_triggers else f'{n_trig} cases x{a.trigger_repeat} on {a.triggers_model}, cap ${a.trigger_cap_usd:.2f} (rough estimate ${min(est_t, a.trigger_cap_usd):.2f})'}",
               f"- agents: {'skipped' if a.skip_agents else f'{len(plan)} case-tier pairs x{a.repeat}, cap ${a.agent_cap_usd:.2f} (rough estimate ${min(est_a, a.agent_cap_usd):.2f})'}",
               ""]
    if not a.skip_agents:
        report += [f"  - `{c['key']}` on {t}" for c, t in plan] + [""]
    print("\n".join(report[-(len(plan) + 4):]))
    if a.dry_run:
        return finish(out, report, "Dry run: nothing ran beyond the one-line sign-in probe.", 0)
    if not ready:
        return finish(out, report, "Preflight failed: the CLI is missing or not signed in (`claude` then /login).", 1)

    failed, spent = False, 0.0
    if not a.skip_triggers:
        text, ok, cost = te.run(root, out / "triggers", None, split(a.cases), a.triggers_model,
                                a.trigger_repeat, a.trigger_cap_usd, exe, a.match)
        spent += cost
        failed |= not ok
        report += ["## Triggers", ""] + text.split("\n", 2)[2:] + [""]
        print(text)
    if not a.skip_agents:
        results = out / "agents-results.jsonl"
        left = a.agent_cap_usd
        for case, tier in plan:
            if left < 0.05:
                report.append(f"- cap reached; `{case['key']}` on {tier} not run")
                continue
            rows, cost = ae.run_case(case, tier, a.repeat, left, exe, root, results)
            left -= cost
            spent += cost
            if not rows:
                report.append(f"- `{case['key']}` on {tier} not run: a package its checks need is missing")
            for r in rows:
                bad = [k for k, v in r["checks"].items() if v is False and not k.startswith("_")]
                print(f"{r['case']} {tier} #{r['n']}: {'pass' if r['passed'] else 'FAIL ' + ', '.join(bad)} (${r['cost_usd']:.2f})")
                failed |= not r["passed"]
        report += ["## Agents", "", ae.summary(results, cases), ""]
        fails = [r for r in ek.read_jsonl(results)] if results.is_file() else []
        for r in fails:
            if not r["passed"]:
                bad = [k for k, v in r["checks"].items() if v is False and not k.startswith("_")]
                report.append(f"- `{r['case']}` {r['model']} #{r['n']} failed {', '.join(bad) or 'with an empty report'}")
        report.append("")
    verdict = f"Spent about ${spent:.2f}. " + ("Some cases failed; see above." if failed else "Every case passed.")
    return finish(out, report, verdict, 1 if failed else 0)


def finish(out: Path, report: list[str], verdict: str, code: int) -> int:
    report += ["## Result", "", verdict, "", f"Run directories: `{out}`"]
    path = out / "local-report.md"
    path.write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"\n{verdict}\nReport: {path}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())

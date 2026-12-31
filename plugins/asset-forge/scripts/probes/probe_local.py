#!/usr/bin/env python3
"""Probe the headless (local-machine) path end to end against fake_claude.py: no model, no login.

Covers what a live run depends on and CI can still check: the argv each runner builds, stopping
when the CLI is signed out, parsing stream-json into routing decisions, judging an agent's
returned report, applying a writer's edits, and test_local.py's report and exit code.
Run: python3 plugins/asset-forge/scripts/probes/probe_local.py
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
FAKE = [sys.executable, str(HERE / "fake_claude.py")]
TMP = Path(tempfile.mkdtemp(prefix="probe-local-"))
os.environ["ASSET_EVAL_DIR"] = str(TMP / "evals")
LOG = TMP / "argv.jsonl"
os.environ["FAKE_CLAUDE_LOG"] = str(LOG)
sys.path.insert(0, str(SCRIPTS))
import agent_eval as ae  # noqa: E402
import evalkit as ek  # noqa: E402
import trigger_eval as te  # noqa: E402

ROOT = ek.repo_root(SCRIPTS)
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, bool(ok), detail))


def calls() -> list[dict]:
    rows = ek.read_jsonl(LOG) if LOG.is_file() else []
    LOG.unlink(missing_ok=True)
    return rows


def flag(argv: list[str], name: str) -> list[str]:
    return [argv[i + 1] for i, a in enumerate(argv) if a == name and i + 1 < len(argv)]


def env(**kw: str) -> None:
    for k in ("FAKE_CLAUDE_SIGNED_OUT", "FAKE_CLAUDE_ROUTES", "FAKE_CLAUDE_REPORT", "FAKE_CLAUDE_OVERLAY"):
        os.environ.pop(k, None)
    os.environ.update(kw)


# --------------------------------------------------------------------------- stub project
if __import__("shutil").which("git"):
    for attempt in (1, 2):   # the second copy replaces the first, read-only git objects included
        stub = te.stub_project()
        git = lambda *a: subprocess.run(["git", *a], cwd=stub, capture_output=True, text=True).stdout.strip()  # noqa: E731
        head, tags, log = git("branch", "--show-current"), git("tag"), git("log", "--format=%s", "main")
        check(f"stub project is a git repository on a branch ahead of main (copy {attempt})",
              head == te.STUB_BRANCH[0] and tags == "v1.9" and len(log.splitlines()) == 1 + len(te.STUB_MERGED)
              and not git("status", "--porcelain") and (stub / ".github" / "pull_request_template.md").is_file(),
              f"branch {head!r}, tags {tags!r}, main log {log.splitlines()}")

# --------------------------------------------------------------------------- sign-in
env(FAKE_CLAUDE_SIGNED_OUT="1")
ok, why = ek.signed_in(FAKE)
check("signed-out CLI is detected", not ok, why)
try:
    te.run(ROOT, TMP / "t0", None, ["github-ops"], "sonnet", 1, 1.0, FAKE)
    check("trigger run refuses a signed-out CLI", False)
except SystemExit:
    check("trigger run refuses a signed-out CLI", True)
env()
check("signed-in CLI is detected", ek.signed_in(FAKE)[0])
calls()

# --------------------------------------------------------------------------- triggers
cases, _ = te.load_cases(ROOT, ["github-ops"])
_, names = te.listing(ROOT)
by_id = {v: k for k, v in names.items()}
routes = {c["prompt"]: [by_id[a] for a in c["expect"]] for c in cases}
(TMP / "routes.json").write_text(json.dumps(routes))
env(FAKE_CLAUDE_ROUTES=str(TMP / "routes.json"))
text, ok, spent = te.run(ROOT, TMP / "t1", None, ["github-ops"], "sonnet", 1, 1.0, FAKE)
check("oracle routing passes every github-ops case", ok, text.splitlines()[2] if ok else text)
runs = [c for c in calls() if "stream-json" in c["argv"]]
argv = runs[0]["argv"] if runs else []
check("one routing run per case", len(runs) == len(cases), f"{len(runs)} runs for {len(cases)} cases")
check("every plugin is loaded with --plugin-dir", len(flag(argv, "--plugin-dir")) == len(ek.plugins(ROOT)))
check("routing runs pass --model, a budget and deny writes",
      flag(argv, "--model") == ["sonnet"] and flag(argv, "--max-budget-usd")
      and "Edit" in "".join(flag(argv, "--disallowedTools")))
check("routing runs keep the user's MCP servers and saved sessions out",
      {"--strict-mcp-config", "--no-session-persistence"} <= set(argv))
one = (100 * 3.0 + 30000 * 0.3 + 50 * 15.0) / 1e6   # fake usage at sonnet ceiling rates
want = sum(one if routes[c["prompt"]] else 0.001 for c in cases)   # a text answer runs to its result
check("a decided run is stopped and its spend estimated from token usage",
      abs(spent - want) < 1e-9, f"${spent:.4f} for {len(cases)} runs, want ${want:.4f}")

text, ok, _ = te.run(ROOT, TMP / "t3", None, ["github-ops"], "sonnet", 1, 1.0, FAKE, "github-releases")
n = sum("github-releases" in c["id"] for c in cases)
check("--match runs only the matching cases", ok and f"{n}/{n} cases passed" in text, text.splitlines()[2])
text, ok, _ = te.run(ROOT, TMP / "t4", None, ["github-ops"], "sonnet", 1, 0.012, FAKE)
# How many cases fit under the cap depends on the shuffled order, so check only that every run case
# passed and the rest are "no answer", not misroutes.
check("a case the cap kept from running is not counted as a misroute",
      not ok and re.search(r"\b(\d+)/\1 cases passed", text) and "no answer" in text
      and "Failed cases" not in text, text.splitlines()[2])

neg = next(c for c in cases if not c["expect"])
(TMP / "routes-builtin.json").write_text(json.dumps({**routes, neg["prompt"]: ["agent general-purpose"]}))
env(FAKE_CLAUDE_ROUTES=str(TMP / "routes-builtin.json"))
try:
    text, ok, _ = te.run(ROOT, TMP / "t5", None, ["github-ops"], "sonnet", 1, 1.0, FAKE)
    check("a built-in agent outside the listing is reported, not a crash",
          ok and "general-purpose" in text, text.splitlines()[2])
except Exception as e:  # noqa: BLE001
    check("a built-in agent outside the listing is reported, not a crash", False, repr(e))
calls()

env()
text, ok, _ = te.run(ROOT, TMP / "t2", None, ["github-ops"], "sonnet", 1, 1.0, FAKE)
want = sum(bool(c["expect"]) for c in cases)
got = text.count("did not fire")
check("a router that fires nothing fails every should-fire case", not ok and got == want, f"{got}/{want}")
calls()

# --------------------------------------------------------------------------- agents
acases, _ = ae.load_cases(ROOT)
ae.RUNS = TMP / "agents"
res_file = TMP / "agent-results.jsonl"
prose = acases["code-quality/prose-auditor-planted-prose"]
env(FAKE_CLAUDE_REPORT=str(prose["dir"] / "samples/pass/report.md"))
rows, _ = ae.run_case(prose, "haiku", 1, 1.0, FAKE, ROOT, res_file)
check("agent pass sample, returned by the CLI, passes", rows and rows[0]["passed"],
      json.dumps(rows[0]["checks"]) if rows else "")
c = calls()[0]
argv = c["argv"]
body = ek.agent_body(prose["asset"]["path"])
check("agent body is the system prompt", flag(argv, "--system-prompt") == [body.replace(
    "${CLAUDE_PLUGIN_ROOT}", str(ek.plugins(ROOT)["code-quality"]))])
check("agent's tools: line is the allowlist", flag(argv, "--allowedTools") == ["Read,Grep,Glob,Bash"])
check("read-only agent is denied writes", "Write" in "".join(flag(argv, "--disallowedTools")))
os.environ["GH_TOKEN"] = "the-users-own-token"
ae.run_case(prose, "haiku", 1, 1.0, FAKE, ROOT, res_file)
del os.environ["GH_TOKEN"]
call = calls()[0]
check("an agent run can't reach GitHub as the user", call["gh_token"] == ek.NO_GITHUB["GH_TOKEN"])
check("an agent run can't install packages", call["pip_offline"] == "1")
check("agent runs inside its fixture copy", Path(c["cwd"]).name == "project" and (Path(c["cwd"]) / "ledger.py").is_file())

env(FAKE_CLAUDE_REPORT=str(prose["dir"] / "samples/fail/report.md"))
rows, _ = ae.run_case(prose, "haiku", 1, 1.0, FAKE, ROOT, res_file)
check("agent fail sample fails", rows and not rows[0]["passed"])
calls()

quant = acases["quant-finance/quant-developer-risk-metrics"]
token = acases["claudebrain/token-manager-bulk-triage"]
ae.run_case(token, "haiku", 1, 1.0, FAKE, ROOT, res_file)
check("the agent's maxTurns is enforced", flag(calls()[0]["argv"], "--max-turns") == [token["asset"]["fm"]["maxTurns"]])
env(FAKE_CLAUDE_REPORT=str(quant["dir"] / "samples/pass/report.md"),
    FAKE_CLAUDE_OVERLAY=str(quant["dir"] / "samples/pass/project"))
available = ae._available
ae._available = lambda r: r != "numpy" and available(r)
rows, spent = ae.run_case(quant, "sonnet", 1, 1.0, FAKE, ROOT, res_file)
check("a case whose packages are missing is not run or scored", not rows and not spent and not calls())
ae._available = lambda r: True     # plan the run even here; the hidden tests then need the real packages
rows, _ = ae.run_case(quant, "sonnet", 1, 1.0, FAKE, ROOT, res_file)
ae._available = available
argv = calls()[0]["argv"]
failed = {k for k, v in rows[0]["checks"].items() if v is False}
lacking = {"hidden-and-own-tests-pass"} if not all(map(available, ("pytest", "numpy", "pandas"))) else set()
lacking |= {"ruff-clean"} if not available("ruff") else set()
check("writer's edits are judged (hidden tests, scope)", failed <= lacking, json.dumps(rows[0]["checks"]))
check("a dependency plugin is loaded too (quant-finance -> python-dev)",
      any(p.endswith("python-dev") for p in flag(argv, "--plugin-dir")))
check("summary shows the tier pass rates", "2/3" in ae.summary(res_file, acases))

# --------------------------------------------------------------------------- test_local.py
fake_cmd = f'"{sys.executable}" "{HERE / "fake_claude.py"}"'
env(FAKE_CLAUDE_ROUTES=str(TMP / "routes.json"), FAKE_CLAUDE_REPORT=str(prose["dir"] / "samples/pass/report.md"))
r = subprocess.run([sys.executable, str(SCRIPTS / "test_local.py"), "--claude", fake_cmd, "--cases", "github-ops",
                    "--agents", "prose-auditor-planted-prose", "--out", str(TMP / "local")],
                   capture_output=True, text=True, cwd=ROOT)
rep = (TMP / "local" / "local-report.md").read_text() if (TMP / "local" / "local-report.md").is_file() else ""
check("test_local.py passes end to end", r.returncode == 0 and "Every case passed" in rep, r.stdout[-400:] + r.stderr[-400:])
env(FAKE_CLAUDE_SIGNED_OUT="1")
r = subprocess.run([sys.executable, str(SCRIPTS / "test_local.py"), "--claude", fake_cmd, "--out", str(TMP / "local2")],
                   capture_output=True, text=True, cwd=ROOT)
check("test_local.py stops on a signed-out CLI", r.returncode == 1 and "Preflight failed" in r.stdout, r.stdout[-300:])
env()
calls()
r = subprocess.run([sys.executable, str(SCRIPTS / "test_local.py"), "--claude", fake_cmd, "--dry-run",
                    "--tiers", "haiku,sonnet", "--out", str(TMP / "local3")], capture_output=True, text=True, cwd=ROOT)
check("test_local.py --dry-run plans without calling a model", r.returncode == 0 and "Dry run" in r.stdout
      and not any("stream-json" in c["argv"] or "--system-prompt" in c["argv"] for c in calls()))

for name, ok, detail in results:
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  [{detail}]" if detail and not ok else ""))
bad = sum(not ok for _, ok, _ in results)
print(f"{len(results) - bad}/{len(results)} passed")
sys.exit(1 if bad else 0)

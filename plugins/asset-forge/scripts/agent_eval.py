#!/usr/bin/env python3
"""Agent quality tests: give an agent a fixture project with planted defects, judge what it returns.

A case is a directory, `plugins/<p>/evals/agents/<case>/`:

  case.json          {"agent": "<name in this plugin>", "task": "<what the caller asks>",
                      "readonly": true, "setup": "setup.py", "note": "<the planted defects>",
                      "checks": [{"id": "...", <one check>}, ...]}
  project/           the fixture the agent works in (copied fresh for every run)
  setup.py           optional: `python3 -I setup.py PROJECT` builds what can't be committed
                     (a git history, a large generated log) after the copy
  samples/pass/      report.md (+ project/ overlay for a writer) that every check must pass
  samples/fail/      a plausible weak answer; `fails.json` lists the checks it must fail
  hidden/            optional: files a `cmd` check injects (hidden tests the agent never sees)

Checks, each with an `id` (regexes are case-insensitive unless the check sets "case": true):

  "report": RE | [RE, ...]       the report matches every pattern
  "report_not": RE               the report does not match
  "line": [RE, ...]              some single line of the report matches every pattern
  "line_not": [RE, ...]          no single line matches every pattern
  "cites": N, "near": RE         a line cites line N (`L14`, `line 14`, `lines 12-16`, `file.py:14`,
                                 or a bare `14` alone in a table cell)
                                 and matches RE
  "count": RE, "max": N          RE matches at most N times in the report (multi-line mode)
  "max_lines": N / "max_words": N   the report is no longer (non-blank lines / words)
  "file": PATH, "matches": RE / "not_matches": RE   a project file after the run
  "cmd": [ARGV], "cwd": DIR, "inject": {DEST: SRC}, "requires": [MODULE|EXE]
                                 exit 0 in the project; SRC files from the case dir are copied to
                                 DEST for the command and removed after it
  "changed_only": [RE, ...]      every changed project path matches one pattern
  "changed_any": RE              some changed project path matches
  "script": FILE                 `python3 -I FILE RUN_DIR` prints {"check id": bool, ...}
A `readonly` case adds a "read-only" check: no project file changed.

Model tiers: a run is one (case, model, n). `summary` lists the pass rate per tier beside the
model the agent ships with, and says whether a cheaper tier held (every run passed, n >= 2) or the
shipped tier failed.

Two ways to run, judged the same way:

  in-session `prepare` copies the fixture to a run directory and prints a prompt. Start a
             subagent on the model under test with it (a general-purpose subagent role-plays the
             agent from its file; `--as native` prints the prompt for the real agent type, whose
             reply the caller saves as report.md). Then `judge` the run directory.
  headless   `run` drives `claude -p` with the agent's body as the system prompt, its `tools:` as
             the allowed tools and its plugin loaded. Needs a signed-in CLI; `--cap-usd` bounds it.

Usage:
  agent_eval.py lint | coverage | selfcheck [--strict] [--root DIR]
  agent_eval.py prepare CASE --model haiku [--n 1] [--as roleplay|native]
  agent_eval.py judge RUN_DIR
  agent_eval.py run CASE --model haiku [--repeat 2] [--cap-usd 2]
  agent_eval.py summary [--results FILE]
CASE is `<plugin>/<case>` or a bare case name.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as ek  # noqa: E402

RUNS = ek.SCRATCH / "agents"
RESULTS = RUNS / "results.jsonl"
TIERS = ["haiku", "sonnet", "opus"]           # cheapest first
IGNORE = {"__pycache__", ".pytest_cache", ".ruff_cache", ".git", ".mypy_cache"}
CHECK_KEYS = {"report", "report_not", "line", "line_not", "cites", "count", "max_lines", "max_words",
              "file", "cmd", "changed_only", "changed_any", "script"}
CMD_TIMEOUT_S = 300
RUN_TIMEOUT_S = 1200


# --------------------------------------------------------------------------- cases
def load_cases(root: Path) -> tuple[dict[str, dict], list[str]]:
    """{`plugin/case`: case} and the problems found."""
    every = ek.plugins(root)
    cases, problems = {}, []
    for plugin, pdir in every.items():
        known = ek.assets(plugin, pdir)
        for cj in sorted((pdir / ek.EVAL_DIR / ek.AGENT_CASES).glob("*/case.json")):
            cdir = cj.parent
            rel = cj.relative_to(root)
            try:
                case = json.loads(cj.read_text(encoding="utf-8"))
            except ValueError as e:
                problems.append(f"{rel}: not JSON ({e})")
                continue
            key = f"{plugin}/{cdir.name}"
            aid = f"agent:{plugin}:{case.get('agent', '')}"
            if aid not in known:
                problems.append(f"{rel}: agent {case.get('agent')!r} is not an agent of {plugin}")
            if not str(case.get("task", "")).strip():
                problems.append(f"{rel}: `task` is empty")
            if not (cdir / "project").is_dir():
                problems.append(f"{rel}: no project/ fixture")
            if case.get("setup") and not (cdir / case["setup"]).is_file():
                problems.append(f"{rel}: setup {case['setup']} is missing")
            ids = set()
            for i, chk in enumerate(case.get("checks") or []):
                kinds = {"max_lines" if k == "max_words" else k for k in CHECK_KEYS & set(chk)}
                cid = chk.get("id")
                if not cid or cid in ids:
                    problems.append(f"{rel}: check {i} needs a unique `id`")
                ids.add(cid)
                if len(kinds) != 1:
                    problems.append(f"{rel}: check {cid!r} must have exactly one of {sorted(CHECK_KEYS)}")
                    continue
                for pat in _patterns(chk):
                    try:
                        re.compile(pat)
                    except re.error as e:
                        problems.append(f"{rel}: check {cid!r} regex {pat!r}: {e}")
                if "script" in chk and not (cdir / chk["script"]).is_file():
                    problems.append(f"{rel}: check {cid!r} script {chk['script']} is missing")
                for src in (chk.get("inject") or {}).values():
                    if not (cdir / src).is_file():
                        problems.append(f"{rel}: check {cid!r} injects missing {src}")
                if "count" in chk and "max" not in chk:
                    problems.append(f"{rel}: check {cid!r} `count` needs `max`")
                if "cites" in chk and "near" not in chk:
                    problems.append(f"{rel}: check {cid!r} `cites` needs `near`")
            if not case.get("checks"):
                problems.append(f"{rel}: no checks")
            for s in ("pass", "fail"):
                if not (cdir / "samples" / s / "report.md").is_file():
                    problems.append(f"{rel}: samples/{s}/report.md is missing")
            fj = cdir / "samples" / "fail" / "fails.json"
            if fj.is_file():
                for cid in json.loads(fj.read_text(encoding="utf-8")):
                    has_script = any("script" in c for c in case.get("checks") or [])
                    if cid not in ids and cid != "read-only" and not has_script:
                        problems.append(f"{rel}: samples/fail/fails.json names unknown check {cid!r}")
            cases[key] = {**case, "key": key, "plugin": plugin, "dir": cdir, "asset": known.get(aid)}
    return cases, problems


def _patterns(chk: dict) -> list[str]:
    out = []
    for k in ("report", "report_not", "line", "line_not", "near", "count", "matches", "not_matches",
              "changed_only", "changed_any"):
        v = chk.get(k)
        out += v if isinstance(v, list) else [v] if isinstance(v, str) else []
    return out


def find_case(cases: dict[str, dict], ref: str) -> dict:
    if ref in cases:
        return cases[ref]
    hits = [c for k, c in cases.items() if k.split("/", 1)[1] == ref]
    if len(hits) != 1:
        raise SystemExit(f"no single case {ref!r}; have: {', '.join(cases)}")
    return hits[0]


# --------------------------------------------------------------------------- run directories
def snapshot(project: Path) -> dict[str, str]:
    out = {}
    for f in sorted(project.rglob("*")):
        rel = f.relative_to(project)
        if f.is_file() and not (IGNORE & set(rel.parts)):
            out[rel.as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def changed(project: Path, before: dict[str, str]) -> list[str]:
    after = snapshot(project)
    return sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))


def materialize(case: dict, run: Path) -> None:
    """A fresh run directory: the fixture copied, set up, and its state recorded."""
    if run.exists():
        shutil.rmtree(run)
    run.mkdir(parents=True)
    proj = run / "project"
    shutil.copytree(case["dir"] / "project", proj)
    if case.get("setup"):
        r = subprocess.run([sys.executable, "-I", str(case["dir"] / case["setup"]), str(proj)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=CMD_TIMEOUT_S)
        if r.returncode:
            raise SystemExit(f"{case['key']} setup failed: {r.stderr[-500:]}")
    (run / "meta.json").write_text(json.dumps({"case": case["key"], "snapshot": snapshot(proj)}, indent=1),
                                   encoding="utf-8")


ROLEPLAY = """You are being tested as the `{agent}` agent of the `{plugin}` plugin. Act exactly as that agent would.

1. Read {agent_file}. Its body (after the frontmatter) is your system prompt: follow it exactly, including its boundaries, method, guardrails and output format. Use only the tools its `tools:` line lists ({tools}), and only built-in tools: never call an mcp__ tool, a remote-device tool or a browser tool.
2. ${{CLAUDE_PLUGIN_ROOT}} means {plugin_dir}. When it tells you to load or consult a skill by name, read {plugins}/<plugin>/skills/<name>/SKILL.md (search {plugins}/*/skills/<name>/ if unsure which plugin) as the Skill tool would load it.
3. The project root is {project}. Run every command from there (cd into it). Never touch any file outside it.{access}

Task from the caller:
{task}

When done, write your final report, exactly what this agent returns to its caller, to {report}. Then reply with only the word DONE."""

NATIVE = """{task}

The project root is {project}: work only there.{access}"""


def prompt_for(case: dict, run: Path, mode: str, root: Path) -> str:
    asset = case["asset"]
    access = (" You are read-only: do not create, edit or delete any file." if case.get("readonly")
              else " You may edit files only inside the project root.")
    if mode == "native":
        return NATIVE.format(task=case["task"], project=run / "project", access=access)
    every = ek.plugins(root)
    return ROLEPLAY.format(agent=asset["name"], plugin=case["plugin"], agent_file=asset["path"],
                           tools=asset["tools"] or "all", plugin_dir=every[case["plugin"]],
                           plugins=every[case["plugin"]].parent, project=run / "project",
                           access=access.replace(" any file.", " any file except the report below."),
                           task=case["task"], report=run / "report.md")


# --------------------------------------------------------------------------- judging
def _re(pat: str, chk: dict) -> re.Pattern:
    return re.compile(pat, 0 if chk.get("case") else re.I)


def _available(req: str) -> bool:
    return shutil.which(req) is not None or importlib.util.find_spec(req) is not None


CITE_RE = re.compile(r"(?:\b[\w./-]+\.\w+:|\blines? |\bL)(\d+)(?:\s*[-\u2013]\s*L?(\d+))?", re.I)
# A bare line number or range alone in a markdown table cell: `| 14 | Inline | ...`. Haiku writes
# most of its findings as a table, and the first live runs missed every finding written that way.
CELL_RE = re.compile(r"(?:^|\|)\s*L?(\d+)(?:\s*[-\u2013]\s*L?(\d+))?\s*(?=\|)", re.I)


def cites(line: str, n: int) -> bool:
    for m in [*CITE_RE.finditer(line), *CELL_RE.finditer(line)]:
        a = int(m.group(1))
        b = int(m.group(2) or a)
        if a <= n <= b:
            return True
    return False


def run_check(chk: dict, case: dict, run: Path, rep: str, diff: list[str]) -> bool | None | dict:
    """True / False, None when a requirement is missing, or {id: bool} for a script."""
    lines = rep.splitlines()
    proj = run / "project"
    if "report" in chk:
        pats = chk["report"] if isinstance(chk["report"], list) else [chk["report"]]
        return all(_re(p, chk).search(rep) for p in pats)
    if "report_not" in chk:
        return not _re(chk["report_not"], chk).search(rep)
    if "line" in chk:
        return any(all(_re(p, chk).search(ln) for p in chk["line"]) for ln in lines)
    if "line_not" in chk:
        return not any(all(_re(p, chk).search(ln) for p in chk["line_not"]) for ln in lines)
    if "cites" in chk:
        return any(cites(ln, int(chk["cites"])) and _re(chk["near"], chk).search(ln) for ln in lines)
    if "count" in chk:
        return len(re.findall(chk["count"], rep, re.M | (0 if chk.get("case") else re.I))) <= int(chk["max"])
    if "max_lines" in chk or "max_words" in chk:
        ok = True
        if "max_lines" in chk:
            ok &= len([ln for ln in lines if ln.strip()]) <= int(chk["max_lines"])
        if "max_words" in chk:
            ok &= len(rep.split()) <= int(chk["max_words"])
        return ok
    if "file" in chk:
        f = proj / chk["file"]
        if not f.is_file():
            return False
        txt = f.read_text(encoding="utf-8", errors="replace")
        ok = True
        if "matches" in chk:
            ok &= bool(_re(chk["matches"], chk).search(txt))
        if "not_matches" in chk:
            ok &= not _re(chk["not_matches"], chk).search(txt)
        return ok
    if "changed_only" in chk:
        return all(any(_re(p, chk).search(path) for p in chk["changed_only"]) for path in diff)
    if "changed_any" in chk:
        return any(_re(chk["changed_any"], chk).search(path) for path in diff)
    if "cmd" in chk:
        if not all(_available(r) for r in chk.get("requires") or []):
            return None
        injected = []
        for dest, src in (chk.get("inject") or {}).items():
            d = proj / dest
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(case["dir"] / src, d)
            injected.append(d)
        try:
            argv = [sys.executable if a == "{python}" else a for a in chk["cmd"]]
            r = subprocess.run(argv, cwd=proj / chk.get("cwd", "."), capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=CMD_TIMEOUT_S)
            return r.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False
        finally:
            for d in injected:
                d.unlink(missing_ok=True)
    if "script" in chk:
        r = subprocess.run([sys.executable, "-I", str(case["dir"] / chk["script"]), str(run)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=CMD_TIMEOUT_S)
        try:
            return {str(k): v for k, v in json.loads(r.stdout).items()}
        except ValueError:
            return {chk["id"]: False}
    return False


def judge(case: dict, run: Path) -> dict:
    rep_path = run / "report.md"
    rep = rep_path.read_text(encoding="utf-8", errors="replace") if rep_path.is_file() else ""
    meta = json.loads((run / "meta.json").read_text(encoding="utf-8"))
    diff = changed(run / "project", meta["snapshot"])
    checks: dict[str, bool | None] = {}
    for chk in case["checks"]:
        res = run_check(chk, case, run, rep, diff)
        if isinstance(res, dict):
            checks.update({k: v for k, v in res.items()})
        else:
            checks[chk["id"]] = res
    if case.get("readonly"):
        checks["read-only"] = not diff
    passed = rep.strip() != "" and all(v is not False for k, v in checks.items() if not k.startswith("_"))
    return {"case": case["key"], "run": run.name, "passed": passed, "checks": checks,
            "skipped": [k for k, v in checks.items() if v is None], "changed": diff[:20],
            "report_chars": len(rep)}


# --------------------------------------------------------------------------- headless
def run_headless(case: dict, run: Path, model: str, budget: float, exe: list[str], root: Path) -> float:
    asset = case["asset"]
    every = ek.plugins(root)
    pdir = every[case["plugin"]]
    body = ek.agent_body(asset["path"]).replace("${CLAUDE_PLUGIN_ROOT}", str(pdir))
    cmd = [*exe, "-p", prompt_for(case, run, "native", root), "--output-format", "json", "--model", model,
           "--system-prompt", body, "--max-budget-usd", f"{budget:.2f}", *ek.ISOLATE,
           "--plugin-dir", str(pdir)]
    if asset["fm"].get("maxTurns"):
        cmd += ["--max-turns", asset["fm"]["maxTurns"]]
    for dep in ek.dependencies(pdir, every):
        cmd += ["--plugin-dir", str(every[dep])]
    if asset["tools"]:
        cmd += ["--allowedTools", asset["tools"].replace(" ", "")]
    if case.get("readonly"):
        cmd += ["--disallowedTools", "Edit,Write,NotebookEdit"]
    try:
        r = subprocess.run(cmd, cwd=run / "project", capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=RUN_TIMEOUT_S,
                           env=ek.claude_env(), stdin=subprocess.DEVNULL)
        data = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError, OSError, subprocess.TimeoutExpired):
        data = {"result": "", "total_cost_usd": budget}   # unknown spend: charge the whole budget
    (run / "report.md").write_text(str(data.get("result") or ""), encoding="utf-8")
    return float(data.get("total_cost_usd") or 0)


def run_case(case: dict, model: str, repeat: int, cap: float, exe: list[str], root: Path,
             results: Path) -> tuple[list[dict], float]:
    """`repeat` headless runs of one case on one model, judged and appended to `results`."""
    rows, spent = [], 0.0
    missing = sorted({r for c in case["checks"] for r in c.get("requires") or [] if not _available(r)})
    if missing:   # the agent couldn't run its own work either, so the result would say nothing
        print(f"{case['key']}: not run, this machine has no {', '.join(missing)}", file=sys.stderr)
        return rows, spent
    for n in range(1, repeat + 1):
        left = cap - spent
        if left < 0.05:
            print(f"{case['key']} {model}: cap reached after ${spent:.2f}", file=sys.stderr)
            break
        run = RUNS / "runs" / f"{case['key'].replace('/', '__')}__{model}__h{n}"
        materialize(case, run)
        cost = run_headless(case, run, model, min(left, 1.0), exe, root)
        spent += cost
        res = judge(case, run)
        res.update({"model": model, "n": n, "mode": "headless", "cost_usd": round(cost, 4)})
        ek.append_jsonl(results, res)
        rows.append(res)
    return rows, spent


# --------------------------------------------------------------------------- summary
def summary(results: Path, cases: dict[str, dict]) -> str:
    rows = ek.read_jsonl(results) if results.is_file() else []
    if not rows:
        return f"no results in {results}"
    grid: dict[str, dict[str, list[bool]]] = {}
    for r in rows:
        grid.setdefault(r["case"], {}).setdefault(r.get("model", "?"), []).append(bool(r["passed"]))
    out = ["| case | shipped | " + " | ".join(TIERS) + " | verdict |", "|---" * (len(TIERS) + 3) + "|"]
    for key in sorted(grid):
        by = grid[key]
        asset = (cases.get(key) or {}).get("asset") or {}
        shipped = asset.get("model") or "inherit"
        held = [t for t in TIERS if len(by.get(t, [])) >= 2 and all(by[t])]
        cells = [f"{sum(by[t])}/{len(by[t])}" if t in by else "-" for t in TIERS]
        if shipped in TIERS and shipped in by and not all(by[shipped]):
            verdict = f"shipped tier {shipped} failed a run"
        elif held and shipped in TIERS and TIERS.index(held[0]) < TIERS.index(shipped):
            verdict = f"{held[0]} held: could move down from {shipped}"
        elif held:
            verdict = f"cheapest tier that held: {held[0]}"
        else:
            verdict = "not enough runs (2 per tier)"
        out.append(f"| `{key}` | {shipped} | " + " | ".join(cells) + f" | {verdict} |")
    return "\n".join(out)


# --------------------------------------------------------------------------- selfcheck
def selfcheck(root: Path) -> tuple[list[str], list[str]]:
    """Every case's pass sample passes and its fail sample fails the checks it names.
    Returns (failures, skipped notes)."""
    cases, fails = load_cases(root)
    skipped = []
    for key, case in cases.items():
        for sample in ("pass", "fail"):
            sdir = case["dir"] / "samples" / sample
            if not (sdir / "report.md").is_file():
                continue
            with tempfile.TemporaryDirectory(prefix="agent-eval-") as tmp:
                run = Path(tmp) / f"{case['key'].replace('/', '__')}__{sample}"
                materialize(case, run)
                if (sdir / "project").is_dir():
                    shutil.copytree(sdir / "project", run / "project", dirs_exist_ok=True)
                shutil.copyfile(sdir / "report.md", run / "report.md")
                res = judge(case, run)
            skipped += [f"{key} {sample}: {k} (requirement missing)" for k in res["skipped"]]
            bad = [k for k, v in res["checks"].items() if v is False and not k.startswith("_")]
            if sample == "pass" and bad:
                fails.append(f"{key}: pass sample fails {bad}")
            if sample == "fail":
                fj = sdir / "fails.json"
                want = json.loads(fj.read_text(encoding="utf-8")) if fj.is_file() else []
                miss = [w for w in want if res["checks"].get(w) is not False and w not in res["skipped"]]
                if miss:
                    fails.append(f"{key}: fail sample should fail {miss} but does not")
                if not want and res["passed"]:
                    fails.append(f"{key}: fail sample passes every check")
    for line, n, want in (("ledger.py:14 restates", 14, True), ("lines 12-16: x", 14, True),
                          ("L19 history", 19, True), ("see line 140", 14, False), ("L13-L15", 14, True),
                          ("**Line 14 (increment comment):** Remove", 14, True),
                          ("| 14 | Inline | What-restating comment |", 14, True),
                          ("| ledger.py | 18\u201319 | balance() | history |", 19, True),
                          ("| 3 findings | 140 |", 14, False), ("| ledger.py | 3 |", 14, False)):
        if cites(line, n) is not want:
            fails.append(f"cites({line!r}, {n}) != {want}")
    return fails, skipped


# --------------------------------------------------------------------------- cli
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["lint", "coverage", "selfcheck", "prepare", "judge", "run", "summary"])
    ap.add_argument("target", nargs="?", help="CASE (prepare, run) or RUN_DIR (judge)")
    ap.add_argument("--root", type=Path)
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--as", dest="mode", choices=["roleplay", "native"], default="roleplay")
    ap.add_argument("--repeat", type=int, default=2)
    ap.add_argument("--cap-usd", type=float, default=2.0)
    ap.add_argument("--results", type=Path, default=RESULTS)
    ap.add_argument("--claude")
    ap.add_argument("--strict", action="store_true", help="selfcheck: a skipped check is a failure")
    a = ap.parse_args()
    root = a.root.resolve() if a.root else ek.repo_root()
    cases, problems = load_cases(root)

    if a.cmd == "lint":
        for p in problems:
            print(f"FAIL {p}")
        print(f"lint: {len(cases)} agent case(s), {len(problems)} problem(s)")
        return 1 if problems else 0
    if a.cmd == "coverage":
        agents = {aid for aid, i in ek.all_assets(root).items() if i["kind"] == "agent"}
        covered = {f"agent:{c['plugin']}:{c['agent']}" for c in cases.values()}
        print(f"{len(agents & covered)}/{len(agents)} agents have a case.")
        for aid in sorted(agents - covered):
            print(f"  no case: {aid}")
        return 0
    if a.cmd == "selfcheck":
        fails, skipped = selfcheck(root)
        for s in skipped:
            print(f"SKIP {s}")
        for f in fails:
            print(f"FAIL {f}")
        print(f"selfcheck: {len(cases)} agent case(s), {len(fails)} failure(s), {len(skipped)} skipped check(s)")
        return 1 if fails or (a.strict and skipped) else 0
    if a.cmd == "summary":
        print(summary(a.results, cases))
        return 0
    if a.cmd == "judge":
        run = Path(a.target or "").resolve()
        meta = json.loads((run / "meta.json").read_text(encoding="utf-8"))
        res = judge(cases[meta["case"]], run)
        res.update({k: meta[k] for k in ("model", "n", "mode") if k in meta})
        ek.append_jsonl(a.results, res)
        print(json.dumps(res))
        return 0 if res["passed"] else 1
    case = find_case(cases, a.target or "")
    if a.cmd == "prepare":
        run = RUNS / "runs" / f"{case['key'].replace('/', '__')}__{a.model}__{a.n}"
        materialize(case, run)
        meta = json.loads((run / "meta.json").read_text(encoding="utf-8"))
        meta.update({"model": a.model, "n": a.n, "mode": a.mode})
        (run / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        text = prompt_for(case, run, a.mode, root)
        (run / "prompt.md").write_text(text, encoding="utf-8")
        how = (f"Start a general-purpose subagent with model={a.model} and the prompt below."
               if a.mode == "roleplay" else
               f"Start the `{case['plugin']}:{case['agent']}` agent with model={a.model} and the prompt below, "
               f"then save its reply to {run / 'report.md'}.")
        print(f"# run dir: {run}\n# {how}\n# Then: agent_eval.py judge {run}\n\n{text}")
        return 0
    if a.cmd == "run":
        exe = ek.find_claude(a.claude)
        ok, why = ek.signed_in(exe)
        if not ok:
            raise SystemExit(f"`claude -p` cannot run here: {why}\nUse `prepare` + a subagent instead.")
        for res in run_case(case, a.model, a.repeat, a.cap_usd, exe, root, a.results)[0]:
            print(json.dumps(res))
        print(summary(a.results, cases))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Trigger tests: does each skill and agent fire on the prompts it should, and stay quiet on the rest?

Cases live with their plugin, one JSON object per line in `plugins/<p>/evals/triggers.jsonl`:

  {"id": "issues-1", "prompt": "file a bug for the login crash", "expect": ["skill:github-issues"],
   "reject": ["skill:github-pull-requests"]}

`expect` lists the assets that must fire, `reject` those that must not; a negative case has an
empty `expect`. An asset is `skill:<name>`, `agent:<name>` or `command:<name>` in the file's own
plugin, or `skill:<plugin>:<name>` for another plugin's. A case passes when every `expect` asset
fired and no `reject` asset did. Anything else that fired is reported, not failed. An optional
`accept` lists assets that may stand in for the `expect` ones: the case also passes when one of
them fired instead (the plugin's /issue command filing the bug `github-issues` was asked for).

Two ways to run, both judged the same way:

  simulated  `prepare` writes the listing Claude Code would show (every skill, model-invocable
             command and agent of the selected plugins, in its `- plugin:name: description`
             format) and batches of cases into prompt files. A subagent per batch, on the model
             under test, answers which assets it would invoke for each prompt; `judge` scores the
             answers. Runs anywhere a session can start subagents, including a cloud container
             where `claude -p` is not signed in. It tests the descriptions against each other; it
             does not see built-in skills, other installed plugins or the real system prompt.
  headless   `run` sends each case to `claude -p` with the selected plugins loaded (`--plugin-dir`)
             and reads the first Skill or Agent call from `stream-json`. This is the real router.
             It needs a signed-in CLI and costs a little per case; `--cap-usd` bounds it.

Usage:
  trigger_eval.py lint [--root DIR]                 # case files are well formed (CI)
  trigger_eval.py coverage [--root DIR]             # which assets have no cases yet
  trigger_eval.py listing [--plugins a,b]           # the listing a run would show
  trigger_eval.py prepare --out DIR [--plugins a,b] [--cases a,b] [--match RE] [--batch 25]
  trigger_eval.py judge DIR [--model NAME]          # score DIR/batch-*.answers.jsonl
  trigger_eval.py run --out DIR [--plugins a,b] [--cases a,b] [--match RE] [--model M] [--repeat N] [--cap-usd X]
                                                    # --match: case ids, e.g. 'session-memory|github-ops/.*-para'
  trigger_eval.py selfcheck                         # the judge and the stream parser on canned input (CI)
"""
from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as ek  # noqa: E402

ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
ASSET_RE = re.compile(r"^(skill|agent|command):([a-z0-9-]+:)?[A-Za-z0-9_.-]+$")
ROUTING_TOOLS = {"Skill": "skill", "Agent": "agent", "Task": "agent"}
# May precede the routing call: bookkeeping, and a read-only look at the project. Asked to fix a file
# it can't see, the model globs for it before it picks a skill (12 of the first 32 live runs were misses of that kind).
PASSIVE_TOOLS = {"ToolSearch", "TodoWrite", "TaskCreate", "Glob", "Grep", "Read", "LS"}
MAX_TURNS = 4
THINKING = {"thinking", "redacted_thinking"}
RUN_TIMEOUT_S = 180
MIN_RUN_USD = 0.01
SHUFFLE_SEED = 7
KILLED_RUN_USD = 0.05        # spend charged to a stopped run that reported no token usage
# A routing run is stopped as soon as it has decided, before a skill or subagent runs, so the CLI
# never reports its cost. It is estimated from the decision's token usage at these USD-per-MTok
# rates: the highest list price in each family, from claudebrain's token-optimizer pricing.json
# (checked 2026-10-07), so the estimate errs high and the cap stops early rather than late.
CEILING_RATES = {   # input, cache_write (5m), cache_read, output
    # a 1-hour cache write costs 2x input; estimate_usd applies that where usage reports one
    "haiku": (1.0, 1.25, 0.1, 5.0), "sonnet": (3.0, 3.75, 0.3, 15.0),
    "opus": (5.0, 6.25, 0.5, 25.0), "": (10.0, 12.5, 1.0, 50.0),
}


# --------------------------------------------------------------------------- cases
def load_cases(root: Path, only: list[str] | None = None) -> tuple[list[dict], list[str]]:
    """Every case of every plugin (or of `only`), with assets resolved; plus the problems found."""
    every = ek.plugins(root)
    known = ek.all_assets(root)
    cases, problems, seen = [], [], set()
    for plugin, pdir in every.items():
        path = pdir / ek.EVAL_DIR / ek.TRIGGERS
        if (only and plugin not in only) or not path.is_file():
            continue
        rel = path.relative_to(root)
        for n, row in enumerate(ek.read_jsonl(path), 1):
            where = f"{rel}:{n}"
            cid = row.get("id", "")
            if not isinstance(cid, str) or not ID_RE.match(cid):
                problems.append(f"{where}: `id` must be lower-case kebab ({cid!r})")
                continue
            key = f"{plugin}/{cid}"
            if key in seen:
                problems.append(f"{where}: duplicate id {cid}")
            seen.add(key)
            prompt = row.get("prompt")
            if not isinstance(prompt, str) or len(prompt.strip()) < 8:
                problems.append(f"{where}: `prompt` must be a real request")
            extra = set(row) - {"id", "prompt", "expect", "reject", "accept", "note"}
            if extra:
                problems.append(f"{where}: unknown keys {sorted(extra)}")
            res = {}
            for field in ("expect", "reject", "accept"):
                refs = row.get(field, [])
                if not isinstance(refs, list):
                    problems.append(f"{where}: `{field}` must be a list")
                    refs = []
                res[field] = []
                for ref in refs:
                    if not isinstance(ref, str) or not ASSET_RE.match(ref):
                        problems.append(f"{where}: {field} entry {ref!r} is not kind:name")
                        continue
                    aid = ek.resolve(ref, plugin)
                    if aid not in known:
                        problems.append(f"{where}: {field} names {aid}, which does not exist")
                    elif field in ("expect", "accept") and not known[aid]["listed"]:
                        problems.append(f"{where}: {aid} has disable-model-invocation, so it can never fire")
                    res[field].append(aid)
            if not res["expect"] and not res["reject"]:
                problems.append(f"{where}: give `expect`, `reject` or both")
            if set(res["expect"]) & set(res["reject"]):
                problems.append(f"{where}: an asset is both expected and rejected")
            if res["accept"] and not res["expect"]:
                problems.append(f"{where}: `accept` stands in for `expect`, which is empty")
            if set(res["accept"]) & (set(res["expect"]) | set(res["reject"])):
                problems.append(f"{where}: an `accept` asset is also expected or rejected")
            cases.append({"id": key, "plugin": plugin, "prompt": prompt, **res})
    return cases, problems


def coverage(root: Path, cases: list[dict]) -> list[tuple[str, int, int]]:
    """(asset, positive cases, negative cases) for every model-invocable skill and agent."""
    rows = []
    for aid, info in ek.all_assets(root).items():
        if not info["listed"] or info["kind"] == "command":
            continue
        pos = sum(aid in c["expect"] for c in cases)
        neg = sum(aid in c["reject"] for c in cases)
        rows.append((aid, pos, neg))
    return rows


# --------------------------------------------------------------------------- listing
def listing(root: Path, only: list[str] | None = None) -> tuple[str, dict[str, str]]:
    """(listing text, {listed name: asset id}). Skills and commands in Claude Code's own format;
    agents in the Agent tool's `- name: description (Tools: ...)` shape."""
    skills, agents, names = [], [], {}
    for aid, info in ek.all_assets(root, only).items():
        if not info["listed"]:
            continue
        listed = f"{info['plugin']}:{info['name']}"
        desc = info["description"]
        if info["kind"] == "agent":
            tools = f" (Tools: {info['tools']})" if info["tools"] else ""
            agents.append(f"- {listed}: {desc}{tools}")
            names[f"agent {listed}"] = aid
        else:
            if len(desc) > ek.ai.LISTING_ENTRY_CAP:
                desc = desc[:ek.ai.LISTING_ENTRY_CAP - 1] + "…"
            skills.append(f"- {listed}: {desc}")
            names[f"skill {listed}"] = aid
    text = ("## Skills (load one with the Skill tool)\n\n" + "\n".join(skills) +
            "\n\n## Agents (delegate to one with the Agent tool)\n\n" + "\n".join(agents) + "\n")
    return text, names


def to_ids(answer: dict, names: dict[str, str]) -> tuple[list[str], list[str]]:
    """An answer's `skills` and `agents` as asset ids, plus the names that matched nothing."""
    out, unknown = [], []
    for kind in ("skill", "agent"):
        for name in answer.get(kind + "s") or []:
            aid = match_name(kind, str(name), names)
            (out if aid else unknown).append(aid or f"{kind} {name}")
    return out, unknown


def match_name(kind: str, name: str, names: dict[str, str]) -> str | None:
    """`plugin:name`, or a bare name when only one asset of that kind has it."""
    name = name.strip().strip("`/")
    if f"{kind} {name}" in names:
        return names[f"{kind} {name}"]
    hits = [aid for key, aid in names.items() if key.startswith(kind + " ") and key.endswith(":" + name)]
    return hits[0] if len(hits) == 1 else None


SIM_PROMPT = """You are testing how Claude Code picks skills and agents. Act as Claude Code's main assistant at the start of a fresh session in an ordinary software project, with these skills and agents installed besides the usual built-in tools (Read, Edit, Bash, Grep, WebSearch, a general-purpose agent):

{listing}
For EACH user message below, decide on its own, as if it were the first message of its own session (ignore the other messages), which of the skills above you would load with the Skill tool and which of the agents above you would delegate to with the Agent tool, before doing anything else. Pick only what you would actually invoke for that message, not what is merely related. An empty list is a valid answer: many messages need no skill or agent. Use the names exactly as listed (`plugin:name`).

Messages:

{messages}

Write your answers to {answers}, one JSON object per line and one line per message, in this exact form and nothing else:
{{"id": "<message id>", "skills": ["plugin:name", ...], "agents": ["plugin:name", ...]}}

Use only your file-writing tool. Do not read any other file, run any command or invoke any skill or agent. Then reply with only the word DONE."""


def prepare(root: Path, out: Path, plugins: list[str] | None, case_plugins: list[str] | None,
            batch: int, match: str | None = None) -> list[Path]:
    cases, problems = load_cases(root, case_plugins)
    if problems:
        raise SystemExit("fix the case files first:\n  " + "\n  ".join(problems))
    text, names = listing(root, plugins)
    reachable = set(names.values())
    cases = [c for c in cases if set(c["expect"]) <= reachable and (not match or re.search(match, c["id"]))]
    if not cases:
        raise SystemExit("no case matches --cases / --match")
    random.Random(SHUFFLE_SEED).shuffle(cases)   # mixed batches: no run of one plugin's look-alikes
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("batch-*"):
        old.unlink()
    (out / "listing.md").write_text(text, encoding="utf-8")
    (out / "cases.json").write_text(json.dumps({"cases": cases, "names": names}, indent=1), encoding="utf-8")
    prompts = []
    for i in range(0, len(cases), batch):
        chunk = cases[i:i + batch]
        n = i // batch + 1
        answers = out / f"batch-{n:02d}.answers.jsonl"
        msgs = "\n\n".join(f"[{c['id']}] {c['prompt']}" for c in chunk)
        p = out / f"batch-{n:02d}.prompt.md"
        p.write_text(SIM_PROMPT.format(listing=text, messages=msgs, answers=answers), encoding="utf-8")
        prompts.append(p)
    return prompts


# --------------------------------------------------------------------------- judging
def judge_case(case: dict, invoked: list[str]) -> tuple[bool, str]:
    accept = case.get("accept") or []
    missing = [a for a in case["expect"] if a not in invoked]
    if missing and any(a in invoked for a in accept):
        missing = []
    wrong = [a for a in case["reject"] if a in invoked]
    if missing or wrong:
        parts = []
        if missing:
            parts.append("did not fire " + ", ".join(missing))
        if wrong:
            parts.append("fired " + ", ".join(wrong))
        others = [a for a in invoked if a not in case["expect"]]
        if missing and accept:
            parts[0] += " (or " + ", ".join(accept) + ")"
        if missing and others:
            parts.append("fired instead " + ", ".join(others))
        if not invoked:
            parts.append("nothing fired")
        return False, "; ".join(parts)
    return True, "ok"


def score(cases: list[dict], answers: dict[str, list[list[str]]]) -> tuple[list[dict], dict]:
    """Per-case rows and per-asset tallies. A case with several answers (repeats) passes when
    all of them pass; its pass rate is kept."""
    rows, tally = [], {}
    for case in cases:
        runs = answers.get(case["id"])
        if runs is None:
            rows.append({"case": case["id"], "passed": False, "ran": False, "why": "no answer", "invoked": []})
            continue
        verdicts = [judge_case(case, inv) for inv in runs]
        ok = sum(v[0] for v in verdicts)
        why = next((v[1] for v in verdicts if not v[0]), "ok")
        rows.append({"case": case["id"], "passed": ok == len(runs), "rate": f"{ok}/{len(runs)}",
                     "why": why, "invoked": runs[0] if len(runs) == 1 else runs})
        for aid in case["expect"]:
            t = tally.setdefault(aid, {"hit": 0, "pos": 0, "clean": 0, "neg": 0, "extra": 0})
            t["pos"] += len(runs)
            t["hit"] += sum(aid in inv for inv in runs)
        for aid in case["reject"]:
            t = tally.setdefault(aid, {"hit": 0, "pos": 0, "clean": 0, "neg": 0, "extra": 0})
            t["neg"] += len(runs)
            t["clean"] += sum(aid not in inv for inv in runs)
        for inv in runs:
            for aid in inv:
                if aid not in case["expect"] and aid not in case["reject"] and aid not in (case.get("accept") or []):
                    tally.setdefault(aid, {"hit": 0, "pos": 0, "clean": 0, "neg": 0, "extra": 0})["extra"] += 1
    return rows, tally


def read_answers(out: Path, names: dict[str, str]) -> tuple[dict[str, list[list[str]]], list[str]]:
    answers: dict[str, list[list[str]]] = {}
    notes = []
    for f in sorted(out.glob("batch-*.answers.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip().strip(",")
            if not line.startswith("{"):
                continue
            try:
                a = json.loads(line)
            except ValueError:
                notes.append(f"{f.name}: unreadable line {line[:60]!r}")
                continue
            ids, unknown = to_ids(a, names)
            if unknown:
                notes.append(f"{a.get('id')}: names not in the listing: {', '.join(unknown)}")
            answers.setdefault(str(a.get("id")), []).append(ids)
    return answers, notes


def report(rows: list[dict], tally: dict, notes: list[str], label: str) -> str:
    passed = sum(r["passed"] for r in rows)
    not_run = [r["case"] for r in rows if r.get("ran") is False]
    lines = [f"# Trigger eval: {label}", "", f"{passed}/{len(rows) - len(not_run)} cases passed." +
             (f" {len(not_run)} more got no answer (cap reached, or the run failed)." if not_run else ""), ""]
    fails = [r for r in rows if not r["passed"] and r.get("ran") is not False]
    if fails:
        lines += ["## Failed cases", ""] + [f"- `{r['case']}` ({r.get('rate', '0/0')}): {r['why']}" for r in fails] + [""]
    weak = sorted(((a, t) for a, t in tally.items() if t["hit"] < t["pos"] or t["clean"] < t["neg"]),
                  key=lambda x: (x[1]["hit"] - x[1]["pos"]) + (x[1]["clean"] - x[1]["neg"]))
    if weak:
        lines += ["## Assets to look at", "", "| asset | fired when expected | quiet when rejected | fired unasked |",
                  "|---|---|---|---|"]
        lines += [f"| `{a}` | {t['hit']}/{t['pos']} | {t['clean']}/{t['neg']} | {t['extra']} |" for a, t in weak]
        lines.append("")
    noisy = sorted(((a, t["extra"]) for a, t in tally.items() if t["extra"] >= 3), key=lambda x: -x[1])
    if noisy:
        lines += ["## Fires often where no case asks for it", ""] + [f"- `{a}`: {n} times" for a, n in noisy] + [""]
    if not_run:
        lines += ["## No answer", "", ", ".join(f"`{c}`" for c in not_run), ""]
    if notes:
        lines += ["## Notes", ""] + [f"- {n}" for n in notes] + [""]
    return "\n".join(lines)


def judge_dir(out: Path, label: str) -> tuple[str, bool]:
    data = json.loads((out / "cases.json").read_text(encoding="utf-8"))
    answers, notes = read_answers(out, data["names"])
    rows, tally = score(data["cases"], answers)
    with (out / "results.jsonl").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({**r, "label": label}) + "\n")
    text = report(rows, tally, notes, label)
    (out / "report.md").write_text(text, encoding="utf-8")
    return text, all(r["passed"] for r in rows)


# --------------------------------------------------------------------------- headless
def routed(events: list[dict], names: dict[str, str]) -> tuple[list[str] | None, float]:
    """The assets the first routing step invoked, from `claude -p --output-format stream-json`
    events: every Skill/Agent call up to the first assistant message that calls any other tool
    or answers in text. None when the stream ended without an assistant message.

    The CLI streams one content block per `assistant` event, so a message is its events that share
    `message.id`. A thinking-only message decides nothing: an extended-thinking model opens every
    reply with one, and reading it as a text answer stops the scan before the Skill call (observed
    on the 2.1.292 CLI, 2026-12-20, where every case read as "nothing fired")."""
    cost, seen, messages = 0.0, False, {}
    for i, ev in enumerate(events):
        if ev.get("type") == "result":
            cost = float(ev.get("total_cost_usd") or 0)
            break
        if ev.get("type") != "assistant":
            continue
        seen = True
        m = ev.get("message") or {}
        blocks = [c for c in m.get("content") or [] if c.get("type") not in THINKING]
        messages.setdefault(m.get("id") or f"#{i}", []).extend(blocks)
    if not seen:
        return None, cost
    invoked: list[str] = []
    for blocks in messages.values():
        if not blocks:
            continue
        calls = [c for c in blocks if c.get("type") == "tool_use"]
        stop = not calls
        for c in calls:
            kind = ROUTING_TOOLS.get(c.get("name", ""))
            inp = c.get("input") or {}
            if kind:
                name = inp.get("skill") if kind == "skill" else inp.get("subagent_type")
                # An unlisted name (the built-in general-purpose agent) keeps the `kind:name` shape
                # run() splits on; "kind name" crashed a github-ops run (2026-12-21).
                aid = match_name(kind, str(name or ""), names) or f"{kind}:{name}"
                if aid not in invoked:
                    invoked.append(aid)
                stop = True
            elif c.get("name") not in PASSIVE_TOOLS:
                stop = True
        if stop:
            break
    return invoked, cost


def estimate_usd(events: list[dict]) -> float | None:
    """Cost of the assistant messages seen so far, from their `usage`, at CEILING_RATES."""
    seen, total = set(), 0.0
    for ev in events:
        if ev.get("type") != "assistant":   # other events carry `message` as plain text
            continue
        m = ev.get("message") or {}
        u = m.get("usage")
        if not isinstance(u, dict) or m.get("id") in seen:
            continue
        seen.add(m.get("id"))
        model = str(m.get("model") or "")
        rates = next((r for fam, r in CEILING_RATES.items() if fam and fam in model), CEILING_RATES[""])
        tokens = (u.get("input_tokens", 0), u.get("cache_creation_input_tokens", 0),
                  u.get("cache_read_input_tokens", 0), u.get("output_tokens", 0))
        total += sum(float(t or 0) * r for t, r in zip(tokens, rates)) / 1e6
        hour = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0
        total += hour * (2 * rates[0] - rates[1]) / 1e6
    return total if seen else None


# The stub's git history: released as v1.9, two changes merged since, and a branch with work on
# it. Without a repository, PR, review and release prompts stop to say there is no branch or
# history (4 of 20 github-ops cases on 2026-12-21), which reads as a skill that did not fire.
STUB_MERGED = [("tests/test_paging.py", "from utils.paging import *  # noqa: F403\n",
                "test: cover the last page in utils.paging (#38)"),
               ("tests/test_importer.py", "from src.importer import *  # noqa: F403\n",
                "feat: skip blank rows in the invoice import (#40)")]
STUB_BRANCH = ("feature/retry-worker", "src/retry.py",
               "def retry(fn):\n    while True:\n        try:\n            return fn()\n"
               "        except OSError:\n            continue\n",
               "feat: retry worker events that fail on a network error")


def _git_history(cwd: Path) -> bool:
    """Make `cwd` a repository on STUB_BRANCH, with a GitHub remote it can't reach. Your own git
    config stays out of it: no signing, no hooks, fixed identity and dates. False without git."""
    if shutil.which("git") is None:
        return False

    def git(*args: str, date: str = "2026-11-02T10:00:00Z") -> None:
        env = {**ek.claude_env(), "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
        subprocess.run(["git", "-c", "user.name=Northwind Dev", "-c", "user.email=dev@example.invalid",
                        "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", "-c", "core.autocrlf=false",
                        "-c", "core.hooksPath=.git/hooks", *args], cwd=cwd, env=env, check=True,
                       capture_output=True, stdin=subprocess.DEVNULL)

    def commit(path: str, text: str, message: str, date: str) -> None:
        (cwd / path).parent.mkdir(parents=True, exist_ok=True)
        (cwd / path).write_text(text, encoding="utf-8")
        git("add", "-A", date=date)
        git("commit", "-q", "--no-verify", "-m", message, date=date)

    try:
        git("init", "-q", "-b", "main")
        git("add", "-A")
        git("commit", "-q", "--no-verify", "-m", "chore: release 1.9.0")
        git("tag", "-a", "v1.9", "-m", "v1.9")
        for day, (path, text, message) in enumerate(STUB_MERGED, start=5):
            commit(path, text, message, f"2026-11-{day:02d}T10:00:00Z")
        branch, path, text, message = STUB_BRANCH
        git("checkout", "-q", "-b", branch)
        commit(path, text, message, "2026-11-12T10:00:00Z")
        git("remote", "add", "origin", "https://github.com/northwind-dev/backoffice.git")
    except (OSError, subprocess.CalledProcessError):
        return False
    return True


def stub_project() -> Path:
    """A fresh copy of `trigger_project/`, the small project every run starts in. It holds the files
    the prompts name: in an empty directory the model looks for them, finds nothing and stops to say
    so, which reads as a skill that did not fire. It is copied out of the repo so the repo's own
    CLAUDE.md and settings don't load, then given a git history (`_git_history`)."""
    cwd = Path(tempfile.gettempdir()) / "asset-evals" / "trigger-project"
    ek.rmtree(cwd)
    shutil.copytree(Path(__file__).resolve().parent / "trigger_project", cwd, dirs_exist_ok=True)
    _git_history(cwd)
    return cwd


def run_one(exe: list[str], prompt: str, plugin_dirs: list[Path], model: str, budget: float,
            names: dict[str, str], keep: Path | None = None) -> tuple[list[str] | None, float, str]:
    """One routing decision. `keep` saves the raw events, to see what a misrouted case did instead."""
    cmd = [*exe, "-p", prompt, "--output-format", "stream-json", "--verbose", "--model", model,
           "--max-turns", str(MAX_TURNS), "--max-budget-usd", f"{budget:.2f}", *ek.ISOLATE,
           "--disallowedTools", "Edit,Write,NotebookEdit,Bash"]
    for d in plugin_dirs:
        cmd += ["--plugin-dir", str(d)]
    events: list[dict] = []
    cwd = stub_project()
    proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", env=ek.claude_env())
    start = time.time()
    try:
        for line in proc.stdout:  # type: ignore[union-attr]
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
            last = events[-1]
            if last.get("type") == "result" or (last.get("type") == "assistant" and _decided(last)):
                break   # routing is settled; stop before a subagent or skill runs up cost
            if time.time() - start > RUN_TIMEOUT_S:
                break
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
    if keep:
        keep.parent.mkdir(parents=True, exist_ok=True)
        keep.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
    inv, cost = routed(events, names)
    if not any(e.get("type") == "result" for e in events):
        est = estimate_usd(events)   # stopped before the CLI reported spend
        cost = est if est is not None else KILLED_RUN_USD
    err = next((str(e.get("result"))[:200] for e in events if e.get("type") == "result" and e.get("is_error")), "")
    return inv, cost, err


def _decided(ev: dict) -> bool:
    """True once an assistant event settles routing: a non-passive tool call. A text block does
    not settle it, since a Skill call may follow in the same message; the result ends that run."""
    return any(c.get("type") == "tool_use" and c.get("name") not in PASSIVE_TOOLS
               for c in (ev.get("message") or {}).get("content") or [])


def run(root: Path, out: Path, plugins: list[str] | None, case_plugins: list[str] | None, model: str,
        repeat: int, cap: float, exe: list[str], match: str | None = None) -> tuple[str, bool, float]:
    ok, why = ek.signed_in(exe)
    if not ok:
        raise SystemExit(f"`claude -p` cannot run here: {why}\nUse `prepare` + subagents instead.")
    prepare(root, out, plugins, case_plugins, 10 ** 6, match)
    for p in out.glob("batch-*.prompt.md"):
        p.unlink()
    data = json.loads((out / "cases.json").read_text(encoding="utf-8"))
    every = ek.plugins(root)
    chosen = plugins or list(every)
    dirs = [every[p] for p in chosen]
    spent = 0.0
    answers = out / "batch-01.answers.jsonl"
    capped = False
    with answers.open("w", encoding="utf-8") as f:
        for case in data["cases"]:
            for n in range(1, (0 if capped else repeat) + 1):
                left = cap - spent
                if left < MIN_RUN_USD:
                    print(f"cap reached after ${spent:.2f}; stopping", file=sys.stderr)
                    capped = True
                    break
                inv, cost, err = run_one(exe, case["prompt"], dirs, model, min(left, 0.25), data["names"],
                                       out / "streams" / (case["id"].replace("/", "__") + (f"__{n}" if repeat > 1 else "") + ".jsonl"))
                spent += cost
                if inv is None:
                    print(f"{case['id']}: no answer {err}", file=sys.stderr)
                    continue
                skills = [i.split(":", 1)[1] for i in inv if not i.startswith("agent")]
                agents = [i.split(":", 1)[1] for i in inv if i.startswith("agent")]
                f.write(json.dumps({"id": case["id"], "skills": skills, "agents": agents}) + "\n")
                f.flush()   # a run stopped part-way keeps its answers: `judge OUT` scores them
    text, ok = judge_dir(out, f"headless {model}, x{repeat}, ${spent:.2f}")
    return text, ok, spent


# --------------------------------------------------------------------------- selfcheck
def selfcheck(root: Path) -> list[str]:
    fails = []
    names = {"skill a:one": "skill:a:one", "skill a:two": "skill:a:two", "agent a:helper": "agent:a:helper"}
    case = {"id": "a/x", "plugin": "a", "prompt": "p", "expect": ["skill:a:one"], "reject": ["skill:a:two"]}
    for inv, want in ((["skill:a:one"], True), ([], False), (["skill:a:one", "skill:a:two"], False),
                      (["agent:a:helper"], False), (["skill:a:one", "agent:a:helper"], True)):
        if judge_case(case, inv)[0] is not want:
            fails.append(f"judge_case({inv}) != {want}")
    alt = {**case, "accept": ["agent:a:helper"]}
    for inv, want in ((["agent:a:helper"], True), (["skill:a:one"], True), ([], False),
                      (["agent:a:helper", "skill:a:two"], False)):
        if judge_case(alt, inv)[0] is not want:
            fails.append(f"judge_case(accept, {inv}) != {want}")
    if to_ids({"skills": ["one", "a:two"], "agents": ["helper"]}, names) != (
            ["skill:a:one", "skill:a:two", "agent:a:helper"], []):
        fails.append("to_ids does not resolve bare and qualified names")
    tool = lambda name, **inp: {"type": "tool_use", "name": name, "input": inp}  # noqa: E731
    msg = lambda *content: {"type": "assistant", "message": {"content": list(content)}}  # noqa: E731
    part = lambda mid, block: {"type": "assistant", "message": {"id": mid, "content": [block]}}  # noqa: E731
    streams = [
        ([{"type": "system"}, msg(tool("Skill", skill="a:one")), {"type": "result", "total_cost_usd": 0.01}],
         ["skill:a:one"]),
        ([msg({"type": "text", "text": "hi"}), msg(tool("Skill", skill="a:one"))], []),
        ([msg(tool("ToolSearch", query="x")), msg(tool("Agent", subagent_type="a:helper"))], ["agent:a:helper"]),
        ([msg(tool("Bash", command="x")), msg(tool("Skill", skill="a:one"))], []),
        ([msg(tool("Glob", pattern="x")), msg(tool("Skill", skill="a:one"))], ["skill:a:one"]),
        ([msg(tool("Skill", skill="one"), tool("Task", subagent_type="helper"))], ["skill:a:one", "agent:a:helper"]),
        ([{"type": "system"}, {"type": "result", "is_error": True}], None),
        # the 2.1.292 shape: one block per event, a thinking block first, sharing the message id
        ([part("m1", {"type": "thinking", "thinking": ""}), part("m1", tool("Skill", skill="a:one"))],
         ["skill:a:one"]),
        ([part("m1", {"type": "text", "text": "Let me load it."}), part("m1", tool("Skill", skill="a:one"))],
         ["skill:a:one"]),
        ([part("m1", {"type": "text", "text": "Done."}), part("m2", tool("Skill", skill="a:one"))], []),
    ]
    for events, want in streams:
        got, _ = routed(events, names)
        if got != want:
            fails.append(f"routed() gave {got}, want {want}")
    usage = {"input_tokens": 1000, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 1_000_000,
             "output_tokens": 0}
    ev = {"type": "assistant", "message": {"id": "m1", "model": "claude-sonnet-5-5", "usage": usage, "content": []}}
    est = estimate_usd([{"type": "system", "message": "plain text"}, ev, ev])
    if est is None or abs(est - (1000 * 3.0 + 1_000_000 * 0.3) / 1e6) > 1e-9:
        fails.append(f"estimate_usd() gave {est}; want one sonnet message at ceiling rates")
    rows, tally = score([case], {"a/x": [["skill:a:one"], ["skill:a:two"]]})
    if rows[0]["passed"] or rows[0]["rate"] != "1/2" or tally["skill:a:one"]["hit"] != 1:
        fails.append("score() mishandles repeats")
    rows, tally = score([case, {**case, "id": "a/y"}], {"a/x": [["skill:a:one"]]})
    if "1/1 cases passed. 1 more got no answer" not in report(rows, tally, [], "x"):
        fails.append("report() counts a case that never ran as a failure")
    _, problems = load_cases(root)
    fails += problems
    return fails


# --------------------------------------------------------------------------- cli
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["lint", "coverage", "listing", "prepare", "judge", "run", "selfcheck"])
    ap.add_argument("dir", nargs="?", help="results directory (judge)")
    ap.add_argument("--root", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--plugins", help="plugins whose assets the listing holds (default: all)")
    ap.add_argument("--cases", help="plugins whose cases run (default: all)")
    ap.add_argument("--match", help="regex over case ids (`plugin/id`): run only the matching cases")
    ap.add_argument("--batch", type=int, default=25)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--cap-usd", type=float, default=2.0)
    ap.add_argument("--claude")
    a = ap.parse_args()
    root = a.root.resolve() if a.root else ek.repo_root()
    split = lambda s: [x.strip() for x in s.split(",") if x.strip()] if s else None  # noqa: E731

    if a.cmd in ("lint", "selfcheck"):
        fails = selfcheck(root) if a.cmd == "selfcheck" else load_cases(root)[1]
        for f in fails:
            print(f"FAIL {f}")
        cases = load_cases(root)[0]
        print(f"{'selfcheck' if a.cmd == 'selfcheck' else 'lint'}: {len(cases)} cases, "
              f"{len(fails)} problem(s)")
        return 1 if fails else 0
    if a.cmd == "coverage":
        cases, _ = load_cases(root)
        rows = coverage(root, cases)
        bare = [r for r in rows if not r[1]]
        no_neg = [r for r in rows if r[1] and not r[2]]
        print(f"{len(rows) - len(bare)}/{len(rows)} skills and agents have a should-fire case; "
              f"{len(no_neg)} of those have no should-not-fire case.")
        for aid, _, _ in bare:
            print(f"  no cases: {aid}")
        for aid, _, _ in no_neg:
            print(f"  no negative: {aid}")
        return 0
    if a.cmd == "listing":
        text, _ = listing(root, split(a.plugins))
        print(text)
        print(f"({len(text):,} chars)", file=sys.stderr)
        return 0
    if a.cmd == "prepare":
        out = a.out or ek.SCRATCH / "triggers"
        prompts = prepare(root, out, split(a.plugins), split(a.cases), a.batch, a.match)
        print(f"{len(prompts)} batch prompt(s) in {out}. Give each file's whole text to its own subagent on "
              f"the model under test, then run: trigger_eval.py judge {out} --model <model>")
        for p in prompts:
            print(p)
        return 0
    if a.cmd == "judge":
        out = Path(a.dir or (a.out or ek.SCRATCH / "triggers"))
        text, ok = judge_dir(out, f"simulated {a.model}")
        print(text)
        return 0 if ok else 1
    if a.cmd == "run":
        out = a.out or ek.SCRATCH / "triggers-headless"
        text, ok, _ = run(root, out, split(a.plugins), split(a.cases), a.model, a.repeat, a.cap_usd,
                          ek.find_claude(a.claude), a.match)
        print(text)
        return 0 if ok else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

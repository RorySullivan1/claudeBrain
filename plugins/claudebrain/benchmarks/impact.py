#!/usr/bin/env python3
"""Measure what the claudebrain plugin costs and what it buys, hook by hook.

    python3 plugins/claudebrain/benchmarks/impact.py            # markdown report
    python3 plugins/claudebrain/benchmarks/impact.py --json     # machine-readable
    python3 plugins/claudebrain/benchmarks/impact.py --check    # exit 1 if an effect regressed

Every number comes from running the real hook scripts the way the harness does: the command
and args from `hooks/hooks.json`, a JSON payload on stdin, CLAUDE_PROJECT_DIR set to a planted
project. Nothing is mocked, so a hook that is slow or wrong here is slow or wrong in a session.

Four questions, one section each:

1. Cost    — wall-clock per hook call (median of --repeat runs), in a bare project and in one
             that has adopted everything (memory, context notes, catalog, spend log).
2. Context — tokens each hook puts into the model's context (stdout, additionalContext,
             reason). SessionStart output is paid once per session and again per compaction.
3. Effect  — tokens the guards save: the Bash output filter on long outputs (and whether the
             harness would accept its rewrite: it must keep Bash's output shape), and the Read
             guard on a large text file (and that it leaves binary files alone).
4. Scaling — spend_record's time per Stop as the transcript grows. It runs every turn, so a
             per-call cost that grows with the transcript makes a session quadratic.

Token counts use ~4 chars/token, like the token-optimizer's estimator: an order of magnitude,
not a bill. Latency includes interpreter start-up, because the harness pays that too.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
HOOKS_JSON = PLUGIN / "hooks" / "hooks.json"
SESSION = "bench-session"


def tok(chars: int) -> int:
    return round(chars / 4)


# --------------------------------------------------------------------------- fixtures
def bare_project(tmp: Path) -> Path:
    root = tmp / "bare"
    (root / ".git").mkdir(parents=True)
    return root


def adopted_project(tmp: Path) -> Path:
    """A project that has adopted every claudebrain feature, at realistic sizes."""
    root = tmp / "adopted"
    (root / ".git").mkdir(parents=True)
    c = root / ".claude"
    mem = c / "memory"
    (mem / "sessions").mkdir(parents=True)
    index = ["# MEMORY INDEX", "", "## State"] + [f"- state line {i} about the current build" for i in range(8)]
    index += ["", "## Decisions"] + [f"- {i}. decided to keep approach {i} because of reason {i}" for i in range(40)]
    index += ["", "## Threads"] + [f"- open thread {i}" for i in range(6)] + ["", "## Log"]
    index += [f"- 2026-12-{i % 28 + 1:02d} sessions/2026-12-{i % 28 + 1:02d}-log-{i}.md" for i in range(15)]
    (mem / "INDEX.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    for i in range(30):
        (mem / "sessions" / f"2026-12-{i % 28 + 1:02d}-1200-log-{i}.md").write_text(
            f"# log {i}\n\n**Goal:** goal {i}\n\n## What happened\n- did thing {i}\n", encoding="utf-8")
    notes = c / "context" / "notes"
    notes.mkdir(parents=True)
    for i in range(25):
        (notes / f"note-{i}.md").write_text(f"# Note {i}\ntype: concept\n\nbody {i}\n", encoding="utf-8")
    sys.path.insert(0, str(PLUGIN / "skills" / "knowledge-router" / "scripts"))
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(root))
    subprocess.run([sys.executable, str(PLUGIN / "skills/knowledge-router/scripts/context.py"), "reindex"],
                   env=env, capture_output=True, check=True)
    for layer in ("skills/demo", "agents", "commands"):
        (c / layer).mkdir(parents=True)
    (c / "skills/demo/SKILL.md").write_text("---\nname: demo\ndescription: a demo skill\n---\nbody\n")
    (c / "agents/helper.md").write_text("---\nname: helper\ndescription: a helper agent\n---\nbody\n")
    subprocess.run([sys.executable, str(PLUGIN / "hooks/catalog.py")], env=env, capture_output=True, check=True)
    (c / "spend").mkdir()
    return root


def transcript(path: Path, turns: int) -> Path:
    """A main-session log shaped like Claude Code's: prompt, tool call, tool result, answer."""
    lines = []
    ts = "2026-12-18T10:00:00Z"
    for i in range(turns):
        lines.append({"type": "user", "sessionId": SESSION, "uuid": f"u{i}", "timestamp": ts,
                      "message": {"role": "user", "content": f"prompt number {i}: please fix the thing"}})
        usage = {"input_tokens": 12, "cache_creation_input_tokens": 400, "cache_read_input_tokens": 20000 + i,
                 "output_tokens": 150}
        lines.append({"type": "assistant", "sessionId": SESSION, "timestamp": ts,
                      "message": {"id": f"m{i}a", "model": "claude-sonnet-4-5", "usage": usage,
                                  "content": [{"type": "tool_use", "id": f"t{i}", "name": "Bash",
                                               "input": {"command": "ls"}}]}})
        lines.append({"type": "user", "sessionId": SESSION, "timestamp": ts,
                      "message": {"role": "user", "content": [
                          {"type": "tool_result", "tool_use_id": f"t{i}", "content": "x" * 2000}]}})
        lines.append({"type": "assistant", "sessionId": SESSION, "timestamp": ts,
                      "message": {"id": f"m{i}b", "model": "claude-sonnet-4-5", "usage": usage,
                                  "content": [{"type": "text", "text": "done " * 40}]}})
    path.write_text("".join(json.dumps(d) + "\n" for d in lines), encoding="utf-8")
    return path


# --------------------------------------------------------------------------- running hooks
def hook_entries() -> list[dict]:
    """Every command hook in hooks.json, as the harness would run it: exec form (command +
    args) or a shell-form string, with ${CLAUDE_PLUGIN_ROOT} substituted."""
    out = []
    for event, groups in json.loads(HOOKS_JSON.read_text())["hooks"].items():
        for g in groups:
            for h in g["hooks"]:
                sub = lambda x: x.replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))
                if h.get("args"):
                    cmd = [sub(h["command"]), *map(sub, h["args"])]
                    words = cmd[1:]
                else:
                    cmd = sub(h["command"])
                    words = [w for w in cmd.split() if w.endswith(".py")]
                    words += cmd.split()[cmd.split().index(words[0]) + 1:] if words else []
                script = Path(words[0]).stem if words else cmd
                out.append({"event": event, "matcher": g.get("matcher", ""), "cmd": cmd,
                            "script": Path(words[0]).name if words else "",
                            "timeout": h.get("timeout", 60),
                            "name": script + (f" {words[1]}" if len(words) > 1 else "")})
    return out


def run(args, payload: dict, root: Path, timeout: float = 60) -> tuple[float, subprocess.CompletedProcess]:
    """args: a shell string (run with sh -c, as shell-form hooks are), a full argv whose first
    word is not a .py file, or a script plus its arguments (run with this interpreter)."""
    if isinstance(args, str):
        argv = ["sh", "-c", args]
    elif str(args[0]).endswith(".py"):
        argv = [sys.executable, *args]
    else:
        argv = list(args)
    t0 = time.perf_counter()
    p = subprocess.run(argv, input=json.dumps(payload), capture_output=True, text=True,
                       env=dict(os.environ, CLAUDE_PROJECT_DIR=str(root)), timeout=timeout)
    return (time.perf_counter() - t0) * 1000, p


def timed(args, payload, root, repeat) -> tuple[float, subprocess.CompletedProcess]:
    times, last = [], None
    for _ in range(repeat):
        ms, last = run(args, payload, root)
        times.append(ms)
    return statistics.median(times), last


def context_chars(event: str, stdout: str) -> int:
    """What reaches the model: plain stdout on SessionStart/UserPromptSubmit/PreCompact, else
    the JSON fields the harness injects."""
    s = stdout.strip()
    if not s:
        return 0
    try:
        d = json.loads(s)
    except ValueError:
        return len(s) if event in ("SessionStart", "UserPromptSubmit", "PreCompact") else 0
    if not isinstance(d, dict):
        return 0
    hso = d.get("hookSpecificOutput") or {}
    return len(hso.get("additionalContext") or "") + len(d.get("reason") or "")


def payload_for(e: dict, tmp: Path, root: Path) -> dict:
    base = {"session_id": SESSION, "transcript_path": str(tmp / "t-small.jsonl"), "cwd": str(root),
            "hook_event_name": e["event"]}
    ev, script = e["event"], e["script"]
    if ev == "SessionStart":
        return dict(base, source="startup")
    if ev == "UserPromptSubmit":
        return dict(base, prompt="continue where we left off")
    if ev == "PreToolUse":
        return dict(base, tool_name="Read", tool_input={"file_path": str(tmp / "big.txt")})
    if ev == "PostToolUse" and script == "post_bash_filter.py":
        return dict(base, tool_name="Bash", tool_input={"command": "seq 1 3000"},
                    tool_response=bash_response("\n".join(map(str, range(1, 3001)))))
    if ev == "PostToolUse" and script == "catalog.py":
        return dict(base, tool_name="Write", tool_input={"file_path": str(root / ".claude/agents/helper.md")})
    if ev == "PostToolUse":
        return dict(base, tool_name="ExitPlanMode", tool_input={"plan": "do it"})
    if ev == "PreCompact":
        return dict(base, trigger="auto")
    if ev == "SubagentStop":
        return dict(base, agent_id="none", stop_hook_active=False)
    return dict(base, stop_hook_active=False)


def bash_response(stdout: str, stderr: str = "") -> dict:
    return {"stdout": stdout, "stderr": stderr, "interrupted": False, "isImage": False}


# --------------------------------------------------------------------------- sections
def section_cost(tmp: Path, repeat: int) -> list[dict]:
    rows = []
    bare, adopted = bare_project(tmp), adopted_project(tmp)
    (tmp / "big.txt").write_text("".join(f"line {i} " + "y" * 60 + "\n" for i in range(4000)))
    transcript(tmp / "t-small.jsonl", 20)
    for e in hook_entries():
        row = {"event": e["event"], "hook": e["name"], "timeout_s": e["timeout"]}
        for label, root in (("bare", bare), ("adopted", adopted)):
            ms, p = timed(e["cmd"], payload_for(e, tmp, root), root, repeat)
            row[f"{label}_ms"] = round(ms, 1)
            row[f"{label}_ctx_tok"] = tok(context_chars(e["event"], p.stdout))
            row[f"{label}_exit"] = p.returncode
            if e["event"] == "Stop" and '"decision": "block"' in p.stdout:
                row[f"{label}_blocks"] = True
        rows.append(row)
    return rows


def bash_effect(lines: int, width: int = 20) -> dict:
    text = "\n".join(f"{i:>{width}}" for i in range(lines))
    resp = bash_response(text)
    _, p = run([str(PLUGIN / "hooks" / "post_bash_filter.py")],
               {"tool_name": "Bash", "tool_input": {"command": "x"}, "tool_response": resp}, PLUGIN)
    before = len(text)
    row = {"lines": lines, "before_tok": tok(before)}
    if not p.stdout.strip():
        return dict(row, rewrite="none", accepted=True, after_tok=tok(before), saved_tok=0)
    out = json.loads(p.stdout)["hookSpecificOutput"]["updatedToolOutput"]
    # The harness keeps the original output unless the rewrite has the tool's own shape.
    accepted = isinstance(out, dict) and set(resp) <= set(out) and all(
        isinstance(out[k], type(resp[k])) for k in resp)
    after = len(out["stdout"]) + len(out.get("stderr") or "") if isinstance(out, dict) else len(out)
    effective = after if accepted else before
    return dict(row, rewrite="dict" if isinstance(out, dict) else type(out).__name__, accepted=accepted,
                after_tok=tok(effective), saved_tok=tok(before - effective))


def read_effect(tmp: Path, root: Path) -> list[dict]:
    rows = []
    text = tmp / "big-text.log"
    text.write_text("".join(f"{i} " + "z" * 70 + "\n" for i in range(5000)))
    png = tmp / "shot.png"
    png.write_bytes(b"\x89PNG\r\n\x1a\n" + bytes((i * 37 + 11) % 256 for i in range(600_000)))
    src = root / "src"
    src.mkdir(exist_ok=True)
    golden = src / "golden.py"
    golden.write_text(text.read_text())
    lib = root / "lib"
    lib.mkdir(exist_ok=True)
    lib_golden = lib / "golden.py"
    lib_golden.write_text(text.read_text())
    cfg = root / ".claude" / "claudebrain.json"
    cfg.write_text(json.dumps({"read_guard": {"exempt_dirs": ["src", "lib"]}}))
    for label, f, want_cap in (("large text log", text, True), ("600 KB PNG", png, False),
                               ("src/ (exempt by default)", golden, False),
                               ("lib/ (exempt via .claude/claudebrain.json)", lib_golden, False)):
        _, p = run([str(PLUGIN / "hooks" / "pre_read_guard.py")],
                   {"tool_name": "Read", "tool_input": {"file_path": str(f)}}, root)
        capped = bool(p.stdout.strip())
        size = f.stat().st_size
        saved = 0
        if capped:
            lim = json.loads(p.stdout)["hookSpecificOutput"]["updatedInput"]["limit"]
            kept = sum(len(ln) for ln in f.read_text(errors="replace").splitlines(True)[:lim])
            saved = tok(size - kept)
        rows.append({"file": label, "size_kb": size // 1024, "capped": capped, "should_cap": want_cap,
                     "saved_tok": saved, "ok": capped == want_cap})
    cfg.unlink()
    return rows


def section_scaling(tmp: Path, sizes: list[int]) -> list[dict]:
    rows = []
    root = tmp / "spendproj"
    (root / ".claude" / "spend").mkdir(parents=True)
    hook = str(PLUGIN / "hooks" / "spend_record.py")
    for n in sizes:
        t = transcript(tmp / f"t-{n}.jsonl", n)
        payload = {"session_id": SESSION, "transcript_path": str(t), "hook_event_name": "Stop"}
        cold, _ = run([hook], payload, root)
        warm, _ = timed([hook], payload, root, 3)       # nothing new since the last Stop
        with t.open("a", encoding="utf-8") as fh:        # one more turn, then Stop again
            transcript(tmp / "one.jsonl", 1)
            fh.write((tmp / "one.jsonl").read_text().replace('"u0"', f'"u{n}"')
                     .replace('"m0a"', f'"m{n}a"').replace('"m0b"', f'"m{n}b"').replace('"t0"', f'"t{n}"'))
        nxt, _ = run([hook], payload, root)
        end, _ = run([hook], dict(payload, hook_event_name="SessionEnd"), root)   # always records
        rows.append({"turns": n, "transcript_mb": round(t.stat().st_size / 1e6, 2), "cold_ms": round(cold),
                     "warm_ms": round(warm), "next_turn_ms": round(nxt), "session_end_ms": round(end)})
        log = root / ".claude" / "spend" / "log.jsonl"
        rec = json.loads(log.read_text().splitlines()[0])
        rows[-1]["calls_logged"] = rec.get("calls")
    return rows


# --------------------------------------------------------------------------- report
def markdown(r: dict) -> str:
    out = ["# claudebrain impact", ""]
    out += ["## 1–2. Cost and context per hook call", "",
            "| event | hook | bare ms | adopted ms | context tok (adopted) | note |", "|---|---|--:|--:|--:|---|"]
    for x in r["cost"]:
        note = "blocks the turn once" if x.get("adopted_blocks") else ""
        if x["bare_exit"] or x["adopted_exit"]:
            note = f"exit {x['bare_exit']}/{x['adopted_exit']}"
        out.append(f"| {x['event']} | {x['hook']} | {x['bare_ms']} | {x['adopted_ms']} | {x['adopted_ctx_tok']} | {note} |")
    s = r["summary"]
    out += ["", f"- Session start: **{s['start_ms']} ms** of hooks, **{s['start_ctx_tok']} tokens** into context "
            f"(paid again after each compaction).",
            f"- Every prompt: **{s['per_prompt_ms']} ms** (UserPromptSubmit + Stop hooks).",
            f"- Every tool call: **{s['per_bash_ms']} ms** per Bash, **{s['per_read_ms']} ms** per Read, "
            f"**{s['per_edit_ms']} ms** per Edit/Write.", ""]
    out += ["## 3. Effect: Bash output filter", "",
            "| output lines | tokens before | rewrite | accepted by harness | tokens after | saved |",
            "|--:|--:|---|---|--:|--:|"]
    for x in r["bash"]:
        out.append(f"| {x['lines']} | {x['before_tok']} | {x['rewrite']} | {x['accepted']} | {x['after_tok']} | {x['saved_tok']} |")
    out += ["", "## 3. Effect: Read guard", "", "| file | KB | capped | should cap | tokens saved |", "|---|--:|---|---|--:|"]
    for x in r["read"]:
        out.append(f"| {x['file']} | {x['size_kb']} | {x['capped']} | {x['should_cap']} | {x['saved_tok']} |")
    out += ["", "## 4. Scaling: spend_record per Stop", "",
            "| turns | transcript MB | first Stop ms | unchanged Stop ms | next-turn Stop ms | SessionEnd ms |",
            "|--:|--:|--:|--:|--:|--:|"]
    for x in r["scaling"]:
        out.append(f"| {x['turns']} | {x['transcript_mb']} | {x['cold_ms']} | {x['warm_ms']} | {x['next_turn_ms']} "
                   f"| {x['session_end_ms']} |")
    if r.get("problems"):
        out += ["", "## Problems", ""] + [f"- {p}" for p in r["problems"]]
    return "\n".join(out) + "\n"


def summarize(cost: list[dict]) -> dict:
    def ms(event, hook=None):
        return round(sum(x["adopted_ms"] for x in cost if x["event"] == event and (hook is None or hook in x["hook"])))
    return {"start_ms": ms("SessionStart"),
            "start_ctx_tok": sum(x["adopted_ctx_tok"] for x in cost if x["event"] == "SessionStart"),
            "per_prompt_ms": ms("UserPromptSubmit") + ms("Stop"),
            "per_bash_ms": ms("PostToolUse", "post_bash_filter"),
            "per_read_ms": ms("PreToolUse", "pre_read_guard"),
            "per_edit_ms": ms("PostToolUse", "catalog")}


def problems(r: dict) -> list[str]:
    out = []
    for x in r["bash"]:
        if x["lines"] >= 1000 and not (x["accepted"] and x["saved_tok"] > 0):
            out.append(f"Bash filter saves nothing on {x['lines']} lines (rewrite {x['rewrite']}, accepted={x['accepted']})")
    for x in r["read"]:
        if not x["ok"]:
            out.append(f"Read guard on {x['file']}: capped={x['capped']}, should be {x['should_cap']}")
    sc = r["scaling"]
    if len(sc) >= 2 and sc[-1]["next_turn_ms"] > 4 * max(sc[0]["next_turn_ms"], 50):
        out.append(f"spend_record per-turn time grows with the transcript: "
                   f"{sc[0]['next_turn_ms']} ms at {sc[0]['turns']} turns -> {sc[-1]['next_turn_ms']} ms at {sc[-1]['turns']}")
    for x in sc:
        if x["calls_logged"] != 2 * (x["turns"] + 1):
            out.append(f"spend_record logged {x['calls_logged']} calls for {x['turns'] + 1} turns (want {2 * (x['turns'] + 1)})")
    for x in r["cost"]:
        # Hooks that serve project state must say nothing until the project adopts it. The
        # tool-call guards (Read cap, plan nudge) act on the call itself, so they are exempt.
        if x["bare_ctx_tok"] and x["event"] not in ("PreToolUse", "PostToolUse"):
            out.append(f"{x['event']} {x['hook']} adds {x['bare_ctx_tok']} tokens in a project that adopted nothing")
        if x["bare_exit"] or x["adopted_exit"]:
            out.append(f"{x['event']} {x['hook']} exits non-zero")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--check", action="store_true", help="exit 1 if any effect regressed")
    ap.add_argument("--repeat", type=int, default=5)
    ap.add_argument("--sizes", default="200,1000,4000", help="transcript sizes (turns) for the scaling test")
    a = ap.parse_args(argv)
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        r = {"cost": section_cost(tmp, a.repeat)}
        r["summary"] = summarize(r["cost"])
        r["bash"] = [bash_effect(n) for n in (50, 1000, 5000)]
        r["read"] = read_effect(tmp, tmp / "adopted")
        r["scaling"] = section_scaling(tmp, [int(s) for s in a.sizes.split(",")])
    r["problems"] = problems(r)
    print(json.dumps(r, indent=2) if a.json else markdown(r))
    return 1 if a.check and r["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

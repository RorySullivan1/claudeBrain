"""A stand-in for `claude -p`, so the headless plumbing can be tested with no model and no login.

Behaviour comes from environment variables, and every call's argv is appended to $FAKE_CLAUDE_LOG:
  FAKE_CLAUDE_SIGNED_OUT=1   answer like a CLI that is not signed in
  FAKE_CLAUDE_ROUTES=FILE    JSON {prompt: ["skill plugin:name" | "agent plugin:name", ...]}: in
                             stream-json mode, call those via the Skill / Agent tools, else answer text
  FAKE_CLAUDE_REPORT=FILE    in json mode, return this file's text as the result
  FAKE_CLAUDE_OVERLAY=DIR    in json mode, copy this directory over the working directory first
"""
import json
import os
import shutil
import sys
from pathlib import Path

argv = sys.argv[1:]
if os.environ.get("FAKE_CLAUDE_LOG"):
    with open(os.environ["FAKE_CLAUDE_LOG"], "a", encoding="utf-8") as f:
        f.write(json.dumps({"argv": argv, "cwd": os.getcwd(), "gh_token": os.environ.get("GH_TOKEN", ""),
                            "pip_offline": os.environ.get("PIP_NO_INDEX", "")}) + "\n")
if argv[:1] == ["--version"]:
    print("0.0.0 (fake)")
    sys.exit(0)
prompt = argv[argv.index("-p") + 1] if "-p" in argv else ""
fmt = argv[argv.index("--output-format") + 1] if "--output-format" in argv else "text"


def emit(ev):
    print(json.dumps(ev), flush=True)


if os.environ.get("FAKE_CLAUDE_SIGNED_OUT"):
    emit({"type": "result", "is_error": True, "result": "Not logged in · Please run /login"})
    sys.exit(1)
if prompt == "Reply with the single word OK.":
    emit({"type": "result", "is_error": False, "result": "OK", "total_cost_usd": 0.0001})
    sys.exit(0)
if fmt == "stream-json":
    routes = json.loads(Path(os.environ["FAKE_CLAUDE_ROUTES"]).read_text()) if os.environ.get("FAKE_CLAUDE_ROUTES") else {}
    emit({"type": "system", "subtype": "init"})
    calls = []
    for target in routes.get(prompt, []):
        kind, name = target.split(" ", 1)
        calls.append({"type": "tool_use", "name": "Skill" if kind == "skill" else "Agent",
                      "input": {"skill": name} if kind == "skill" else {"subagent_type": name, "prompt": "x"}})
    usage = {"input_tokens": 100, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 30000,
             "output_tokens": 50}
    emit({"type": "assistant", "message": {"id": "msg_fake", "model": "claude-sonnet-5-5", "usage": usage,
                                           "content": calls or [{"type": "text", "text": "Sure."}]}})
    if calls:   # a real CLI would now run the skill or subagent: the runner must stop it here
        import time
        time.sleep(30)
    emit({"type": "result", "is_error": False, "result": "", "total_cost_usd": 0.001})
    sys.exit(0)
if os.environ.get("FAKE_CLAUDE_OVERLAY"):
    shutil.copytree(os.environ["FAKE_CLAUDE_OVERLAY"], os.getcwd(), dirs_exist_ok=True)
report = Path(os.environ["FAKE_CLAUDE_REPORT"]).read_text(encoding="utf-8") if os.environ.get("FAKE_CLAUDE_REPORT") else ""
emit({"type": "result", "is_error": False, "result": report, "total_cost_usd": 0.002})

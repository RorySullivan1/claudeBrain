"""Shared helpers for trigger_eval.py and agent_eval.py: find the plugins, read their assets.

Stdlib only. The frontmatter parser and the listing format come from this plugin's own
`hooks/asset_integrity.py`, so the evals read an asset exactly as the integrity guard does.
"""
from __future__ import annotations

import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hooks"))
import asset_integrity as ai  # noqa: E402

EVAL_DIR = "evals"                      # plugins/<p>/evals/
TRIGGERS = "triggers.jsonl"             # plugins/<p>/evals/triggers.jsonl
AGENT_CASES = "agents"                  # plugins/<p>/evals/agents/<case>/case.json
SCRATCH = Path(os.environ.get("ASSET_EVAL_DIR") or Path(tempfile.gettempdir()) / "asset-evals")
# The calling session's identity and effort: a child that inherits them reports this session's id,
# or runs at this session's effort, which changes what is being measured. Auth and provider
# variables (ANTHROPIC_*, CLAUDE_CONFIG_DIR, CLAUDE_CODE_USE_*) pass through.
SCRUB_ENV = {"CLAUDECODE", "CLAUDE_PID", "CLAUDE_EFFORT", "CLAUDE_CODE_EFFORT_LEVEL", "CLAUDE_CODE_SESSION_ID",
             "CLAUDE_CODE_REMOTE_SESSION_ID", "CLAUDE_CODE_HOST_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION",
             "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN",
             "CLAUDE_PROJECT_DIR"}
# No run may act on GitHub as you: a bad token overrides the `gh` sign-in, and git never prompts.
NO_GITHUB = {"GH_TOKEN": "asset-eval-no-access", "GITHUB_TOKEN": "asset-eval-no-access",
             "GH_PROMPT_DISABLED": "1", "GIT_TERMINAL_PROMPT": "0"}
# No run may install software: an agent missing a package built itself a venv and downloaded three
# from PyPI (quant-developer, 2026-12-20). Offline flags make that fail, so the gap is reported.
NO_INSTALL = {"PIP_NO_INDEX": "1", "UV_OFFLINE": "1", "NPM_CONFIG_OFFLINE": "true"}
# One run ends in seconds, so it gains nothing from the 1-hour prompt cache, whose writes cost more.
CACHE = {"FORCE_PROMPT_CACHING_5M": "1"}
# Every nested run: only the plugins under test (your MCP servers and connectors stay out, so an
# agent can't reach them and the tool list is the same on every machine), and no saved session
# (a saved one would land in the logs the spend audit reads).
ISOLATE = ["--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence"]

for _stream in (sys.stdout, sys.stderr):   # Windows pipes default to cp1252, which mangles or rejects non-ASCII
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def rmtree(path: Path) -> None:
    """Remove a directory that may hold a git repository. On Windows git's object files are
    read-only, and `shutil.rmtree` stops at the first one, leaving the old repository behind."""
    def unlock(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    if Path(path).exists():
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=unlock)
        else:
            shutil.rmtree(path, onerror=unlock)


def repo_root(start: Path | None = None) -> Path:
    """The marketplace root: the nearest ancestor holding `.claude-plugin/marketplace.json`."""
    here = (start or Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())).resolve()
    for d in (here, *here.parents):
        if (d / ".claude-plugin" / "marketplace.json").is_file():
            return d
    raise SystemExit(f"no .claude-plugin/marketplace.json at or above {here}; pass --root")


def plugins(root: Path) -> dict[str, Path]:
    """{plugin name: dir} for every plugin of the marketplace at `root`."""
    found: dict[str, Path] = {}
    for market in ai.marketplaces(root).values():
        found.update(market)
    return dict(sorted(found.items()))


def manifest(plugin_dir: Path) -> dict:
    try:
        return json.loads((plugin_dir / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def dependencies(plugin_dir: Path, every: dict[str, Path]) -> list[str]:
    """The plugin's `dependencies`, transitively, that this marketplace holds."""
    out, todo = [], [plugin_dir]
    while todo:
        for dep in manifest(todo.pop()).get("dependencies") or []:
            name = dep if isinstance(dep, str) else (dep or {}).get("name", "")
            name = name.split("@")[0]
            if name in every and name not in out:
                out.append(name)
                todo.append(every[name])
    return out


def assets(plugin: str, plugin_dir: Path) -> dict[str, dict]:
    """{asset id: info} for the plugin's skills, agents and commands. Ids are `skill:<plugin>:<name>`,
    `agent:<plugin>:<name>`, `command:<plugin>:<name>`; info holds name, description, listed
    (False for disable-model-invocation), model and tools (agents), path and frontmatter."""
    out: dict[str, dict] = {}
    for kind, paths in (("skill", sorted(plugin_dir.glob("skills/*/SKILL.md"))),
                        ("agent", sorted(plugin_dir.glob("agents/*.md"))),
                        ("command", sorted(plugin_dir.glob("commands/*.md")))):
        for path in paths:
            fm = ai.frontmatter(ai.read(path) or "") or {}
            name = fm.get("name") or (path.parent.name if kind == "skill" else path.stem)
            out[f"{kind}:{plugin}:{name}"] = {
                "kind": kind, "plugin": plugin, "name": name, "path": path, "fm": fm,
                "description": ai.listing_entry(fm),
                "listed": fm.get("disable-model-invocation", "").lower() != "true",
                "model": fm.get("model", ""), "tools": fm.get("tools", ""),
            }
    return out


def all_assets(root: Path, only: list[str] | None = None) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for name, d in plugins(root).items():
        if only is None or name in only:
            out.update(assets(name, d))
    return out


def resolve(ref: str, plugin: str) -> str:
    """`skill:x` in plugin p's file -> `skill:p:x`; a full id passes through."""
    kind, _, rest = ref.partition(":")
    return f"{kind}:{rest}" if ":" in rest else f"{kind}:{plugin}:{rest}"


def agent_body(path: Path) -> str:
    """An agent file's system prompt: everything after its frontmatter."""
    text = ai.read(path) or ""
    m = ai.FM_RE.match(text)
    return text[m.end():].strip() if m else text.strip()


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError as e:
                raise SystemExit(f"{path}:{n}: not JSON ({e})")
    return rows


def append_jsonl(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def find_claude(explicit: str | None = None) -> list[str]:
    """The command that starts the CLI, as an argv prefix: `--claude` (a path, or a command line
    such as "python3 fake_claude.py"), else $CLAUDE_BIN, else `claude` on PATH."""
    explicit = explicit or os.environ.get("CLAUDE_BIN")
    if explicit:
        if Path(explicit).is_file():
            return [explicit]
        if os.name == "nt":   # Windows: split like cmd.exe, then drop the quotes it keeps
            return [t[1:-1] if len(t) > 1 and t[0] == t[-1] == '"' else t for t in shlex.split(explicit, posix=False)]
        return shlex.split(explicit)
    exe = shutil.which("claude")
    if not exe:
        raise SystemExit("no `claude` on PATH; install Claude Code, pass --claude, or use the in-session "
                         "`prepare` mode")
    return [exe]


def claude_env() -> dict:
    """The environment for a nested `claude -p`: this session's identity scrubbed (CLAUDECODE
    unset lets the CLI nest), GitHub access and package installs removed."""
    return {**{k: v for k, v in os.environ.items() if k not in SCRUB_ENV}, **NO_GITHUB, **NO_INSTALL, **CACHE}


def signed_in(exe: list[str]) -> tuple[bool, str]:
    """Can this machine run `claude -p` at all? (False, why) when it is not signed in."""
    try:
        r = subprocess.run([*exe, "-p", "Reply with the single word OK.", "--output-format", "json",
                            "--max-turns", "1", "--max-budget-usd", "0.25", "--model", "haiku", *ISOLATE],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, env=claude_env(),
                           stdin=subprocess.DEVNULL)
        data = json.loads(r.stdout.strip().splitlines()[-1])
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired) as e:
        return False, f"`claude -p` did not answer: {e}"
    if data.get("is_error") or "OK" not in str(data.get("result", "")):
        return False, str(data.get("result") or data)[:300]
    return True, f"signed in (probe cost ${data.get('total_cost_usd', 0):.4f})"

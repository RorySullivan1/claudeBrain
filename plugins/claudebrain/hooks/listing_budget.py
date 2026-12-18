#!/usr/bin/env python3
"""listing_budget — does this project's whole skill listing fit Claude Code's budget?

Claude Code puts one line per skill and command into every session: `- name: description`,
with `when_to_use` appended after ` - `. Each entry is cut at 1,536 chars, and the whole listing
gets a character budget of 1% of the context window (8,000 chars on a 200k-token model, at 4
chars per token). The budget is shared by everything enabled at once: every enabled plugin's
skills and commands (listed as `plugin:name`), the project's `.claude/skills` and
`.claude/commands`, and the user's `~/.claude/skills` and `~/.claude/commands`. Past it, Claude
Code drops descriptions to bare names, starting with the skills invoked least, so a skill whose
description is gone can no longer trigger on its keywords. A per-plugin check cannot see this:
four plugins that each fit can still overflow together.

Modes:
    listing_budget.py --session-start   # SessionStart hook: one warning line when over budget
    listing_budget.py report [--project DIR] [--settings FILE] [--marketplace DIR] [--budget N]

`report` prints the whole listing: total, budget, the range of entries that lose their
descriptions, per-plugin chars and the largest entries. `--settings` measures one settings file
alone (say, an example project's) instead of the merged user + project + local settings.
`--marketplace` resolves `name@marketplace` from a marketplace working tree first, so an author
can measure a set before installing it.

The enabled set is `enabledPlugins` merged from `~/.claude/settings.json`, then the project's
`.claude/settings.json`, then `.claude/settings.local.json` (later wins, `false` disables). Each
plugin is found where Claude Code loads it: the `installPath` in
`~/.claude/plugins/installed_plugins.json` (a project or local install only for its own project),
else a marketplace directory from `known_marketplaces.json` or the project's own
`.claude-plugin/marketplace.json`. A plugin found nowhere is not counted, and Claude Code's own
bundled skills are not counted either, so the total is a floor.

The budget honours what Claude Code honours: `SLASH_COMMAND_TOOL_CHAR_BUDGET` (a fixed char count),
else `skillListingBudgetFraction` from the merged settings, times the context window (1M tokens
when the session's model ends in `[1m]`, else 200k), times 4. Skills with
`disable-model-invocation: true` are not listed and not counted.

The hook is advisory and fails safe: on any error, or when the listing fits, it prints nothing.
It writes a `systemMessage` for the user and nothing into Claude's context, since the fix is a
setting or a plugin choice, not something Claude can act on mid-session.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ENTRY_CAP = 1536           # code.claude.com/docs/en/skills: each entry is cut at 1,536 chars
DEFAULT_FRACTION = 0.01    # same page: "The budget scales at 1% of the model's context window"
CHARS_PER_TOKEN = 4        # Claude Code's own conversion from context tokens to listing chars
CONTEXT_TOKENS = 200_000
CONTEXT_TOKENS_1M = 1_000_000
TOP = 3                    # plugins and entries named in the one-line warning

FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.DOTALL)
FOLD_MARKERS = {">", ">-", ">+", "|", "|-", "|+"}


def frontmatter(text: str) -> dict[str, str] | None:
    """Top-level frontmatter as {key: scalar}; folded values joined, quotes and ` # comment`
    dropped. Duplicated from asset-forge's asset_integrity.py on purpose: plugins install alone."""
    m = FM_RE.match(text)
    if m is None:
        return None
    fm: dict[str, str] = {}
    key = None
    for line in m.group(1).splitlines():
        if line[:1].isspace():
            if key is not None and line.strip():
                fm[key] = (fm[key] + " " + line.strip()).strip()
            continue
        k = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if k:
            key, val = k.group(1), k.group(2).strip()
            if val in FOLD_MARKERS:
                fm[key] = ""
            elif val[:1] in ("'", '"'):
                end = val.find(val[0], 1)
                fm[key] = val[1:end] if end > 0 else val.strip("\"'")
            else:
                fm[key] = re.sub(r"(?:^|\s)#.*$", "", val).strip()
    return fm


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def config_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


# ---- the listing ---------------------------------------------------------------------------

def entry_line(name: str, fm: dict[str, str]) -> str:
    text = fm.get("description", "")
    if fm.get("when_to_use"):
        text = f"{text} - {fm['when_to_use']}"
    if len(text) > ENTRY_CAP:
        text = text[:ENTRY_CAP - 1] + "…"
    return f"- {name}: {text}"


def entries(base: Path, prefix: str = "") -> list[tuple[str, str]]:
    """(listed name, listing line) for every skill and command under `base` that Claude lists."""
    paths = [(d.name, d / "SKILL.md") for d in sorted((base / "skills").glob("*")) if d.is_dir()]
    paths += [(p.stem, p) for p in sorted((base / "commands").glob("*.md"))]
    out = []
    for stem, path in paths:
        try:
            fm = frontmatter(path.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        if fm is None or fm.get("disable-model-invocation", "").lower() == "true":
            continue
        name = prefix + (fm.get("name") or stem)
        out.append((name, entry_line(name, fm)))
    return out


def total(lines: list[str]) -> int:
    return sum(len(x) for x in lines) + max(len(lines) - 1, 0)


def drop_range(items: list[tuple[str, str]], budget: int) -> tuple[int, int]:
    """(fewest, most) entries that lose their description to fit `budget`. Claude Code drops
    the least-invoked first, which a static check cannot know: dropping the largest first gives
    the fewest, dropping the smallest first the most."""
    full = total([line for _, line in items])
    if full <= budget:
        return 0, 0
    savings = sorted(len(line) - len(f"- {name}") for name, line in items)
    counts = []
    for order in (reversed(savings), iter(savings)):
        over, n = full - budget, 0
        for s in order:
            if over <= 0:
                break
            over -= s
            n += 1
        counts.append(n)
    return counts[0], counts[1]


# ---- the enabled set -----------------------------------------------------------------------

def merged_settings(project: Path, only: Path | None) -> dict:
    files = [only] if only else [config_dir() / "settings.json",
                                 project / ".claude" / "settings.json",
                                 project / ".claude" / "settings.local.json"]
    merged: dict = {"enabledPlugins": {}}
    for f in files:
        data = read_json(f)
        enabled = data.get("enabledPlugins")
        if isinstance(enabled, dict):
            merged["enabledPlugins"].update(enabled)
        for key in ("skillListingBudgetFraction", "model"):
            if key in data:
                merged[key] = data[key]
    return merged


def marketplace_plugins(root: Path) -> tuple[str, dict[str, Path]]:
    """(marketplace name, {plugin: dir}) for a marketplace directory, from relative sources."""
    data = read_json(root / ".claude-plugin" / "marketplace.json")
    found = {}
    for p in data.get("plugins") or []:
        src = p.get("source") if isinstance(p, dict) else None
        if isinstance(src, str) and isinstance(p.get("name"), str):
            found[p["name"]] = (root / src).resolve()
    return str(data.get("name") or ""), found


def resolve(key: str, project: Path, trees: list[Path]) -> Path | None:
    name, _, market = key.partition("@")
    for tree in trees:  # an author's working tree, when asked for
        mname, plugins = marketplace_plugins(tree)
        if mname == market and name in plugins and plugins[name].is_dir():
            return plugins[name]
    known = read_json(config_dir() / "plugins" / "known_marketplaces.json").get(market) or {}
    src = known.get("source") if isinstance(known, dict) else None
    if isinstance(src, dict) and src.get("source") == "directory" and src.get("path"):
        # A directory marketplace loads its plugins in place, not from the install cache.
        mname, plugins = marketplace_plugins(Path(src["path"]))
        if mname == market and name in plugins and plugins[name].is_dir():
            return plugins[name]
    reg = read_json(config_dir() / "plugins" / "installed_plugins.json").get("plugins") or {}
    installs = reg.get(key) if isinstance(reg, dict) else None
    here = str(project.resolve())
    for inst in installs if isinstance(installs, list) else []:
        if not isinstance(inst, dict) or not inst.get("installPath"):
            continue
        proj = inst.get("projectPath")
        if proj and str(Path(proj).resolve()) != here:
            continue
        if Path(inst["installPath"]).is_dir():
            return Path(inst["installPath"])
    location = known.get("installLocation") if isinstance(known, dict) else None
    for root in (location, config_dir() / "plugins" / "marketplaces" / market, project):
        if root:
            mname, plugins = marketplace_plugins(Path(root))
            if mname == market and name in plugins and plugins[name].is_dir():
                return plugins[name]
    return None


def measure(project: Path, settings: Path | None = None, trees: list[Path] | None = None,
            budget: int | None = None, model: str = "") -> dict:
    cfg = merged_settings(project, settings)
    groups: dict[str, list[tuple[str, str]]] = {}
    missing = []
    for key, on in sorted(cfg["enabledPlugins"].items()):
        if on is not True:
            continue
        path = resolve(key, project, trees or [])
        if path is None:
            missing.append(key)
            continue
        plugin = key.split("@")[0]
        groups[plugin] = entries(path, plugin + ":")
    groups["(project)"] = entries(project / ".claude")
    if settings is None:
        groups["(personal)"] = entries(config_dir())
    items = [e for g in groups.values() for e in g]
    if budget is None:
        budget = budget_chars(cfg, model)
    lo, hi = drop_range(items, budget)
    return {"total": total([line for _, line in items]), "budget": budget, "entries": items,
            "groups": {k: total([line for _, line in v]) for k, v in groups.items() if v},
            "plugins": sum(1 for k in groups if not k.startswith("(")), "missing": missing,
            "drop": (lo, hi)}


def budget_chars(cfg: dict, model: str) -> int:
    try:
        fixed = int(float(os.environ.get("SLASH_COMMAND_TOOL_CHAR_BUDGET", "")))
        if fixed > 0:
            return fixed
    except ValueError:
        pass
    frac = cfg.get("skillListingBudgetFraction")
    if not isinstance(frac, (int, float)) or isinstance(frac, bool) or not 0 < frac <= 1:
        frac = DEFAULT_FRACTION
    model = model or str(cfg.get("model") or "")
    context = CONTEXT_TOKENS_1M if model.lower().endswith("[1m]") else CONTEXT_TOKENS
    return int(context * CHARS_PER_TOKEN * frac)


# ---- output --------------------------------------------------------------------------------

def warning(m: dict) -> str | None:
    if m["total"] <= m["budget"]:
        return None
    lo, hi = m["drop"]
    n = len(m["entries"])
    span = f"{lo}" if lo == hi else f"between {lo} and {hi}"
    biggest = sorted(m["groups"].items(), key=lambda kv: -kv[1])[:TOP]
    return (f"claudebrain: the skill listing is {m['total']:,} chars, "
            f"{m['total'] / m['budget']:.1f}x its {m['budget']:,}-char budget, so Claude Code lists "
            f"{span} of {n} skills by name only, starting with those invoked least. Largest: "
            + ", ".join(f"{k} {v:,}" for k, v in biggest)
            + ". Disable plugins this project doesn't use, or raise skillListingBudgetFraction; "
              "`/skill-doctor` shows which skills you use.")


def report(m: dict) -> str:
    lo, hi = m["drop"]
    rows = [f"Skill listing: {m['total']:,} chars from {len(m['entries'])} entries "
            f"({m['plugins']} plugins); budget {m['budget']:,} chars "
            f"({m['total'] / m['budget']:.0%} of it)."]
    if m["total"] > m["budget"]:
        rows.append(f"Over budget: {lo}-{hi} entries lose their descriptions (fewest if the "
                    "largest are the least used, most if the smallest are).")
    if m["missing"]:
        rows.append("Not found, not counted: " + ", ".join(m["missing"]))
    rows.append("\nBy source:")
    for k, v in sorted(m["groups"].items(), key=lambda kv: -kv[1]):
        rows.append(f"  {v:>7,}  {k}")
    rows.append("\nLargest entries:")
    for name, line in sorted(m["entries"], key=lambda e: -len(e[1]))[:10]:
        rows.append(f"  {len(line):>7,}  {name}")
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--session-start", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    r = sub.add_parser("report")
    r.add_argument("--project", type=Path)
    r.add_argument("--settings", type=Path)
    r.add_argument("--marketplace", type=Path, action="append", default=[])
    r.add_argument("--budget", type=int)
    args = ap.parse_args(argv)
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    if args.cmd == "report":
        if args.settings and not args.project:
            args.project = args.settings.resolve().parent.parent
        print(report(measure((args.project or project).resolve(), args.settings,
                             [t.resolve() for t in args.marketplace], args.budget)))
        return 0
    if not args.session_start:
        ap.print_help()
        return 0
    try:  # hook mode: fail safe, silent unless over budget
        try:
            payload = json.loads(sys.stdin.read() or "{}")
        except ValueError:
            payload = {}
        model = payload.get("model") if isinstance(payload, dict) else ""
        if isinstance(model, dict):
            model = model.get("id") or ""
        msg = warning(measure(project, model=str(model or "")))
    except (OSError, RecursionError, ValueError, TypeError, AttributeError):
        return 0
    if msg:
        print(json.dumps({"systemMessage": msg}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Git-triggered guard: report `.claude/` asset defects before a commit or push.

Checks the structural invariants that are cheap to break and expensive to notice later:
a skill folder that no longer matches its `name:` frontmatter, an asset missing `name:` or
`description:`, a `references/` file cited by a SKILL.md that isn't there, broken
symlinks (this repo single-sources some assets, so a moved canonical file silently breaks
the link), and an installed copy that has drifted from its skill's source. A skill declares
those copies in `installs.json`, as {skill-relative source: project-relative target}. Only
targets that exist are compared: a copy that isn't installed is not a defect. A skill whose
SKILL.md carries a `**Routes to:**` line declares the sibling skills it hands work to; each
declared skill must be installed (a partial pull learns what else to take), and every installed
skill the body names must be declared (the line can't drift from the text). In a plugin (a
directory holding `.claude-plugin/`), every `${CLAUDE_PLUGIN_ROOT}/...` path that a skill, agent,
command or `hooks/hooks.json` cites must exist: a moved file breaks the reference silently, and
a hook script that moved makes the interpreter exit 2, which vetoes every call the hook matches.
A plugin is installed on its own, so when its skill, agent, command or workflow names a sibling
plugin's skill, agent, command or workflow, the same paragraph, list item or table row must name
that plugin ("claudebrain's `session-memory`"), or `plugin.json` must list it in `dependencies`;
siblings are the other plugins of a `.claude-plugin/marketplace.json` in the tree. A plugin's
`README.md` lists its skills, agents and commands under `## Skills`, `## Agents` and
`## Commands`, each agent with `(model: `x`)`: every line must name an asset the plugin ships, with
the `model:` its frontmatter sets, and every shipped asset must have a line. A renamed asset or a
re-tiered agent otherwise leaves the README telling readers something false.

Skill descriptions are checked against the listing Claude loads into every session: a
`description` + `when_to_use` past 1,536 chars is cut there, a `description` past 1,024 breaks the
Agent Skills spec, and a skills directory (a plugin's skills and commands) whose listing passes
8,000 chars overflows on its own the budget of a 200k-token model, so Claude Code drops
descriptions to bare names. See LISTING_* below. The budget is shared, so a project's
`.claude/settings.json` is checked too: the skills and commands of every plugin it enables (found
through a `.claude-plugin/marketplace.json` in this tree), plus the project's own, must fit
together. Plugins that fit one by one can still overflow as a set. Agent descriptions have no
listing budget, but the Agent tool lists every enabled agent's description in every session, so
one past AGENT_DESCRIPTION_CAP is reported too.

Fires on a real `git commit` or `git push` only: the command is tokenized, so `git -C dir
commit` counts and `echo "git commit"` or `git log --grep 'git push'` does not.

Opt-in BY PRESENCE: silent in a project with no `.claude/skills` or `.claude/agents` and no
plugin directory.

**Non-mutating by contract.** It reads, it reports, it never writes — no reformatting, no
renaming, no "helpful" fixes. A hook that edits files during a commit turns a review into a
moving target, and the diff you approved is not the diff you push. If something is wrong,
a human or the model fixes it deliberately.

It never blocks: it emits only an `additionalContext` warning, with no `permissionDecision`,
so a commit is never vetoed; the model just learns what's broken. Fails safe: on any
unexpected shape or error it reports nothing and the command proceeds. `hooks.json` runs it
through `hooks/py`, which picks `python3` or `python` and exits 0 if this file is missing.
"""
from __future__ import annotations
import json
import os
import re
import shlex
import sys
from pathlib import Path

GIT_RE = re.compile(r"\bgit\s+(commit|push)\b")  # fallback when the command won't tokenize
TRIGGERS = {"commit", "push"}
# Option flags of `git` itself that take the next token as their value.
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace",
                       "--super-prefix", "--exec-path", "--config-env"}
SEPARATORS = set(";&|()\n")
FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.DOTALL)
REF_RE = re.compile(r"`(references/[A-Za-z0-9._/-]+)`")
SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "dist", "build"}
FOLD_MARKERS = {">", ">-", ">+", "|", "|-", "|+"}
# A plugin file cited as `${CLAUDE_PLUGIN_ROOT}/path`; the launcher form names its script after.
CITE_RE = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\s`'\"()\[\]\\]+)")
LAUNCHER_RE = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/hooks/py\"?\s+([^\s\"']+)")
PLACEHOLDER_CHARS = set("$<>*{}")
ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")
FM_KEY_RE = re.compile(r"^[A-Za-z0-9_-]+\s*:")
MAX_FINDINGS = 12
# Skill listing limits. Claude Code cuts each entry's description + when_to_use at 1,536 chars
# (code.claude.com/docs/en/skills, "Skill descriptions are cut short"); the Agent Skills spec
# caps `description` at 1,024 (agentskills.io/specification). The whole listing gets 1% of the
# context window; 8,000 chars is that share of a 200k-token window at ~4 chars per token, so a
# directory over it fills the listing by itself before any other plugin or project skill.
LISTING_ENTRY_CAP = 1536
SPEC_DESCRIPTION_CAP = 1024
LISTING_BUDGET = 8000
# House cap, not a Claude Code limit: an agent's description is its delegation trigger, so it gets
# room for the "Use proactively" cue that a skill's ~150 chars leaves out; boundaries go in the body.
AGENT_DESCRIPTION_CAP = 400


def project_root() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())


def git_subcommands(command: str) -> list[str]:
    """The subcommand of every `git` invocation in a shell command, in order.

    Only a `git` that starts a command counts: `echo "git commit"` and `git log --grep 'git
    push'` are not commits, `git -C repo commit` and `FOO=1 git push` are. Unparseable input (an
    unbalanced quote) falls back to a plain `git commit`/`git push` match.
    """
    try:
        lex = shlex.shlex(command, posix=True, punctuation_chars=";&|()\n")
        lex.whitespace = " \t\r"
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:
        return [m.group(1) for m in GIT_RE.finditer(command)]
    found, segment = [], []
    for tok in tokens + [";"]:
        if tok and set(tok) <= SEPARATORS:
            sub = _subcommand(segment)
            if sub:
                found.append(sub)
            segment = []
        else:
            segment.append(tok)
    return found


def _subcommand(tokens: list[str]) -> str:
    i = 0
    while i < len(tokens) and re.match(r"^[A-Za-z_]\w*=", tokens[i]):
        i += 1  # leading VAR=value assignments
    if i >= len(tokens) or os.path.basename(tokens[i]) not in ("git", "git.exe"):
        return ""
    i += 1
    while i < len(tokens):
        tok = tokens[i]
        if tok in GIT_OPTS_WITH_VALUE:
            i += 2
        elif tok.startswith("-"):
            i += 1
        else:
            return tok
    return ""


def is_plugin_root(path: Path) -> bool:
    return (path / ".claude-plugin").is_dir()


def claude_dirs(root: Path) -> list[Path]:
    """`.claude` directories at depth <= 3. SKIP_DIRS applies to path parts BELOW root
    only — an ancestor directory named `build`/`dist`/… must not disable the guard.
    Deeper trees come first so a defect in a single-sourced asset is reported under its
    canonical path, not a symlink into it."""
    found = []
    for pattern in ("*/*/.claude", "*/.claude", ".claude"):
        for p in root.glob(pattern):
            if p.is_dir() and not (SKIP_DIRS & set(p.relative_to(root).parts)):
                found.append(p)
    # A plugin root (the directory holding `.claude-plugin/`) has the same asset layout.
    for pattern in ("*/*/.claude-plugin", "*/.claude-plugin", ".claude-plugin"):
        for p in root.glob(pattern):
            if p.is_dir() and not (SKIP_DIRS & set(p.relative_to(root).parts)):
                found.append(p.parent)
    return found


def frontmatter(text: str) -> dict[str, str] | None:
    """Top-level frontmatter as {key: scalar}, or None if there is no block. One parse
    serves every check. Folded/literal values (`>-` etc.) resolve to their joined
    continuation lines; quotes and a trailing ` # comment` are dropped as YAML drops them, so
    `name: "x"`, `name: x # note` and `name: x` agree."""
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
            key = k.group(1)
            val = k.group(2).strip()
            fm[key] = "" if val in FOLD_MARKERS else scalar(val)
    return fm


def scalar(val: str) -> str:
    """A one-line YAML scalar: the text inside its quotes, or plain text up to a ` #` comment."""
    if val[:1] in ("'", '"'):
        end = val.find(val[0], 1)
        return val[1:end] if end > 0 else val.strip("\"'")
    return re.sub(r"(?:^|\s)#.*$", "", val).strip()


def read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def check_frontmatter(text: str, rel: str, expected_name: str, out: list[str]) -> dict[str, str]:
    """Shared skill/agent frontmatter contract: block present, name+description present,
    `name:` equal to the containing folder / filename stem. Returns the parsed block."""
    fm = frontmatter(text)
    if fm is None:
        out.append(f"{rel} has no YAML frontmatter block")
        return {}
    for required in ("name", "description"):
        if required not in fm:
            out.append(f"{rel} frontmatter is missing `{required}:`")
        elif not fm[required]:
            out.append(f"{rel} frontmatter `{required}:` is empty")
    name = fm.get("name", "")
    if name and name != expected_name:
        out.append(f"{rel} frontmatter `name: {name}` != `{expected_name}` (they must match)")
    return fm


def listing_entry(fm: dict[str, str]) -> str:
    """The text Claude Code lists for a skill or command: `when_to_use` is appended to
    `description` and counts toward the same cap."""
    return " ".join(v for v in (fm.get("description", ""), fm.get("when_to_use", "")) if v)


def check_listing(fm: dict[str, str], rel: str, out: list[str]) -> None:
    entry, desc = listing_entry(fm), fm.get("description", "")
    if len(entry) > LISTING_ENTRY_CAP:
        out.append(f"{rel} description + when_to_use is {len(entry):,} chars; Claude Code cuts "
                   f"the listing entry at {LISTING_ENTRY_CAP:,}, so the text past it never triggers")
    elif len(desc) > SPEC_DESCRIPTION_CAP:
        out.append(f"{rel} `description:` is {len(desc):,} chars, over the Agent Skills spec's "
                   f"{SPEC_DESCRIPTION_CAP:,}")


def check_agent_description(fm: dict[str, str], rel: str, out: list[str]) -> None:
    desc = fm.get("description", "")
    if len(desc) > AGENT_DESCRIPTION_CAP:
        out.append(f"{rel} `description:` is {len(desc):,} chars, over the {AGENT_DESCRIPTION_CAP} "
                   "agent cap; the Agent tool lists it in every session, so move boundaries "
                   "into the body")


def listing_lines(cdir: Path, prefix: str = "") -> list[tuple[str, str]]:
    """(listed name, line) for each skill and command this directory adds to the listing, as
    Claude Code writes it: `- name: description - when_to_use`, cut at 1,536 chars, with a
    plugin's entries named `plugin:name`. A `disable-model-invocation: true` entry isn't listed."""
    paths = [f / "SKILL.md" for f in sorted((cdir / "skills").glob("*")) if f.is_dir()]
    paths += sorted((cdir / "commands").glob("*.md"))
    out = []
    for path in paths:
        text = read(path) if path.is_file() else None
        fm = frontmatter(text) if text is not None else None
        if fm is None or fm.get("disable-model-invocation", "").lower() == "true":
            continue
        name = prefix + (fm.get("name") or (path.parent.name if path.name == "SKILL.md" else path.stem))
        entry = " - ".join(v for v in (fm.get("description", ""), fm.get("when_to_use", "")) if v)
        if len(entry) > LISTING_ENTRY_CAP:
            entry = entry[:LISTING_ENTRY_CAP - 1] + "…"
        out.append((name, f"- {name}: {entry}"))
    return out


def listing_chars(lines: list[tuple[str, str]]) -> int:
    return sum(len(line) for _, line in lines) + max(len(lines) - 1, 0)


def plugin_name(plugin: Path) -> str:
    try:
        data = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        return str(data.get("name") or plugin.name)
    except (OSError, ValueError, AttributeError):
        return plugin.name


def listing_size(cdir: Path) -> tuple[int, int]:
    """(chars, entries) of the skill listing this directory adds on its own."""
    prefix = plugin_name(cdir) + ":" if is_plugin_root(cdir) else ""
    lines = listing_lines(cdir, prefix)
    return listing_chars(lines), len(lines)


def marketplaces(root: Path) -> dict[str, dict[str, Path]]:
    """{marketplace name: {plugin: dir}} for each marketplace.json at depth <= 2 in this tree,
    from its relative `source` paths (a remote source can't be measured from here)."""
    found: dict[str, dict[str, Path]] = {}
    for pattern in (".claude-plugin/marketplace.json", "*/.claude-plugin/marketplace.json",
                    "*/*/.claude-plugin/marketplace.json"):
        for mf in root.glob(pattern):
            try:
                data = json.loads(mf.read_text(encoding="utf-8"))
                plugins = {p["name"]: (mf.parent.parent / p["source"]).resolve()
                           for p in data.get("plugins") or []
                           if isinstance(p, dict) and isinstance(p.get("source"), str)}
            except (OSError, ValueError, AttributeError, KeyError, TypeError):
                continue
            found.setdefault(str(data.get("name") or ""), {}).update(plugins)
    return found


def drop_range(lines: list[tuple[str, str]], budget: int) -> tuple[int, int]:
    """(fewest, most) entries that must lose their description to fit `budget`. Claude Code
    drops the least-invoked first, which a static check can't know, so: largest first, then
    smallest first."""
    over = listing_chars(lines) - budget
    savings = sorted(len(line) - len(f"- {name}") for name, line in lines)
    counts = []
    for order in (savings[::-1], savings):
        left, n = over, 0
        for saved in order:
            if left <= 0:
                break
            left -= saved
            n += 1
        counts.append(n)
    return counts[0], counts[1]


def check_enabled_set(cdir: Path, root: Path, markets: dict[str, dict[str, Path]],
                      out: list[str]) -> None:
    """A project's whole listing: every plugin its settings.json enables that this tree holds,
    plus its own skills and commands, against the one shared budget."""
    try:
        settings = json.loads((cdir / "settings.json").read_text(encoding="utf-8"))
        enabled = settings.get("enabledPlugins")
    except (OSError, ValueError, AttributeError):
        return
    if not isinstance(enabled, dict):
        return
    groups: dict[str, int] = {}
    lines = listing_lines(cdir)
    for key, on in sorted(enabled.items()):
        name, _, market = str(key).partition("@")
        path = markets.get(market, {}).get(name)
        if on is True and path is not None and path.is_dir():
            mine = listing_lines(path, name + ":")
            groups[name] = listing_chars(mine)
            lines += mine
    chars = listing_chars(lines)
    if not groups or chars <= LISTING_BUDGET:
        return
    lo, hi = drop_range(lines, LISTING_BUDGET)
    top = ", ".join(f"{k} {v:,}" for k, v in sorted(groups.items(), key=lambda kv: -kv[1])[:3])
    span = str(lo) if lo == hi else f"{lo}-{hi}"
    out.append(f"{(cdir / 'settings.json').relative_to(root)} enables {len(groups)} plugins whose "
               f"{len(lines)} skills and commands list {chars:,} chars together, "
               f"{chars / LISTING_BUDGET:.1f}x the {LISTING_BUDGET:,} a 200k-token model gives the "
               f"whole listing, so {span} of them lose their descriptions (least-invoked first). "
               f"Largest: {top}. Enable fewer plugins or shorten descriptions.")


def check_installs(folder: Path, rel: str, root: Path, out: list[str]) -> None:
    """Installed copies must be byte-identical to their source. They are copies, not
    symlinks, because the host that reads them (GitHub) may not follow a link."""
    manifest = folder / "installs.json"
    if not manifest.is_file():
        return
    try:
        pairs = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        out.append(f"{rel}/installs.json is not valid JSON")
        return
    if not isinstance(pairs, dict):
        out.append(f"{rel}/installs.json must be an object of source -> target paths")
        return
    for src, dst in pairs.items():
        source, target = folder / str(src), root / str(dst)
        if not source.is_file():
            out.append(f"{rel}/installs.json lists `{src}` but that file does not exist")
        elif target.is_file() and target.read_bytes() != source.read_bytes():
            out.append(f"{dst} has drifted from {rel}/{src}; re-copy it from the source")


ROUTES_RE = re.compile(r"^\*\*Routes to:\*\*(.*)$", re.M)


def check_routes(text: str, folder: Path, rel: str, installed: set[str], out: list[str]) -> None:
    """Opt-in by presence: only a SKILL.md with a **Routes to:** line is checked."""
    m = ROUTES_RE.search(text)
    if m is None:
        return
    declared = set(re.findall(r"`([A-Za-z0-9][A-Za-z0-9-]*)`", m.group(1)))
    for name in sorted(declared - installed):
        out.append(f"{rel}/SKILL.md routes to `{name}`, which isn't installed here: "
                   "pull it too, or that guidance has nowhere to go")
    rest = ROUTES_RE.sub("", text)  # description boundaries count: they hand work off too
    for name in sorted(installed - declared - {folder.name}):
        if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", rest):
            out.append(f"{rel}/SKILL.md names `{name}` but its **Routes to:** line doesn't declare it")


def check_skill(folder: Path, rel: str, out: list[str], root: Path, installed: set[str]) -> None:
    skill = folder / "SKILL.md"
    if not skill.is_file():
        out.append(f"{rel}/ has no SKILL.md")
        return
    text = read(skill)
    if text is None:
        return
    fm = check_frontmatter(text, f"{rel}/SKILL.md", folder.name, out)
    check_listing(fm, f"{rel}/SKILL.md", out)
    for ref in set(REF_RE.findall(text)):
        if not (folder / ref).exists():
            out.append(f"{rel}/SKILL.md cites `{ref}` but that file does not exist")
    check_installs(folder, rel, root, out)
    check_routes(text, folder, rel, installed, out)


def check_citations(text: str, plugin: Path, rel: str, root: Path, out: list[str]) -> None:
    """Every `${CLAUDE_PLUGIN_ROOT}/path` in a plugin's loaded component must exist under the
    plugin root. Placeholders (`$1`, `<name>`, globs) are templates, not paths, and are skipped."""
    cited = set(CITE_RE.findall(text)) | set(LAUNCHER_RE.findall(text))
    for path in sorted(cited):
        path = path.split("#", 1)[0].rstrip(".,;:")
        if not path or PLACEHOLDER_CHARS & set(path):
            continue
        if not (plugin / path).exists():
            out.append(f"{rel} cites plugin file `{path}`, but "
                       f"{(plugin / path).relative_to(root)} does not exist")


def hook_strings(node: object) -> list[str]:
    """Every `command` and `args` string in a hooks.json tree."""
    found: list[str] = []
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "command" and isinstance(v, str):
                found.append(v)
            elif k == "args" and isinstance(v, list):
                found.extend(a for a in v if isinstance(a, str))
            else:
                found.extend(hook_strings(v))
    elif isinstance(node, list):
        for v in node:
            found.extend(hook_strings(v))
    return found


def scan_plugin(plugin: Path, root: Path, out: list[str]) -> None:
    """Plugin-only checks: the `${CLAUDE_PLUGIN_ROOT}` paths its components and hooks cite."""
    sources = [f / "SKILL.md" for f in sorted((plugin / "skills").glob("*")) if f.is_dir()]
    sources += sorted((plugin / "agents").glob("*.md")) + sorted((plugin / "commands").glob("*.md"))
    for path in sources:
        text = read(path) if path.is_file() else None
        if text is not None:
            check_citations(text, plugin, str(path.relative_to(root)), root, out)
    hooks = plugin / "hooks" / "hooks.json"
    if hooks.is_file():
        rel = str(hooks.relative_to(root))
        try:
            config = json.loads(hooks.read_text(encoding="utf-8"))
        except ValueError:
            out.append(f"{rel} is not valid JSON")
            return
        check_citations("\n".join(hook_strings(config)), plugin, rel, root, out)


def component_names(plugin: Path) -> set[str]:
    """Every skill, agent, command and workflow name a plugin ships."""
    names = {f.name for f in (plugin / "skills").glob("*") if (f / "SKILL.md").is_file()}
    for layer in ("agents", "commands", "workflows"):
        names |= {f.stem for f in (plugin / layer).glob("*.md") if f.name != "README.md"}
    return names


def dependencies(plugin: Path) -> set[str]:
    """Plugin names in plugin.json `dependencies` (a string, `name@market`, or {"name": ...})."""
    try:
        deps = json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        deps = deps.get("dependencies") or []
    except (OSError, ValueError, AttributeError):
        return set()
    names = [d.get("name") if isinstance(d, dict) else d for d in deps] if isinstance(deps, list) else []
    return {n.partition("@")[0] for n in names if isinstance(n, str)}


def blocks(text: str) -> list[tuple[int, str]]:
    """(first line number, text) of each block a reader takes as one unit: a paragraph, a list
    item with its indented continuation, a table row or a heading. Fenced code is skipped."""
    out: list[tuple[int, str]] = []
    start, cur, fenced = 0, [], False
    for i, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            line = ""
        if fenced or not line.strip() or ITEM_RE.match(line) or line.lstrip().startswith(("|", "#")):
            if cur:
                out.append((start, "\n".join(cur)))
            cur = [line] if line.strip() and not fenced else []
            start = i
            continue
        if line.strip() == "---" or FM_KEY_RE.match(line):
            if cur:
                out.append((start, "\n".join(cur)))
            cur, start = [line], i
            continue
        if not cur:
            start = i
        cur.append(line)
    if cur:
        out.append((start, "\n".join(cur)))
    return out


def check_cross_refs(plugin: Path, root: Path, markets: dict[str, dict[str, Path]],
                     out: list[str]) -> None:
    """A plugin is installed on its own, so a skill, agent, command or workflow that names a
    sibling plugin's skill, agent or command must name that plugin in the same block (paragraph,
    list item, table row) or declare it in `dependencies`; otherwise Claude looks for an asset
    that isn't there. Siblings are the other plugins of a marketplace in this tree."""
    me = plugin.resolve()
    siblings = next((m for m in markets.values() if me in {p.resolve() for p in m.values()}), None)
    if not siblings:
        return
    mine, deps = component_names(plugin), dependencies(plugin)
    owners: dict[str, str] = {}
    for name, path in siblings.items():
        if path.resolve() != me and name not in deps and path.is_dir():
            for asset in component_names(path) - mine:
                owners.setdefault(asset, name)
    if not owners:
        return
    # Hyphenated names are distinctive anywhere; a one-word name (`branding`, `/issue`) counts
    # only as a code span, so the plain word in prose doesn't.
    words = "|".join(re.escape(n) for n in sorted(owners, key=len, reverse=True))
    ref_re = re.compile(rf"(?<![\w.:-])(?<![\w.~-]/)(`?/?)({words})(?![\w-])(`?)")
    sources = [f / "SKILL.md" for f in sorted((plugin / "skills").glob("*")) if f.is_dir()]
    for layer in ("agents", "commands", "workflows"):
        sources += sorted((plugin / layer).glob("*.md"))
    for path in sources:
        text = read(path) if path.is_file() else None
        if text is None:
            continue
        rel = path.relative_to(root)
        for line_no, block in blocks(text):
            missing: dict[str, list[str]] = {}
            for m in ref_re.finditer(block):
                name = m.group(2)
                if "-" not in name and not (m.group(1).startswith("`") and m.group(3)):
                    continue
                owner = owners[name]
                if re.search(rf"(?<![\w-]){re.escape(owner)}(?![\w-])", block) is None:
                    missing.setdefault(owner, [])
                    if name not in missing[owner]:
                        missing[owner].append(name)
            for owner, names in missing.items():
                listed = ", ".join(f"`{n}`" for n in names)
                out.append(f"{rel}:{line_no} names {listed} from plugin `{owner}` without naming "
                           f"`{owner}` or declaring it in `dependencies`; installed alone, "
                           "Claude looks for an asset that isn't there")


README_SECTIONS = {"Skills": "skill", "Agents": "agent", "Commands": "command"}
README_ITEM_RE = re.compile(r"^-\s+`/?([^`]+)`(.*)$")
README_MODEL_RE = re.compile(r"\(model:\s*`([^`]*)`\)")


def shipped(plugin: Path) -> dict[str, dict[str, dict[str, str]]]:
    """{kind: {name: frontmatter}} for the skills, agents and commands a plugin ships, the
    kinds a README lists under `## Skills`, `## Agents` and `## Commands`."""
    found: dict[str, dict[str, dict[str, str]]] = {"skill": {}, "agent": {}, "command": {}}
    for kind, paths in (("skill", [f / "SKILL.md" for f in sorted((plugin / "skills").glob("*"))]),
                        ("agent", sorted((plugin / "agents").glob("*.md"))),
                        ("command", sorted((plugin / "commands").glob("*.md")))):
        for path in paths:
            if path.name == "README.md" or not path.is_file():
                continue
            text = read(path)
            fm = (frontmatter(text) if text is not None else None) or {}
            found[kind][path.parent.name if kind == "skill" else path.stem] = fm
    return found


def check_readme(plugin: Path, root: Path, out: list[str]) -> None:
    """A plugin README lists its skills, agents and commands, each agent with its model, for a
    reader choosing what to enable. Every line must name an asset the plugin ships, with the
    model its frontmatter sets, and every shipped asset must have a line. Only the name and model
    are checked; the line's prose is the author's. A plugin with no README is skipped."""
    readme = plugin / "README.md"
    text = read(readme) if readme.is_file() else None
    if text is None:
        return
    rel = readme.relative_to(root)
    assets, prefix = shipped(plugin), plugin_name(plugin) + ":"
    listed: dict[str, set[str]] = {k: set() for k in assets}
    kind = None
    fenced = False
    for line_no, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        if fenced:
            continue
        heading = re.match(r"^(#{1,2})\s+(.+?)\s*$", line)
        if heading:  # a `###` subsection stays inside its `##` section
            kind = README_SECTIONS.get(heading.group(2)) if heading.group(1) == "##" else None
            continue
        m = README_ITEM_RE.match(line) if kind else None
        if m is None:
            continue
        name, rest = m.group(1), m.group(2)
        if kind == "agent" and ":" in name:
            owner, _, name = name.rpartition(":")
            if owner + ":" != prefix:
                out.append(f"{rel}:{line_no} lists agent `{owner}:{name}`, but the plugin is "
                           f"`{prefix[:-1]}`, so it is invoked as `{prefix}{name}`")
        listed[kind].add(name)
        if name not in assets[kind]:
            out.append(f"{rel}:{line_no} lists {kind} `{name}`, which the plugin doesn't ship")
            continue
        if kind != "agent":
            continue
        said = README_MODEL_RE.search(rest)
        said_model = said.group(1).strip() if said else ""
        model = assets[kind][name].get("model", "")
        if said_model != model:
            readme_says = f"model `{said_model}`" if said_model else "no model"
            fm_says = f"`model: {model}`" if model else "no `model:`"
            out.append(f"{rel}:{line_no} gives agent `{name}` {readme_says}, but its frontmatter "
                       f"sets {fm_says}")
    for kind, names in assets.items():
        for name in sorted(set(names) - listed[kind]):
            out.append(f"{rel} doesn't list {kind} `{name}` under `## {kind.capitalize()}s`")


def has_assets(cdir: Path) -> bool:
    if (cdir / "skills").is_dir() or (cdir / "agents").is_dir():
        return True
    return is_plugin_root(cdir) and ((cdir / "commands").is_dir()
                                     or (cdir / "hooks" / "hooks.json").is_file())


def scan(root: Path, dirs: list[Path]) -> list[str]:
    out: list[str] = []
    seen: set[Path] = set()  # canonical identities — a symlinked asset is checked once

    def first_visit(path: Path) -> bool:
        try:
            canonical = path.resolve()
        except OSError:
            canonical = path
        if canonical in seen:
            return False
        seen.add(canonical)
        return True

    markets = marketplaces(root)
    installed = {f.name for c in dirs if (c / "skills").is_dir()
                 for f in (c / "skills").iterdir() if f.is_dir()}
    for cdir in dirs:
        # Broken symlinks: the single-sourcing convention links at the layer level, so
        # layer roots plus one level below cover it without an rglob over session logs.
        for link in list(cdir.glob("*")) + list(cdir.glob("*/*")):
            if link.is_symlink() and not link.exists() and first_visit(link):
                out.append(f"{link.relative_to(root)} is a broken symlink")
        skills = cdir / "skills"
        if skills.is_dir():
            for folder in sorted(skills.iterdir()):
                if folder.is_dir() and first_visit(folder):
                    check_skill(folder, str(folder.relative_to(root)), out, root, installed)
        agents = cdir / "agents"
        if agents.is_dir():
            for path in sorted(agents.glob("*.md")):
                if path.name != "README.md" and first_visit(path):
                    text = read(path)
                    if text is not None:
                        rel = path.relative_to(root).as_posix()
                        check_agent_description(check_frontmatter(text, rel, path.stem, out),
                                                rel, out)
        if is_plugin_root(cdir) and first_visit(cdir / ".claude-plugin"):
            scan_plugin(cdir, root, out)
            check_cross_refs(cdir, root, markets, out)
            check_readme(cdir, root, out)
        if not is_plugin_root(cdir) and cdir.name == ".claude":
            check_enabled_set(cdir, root, markets, out)
        chars, entries = listing_size(cdir)
        if chars > LISTING_BUDGET:
            out.append(f"{cdir.relative_to(root) or '.'}: its {entries} skills and commands list "
                       f"{chars:,} chars of descriptions, over the {LISTING_BUDGET:,} a 200k-token "
                       "model gives the whole skill listing; past it Claude Code drops "
                       "descriptions to bare names")
    return out


def check(command: str, root: Path) -> str | None:
    """Advisory message for the dispatcher, or None to stay silent."""
    if not TRIGGERS & set(git_subcommands(command)):
        return None
    try:
        dirs = claude_dirs(root)
        if not any(has_assets(c) for c in dirs):
            return None  # no assets here — nothing this guard can speak to
        findings = scan(root, dirs)
    except (OSError, RecursionError, ValueError):
        return None
    if not findings:
        return None
    shown = findings[:MAX_FINDINGS]
    extra = len(findings) - len(shown)
    return (f"`.claude/` asset integrity — {len(findings)} issue(s) found:\n"
            + "\n".join(f"  - {f}" for f in shown)
            + (f"\n  … and {extra} more" if extra else "")
            + "\nThis check is advisory and non-mutating; fix these deliberately before shipping.")


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
        command = (data.get("tool_input") or {}).get("command") or ""
    except (ValueError, AttributeError):
        return 0
    if not isinstance(command, str) or not command:
        return 0
    msg = check(command, project_root())
    if not msg:
        return 0
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "additionalContext": msg,
        }
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

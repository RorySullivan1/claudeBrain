"""Shared parsing for project-flow's hooks: the `.meta/version` cursor, the roadmap INDEX,
and the git subcommands in a Bash command.

One parser for all three hooks, so the SessionStart status line and the push-time guards
agree on what a label, a status and a goal are. Stdlib only; every function is pure or reads
one file and returns an empty value on any error.
"""
from __future__ import annotations
import os
import re
import shlex
from pathlib import Path

LABEL_RE = re.compile(r"^#?\s*version:\s*(\S+)", re.IGNORECASE)
STATUS_RE = re.compile(r"^status:\s*(.+?)\s*$", re.IGNORECASE)
PLACEHOLDERS = {"<label>", "vX.Y.Z", "<version>"}
# A goal bullet: "- x", "* x", "+ x" or "1. x".
BULLET_RE = re.compile(r"^(?:[-*+]|\d+[.)])\s+\S")
# The Version cell of an INDEX row may carry markdown: **v0.2.0**, `v0.2.0`, [v0.2.0](…).
CELL_LABEL_RE = re.compile(r"^[\s*`\[]*(v\d+(?:\.[\w\-]+)*|\d+\.\d+(?:\.[\w\-]+)*)",
                           re.IGNORECASE)
# Option flags of `git` itself that take the next token as their value.
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace",
                       "--super-prefix", "--exec-path", "--config-env"}
SEPARATORS = set(";&|()\n")
FALLBACK_PUSH_RE = re.compile(r"\bgit\s+push\b")


def project_root() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def norm(label: str) -> str:
    """Compare labels without their `v`: `.meta/version` may say 0.2.0 where the INDEX says v0.2.0."""
    return label.strip().lower().lstrip("v")


def version_label(text: str) -> str:
    """The `version:` label (`# version: v1.2.0` or `version: v1.2.0`), or '' if absent or a placeholder."""
    for line in text.splitlines():
        m = LABEL_RE.match(line.strip())
        if m and m.group(1) not in PLACEHOLDERS:
            return m.group(1)
    return ""


def version_status(text: str) -> str:
    for line in text.splitlines():
        m = STATUS_RE.match(line.strip())
        if m:
            return m.group(1).lower()
    return ""


def goals_present(text: str) -> bool:
    """True if a `## Goals` section holds at least one non-empty list item."""
    in_goals = False
    for line in text.splitlines():
        s = line.strip()
        if s.lower().startswith("## goals"):
            in_goals = True
        elif in_goals and re.match(r"^#{1,2}\s", s):
            return False
        elif in_goals and BULLET_RE.match(s):
            return True
    return False


def parse_index(text: str) -> dict:
    """{normalized label: (label as written, status cell)} from the INDEX Versions table.

    Keyed off each row's own label, never a cursor: the drift check looks up *this*
    worktree's `.meta/version` label, so it stays correct with a second version in flight in
    another worktree (probed 2026-09-10, `probes/PROBES.md`). The status is the last cell.
    """
    rows: dict[str, tuple[str, str]] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 2:
            continue
        m = CELL_LABEL_RE.match(cells[0])
        if not m:
            continue  # header, separator or a non-version row
        rows[norm(m.group(1))] = (m.group(1), cells[-1])
    return rows


def git_subcommands(command: str) -> list[str]:
    """The subcommand of every `git` invocation in a shell command, in order.

    Only a `git` that starts a command counts: `echo "git push"` and `git log --grep 'git push'`
    are not pushes, `git -C repo push` and `FOO=1 git push` are. Unparseable input (an
    unbalanced quote) falls back to a plain `git push` match.
    """
    try:
        lex = shlex.shlex(command, posix=True, punctuation_chars=";&|()\n")
        lex.whitespace = " \t\r"
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:
        return ["push"] if FALLBACK_PUSH_RE.search(command) else []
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


def is_push(command: str) -> bool:
    return "push" in git_subcommands(command)


def drift(root: Path) -> str:
    """One unambiguous disagreement between `.meta/version` and the roadmap INDEX, or ''.

    Silent unless the project has both files and a real label. Keyed off the version's own
    status, so the normal between-versions state (last version shipped, the next one planned)
    says nothing.
    """
    index_text = read(root / ".meta" / "roadmap" / "INDEX.md")
    version_text = read(root / ".meta" / "version")
    current = version_label(version_text)
    if not index_text or not current:
        return ""
    rows = parse_index(index_text)
    if not rows:
        return ""  # couldn't parse the table: say nothing rather than guess
    status = version_status(version_text)
    entry = rows.get(norm(current))
    if entry is None:
        return (f"`.meta/version` is {current}, but that version isn't listed on the roadmap "
                f"INDEX (`.meta/roadmap/INDEX.md`). Add it to the map or re-slice with "
                f"`/roadmap-set`.")
    listed, index_status = entry[0], entry[1].lower()
    if status == "shipped" and "shipped" not in index_status:
        return (f"`.meta/version` marks {current} as shipped, but the roadmap INDEX still lists "
                f"it as `{entry[1]}`. Flip its row to `shipped` so the map tracks reality "
                f"(`/roadmap-status` to reconcile).")
    if status == "in-progress" and "planned" in index_status:
        return (f"{current} is in progress, but the roadmap INDEX still lists it as `planned`. "
                f"Mark its row `in-progress`.")
    if status == "in-progress" and "shipped" in index_status:
        return (f"The roadmap INDEX lists {listed} as shipped, but `.meta/version` still says "
                f"in-progress. If it merged, set `status: shipped` and start the next version "
                f"with `/version-set`.")
    return ""

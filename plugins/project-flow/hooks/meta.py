"""Shared parsing for project-flow's hooks: the `.meta/version` cursor, the
`.meta/planned-features.md` table, and the git subcommands in a Bash command.

One parser for every hook, so the SessionStart status line and the push-time guards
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
ISSUE_RE = re.compile(r"^issue:\s*((?:[\w.-]+/[\w.-]+)?#\d+)", re.IGNORECASE)
PLANNED_HEADER = ("feature", "why", "horizon", "status")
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


def version_issue(text: str) -> str:
    """The `issue:` line of `.meta/version` (`#94`, `owner/repo#94`), or '' if absent or empty."""
    for line in text.splitlines():
        m = ISSUE_RE.match(line.strip())
        if m:
            return m.group(1)
    return ""


def planned_rows(text: str) -> list[dict]:
    """Rows of the `.meta/planned-features.md` table, found by its exact header.

    The header is `| Feature | Why | Horizon | Status |` (project-flow's
    `references/planned-features.md`); a file without it yields no rows rather than a guess.
    """
    rows: list[dict] = []
    inside = False
    for line in text.splitlines():
        s = line.strip()
        cells = [c.strip() for c in s.strip("|").split("|")] if s.startswith("|") else []
        if not inside:
            inside = [c.lower() for c in cells] == list(PLANNED_HEADER)
            continue
        if not cells:
            break  # the table ended
        if len(cells) != 4 or set("".join(cells)) <= set("-: "):
            continue  # the separator row, or a malformed row
        rows.append(dict(zip(PLANNED_HEADER, cells)))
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

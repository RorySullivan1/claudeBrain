#!/usr/bin/env python3
"""Run docs-links.yml's real `run:` script on throwaway git repos with planted links.

The script is pulled out of the workflow file, not copied, so the probe can't drift from
what ships. Each case builds a repo with a base commit and a PR commit, then makes the merge
commit the way `pull_request` checks it out (first parent = base), runs the script there,
and asserts the exit code and the **exact set of (file, line) pairs reported**.

    python3 probe_docs_links.py           # needs bash, git, python3, PyYAML
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parent.parent / "assets" / "docs-links.yml"
GIT_ENV = {"GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@example.invalid",
           "GIT_COMMITTER_NAME": "p", "GIT_COMMITTER_EMAIL": "p@example.invalid"}


def extract() -> tuple[dict, dict]:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return wf, wf["jobs"]["links"]


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false", *args], cwd=repo, check=True,
                   capture_output=True, env=dict(os.environ, **GIT_ENV))


def write(repo: Path, files: dict[str, str | None]) -> None:
    for name, text in files.items():
        p = repo / name
        if text is None:
            p.unlink()
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")


def build(base: dict, pr: dict, renames: dict | None = None) -> Path:
    repo = Path(tempfile.mkdtemp(prefix="docs-links-"))
    git(repo, "init", "-q")
    write(repo, base)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", "base")
    git(repo, "switch", "-q", "-c", "pr")
    for old, new in (renames or {}).items():
        git(repo, "mv", old, new)
    write(repo, pr)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", "pr")
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge", "pr")
    return repo


def fire(script: str, repo: Path, event: str = "pull_request", **env) -> tuple[subprocess.CompletedProcess, set]:
    base = dict(os.environ, MODE="on", IGNORE="", EVENT=event)
    base.update(env)
    r = subprocess.run(["bash", "-c", script], cwd=repo, env=base, capture_output=True, text=True, timeout=60)
    hits = set(re.findall(r"^::(?:error|warning) file=([^,]+),line=(\d+)::", r.stdout, re.M))
    return r, {(f, int(n)) for f, n in hits}


DOC = """# Guide

## Hello, World!

## Setup

## Setup

## The `run` step

<a id="custom-spot"></a>
"""

# (name, base files, PR files, renames, fire kwargs, expected exit, expected (file, line) set)
CASES = [
    ("good relative link -> pass", {"docs/guide.md": DOC}, {"README.md": "[g](docs/guide.md)\n"}, None, {}, 0, set()),
    ("missing file -> reported", {}, {"README.md": "ok\n[x](docs/nope.md)\n"}, None, {}, 1, {("README.md", 2)}),
    ("anchor in another file, punctuation slug -> pass",
     {"docs/guide.md": DOC}, {"README.md": "[h](docs/guide.md#hello-world)\n"}, None, {}, 0, set()),
    ("duplicate heading -> -1 suffix -> pass",
     {"docs/guide.md": DOC}, {"README.md": "[s](docs/guide.md#setup-1)\n"}, None, {}, 0, set()),
    ("heading with a code span -> pass",
     {"docs/guide.md": DOC}, {"README.md": "[r](docs/guide.md#the-run-step)\n"}, None, {}, 0, set()),
    ("explicit HTML id -> pass",
     {"docs/guide.md": DOC}, {"README.md": "[c](docs/guide.md#custom-spot)\n"}, None, {}, 0, set()),
    ("missing anchor -> reported",
     {"docs/guide.md": DOC}, {"README.md": "[m](docs/guide.md#install)\n"}, None, {}, 1, {("README.md", 1)}),
    ("same-file anchor, case-insensitive -> pass",
     {}, {"README.md": "# Top\n\n[t](#TOP)\n"}, None, {}, 0, set()),
    ("same-file missing anchor -> reported", {}, {"README.md": "# Top\n\n[t](#bottom)\n"}, None, {}, 1, {("README.md", 3)}),
    ("leading slash is the repo root -> pass",
     {"docs/guide.md": DOC}, {"a/b/c.md": "[g](/docs/guide.md)\n"}, None, {}, 0, set()),
    ("image, reference definition and HTML href are checked",
     {}, {"README.md": "![i](img.png)\n\n[r]: ref.md\n\n<a href=\"html.md\">h</a>\n"}, None, {}, 1,
     {("README.md", 1), ("README.md", 3), ("README.md", 5)}),
    ("percent-encoded space and a folder link -> pass",
     {"my notes/a.md": "x\n", "docs/guide.md": DOC}, {"README.md": "[n](my%20notes/a.md) [d](docs/)\n"}, None, {}, 0, set()),
    ("link escaping the repo -> reported", {}, {"README.md": "[o](../../etc/passwd)\n"}, None, {}, 1, {("README.md", 1)}),
    ("inline code and fenced code are skipped [control]",
     {}, {"README.md": "`[x](nope.md)`\n\n```md\n[y](nope.md)\n```\n\n~~~\n[z](nope.md)\n~~~\n"}, None, {}, 0, set()),
    ("absolute URLs, mailto and placeholders are skipped [control]",
     {}, {"README.md": "[w](https://x.invalid/a.md) [m](mailto:a@b) [p](${CLAUDE_PLUGIN_ROOT}/x.md) [s](//cdn/x)\n"},
     None, {}, 0, set()),
    ("line anchor into a code file is not a heading check [control]",
     {"src/a.py": "x = 1\n"}, {"README.md": "[l](src/a.py#L1)\n"}, None, {}, 0, set()),
    ("unchanged file with an old broken link is not this PR's fault [control]",
     {"old.md": "[x](gone-long-ago.md)\n"}, {"README.md": "fine\n"}, None, {}, 0, set()),
    ("PR deletes a file an unchanged doc links to -> reported",
     {"docs/guide.md": DOC, "README.md": "see\n[g](docs/guide.md)\n"}, {"docs/guide.md": None}, None, {}, 1, {("README.md", 2)}),
    ("PR renames a file an unchanged doc links to -> reported",
     {"docs/guide.md": DOC, "README.md": "[g](docs/guide.md#setup)\n"}, {}, {"docs/guide.md": "docs/start.md"}, {}, 1,
     {("README.md", 1)}),
    ("ignored glob -> skipped [control]", {}, {"vendor/x.md": "[x](nope.md)\n"}, None, {"IGNORE": "vendor/*"}, 0, set()),
    ("manual run checks every file, old ones included",
     {"old.md": "[x](gone-long-ago.md)\n"}, {"README.md": "fine\n"}, None, {"event": "workflow_dispatch"}, 1, {("old.md", 1)}),
    ("warn mode reports but passes", {}, {"README.md": "[x](nope.md)\n"}, None, {"MODE": "warn"}, 0, {("README.md", 1)}),
    ("off mode -> nothing checked [control]", {}, {"README.md": "[x](nope.md)\n"}, None, {"MODE": "off"}, 0, set()),
    ("unknown mode -> fails before checking", {}, {"README.md": "[x](nope.md)\n"}, None, {"MODE": "strict"}, 1, set()),
]


def static_checks(wf: dict, job: dict) -> list[tuple[str, bool]]:
    on = wf.get("on", wf.get(True))
    co = job["steps"][0]
    return [
        ("triggers: pull_request and workflow_dispatch, never pull_request_target",
         set(on) == {"pull_request", "workflow_dispatch"}),
        ("permissions: contents read only", wf["permissions"] == {"contents": "read"}),
        ("checkout pinned to a commit, depth 2 for the merge parent, no persisted token",
         re.fullmatch(r"actions/checkout@[0-9a-f]{40}", co["uses"]) is not None
         and co["with"] == {"fetch-depth": 2, "persist-credentials": False}),
    ]


def main() -> int:
    wf, job = extract()
    script = job["steps"][1]["run"]
    failed = 0
    checks = static_checks(wf, job)
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        failed += not ok

    for name, base, pr, renames, kw, want_rc, want in CASES:
        repo = build(base, pr, renames)
        r, hits = fire(script, repo, **kw)
        ok = r.returncode == want_rc and hits == want and "Traceback" not in r.stderr
        if "unknown mode" in name:
            ok = ok and "::error::DOCS_LINKS must be" in r.stdout
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            print(f"      rc={r.returncode} hits={sorted(hits)}\n      stdout={r.stdout!r}\n      stderr={r.stderr[-800:]!r}")
        failed += not ok

    total = len(checks) + len(CASES)
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

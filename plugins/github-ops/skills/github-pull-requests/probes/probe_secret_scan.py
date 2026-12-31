#!/usr/bin/env python3
"""Run secret-scan.yml's real `run:` script with a stub gitleaks, and optionally the real one.

The script is pulled out of the workflow file, not copied, so the probe can't drift from
what ships. Offline (the default, and what CI runs), each case builds a throwaway repo, packs
a stub `gitleaks` into a tarball served from a file:// URL, and asserts the exit code, the
commit range the script hands to gitleaks, and that a tampered download never runs.

    python3 probe_secret_scan.py          # offline: bash, git, curl, sha256sum, PyYAML
    python3 probe_secret_scan.py --live   # also downloads the pinned gitleaks and scans planted secrets

The planted token is built at run time, so no secret-shaped string sits in this file.
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import secrets
import string
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parent.parent / "assets" / "secret-scan.yml"
GIT_ENV = {"GIT_AUTHOR_NAME": "p", "GIT_AUTHOR_EMAIL": "p@example.invalid",
           "GIT_COMMITTER_NAME": "p", "GIT_COMMITTER_EMAIL": "p@example.invalid"}
STUB = """#!/bin/bash
printf '%s\\n' "$@" > "$STUB_LOG"
exit "${STUB_RC:-0}"
"""


def extract() -> tuple[dict, dict, dict]:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    job = wf["jobs"]["gitleaks"]
    return wf, job, job["steps"][1]


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false", *args],
                          cwd=repo, check=True, capture_output=True, text=True,
                          env=dict(os.environ, **GIT_ENV)).stdout.strip()


def commit(repo: Path, files: dict[str, str | None], msg: str) -> str:
    for name, text in files.items():
        p = repo / name
        if text is None:
            p.unlink()
        else:
            p.write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", msg)
    return git(repo, "rev-parse", "HEAD")


def pr_repo(pr_commits: list[dict]) -> Path:
    """main has one commit; branch pr adds pr_commits; HEAD is the --no-ff merge, as pull_request checks out."""
    repo = Path(tempfile.mkdtemp(prefix="secret-scan-"))
    git(repo, "init", "-q")
    commit(repo, {"README.md": "hello\n"}, "base")
    git(repo, "switch", "-q", "-c", "pr")
    for i, files in enumerate(pr_commits):
        commit(repo, files, f"pr {i}")
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge", "pr")
    return repo


def push_repo() -> tuple[Path, str, str]:
    repo = Path(tempfile.mkdtemp(prefix="secret-scan-"))
    git(repo, "init", "-q")
    before = commit(repo, {"README.md": "one\n"}, "one")
    commit(repo, {"README.md": "two\n"}, "two")
    after = commit(repo, {"README.md": "three\n"}, "three")
    return repo, before, after


def tarball(dest: Path, version: str, member: str = "gitleaks", body: bytes = STUB.encode()) -> str:
    """Write the release-shaped tarball under dest; return its sha256."""
    d = dest / f"v{version}"
    d.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        info = tarfile.TarInfo(member)
        info.size, info.mode = len(body), 0o755
        tar.addfile(info, io.BytesIO(body))
    data = buf.getvalue()
    (d / f"gitleaks_{version}_linux_x64.tar.gz").write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def fire(script: str, repo: Path, base_url: str, sha: str, version: str = "9.9.9", event: str = "pull_request",
         before: str = "", after: str = "", rc: int = 0, **env) -> tuple[subprocess.CompletedProcess, list[str]]:
    log = Path(tempfile.mkstemp(prefix="stub-args-")[1])
    log.write_text("")
    e = dict(os.environ, MODE="on", GITLEAKS_VERSION=version, GITLEAKS_SHA256=sha, GITLEAKS_BASE=base_url,
             EVENT=event, BEFORE=before, AFTER=after, STUB_LOG=str(log), STUB_RC=str(rc))
    e.update(env)
    r = subprocess.run(["bash", "-c", script], cwd=repo, env=e, capture_output=True, text=True, timeout=120)
    args = log.read_text().splitlines()
    log.unlink()
    return r, args


def report(ok: bool, name: str, r: subprocess.CompletedProcess, args=None) -> int:
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        print(f"      rc={r.returncode} args={args}\n      stdout={r.stdout!r}\n      stderr={r.stderr[-600:]!r}")
    return not ok


def static_checks(wf: dict, job: dict, step: dict) -> list[tuple[str, bool]]:
    on = wf.get("on", wf.get(True))
    co = job["steps"][0]
    env = step["env"]
    return [
        ("triggers: pull_request and push, never pull_request_target", set(on) == {"pull_request", "push"}),
        ("pushes are scanned only on the default branch",
         "format('refs/heads/{0}', github.event.repository.default_branch)" in job["if"]),
        ("permissions: contents read only", wf["permissions"] == {"contents": "read"}),
        ("checkout pinned to a commit, full history, no persisted token",
         re.fullmatch(r"actions/checkout@[0-9a-f]{40}", co["uses"]) is not None
         and co["with"] == {"fetch-depth": 0, "persist-credentials": False}),
        ("gitleaks pinned: exact version and a 64-hex SHA-256 in the file, not a variable",
         re.fullmatch(r"\d+\.\d+\.\d+", env["GITLEAKS_VERSION"]) is not None
         and re.fullmatch(r"[0-9a-f]{64}", env["GITLEAKS_SHA256"]) is not None),
        ("findings are redacted", "--redact" in step["run"]),
    ]


def offline(script: str) -> tuple[int, int]:
    failed = 0
    srv = Path(tempfile.mkdtemp(prefix="gitleaks-release-"))
    base = f"file://{srv}"
    sha = tarball(srv, "9.9.9")

    repo = pr_repo([{"a.txt": "a\n"}, {"b.txt": "b\n"}])
    r, args = fire(script, repo, base, sha)
    ok = r.returncode == 0 and "--log-opts=HEAD^1..HEAD^2" in args and "--redact" in args and args[:2] == ["git", "."]
    failed += report(ok, "PR: scans exactly HEAD^1..HEAD^2, redacted; clean -> pass", r, args)

    r, args = fire(script, repo, base, sha, rc=2)
    failed += report(r.returncode == 1 and "::error::gitleaks found a secret" in r.stdout,
                     "PR: a finding (gitleaks exit 2) -> fails with ::error::", r, args)

    r, args = fire(script, repo, base, sha, rc=3)
    failed += report(r.returncode == 1 and "::error::gitleaks failed (exit 3)" in r.stdout,
                     "gitleaks crashing (other exit) -> fails, not read as clean", r, args)

    prepo, before, after = push_repo()
    r, args = fire(script, prepo, base, sha, event="push", before=before, after=after)
    failed += report(r.returncode == 0 and f"--log-opts={before}..{after}" in args,
                     "push: scans before..after", r, args)

    r, args = fire(script, prepo, base, sha, event="push", before="0" * 40, after=after)
    failed += report(r.returncode == 0 and f"--log-opts=-1 {after}" in args and "::warning::" in r.stdout,
                     "push of a new branch (zero before) -> head commit only, with a warning", r, args)

    r, args = fire(script, prepo, base, sha, event="push", before="f" * 40, after=after)
    failed += report(r.returncode == 0 and f"--log-opts=-1 {after}" in args,
                     "push with a before commit not in history (force push) -> head commit only", r, args)

    r, args = fire(script, repo, base, "0" * 64)
    failed += report(r.returncode == 1 and "SHA-256 check" in r.stdout and not args,
                     "checksum mismatch -> fails, the binary never runs [control]", r, args)

    r, args = fire(script, repo, base, sha, version="1.0.0")
    failed += report(r.returncode == 1 and "Could not download" in r.stdout and not args,
                     "download fails -> fails loudly, nothing runs", r, args)

    sha_other = tarball(srv, "8.8.8", member="README")
    r, args = fire(script, repo, base, sha_other, version="8.8.8")
    failed += report(r.returncode == 1 and "no gitleaks binary" in r.stdout and not args,
                     "archive without the binary -> fails loudly", r, args)

    r, args = fire(script, repo, base, sha, MODE="off")
    failed += report(r.returncode == 0 and not args, "off mode -> nothing scanned [control]", r, args)

    r, args = fire(script, repo, base, sha, MODE="maybe")
    failed += report(r.returncode == 1 and "::error::SECRET_SCAN must be" in r.stdout and not args,
                     "unknown mode -> fails before downloading", r, args)
    return failed, 11


def live(script: str, step: dict) -> tuple[int, int]:
    """Real gitleaks, real download. Not run in CI (needs network)."""
    env = step["env"]
    token = "ghp" + "_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))
    failed = 0
    common = dict(sha=env["GITLEAKS_SHA256"], version=env["GITLEAKS_VERSION"],
                  base_url="https://github.com/gitleaks/gitleaks/releases/download")

    repo = pr_repo([{"config.py": f'TOKEN = "{token}"\n'}, {"config.py": "TOKEN = None\n"}])
    r, _ = fire(script, repo, **common)
    ok = r.returncode == 1 and "found a secret" in r.stdout and token not in r.stdout + r.stderr
    failed += report(ok, "live: token added then deleted inside the PR -> fails, token never printed", r)

    clean = pr_repo([{"notes.md": "no secrets here\n"}])
    r, _ = fire(script, clean, **common)
    failed += report(r.returncode == 0 and "No secrets found" in r.stdout, "live: clean PR -> pass", r)

    old = Path(tempfile.mkdtemp(prefix="secret-scan-"))
    git(old, "init", "-q")
    commit(old, {"config.py": f'TOKEN = "{token}"\n'}, "old leak on main")
    git(old, "switch", "-q", "-c", "pr")
    commit(old, {"notes.md": "unrelated\n"}, "pr")
    git(old, "switch", "-q", "main")
    git(old, "merge", "-q", "--no-ff", "-m", "merge", "pr")
    r, _ = fire(script, old, **common)
    failed += report(r.returncode == 0, "live: a secret already on the base is not this PR's [control]", r)
    return failed, 3


def main() -> int:
    wf, job, step = extract()
    script = step["run"]
    failed, total = 0, 0
    for name, ok in static_checks(wf, job, step):
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        failed += not ok
        total += 1
    f, t = offline(script)
    failed, total = failed + f, total + t
    if "--live" in sys.argv:
        f, t = live(script, step)
        failed, total = failed + f, total + t
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

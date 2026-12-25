#!/usr/bin/env python3
"""Run delete-merged-branch.yml's real `run:` script against a fake GitHub API.

The script is pulled out of the workflow file, not copied, so the probe can't drift from
what ships. It runs under real bash and python3 against a local HTTP server that serves the
ref, branch, branch-rules and open-PR endpoints from an in-memory table. Each case sets the
table and the merged PR's branch, then asserts the exit code and the exact deletes. Most
cases are controls (no delete expected): they guard against a script that "passes" by
deleting every branch it sees.

    python3 probe_delete_branch.py        # exit 0 = every case passed
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import yaml

WORKFLOW = Path(__file__).resolve().parent.parent / "assets" / "delete-merged-branch.yml"
REPO = "Owner/Repo"
SHA = "a" * 40


class Fake:
    root = ""
    branches: dict[str, dict] = {}   # name -> {sha, protected, rules}
    pulls: list[dict] = []           # open PRs: {number, base, head}
    deletes: list[str] = []
    fail: set[str] = set()           # endpoint kinds that answer 500
    delete_status = 204


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code: int, body=None) -> None:
        data = b"" if body is None else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _route(self, method: str):
        url = urlsplit(self.path)
        path, q = unquote(url.path), parse_qs(url.query)
        m = re.fullmatch(r"/repos/Owner/Repo/(git/refs?/heads|branches|rules/branches|pulls)/?(.*)", path)
        if not m:
            return self._send(404, {"message": "Not Found"})
        kind, name = m.group(1), m.group(2)
        if kind in Fake.fail:
            return self._send(500, {"message": "injected failure"})
        b = Fake.branches.get(name)
        if method == "GET" and kind == "git/ref/heads":
            return self._send(404, {"message": "Not Found"}) if b is None else \
                self._send(200, {"ref": f"refs/heads/{name}", "object": {"type": "commit", "sha": b["sha"]}})
        if method == "GET" and kind == "branches":
            return self._send(404, {"message": "Branch not found"}) if b is None else \
                self._send(200, {"name": name, "protected": b.get("protected", False)})
        if method == "GET" and kind == "rules/branches":
            return self._send(200, [{"type": t} for t in (b or {}).get("rules", [])])
        if method == "GET" and kind == "pulls":
            if q.get("state") != ["open"]:
                return self._send(422, {"message": "probe expects state=open"})
            if "base" in q:
                hits = [p for p in Fake.pulls if p["base"] == q["base"][0]]
            elif "head" in q:
                hits = [p for p in Fake.pulls if f"Owner:{p['head']}" == q["head"][0]]
            else:
                hits = Fake.pulls
            return self._send(200, [{"number": p["number"]} for p in hits])
        if method == "DELETE" and kind == "git/refs/heads":
            if Fake.delete_status != 204:
                return self._send(Fake.delete_status, {"message": "Cannot delete this protected branch"})
            if b is None:
                return self._send(422, {"message": "Reference does not exist"})
            Fake.deletes.append(name)
            Fake.branches.pop(name)
            return self._send(204)
        return self._send(405, {"message": "unexpected call"})

    def do_GET(self):
        self._route("GET")

    def do_DELETE(self):
        self._route("DELETE")


def extract() -> tuple[str, str]:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    job = wf["jobs"]["delete-branch"]
    return job["steps"][0]["run"], job["if"]


def fire(script: str, branch: str, mode: str = "on", labels=(), head_repo: str = REPO,
         head_sha: str = SHA, api: str = "") -> subprocess.CompletedProcess:
    env = dict(os.environ, TOKEN="builtin", MODE=mode, KEEP_LABEL="keep-branch", API=api or Fake.root,
               REPO=REPO, PR="99", BRANCH=branch, HEAD_SHA=head_sha, HEAD_REPO=head_repo,
               DEFAULT="main", LABELS=json.dumps(list(labels)))
    for var in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        env.pop(var, None)  # the fake API is local; a sandbox proxy would intercept it
    return subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, timeout=60)


def B(sha=SHA, protected=False, rules=()) -> dict:
    return {"sha": sha, "protected": protected, "rules": list(rules)}


SELF = {"number": 99, "base": "main", "head": "feat/x"}  # the merged PR, in case a list still shows it
# (name, branches, open PRs, fire kwargs, expected exit, expected deletes)
CASES = [
    ("merged same-repo branch with a slash -> deleted",
     {"feat/x": B()}, [], {"branch": "feat/x"}, 0, ["feat/x"]),
    ("the merged PR itself in the open list does not block it",
     {"feat/x": B()}, [SELF], {"branch": "feat/x"}, 0, ["feat/x"]),
    ("branch name with characters that need encoding -> deleted",
     {"fix/a#b c": B()}, [], {"branch": "fix/a#b c"}, 0, ["fix/a#b c"]),
    ("default branch -> kept [control]",
     {"main": B()}, [], {"branch": "main"}, 0, []),
    ("PR from a fork -> warning, kept [control]",
     {"feat/x": B()}, [], {"branch": "feat/x", "head_repo": "Someone/Repo"}, 0, []),
    ("fork that was deleted (no head repo) -> kept [control]",
     {"feat/x": B()}, [], {"branch": "feat/x", "head_repo": ""}, 0, []),
    ("keep-branch label -> kept [control]",
     {"feat/x": B()}, [], {"branch": "feat/x", "labels": ["keep-branch"]}, 0, []),
    ("off mode -> kept [control]",
     {"feat/x": B()}, [], {"branch": "feat/x", "mode": "off"}, 0, []),
    ("unknown mode -> fails before any delete",
     {"feat/x": B()}, [], {"branch": "feat/x", "mode": "yes"}, 1, []),
    ("branch already gone -> success, nothing to do",
     {}, [], {"branch": "feat/x"}, 0, []),
    ("branch moved after the merge -> kept [control]",
     {"feat/x": B(sha="b" * 40)}, [], {"branch": "feat/x"}, 0, []),
    ("protected branch -> kept [control]",
     {"release/1.x": B(protected=True)}, [], {"branch": "release/1.x"}, 0, []),
    ("ruleset restricts deletion -> kept [control]",
     {"feat/x": B(rules=("pull_request", "deletion"))}, [], {"branch": "feat/x"}, 0, []),
    ("ruleset without a deletion rule -> deleted",
     {"feat/x": B(rules=("pull_request", "non_fast_forward"))}, [], {"branch": "feat/x"}, 0, ["feat/x"]),
    ("still the base of a stacked open PR -> kept [control]",
     {"feat/x": B()}, [{"number": 7, "base": "feat/x", "head": "feat/y"}], {"branch": "feat/x"}, 0, []),
    ("still the head of another open PR -> kept [control]",
     {"feat/x": B()}, [{"number": 8, "base": "release/1.x", "head": "feat/x"}], {"branch": "feat/x"}, 0, []),
    ("unrelated open PRs don't block it",
     {"feat/x": B()}, [{"number": 9, "base": "main", "head": "feat/z"}], {"branch": "feat/x"}, 0, ["feat/x"]),
]

# (name, failing endpoint kind) -> non-zero exit, ::error::, nothing deleted
FAULTS = [
    ("ref lookup 500 -> fails loudly, kept", "git/ref/heads"),
    ("branch lookup 500 -> fails loudly, kept", "branches"),
    ("ruleset lookup 500 -> fails loudly, kept", "rules/branches"),
    ("open-PR lookup 500 -> fails loudly, kept", "pulls"),
]


def reset(branches: dict, pulls: list) -> None:
    Fake.branches = {k: dict(v) for k, v in branches.items()}
    Fake.pulls = [dict(p) for p in pulls]
    Fake.deletes, Fake.fail, Fake.delete_status = [], set(), 204


def report(ok: bool, name: str, r: subprocess.CompletedProcess) -> int:
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        print(f"      rc={r.returncode} deletes={Fake.deletes}\n      stdout={r.stdout!r}\n      stderr={r.stderr!r}")
    return not ok


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Fake.root = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    script, condition = extract()
    failed = 0

    ok = condition.replace(" ", "") == "github.event.pull_request.merged==true"
    print(f"{'PASS' if ok else 'FAIL'}  job runs only for merged PRs (if: {condition})")
    failed += not ok

    for name, branches, pulls, kw, want_rc, want in CASES:
        reset(branches, pulls)
        r = fire(script, **kw)
        failed += report(r.returncode == want_rc and Fake.deletes == want, name, r)

    for name, kind in FAULTS:
        reset({"feat/x": B()}, [])
        Fake.fail = {kind}
        r = fire(script, "feat/x")
        failed += report(r.returncode != 0 and "::error::" in r.stdout and Fake.deletes == [], name, r)

    # The delete itself refused (a rule the lookups missed): fail loudly, not silently.
    reset({"feat/x": B()}, [])
    Fake.delete_status = 422
    r = fire(script, "feat/x")
    failed += report(r.returncode != 0 and "::error::" in r.stdout and Fake.deletes == [],
                     "delete refused with 422 -> fails loudly", r)

    # Transport failure (nothing listening): the run must fail with ::error::, not crash.
    reset({"feat/x": B()}, [])
    r = fire(script, "feat/x", api="http://127.0.0.1:9")
    failed += report(r.returncode != 0 and "::error::" in r.stdout and "Traceback" not in r.stderr,
                     "transport failure -> fails loudly with ::error::", r)

    server.shutdown()
    total = 1 + len(CASES) + len(FAULTS) + 2
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

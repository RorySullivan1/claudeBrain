#!/usr/bin/env python3
"""Run dependabot-automerge.yml's real `run:` script against a fake GitHub API.

The script is pulled out of the workflow file, not copied, so the probe can't drift from
what ships. It runs under real bash and python3 against a local HTTP server that fakes the
repo lookup and the GraphQL endpoint. Each case sets the update type, the repo's auto-merge
setting and GraphQL's answer, then asserts the exit code and the **exact list of
enablePullRequestAutoMerge calls**. The job's `if:`, the pinned action and the permissions
are checked from the file too.

    python3 probe_dependabot_automerge.py     # exit 0 = every case passed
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

import yaml

ASSETS = Path(__file__).resolve().parent.parent / "assets"
WORKFLOW = ASSETS / "dependabot-automerge.yml"
CONFIG = ASSETS / "dependabot.yml"
PATCH, MINOR, MAJOR = (f"version-update:semver-{k}" for k in ("patch", "minor", "major"))


class Fake:
    root = ""
    allow: bool | None = True
    repo_status = 200
    gql_status = 200
    gql_errors: list[dict] = []
    calls: list[tuple] = []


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

    def do_GET(self):
        if self.path != "/repos/Owner/Repo":
            return self._send(404, {"message": "Not Found"})
        if Fake.repo_status != 200:
            return self._send(Fake.repo_status, {"message": "injected failure"})
        body = {"full_name": "Owner/Repo"}
        if Fake.allow is not None:
            body["allow_auto_merge"] = Fake.allow
        return self._send(200, body)

    def do_POST(self):
        if self.path != "/graphql":
            return self._send(404, {"message": "Not Found"})
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
        if "enablePullRequestAutoMerge" not in req.get("query", ""):
            return self._send(400, {"message": "unexpected query"})
        v = req.get("variables", {})
        Fake.calls.append((v.get("id"), v.get("method")))
        if Fake.gql_status != 200:
            return self._send(Fake.gql_status, {"message": "injected failure"})
        if Fake.gql_errors:
            return self._send(200, {"data": {"enablePullRequestAutoMerge": None}, "errors": Fake.gql_errors})
        return self._send(200, {"data": {"enablePullRequestAutoMerge": {"pullRequest": {"number": 7}}}})


def extract() -> tuple[dict, dict]:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return wf, wf["jobs"]["automerge"]


def fire(script: str, kind: str = PATCH, api: str = "", **env) -> subprocess.CompletedProcess:
    root = api or Fake.root
    base = dict(os.environ, TOKEN="builtin", MODE="patch", METHOD="squash", UPDATE_TYPE=kind,
                DEPS="actions/checkout", API=root, GRAPHQL=f"{root}/graphql", REPO="Owner/Repo",
                PR="7", NODE_ID="PR_node7")
    base.update(env)
    for var in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        base.pop(var, None)  # the fake API is local; a sandbox proxy would intercept it
    return subprocess.run(["bash", "-c", script], env=base, capture_output=True, text=True, timeout=60)


def reset(allow=True, errors=(), repo_status=200, gql_status=200) -> None:
    Fake.allow, Fake.gql_errors, Fake.calls = allow, list(errors), []
    Fake.repo_status, Fake.gql_status = repo_status, gql_status


ON = [("PR_node7", "SQUASH")]
CLEAN = [{"message": "Pull request Pull request is in clean status"}]
# (name, reset kwargs, fire kwargs, expected exit, expected calls, phrase in stdout)
CASES = [
    ("patch update -> auto-merge on (squash)", {}, {}, 0, ON, "Auto-merge (squash) is on"),
    ("minor update in patch mode -> left [control]", {}, {"kind": MINOR}, 0, [], "leaves it for a human"),
    ("major update -> left [control]", {}, {"kind": MAJOR}, 0, [], "leaves it for a human"),
    ("major update in minor mode -> left [control]", {}, {"kind": MAJOR, "MODE": "minor"}, 0, [], "leaves it"),
    ("minor update in minor mode -> auto-merge on", {}, {"kind": MINOR, "MODE": "minor"}, 0, ON, "is on"),
    ("patch update in minor mode -> auto-merge on", {}, {"MODE": "minor"}, 0, ON, "is on"),
    ("unknown update type -> left [control]", {}, {"kind": ""}, 0, [], "unknown type"),
    ("off mode -> left [control]", {}, {"MODE": "off"}, 0, [], "is off"),
    ("merge method rebase", {}, {"METHOD": "rebase"}, 0, [("PR_node7", "REBASE")], "(rebase)"),
    ("repo disallows auto-merge -> warns, no call [control]", {"allow": False}, {}, 0, [], "::warning::"),
    ("setting absent from the repo payload -> tries", {"allow": None}, {}, 0, ON, "is on"),
    ("nothing required (clean status) -> warns, merges nothing", {"errors": CLEAN}, {}, 0, ON, "rather than merged unchecked"),
]

SETTINGS = [
    ("unknown mode", {"MODE": "all"}, "DEPENDABOT_AUTOMERGE must be"),
    ("unknown method", {"METHOD": "fast-forward"}, "DEPENDABOT_MERGE_METHOD must be"),
]

FAULTS = [
    ("repo lookup 500", {"repo_status": 500}, []),
    ("GraphQL error other than clean status", {"errors": [{"message": "Resource not accessible by integration"}]}, ON),
    ("GraphQL HTTP 502", {"gql_status": 502}, ON),
]


def report(ok: bool, name: str, r: subprocess.CompletedProcess) -> int:
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        print(f"      rc={r.returncode} calls={Fake.calls}\n      stdout={r.stdout!r}\n      stderr={r.stderr!r}")
    return not ok


def static_checks(wf: dict, job: dict) -> list[tuple[str, bool]]:
    on = wf.get("on", wf.get(True))
    uses = [s.get("uses", "") for s in job["steps"] if "uses" in s]
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    upd = cfg["updates"][0]
    return [
        ("triggers on pull_request only", set(on) == {"pull_request"}),
        ("job runs only for PRs opened by dependabot[bot]",
         job["if"].replace(" ", "") == "github.event.pull_request.user.login=='dependabot[bot]'"),
        ("every action pinned to a full commit SHA", bool(uses) and all(re.search(r"@[0-9a-f]{40}$", u) for u in uses)),
        ("permissions: contents and pull-requests write, nothing else",
         wf["permissions"] == {"contents": "write", "pull-requests": "write"}),
        ("dependabot.yml: v2, github-actions, commit prefix ci with scope",
         cfg["version"] == 2 and upd["package-ecosystem"] == "github-actions"
         and upd["commit-message"] == {"prefix": "ci", "include": "scope"}),
    ]


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Fake.root = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    wf, job = extract()
    script = next(s["run"] for s in job["steps"] if "run" in s)
    failed = 0

    for name, ok in static_checks(wf, job):
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        failed += not ok

    for name, rk, kw, want_rc, want_calls, phrase in CASES:
        reset(**rk)
        r = fire(script, **kw)
        ok = r.returncode == want_rc and Fake.calls == want_calls and phrase in r.stdout
        failed += report(ok and "Traceback" not in r.stderr, name, r)

    for name, kw, phrase in SETTINGS:
        reset()
        r = fire(script, **kw)
        failed += report(r.returncode == 1 and f"::error::{phrase}" in r.stdout and not Fake.calls,
                         f"misconfiguration fails before any call: {name}", r)

    for name, rk, want_calls in FAULTS:
        reset(**rk)
        r = fire(script)
        ok = r.returncode == 1 and "::error::" in r.stdout and Fake.calls == want_calls
        failed += report(ok and "Traceback" not in r.stderr, f"{name} -> fails loudly", r)

    reset()
    r = fire(script, api="http://127.0.0.1:9")
    failed += report(r.returncode != 0 and "::error::" in r.stdout and "Traceback" not in r.stderr,
                     "transport failure -> fails loudly with ::error::", r)

    server.shutdown()
    total = len(static_checks(wf, job)) + len(CASES) + len(SETTINGS) + len(FAULTS) + 1
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

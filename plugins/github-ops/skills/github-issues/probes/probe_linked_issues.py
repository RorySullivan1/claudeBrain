#!/usr/bin/env python3
"""Run linked-issues-on-merge.yml's real `run:` script against a fake GitHub API.

The script is pulled out of the workflow file, not copied, so the probe can't drift from
what ships. It runs under real bash and python3 against a local HTTP server that serves the
issue, parent, comment and GraphQL endpoints from an in-memory table. Each case sets the
table and the merged PR's base, mode and body, then asserts the exit code and the exact
writes, including which token each write used. The controls (no write expected) guard
against a script that "passes" by closing or deleting everything it sees.

    python3 probe_linked_issues.py        # exit 0 = every case passed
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

WORKFLOW = Path(__file__).resolve().parent.parent / "assets" / "linked-issues-on-merge.yml"
REPO = "Owner/Repo"


class Fake:
    issues: dict[int, dict] = {}
    writes: list[tuple] = []
    fail: set[str] = set()
    gql_errors = False


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code: int, body) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _token(self) -> str:
        return self.headers.get("Authorization", "").removeprefix("Bearer ")

    def _issue_json(self, n: int) -> dict:
        i = Fake.issues[n]
        out = {"number": n, "node_id": f"I_{n}", "title": i.get("title", f"issue {n}"),
               "state": i["state"], "labels": [{"name": x} for x in i.get("labels", [])],
               "sub_issues_summary": {"total": i.get("kids", 0)}}
        if i.get("pr"):
            out["pull_request"] = {"url": "x"}
        return out

    def _route(self, method: str):
        path = self.path.partition("?")[0]
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if path in Fake.fail:
            return self._send(500, {"message": "injected failure"})
        if path == "/graphql" and method == "POST":
            n = int(body["variables"]["id"].removeprefix("I_"))
            if Fake.gql_errors:
                return self._send(200, {"errors": [{"message": "must have admin rights"}]})
            Fake.writes.append(("DELETE", n, self._token()))
            Fake.issues.pop(n, None)
            return self._send(200, {"data": {"deleteIssue": {"clientMutationId": None}}})
        m = re.fullmatch(r"/repos/Owner/Repo/issues/(\d+)(/parent|/comments)?", path)
        if not m or int(m.group(1)) not in Fake.issues:
            return self._send(404, {"message": "Not Found"})
        n, tail = int(m.group(1)), m.group(2)
        if method == "GET" and tail is None:
            return self._send(200, self._issue_json(n))
        if method == "GET" and tail == "/parent":
            p = Fake.issues[n].get("parent")
            return self._send(404, {"message": "Not Found"}) if p is None else self._send(200, self._issue_json(p))
        if method == "PATCH" and tail is None:
            Fake.issues[n]["state"] = body["state"]
            Fake.writes.append(("CLOSE", n, body.get("state_reason"), self._token()))
            return self._send(200, self._issue_json(n))
        if method == "POST" and tail == "/comments":
            Fake.writes.append(("COMMENT", n))
            return self._send(201, {"id": 1, "body": body["body"]})
        return self._send(405, {"message": "unexpected call"})

    def do_GET(self):
        self._route("GET")

    def do_PATCH(self):
        self._route("PATCH")

    def do_POST(self):
        self._route("POST")


def extract() -> tuple[str, str]:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    job = wf["jobs"]["linked-issues"]
    return job["steps"][0]["run"], job["if"]


def fire(script: str, base: str, body: str, mode: str = "close", admin: str = "",
         api: str = "", head: str = REPO) -> subprocess.CompletedProcess:
    root = api or Fake.root
    env = dict(os.environ, TOKEN=admin or "builtin", ADMIN_TOKEN=admin, MODE=mode,
               DELETE_LABEL="delete-on-merge", API=root, GRAPHQL=f"{root}/graphql",
               SERVER="https://github.com", REPO=REPO, PR="99", BASE=base, DEFAULT="main", HEAD_REPO=head, BODY=body)
    for var in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        env.pop(var, None)  # the fake API is local; a sandbox proxy would intercept it
    return subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, timeout=60)


def I(state="open", labels=(), parent=None, kids=0, pr=False) -> dict:
    return {"state": state, "labels": list(labels), "parent": parent, "kids": kids, "pr": pr}


D = ("delete-on-merge",)
FENCE = "```"
# (name, table, base, body, mode, admin token, expected exit, expected writes)
CASES = [
    ("close mode, release branch -> each keyword issue closed with a comment",
     {1: I(), 2: I(), 3: I()}, "release/1.x", "Closes #1, fixes #2\n\nPart of #3", "close", "", 0,
     [("CLOSE", 1, "completed", "builtin"), ("COMMENT", 1), ("CLOSE", 2, "completed", "builtin"), ("COMMENT", 2)]),
    ("default branch in close mode -> left to GitHub [control]",
     {1: I()}, "main", "Closes #1", "close", "", 0, []),
    ("one keyword covers one reference: 'Closes #1, #2' closes only #1",
     {1: I(), 2: I()}, "dev", "Closes #1, #2", "close", "", 0,
     [("CLOSE", 1, "completed", "builtin"), ("COMMENT", 1)]),
    ("keywords in HTML comments, fences and inline code are ignored [control]",
     {1: I(), 2: I(), 3: I()}, "dev",
     f"<!-- e.g. Closes #1 -->\n{FENCE}\nCloses #2\n{FENCE}\nSee `Fixes #3`.", "close", "", 0, []),
    ("words that only contain a keyword don't count [control]",
     {1: I()}, "dev", "prefixes #1 and closest #1", "close", "", 0, []),
    ("same-repo long forms close; repo case differs; other repo skipped",
     {4: I(), 5: I(), 6: I()}, "dev",
     "Resolves owner/repo#4\nCloses https://github.com/Owner/Repo/issues/5\nFixes Other/Thing#6",
     "close", "", 0,
     [("CLOSE", 4, "completed", "builtin"), ("COMMENT", 4), ("CLOSE", 5, "completed", "builtin"), ("COMMENT", 5)]),
    ("epic, pull request, already-closed and missing issues are skipped [control]",
     {1: I(kids=3), 2: I(pr=True), 3: I("closed")}, "dev", "Closes #1\nCloses #2\nCloses #3\nCloses #404",
     "close", "", 0, []),
    ("no keyword reference -> success, no write [control]",
     {1: I()}, "dev", "Refs #1", "close", "", 0, []),
    ("off mode -> no write [control]",
     {1: I()}, "dev", "Closes #1", "off", "", 0, []),
    ("unknown mode -> fails before any write",
     {1: I()}, "dev", "Closes #1", "remove", "", 1, []),
    ("delete mode without the admin secret -> fails before any write",
     {1: I(labels=D)}, "dev", "Closes #1", "delete", "", 1, []),
    ("delete mode -> only the labelled issue is deleted, with the admin token; PR gets a list",
     {1: I(labels=D), 2: I()}, "dev", "Closes #1\nCloses #2", "delete", "admin", 0,
     [("DELETE", 1, "admin"), ("CLOSE", 2, "completed", "admin"), ("COMMENT", 2), ("COMMENT", 99)]),
    ("delete mode on the default branch -> labelled deleted, unlabelled left to GitHub",
     {1: I(labels=D), 2: I()}, "main", "Fixes #1\nFixes #2", "delete", "admin", 0,
     [("DELETE", 1, "admin"), ("COMMENT", 99)]),
    ("delete mode, labelled sub-issue -> closed instead of deleted",
     {1: I(kids=1), 2: I(labels=D, parent=1)}, "dev", "Closes #2", "delete", "admin", 0,
     [("CLOSE", 2, "completed", "admin"), ("COMMENT", 2)]),
    ("delete mode, labelled epic -> neither deleted nor closed [control]",
     {1: I(labels=D, kids=2)}, "dev", "Closes #1", "delete", "admin", 0, []),
]

# (name, table, base, body, mode, failing path or "gql") -> non-zero exit, ::error::, and
# the other issues still handled.
FAULTS = [
    ("issue lookup 500 -> fails loudly, the other issue still closes",
     {1: I(), 2: I()}, "dev", "Closes #1\nCloses #2", "close", "/repos/Owner/Repo/issues/1",
     [("CLOSE", 2, "completed", "builtin"), ("COMMENT", 2)]),
    ("parent lookup 500 in delete mode -> not deleted, fails loudly",
     {1: I(labels=D)}, "dev", "Closes #1", "delete", "/repos/Owner/Repo/issues/1/parent", []),
    ("GraphQL answers 200 with errors -> counted as a failure, no PR comment",
     {1: I(labels=D)}, "dev", "Closes #1", "delete", "gql", []),
]


def reset(table: dict) -> None:
    Fake.issues = {k: dict(v) for k, v in table.items()}
    Fake.issues[99] = I(pr=True)  # the merged PR itself, which gets the deletion list
    Fake.writes, Fake.fail, Fake.gql_errors = [], set(), False


def report(ok: bool, name: str, r: subprocess.CompletedProcess) -> int:
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        print(f"      rc={r.returncode} writes={Fake.writes}\n      stdout={r.stdout!r}\n      stderr={r.stderr!r}")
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

    for name, table, base, body, mode, admin, want_rc, want in CASES:
        reset(table)
        r = fire(script, base, body, mode, admin)
        failed += report(r.returncode == want_rc and Fake.writes == want, name, r)

    for name, table, base, body, mode, path, want in FAULTS:
        reset(table)
        Fake.gql_errors = path == "gql"
        if path != "gql":
            Fake.fail = {path}
        r = fire(script, base, body, mode, "admin" if mode == "delete" else "")
        failed += report(r.returncode != 0 and "::error::" in r.stdout and Fake.writes == want, name, r)

    # A fork PR's token is read-only: warn and write nothing, rather than fail on a 403.
    reset({1: I()})
    r = fire(script, "dev", "Closes #1", head="Someone/Repo")
    failed += report(r.returncode == 0 and "::warning::" in r.stdout and Fake.writes == [],
                     "PR from a fork -> warning, no write [control]", r)

    # Transport failure (nothing listening): the run must fail with ::error::, not crash.
    reset({1: I()})
    r = fire(script, "dev", "Closes #1", api="http://127.0.0.1:9")
    failed += report(r.returncode != 0 and "::error::" in r.stdout and "Traceback" not in r.stderr,
                     "transport failure -> fails loudly with ::error::", r)

    server.shutdown()
    total = 1 + len(CASES) + len(FAULTS) + 2
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

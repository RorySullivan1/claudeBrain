#!/usr/bin/env python3
"""Run issue-triage.yml's real `run:` script against a fake GitHub API.

The script is pulled out of the workflow file, not copied, so the probe can't drift from
what ships. It runs under real bash and python3 against a local HTTP server that fakes the
author-history list, label creation, label add and comment endpoints. Each case fires one
`issues: opened` event and asserts the exit code and the **exact list of writes**.

    python3 probe_issue_triage.py         # exit 0 = every case passed
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import yaml

WORKFLOW = Path(__file__).resolve().parent.parent / "assets" / "issue-triage.yml"


class Fake:
    root = ""
    history: dict[str, list[int]] = {}  # login -> issue/PR numbers they opened
    writes: list[tuple] = []
    bodies: list[str] = []
    fail: dict[str, int] = {}
    known_labels: set[str] = set()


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

    def _body(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")

    def do_GET(self):
        url = urlsplit(self.path)
        q = parse_qs(url.query)
        if unquote(url.path) != "/repos/Owner/Repo/issues" or q.get("state") != ["all"]:
            return self._send(404, {"message": "Not Found"})
        if "history" in Fake.fail:
            return self._send(Fake.fail["history"], {"message": "injected failure"})
        nums = Fake.history.get(q.get("creator", [""])[0], [])
        per = int(q.get("per_page", ["30"])[0])
        return self._send(200, [{"number": n} for n in sorted(nums, reverse=True)[:per]])

    def do_POST(self):
        path = unquote(urlsplit(self.path).path)
        body = self._body()
        if path == "/repos/Owner/Repo/labels":
            if "create" in Fake.fail:
                return self._send(Fake.fail["create"], {"message": "injected failure"})
            if body["name"] in Fake.known_labels:
                return self._send(422, {"message": "Validation Failed"})
            Fake.known_labels.add(body["name"])
            Fake.writes.append(("create-label", body["name"]))
            return self._send(201, {})
        if path == "/repos/Owner/Repo/issues/5/labels":
            if "label" in Fake.fail:
                return self._send(Fake.fail["label"], {"message": "injected failure"})
            Fake.writes.append(("label", *body["labels"]))
            return self._send(200, [])
        if path == "/repos/Owner/Repo/issues/5/comments":
            if "comment" in Fake.fail:
                return self._send(Fake.fail["comment"], {"message": "injected failure"})
            Fake.writes.append(("comment",))
            Fake.bodies.append(body["body"])
            return self._send(201, {})
        return self._send(404, {"message": "Not Found"})


def extract() -> tuple[dict, str]:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return wf, wf["jobs"]["triage"]["steps"][0]["run"]


def fire(script: str, author: str = "newbie", assoc: str = "NONE", labels=(), kind: str = "User",
         api: str = "", **env) -> subprocess.CompletedProcess:
    base = dict(os.environ, TOKEN="builtin", MODE="on", LABEL="needs-triage", WELCOME="",
                API=api or Fake.root, REPO="Owner/Repo", NUMBER="5", AUTHOR=author, AUTHOR_TYPE=kind,
                ASSOCIATION=assoc, LABELS=json.dumps(list(labels)))
    base.update(env)
    for var in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        base.pop(var, None)  # the fake API is local; a sandbox proxy would intercept it
    return subprocess.run(["bash", "-c", script], env=base, capture_output=True, text=True, timeout=60)


def reset(history=None, known=()) -> None:
    Fake.history = history if history is not None else {"newbie": [5]}
    Fake.writes, Fake.bodies, Fake.fail, Fake.known_labels = [], [], {}, set(known)


QUEUE = [("create-label", "needs-triage"), ("label", "needs-triage")]
# (name, reset kwargs, fire kwargs, expected exit, expected writes)
CASES = [
    ("first-time author, no labels -> labelled and welcomed", {}, {}, 0, QUEUE + [("comment",)]),
    ("first-time contributor association -> welcomed too", {}, {"assoc": "FIRST_TIME_CONTRIBUTOR"}, 0, QUEUE + [("comment",)]),
    ("returning author (an earlier issue or PR) -> label only", {"history": {"newbie": [5, 2]}}, {}, 0, QUEUE),
    ("already labelled by its template -> welcome only", {}, {"labels": ["bug"]}, 0, [("comment",)]),
    ("returning author, already labelled -> nothing [control]", {"history": {"newbie": [5, 2]}}, {"labels": ["bug"]}, 0, []),
    ("owner -> label, no welcome", {"history": {"owner": [5]}}, {"author": "owner", "assoc": "OWNER"}, 0, QUEUE),
    ("collaborator -> label, no welcome", {"history": {"c": [5]}}, {"author": "c", "assoc": "COLLABORATOR"}, 0, QUEUE),
    ("label already defined in the repo -> reused", {"known": ["needs-triage"]}, {}, 0, [("label", "needs-triage"), ("comment",)]),
    ("bot by type -> skipped [control]", {}, {"author": "renovate[bot]", "kind": "Bot"}, 0, []),
    ("bot by [bot] suffix -> skipped [control]", {}, {"author": "helper[bot]"}, 0, []),
    ("label-only mode -> never comments", {}, {"MODE": "label-only"}, 0, QUEUE),
    ("custom label", {}, {"LABEL": "triage"}, 0, [("create-label", "triage"), ("label", "triage"), ("comment",)]),
    ("off mode -> nothing [control]", {}, {"MODE": "off"}, 0, []),
]

SETTINGS = [("unknown mode", {"MODE": "loud"}, "ISSUE_TRIAGE must be"),
            ("empty label", {"LABEL": " "}, "ISSUE_TRIAGE_LABEL is empty")]

# (name, endpoint, status, writes allowed before the failure)
FAULTS = [("author history 500 -> fails before any write", "history", 500, []),
          ("label create 403 -> fails, no comment", "create", 403, []),
          ("label add 500 -> fails, no comment", "label", 500, [("create-label", "needs-triage")]),
          ("comment 500 -> fails loudly", "comment", 500, QUEUE)]


def report(ok: bool, name: str, r: subprocess.CompletedProcess) -> int:
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        print(f"      rc={r.returncode} writes={Fake.writes}\n      stdout={r.stdout!r}\n      stderr={r.stderr!r}")
    return not ok


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Fake.root = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    wf, script = extract()
    failed = 0

    on = wf.get("on", wf.get(True))
    ok = on == {"issues": {"types": ["opened"]}} and wf["permissions"] == {"issues": "write"}
    print(f"{'PASS' if ok else 'FAIL'}  issues: opened only, issues: write only")
    failed += not ok

    for name, rk, kw, want_rc, want in CASES:
        reset(**rk)
        r = fire(script, **kw)
        failed += report(r.returncode == want_rc and Fake.writes == want and "Traceback" not in r.stderr, name, r)

    reset()
    r = fire(script)
    body = Fake.bodies[0] if Fake.bodies else ""
    failed += report(body.startswith("<!-- issue-triage -->") and "@newbie" in body,
                     "welcome carries its marker and @mentions the author", r)
    reset()
    r = fire(script, WELCOME="Hi {author}, see CONTRIBUTING.md.")
    failed += report(Fake.bodies == ["<!-- issue-triage -->\nHi @newbie, see CONTRIBUTING.md."],
                     "custom welcome text with {author}", r)

    for name, kw, phrase in SETTINGS:
        reset()
        r = fire(script, **kw)
        failed += report(r.returncode == 1 and f"::error::{phrase}" in r.stdout and not Fake.writes,
                         f"misconfiguration fails before any write: {name}", r)

    for name, kind, status, allowed in FAULTS:
        reset()
        Fake.fail = {kind: status}
        r = fire(script)
        failed += report(r.returncode == 1 and "::error::" in r.stdout and Fake.writes == allowed
                         and "Traceback" not in r.stderr, name, r)

    reset()
    r = fire(script, api="http://127.0.0.1:9")
    failed += report(r.returncode != 0 and "::error::" in r.stdout and "Traceback" not in r.stderr,
                     "transport failure -> fails loudly with ::error::", r)

    server.shutdown()
    total = 1 + len(CASES) + 2 + len(SETTINGS) + len(FAULTS) + 1
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

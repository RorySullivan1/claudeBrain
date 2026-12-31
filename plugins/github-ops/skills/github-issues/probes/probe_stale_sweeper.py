#!/usr/bin/env python3
"""Run stale-sweeper.yml's real `run:` script against a fake GitHub API.

The script is pulled out of the workflow file, not copied, so the probe can't drift from
what ships. It runs under real bash and python3 against a local HTTP server that serves the
open-issue list (label filter, oldest-updated first, paged), comment lists, and the label,
comment and close writes from an in-memory table. The clock is pinned with NOW. Each case
sets the issues, fires one run, and asserts the exit code and the **exact list of writes**.

    python3 probe_stale_sweeper.py        # exit 0 = every case passed
"""
from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import yaml

WORKFLOW = Path(__file__).resolve().parent.parent / "assets" / "stale-sweeper.yml"
REPO = "Owner/Repo"
NOW = datetime(2026, 12, 25, 12, 0, tzinfo=timezone.utc)
MARK = "<!-- stale-sweeper -->"


def ago(days: float = 0, minutes: float = 0) -> str:
    return (NOW - timedelta(days=days, minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


class Fake:
    root = ""
    issues: dict[int, dict] = {}
    comments: dict[int, list[dict]] = {}
    writes: list[tuple] = []
    fail: dict[str, int] = {}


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
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def _route(self, method: str):
        url = urlsplit(self.path)
        path, q = unquote(url.path), parse_qs(url.query)
        m = re.fullmatch(r"/repos/Owner/Repo/(issues|labels)(?:/(\d+))?(?:/(labels|comments))?(?:/(.+))?", path)
        if not m:
            return self._send(404, {"message": "Not Found"})
        top, num, sub, tail = m.group(1), m.group(2), m.group(3), m.group(4)
        if top == "labels":
            kind = "create"
        else:
            kind = sub or ("issue" if num else "list")
        if kind in Fake.fail and (method == "GET") == (kind in ("list", "comments")):
            return self._send(Fake.fail[kind], {"message": "injected failure"})
        if method == "GET" and kind == "list" and not num:
            if q.get("state") != ["open"]:
                return self._send(422, {"message": "probe expects state=open"})
            items = [i for i in Fake.issues.values() if i["state"] == "open"]
            if "labels" in q:
                items = [i for i in items if q["labels"][0] in {l["name"] for l in i["labels"]}]
            if q.get("sort") == ["updated"]:
                items.sort(key=lambda i: i["updated_at"], reverse=q.get("direction") != ["asc"])
            per, page = int(q.get("per_page", ["30"])[0]), int(q.get("page", ["1"])[0])
            return self._send(200, items[(page - 1) * per: page * per])
        if top == "labels" and method == "POST":
            Fake.writes.append(("create-label", self._body()["name"]))
            return self._send(201, {})
        n = int(num or 0)
        if n not in Fake.issues:
            return self._send(404, {"message": "Not Found"})
        issue = Fake.issues[n]
        if kind == "comments" and method == "GET":
            per, page = int(q.get("per_page", ["30"])[0]), int(q.get("page", ["1"])[0])
            return self._send(200, Fake.comments.get(n, [])[(page - 1) * per: page * per])
        if kind == "comments" and method == "POST":
            body = self._body()["body"]
            Fake.writes.append(("comment", n, "close" if "Closing" in body else "warn"))
            return self._send(201, {})
        if kind == "labels" and method == "POST":
            Fake.writes.append(("label", n, *self._body()["labels"]))
            return self._send(200, [])
        if kind == "labels" and method == "DELETE":
            Fake.writes.append(("unlabel", n, tail))
            return self._send(200, [])
        if kind == "issue" and method == "PATCH":
            b = self._body()
            Fake.writes.append(("close", n, b.get("state_reason")))
            issue["state"] = b.get("state", issue["state"])
            return self._send(200, issue)
        return self._send(405, {"message": "unexpected call"})

    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        self._route("POST")

    def do_PATCH(self):
        self._route("PATCH")

    def do_DELETE(self):
        self._route("DELETE")


def I(n: int, idle_days: float, labels=(), title: str = "", comments=None, **extra) -> dict:
    item = {"number": n, "title": title or f"Issue {n}", "state": "open", "updated_at": ago(idle_days),
            "labels": [{"name": l} for l in labels], "assignees": [], "milestone": None, "locked": False,
            "comments": 0, "sub_issues_summary": {"total": 0}, "parent_issue_url": None}
    item.update(extra)
    if comments is not None:
        item["comments"] = len(comments)
    return item


def warned(days_ago: float, bot: bool = True, body: str = MARK + "\nThis issue has had no activity") -> dict:
    return {"created_at": ago(days_ago), "body": body, "user": {"type": "Bot" if bot else "User"}}


def human(days_ago: float) -> dict:
    return {"created_at": ago(days_ago), "body": "still needed", "user": {"type": "User"}}


def reset(items, comments=None) -> None:
    Fake.issues = {i["number"]: copy.deepcopy(i) for i in items}  # writes must not leak into CASES
    Fake.comments = copy.deepcopy(comments or {})
    for n, cs in Fake.comments.items():
        Fake.issues[n]["comments"] = len(cs)
    Fake.writes, Fake.fail = [], {}


def extract() -> tuple[dict, dict, str]:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    on = wf.get("on", wf.get(True))
    return on, wf, wf["jobs"]["sweep"]["steps"][0]["run"]


def fire(script: str, api: str = "", **env) -> subprocess.CompletedProcess:
    base = dict(os.environ, TOKEN="builtin", MODE="on", DAYS="60", CLOSE_DAYS="14", LABEL="stale",
                EXEMPT="epic pinned security keep-open", MAX="30", DRY_RUN="false",
                API=api or Fake.root, REPO=REPO, NOW=NOW.isoformat())
    base.update(env)
    for var in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        base.pop(var, None)  # the fake API is local; a sandbox proxy would intercept it
    return subprocess.run(["bash", "-c", script], env=base, capture_output=True, text=True, timeout=60)


WARN = lambda n: [("create-label", "stale"), ("label", n, "stale"), ("comment", n, "warn")]
STALE = ["stale"]
# (name, issues, comments, fire kwargs, expected exit, expected writes)
CASES = [
    ("idle 61 days -> warned", [I(1, 61)], None, {}, 0, WARN(1)),
    ("idle 59 days -> untouched [control]", [I(1, 59)], None, {}, 0, []),
    ("idle PR -> warned", [I(1, 61, pull_request={})], None, {}, 0, WARN(1)),
    ("warned 15 days ago, no activity -> closed not planned",
     [I(1, 15, STALE)], {1: [warned(15)]}, {}, 0, [("comment", 1, "close"), ("close", 1, "not_planned")]),
    ("warned 13 days ago -> waits [control]", [I(1, 13, STALE)], {1: [warned(13)]}, {}, 0, []),
    ("comment after the warning -> label removed",
     [I(1, 2, STALE)], {1: [warned(20), human(2)]}, {}, 0, [("unlabel", 1, "stale")]),
    ("edit after the warning (updated later, no comment) -> label removed",
     [I(1, 3, STALE)], {1: [warned(20)]}, {}, 0, [("unlabel", 1, "stale")]),
    ("label added by hand, no warning comment -> removed, not closed",
     [I(1, 20, STALE)], None, {}, 0, [("unlabel", 1, "stale")]),
    ("a human pasting the marker is not a warning [control]",
     [I(1, 20, STALE)], {1: [warned(20, bot=False)]}, {}, 0, [("unlabel", 1, "stale")]),
    ("epic by title [control]", [I(1, 90, title="Epic: Big plan")], None, {}, 0, []),
    ("epic by label [control]", [I(1, 90, ["Epic"])], None, {}, 0, []),
    ("issue with sub-issues [control]", [I(1, 90, sub_issues_summary={"total": 3})], None, {}, 0, []),
    ("sub-issue of an epic [control]",
     [I(1, 90, parent_issue_url="https://api.github.com/repos/Owner/Repo/issues/7")], None, {}, 0, []),
    ("assigned [control]", [I(1, 90, assignees=[{"login": "a"}])], None, {}, 0, []),
    ("milestoned [control]", [I(1, 90, milestone={"number": 1})], None, {}, 0, []),
    ("draft PR [control]", [I(1, 90, pull_request={}, draft=True)], None, {}, 0, []),
    ("locked [control]", [I(1, 90, locked=True)], None, {}, 0, []),
    ("exempt label [control]", [I(1, 90, ["pinned"])], None, {}, 0, []),
    ("custom exempt label [control]", [I(1, 90, ["later"])], None, {"EXEMPT": "later"}, 0, []),
    ("stale item that became exempt -> label removed, never closed",
     [I(1, 20, ["stale"], assignees=[{"login": "a"}])], {1: [warned(20)]}, {}, 0, [("unlabel", 1, "stale")]),
    ("custom label and windows",
     [I(1, 8), I(2, 4, ["idle"])], {2: [warned(4)]}, {"DAYS": "7", "CLOSE_DAYS": "3", "LABEL": "idle"}, 0,
     [("comment", 2, "close"), ("close", 2, "not_planned"),
      ("create-label", "idle"), ("label", 1, "idle"), ("comment", 1, "warn")]),
    ("several to warn -> the label is created once",
     [I(1, 70), I(2, 65)], None, {}, 0,
     [("create-label", "stale"), ("label", 1, "stale"), ("comment", 1, "warn"),
      ("label", 2, "stale"), ("comment", 2, "warn")]),
    ("dry run -> plan only, no writes", [I(1, 61), I(2, 15, STALE)], {2: [warned(15)]}, {"DRY_RUN": "true"}, 0, []),
    ("off mode -> no writes [control]", [I(1, 61)], None, {"MODE": "off"}, 0, []),
    ("cap: 3 idle, STALE_MAX 2 -> oldest two only",
     [I(1, 61), I(2, 90), I(3, 70)], None, {"MAX": "2"}, 0,
     [("create-label", "stale"), ("label", 2, "stale"), ("comment", 2, "warn"),
      ("label", 3, "stale"), ("comment", 3, "warn")]),
]

SETTINGS = [
    ("unknown mode", {"MODE": "yes"}, "STALE_SWEEPER must be"),
    ("non-numeric days", {"DAYS": "soon"}, "must be whole numbers"),
    ("zero close days", {"CLOSE_DAYS": "0"}, "must be at least 1"),
    ("empty label", {"LABEL": " "}, "STALE_LABEL is empty"),
]

FAULTS = [
    ("issue list 500", "list"),
    ("comment list 500", "comments"),
    ("label write 403", "labels"),
    ("close 500", "issue"),
]


def report(ok: bool, name: str, r: subprocess.CompletedProcess) -> int:
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        print(f"      rc={r.returncode} writes={Fake.writes}\n      stdout={r.stdout!r}\n      stderr={r.stderr!r}")
    return not ok


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Fake.root = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    on, wf, script = extract()
    failed = 0

    ok = set(on) == {"schedule", "workflow_dispatch"} and on["workflow_dispatch"]["inputs"]["dry_run"]["default"] is True
    ok = ok and "pull_request_target" not in on and wf.get("concurrency")
    print(f"{'PASS' if ok else 'FAIL'}  schedule + workflow_dispatch (dry run by default), one run at a time")
    failed += not ok

    for name, items, comments, kw, want_rc, want in CASES:
        reset(items, comments)
        r = fire(script, **kw)
        ok = r.returncode == want_rc and Fake.writes == want and "Traceback" not in r.stderr
        if "dry run" in name:
            ok = ok and r.stdout.count("[dry run]") == 2
        failed += report(ok, name, r)

    # 150 idle items: the listing pages past 100 and stops at the first fresh one.
    reset([I(n, 200 - n) for n in range(1, 151)] + [I(999, 1)])
    r = fire(script, MAX="500")
    warned_n = [w[1] for w in Fake.writes if w[0] == "comment"]
    failed += report(r.returncode == 0 and len(warned_n) == 140 and 999 not in warned_n,
                     "150 items over two pages: 140 idle warned, fresh ones left", r)

    for name, kw, phrase in SETTINGS:
        reset([I(1, 61)])
        r = fire(script, **kw)
        failed += report(r.returncode == 1 and "::error::" in r.stdout and phrase in r.stdout and not Fake.writes,
                         f"misconfiguration fails before any write: {name}", r)

    for name, kind in FAULTS:
        reset([I(1, 61), I(2, 15, STALE)], {2: [warned(15)]})
        Fake.fail = {kind: 500 if "500" in name else 403}
        r = fire(script)
        ok = r.returncode == 1 and "::error::" in r.stdout and "Traceback" not in r.stderr
        if kind in ("list", "comments"):  # the plan is built before any write
            ok = ok and not Fake.writes
        elif kind == "labels":  # no warning comment without its label
            ok = ok and ("comment", 1, "warn") not in Fake.writes
        else:  # a failed close stops the run there
            ok = ok and Fake.writes == [("comment", 2, "close")]
        failed += report(ok, f"{name} -> fails loudly", r)

    reset([I(1, 61)])
    r = fire(script, api="http://127.0.0.1:9")
    failed += report(r.returncode != 0 and "::error::" in r.stdout and "Traceback" not in r.stderr,
                     "transport failure -> fails loudly with ::error::", r)

    server.shutdown()
    total = 1 + len(CASES) + 1 + len(SETTINGS) + len(FAULTS) + 1
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

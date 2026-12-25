#!/usr/bin/env python3
"""Run pr-labeler.yml's real `run:` script against a fake GitHub API.

The script is pulled out of the workflow file, not copied, so the probe can't drift from
what ships. It runs under real bash and python3 against a local HTTP server that serves the
PR's file list (paged), its labels, and the repo's label set from an in-memory table. Each
case sets the files, sizes and existing labels, then asserts the exit code and the exact
label set the PR ends with.

    python3 probe_pr_labeler.py           # exit 0 = every case passed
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

WORKFLOW = Path(__file__).resolve().parent.parent / "assets" / "pr-labeler.yml"
REPO = "Owner/Repo"


class Fake:
    root = ""
    files: list[dict] = []
    labels: set[str] = set()       # on the PR
    repo_labels: set[str] = set()  # defined in the repo
    created: list[str] = []
    writes = 0                     # successful POST/DELETE calls
    fail: dict[str, int] = {}      # endpoint kind -> status to answer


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
        if path == "/repos/Owner/Repo/pulls/99/files":
            kind = "files"
        elif path == "/repos/Owner/Repo/labels":
            kind = "create"
        elif path.startswith("/repos/Owner/Repo/issues/99/labels"):
            kind = "issue-labels"
        else:
            return self._send(404, {"message": "Not Found"})
        if kind in Fake.fail:
            return self._send(Fake.fail[kind], {"message": "injected failure"})
        if kind == "files" and method == "GET":
            per, page = int(q.get("per_page", ["30"])[0]), int(q.get("page", ["1"])[0])
            return self._send(200, Fake.files[(page - 1) * per: page * per])
        if kind == "create" and method == "POST":
            name = self._body()["name"]
            if name in Fake.repo_labels:
                return self._send(422, {"message": "Validation Failed", "errors": [{"code": "already_exists"}]})
            Fake.repo_labels.add(name)
            Fake.created.append(name)
            return self._send(201, {"name": name})
        if kind == "issue-labels":
            tail = path[len("/repos/Owner/Repo/issues/99/labels"):].lstrip("/")
            if method == "GET" and not tail:
                return self._send(200, [{"name": n} for n in sorted(Fake.labels)])
            if method == "POST" and not tail:
                names = self._body()["labels"]
                missing = [n for n in names if n not in Fake.repo_labels]
                if missing:
                    return self._send(422, {"message": f"label does not exist: {missing}"})
                Fake.labels |= set(names)
                return self._send(200, [{"name": n} for n in sorted(Fake.labels)])
            if method == "DELETE" and tail:
                if tail not in Fake.labels:
                    return self._send(404, {"message": "Label does not exist"})
                Fake.labels.discard(tail)
                return self._send(200, [{"name": n} for n in sorted(Fake.labels)])
        return self._send(405, {"message": "unexpected call"})

    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        Fake.writes += 1
        self._route("POST")

    def do_DELETE(self):
        Fake.writes += 1
        self._route("DELETE")


def extract() -> tuple[dict, str]:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    on = wf.get("on", wf.get(True))
    return on, wf["jobs"]["label"]["steps"][0]["run"]


def fire(script: str, add: int = 5, dele: int = 0, head_repo: str = REPO, api: str = "", **env):
    base = dict(os.environ, TOKEN="builtin", MODE="on", ROOTS="plugins packages apps services libs",
                PREFIX="area:", LIMITS="10 50 200 800", API=api or Fake.root, REPO=REPO, PR="99",
                HEAD_REPO=head_repo, ADDITIONS=str(add), DELETIONS=str(dele))
    base.update(env)
    for var in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        base.pop(var, None)  # the fake API is local; a sandbox proxy would intercept it
    return subprocess.run(["bash", "-c", script], env=base, capture_output=True, text=True, timeout=60)


def F(*paths: str, renamed_from: str = "") -> list[dict]:
    out = [{"filename": p} for p in paths]
    if renamed_from:
        out[-1]["previous_filename"] = renamed_from
    return out


def reset(files, labels=(), repo_labels=()) -> None:
    Fake.files = list(files)
    Fake.labels = set(labels)
    Fake.repo_labels = set(repo_labels) | set(labels)
    Fake.created, Fake.fail, Fake.writes = [], {}, 0


GH = "plugins/github-ops/README.md"
# (name, files, labels already on the PR, fire kwargs, expected exit, expected final labels)
CASES = [
    ("one plugin, 5 lines -> area + size/XS",
     F(GH), [], {}, 0, {"area:github-ops", "size/XS"}),
    ("two plugins -> both areas",
     F(GH, "plugins/claudebrain/hooks/x.py"), [], {"add": 30}, 0, {"area:github-ops", "area:claudebrain", "size/S"}),
    ("root-only files -> size label only",
     F("README.md", "CLAUDE.md"), [], {}, 0, {"size/XS"}),
    ("a file directly in a root folder is not an area",
     F("plugins/README.md"), [], {}, 0, {"size/XS"}),
    ("nested monorepo roots -> packages and apps",
     F("packages/web/src/a.ts", "apps/api/main.go"), [], {}, 0, {"area:web", "area:api", "size/XS"}),
    ("rename out of a plugin labels both sides",
     F("plugins/new/x.md", renamed_from="plugins/old/x.md"), [], {}, 0, {"area:new", "area:old", "size/XS"}),
    ("custom roots and prefix",
     F("src/core/a.py", GH), [], {"ROOTS": "src", "PREFIX": "plugin:"}, 0, {"plugin:core", "size/XS"}),
    ("size boundary: 9 lines -> XS", F(GH), [], {"add": 9}, 0, {"area:github-ops", "size/XS"}),
    ("size boundary: 10 lines -> S", F(GH), [], {"add": 6, "dele": 4}, 0, {"area:github-ops", "size/S"}),
    ("size: 50 -> M", F(GH), [], {"add": 50}, 0, {"area:github-ops", "size/M"}),
    ("size: 200 -> L", F(GH), [], {"add": 100, "dele": 100}, 0, {"area:github-ops", "size/L"}),
    ("size: 800 -> XL", F(GH), [], {"add": 800}, 0, {"area:github-ops", "size/XL"}),
    ("custom limits", F(GH), [], {"add": 3, "LIMITS": "1 2 3 4"}, 0, {"area:github-ops", "size/L"}),
    ("size changed -> old size label swapped",
     F(GH), ["size/XS", "area:github-ops"], {"add": 60}, 0, {"area:github-ops", "size/M"}),
    ("area no longer touched -> its label removed",
     F(GH), ["area:claudebrain", "size/XS"], {}, 0, {"area:github-ops", "size/XS"}),
    ("labels it doesn't manage stay [control]",
     F(GH), ["bug", "keep-branch", "size/XS"], {}, 0, {"bug", "keep-branch", "area:github-ops", "size/XS"}),
    ("nothing to change -> no writes",
     F(GH), ["area:github-ops", "size/XS"], {}, 0, {"area:github-ops", "size/XS"}),
    ("labels already defined in the repo are reused, not an error",
     F(GH), [], {}, 0, {"area:github-ops", "size/XS"}),
    ("fork PR -> warning, nothing labelled [control]",
     F(GH), [], {"head_repo": "Someone/Repo"}, 0, set()),
    ("deleted fork -> warning, nothing labelled [control]",
     F(GH), [], {"head_repo": ""}, 0, set()),
    ("off mode -> nothing labelled [control]",
     F(GH), [], {"MODE": "off"}, 0, set()),
]

# (name, fire kwargs, phrase) -> exit 1, ::error::, no labels changed
SETTINGS = [
    ("unknown mode", {"MODE": "yes"}, "PR_LABELER must be"),
    ("three size limits", {"LIMITS": "10 50 200"}, "PR_SIZE_LIMITS must be"),
    ("limits out of order", {"LIMITS": "10 200 50 800"}, "PR_SIZE_LIMITS must be"),
    ("non-numeric limits", {"LIMITS": "a b c d"}, "PR_SIZE_LIMITS must be"),
    ("empty prefix", {"PREFIX": ""}, "PR_LABEL_PREFIX must be"),
    ("prefix that collides with size/", {"PREFIX": "size/"}, "PR_LABEL_PREFIX must be"),
]

# (name, endpoint kind, status) -> exit 1, ::error::
FAULTS = [
    ("file list 500", "files", 500),
    ("label list 500", "issue-labels", 500),
    ("label create 403 (read-only token)", "create", 403),
]


def report(ok: bool, name: str, r: subprocess.CompletedProcess) -> int:
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        print(f"      rc={r.returncode} labels={sorted(Fake.labels)} created={Fake.created}\n"
              f"      stdout={r.stdout!r}\n      stderr={r.stderr!r}")
    return not ok


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Fake.root = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    on, script = extract()
    failed = 0

    ok = set(on) == {"pull_request"} and set(on["pull_request"]["types"]) == {"opened", "reopened", "synchronize"}
    print(f"{'PASS' if ok else 'FAIL'}  triggers on pull_request opened/reopened/synchronize only")
    failed += not ok

    for name, files, labels, kw, want_rc, want in CASES:
        repo_labels = {"area:github-ops", "size/XS"} if "reused" in name else ()
        reset(files, labels, repo_labels)
        r = fire(script, **kw)
        ok = r.returncode == want_rc and Fake.labels == want and "Traceback" not in r.stderr
        if "fork" in name:
            ok = ok and "::warning::" in r.stdout
        if "no writes" in name or "[control]" in name and not want:
            ok = ok and Fake.writes == 0
        failed += report(ok, name, r)

    # Pagination: 230 files, the last page holds the only area. Truncating at 100 misses it.
    reset([{"filename": f"docs/f{i}.md"} for i in range(229)] + [{"filename": GH}])
    r = fire(script)
    failed += report(r.returncode == 0 and Fake.labels == {"area:github-ops", "size/XS"},
                     "230 files are paged, not truncated at 100", r)

    for name, kw, phrase in SETTINGS:
        reset(F(GH))
        r = fire(script, **kw)
        ok = r.returncode == 1 and f"::error::{phrase}" in r.stdout and not Fake.labels and not Fake.created
        failed += report(ok, f"misconfiguration fails before any write: {name}", r)

    for name, kind, status in FAULTS:
        reset(F(GH))
        Fake.fail = {kind: status}
        r = fire(script)
        ok = r.returncode == 1 and "::error::" in r.stdout and not Fake.labels and "Traceback" not in r.stderr
        failed += report(ok, f"{name} -> fails loudly, labels nothing", r)

    reset(F(GH))
    r = fire(script, api="http://127.0.0.1:9")
    failed += report(r.returncode != 0 and "::error::" in r.stdout and "Traceback" not in r.stderr,
                     "transport failure -> fails loudly with ::error::", r)

    server.shutdown()
    total = 1 + len(CASES) + 1 + len(SETTINGS) + len(FAULTS) + 1
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

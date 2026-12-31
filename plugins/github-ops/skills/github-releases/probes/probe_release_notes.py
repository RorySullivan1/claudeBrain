#!/usr/bin/env python3
"""Run release-notes.yml's real `run:` script against a fake GitHub API.

The script is pulled out of the workflow file, not copied, so the probe can't drift from
what ships. It runs under real bash and python3 against a local HTTP server that fakes the
tag lookup, the release list (drafts included, paged) and release creation. Each case sets
the tags and releases, fires one push or manual run, and asserts the exit code and the
**exact list of releases created**. The triggers, permissions and release.yml shape are
checked from the files too.

    python3 probe_release_notes.py        # exit 0 = every case passed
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

ASSETS = Path(__file__).resolve().parent.parent / "assets"
WORKFLOW = ASSETS / "release-notes.yml"
CONFIG = ASSETS / "release.yml"
PATTERN = r"^v\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$"


class Fake:
    root = ""
    tags: set[str] = set()
    releases: list[dict] = []
    created: list[dict] = []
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

    def do_GET(self):
        url = urlsplit(self.path)
        path, q = unquote(url.path), parse_qs(url.query)
        if path.startswith("/repos/Owner/Repo/git/ref/tags/"):
            if "tag" in Fake.fail:
                return self._send(Fake.fail["tag"], {"message": "injected failure"})
            name = path.rsplit("/tags/", 1)[1]
            return self._send(200, {"ref": f"refs/tags/{name}"}) if name in Fake.tags else \
                self._send(404, {"message": "Not Found"})
        if path == "/repos/Owner/Repo/releases":
            if "list" in Fake.fail:
                return self._send(Fake.fail["list"], {"message": "injected failure"})
            per, page = int(q.get("per_page", ["30"])[0]), int(q.get("page", ["1"])[0])
            return self._send(200, Fake.releases[(page - 1) * per: page * per])
        return self._send(404, {"message": "Not Found"})

    def do_POST(self):
        if urlsplit(self.path).path != "/repos/Owner/Repo/releases":
            return self._send(404, {"message": "Not Found"})
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
        if "create" in Fake.fail:
            return self._send(Fake.fail["create"], {"message": "Validation Failed"})
        Fake.created.append(body)
        return self._send(201, {"html_url": f"https://github.com/Owner/Repo/releases/tag/{body['tag_name']}"})


def extract() -> tuple[dict, str]:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return wf, wf["jobs"]["draft"]["steps"][0]["run"]


def fire(script: str, tag: str = "v1.2.0", event: str = "push", api: str = "", **env) -> subprocess.CompletedProcess:
    base = dict(os.environ, TOKEN="builtin", MODE="on", PATTERN=PATTERN, EVENT=event,
                PUSHED_TAG=tag if event == "push" else "main", INPUT_TAG=tag if event != "push" else "",
                API=api or Fake.root, REPO="Owner/Repo", SERVER="https://github.com")
    base.update(env)
    for var in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        base.pop(var, None)  # the fake API is local; a sandbox proxy would intercept it
    return subprocess.run(["bash", "-c", script], env=base, capture_output=True, text=True, timeout=60)


def reset(tags=("v1.2.0",), releases=()) -> None:
    Fake.tags, Fake.releases, Fake.created, Fake.fail = set(tags), [dict(r) for r in releases], [], {}


def draft(tag: str, pre: bool = False) -> list[dict]:
    return [{"tag_name": tag, "name": tag, "draft": True, "prerelease": pre, "generate_release_notes": True}]


OLD = [{"tag_name": "v1.1.0", "draft": False}]
# (name, reset kwargs, fire kwargs, expected exit, expected creates)
CASES = [
    ("new version tag -> one draft with generated notes", {"releases": OLD}, {}, 0, draft("v1.2.0")),
    ("rc tag -> draft marked pre-release",
     {"tags": ["v2.0.0-rc.1"]}, {"tag": "v2.0.0-rc.1"}, 0, draft("v2.0.0-rc.1", pre=True)),
    ("manual run for an existing tag -> draft",
     {"tags": ["v1.0.0"]}, {"tag": "v1.0.0", "event": "workflow_dispatch"}, 0, draft("v1.0.0")),
    ("tag already published -> nothing [control]",
     {"releases": [{"tag_name": "v1.2.0", "draft": False}]}, {}, 0, []),
    ("tag already has a draft -> nothing [control]",
     {"releases": [{"tag_name": "v1.2.0", "draft": True}]}, {}, 0, []),
    ("existing draft on page two of the list -> nothing [control]",
     {"releases": [{"tag_name": f"v0.{i}.0", "draft": False} for i in range(100)] + [{"tag_name": "v1.2.0", "draft": True}]},
     {}, 0, []),
    ("non-version tag -> skipped [control]", {"tags": ["nightly"]}, {"tag": "nightly"}, 0, []),
    ("v-prefixed but not semver -> skipped [control]", {"tags": ["v1"]}, {"tag": "v1"}, 0, []),
    ("custom pattern accepts a date tag", {"tags": ["2026.12.25"]},
     {"tag": "2026.12.25", "PATTERN": r"^\d{4}\.\d{2}\.\d{2}$"}, 0, draft("2026.12.25")),
    ("off mode -> nothing [control]", {}, {"MODE": "off"}, 0, []),
]

# (name, reset kwargs, fire kwargs, phrase) -> exit 1, ::error::, nothing created
FAILS = [
    ("manual run for a missing tag", {"tags": []}, {"tag": "v9.9.9", "event": "workflow_dispatch"}, "does not exist"),
    ("manual run with an empty tag", {}, {"tag": " ", "event": "workflow_dispatch"}, "No tag given"),
    ("unknown mode", {}, {"MODE": "draft"}, "RELEASE_NOTES must be"),
    ("bad pattern", {}, {"PATTERN": "("}, "RELEASE_TAG_PATTERN is not a valid regex"),
]

FAULTS = [("tag lookup 500", "tag", 500), ("release list 500", "list", 500), ("create 422", "create", 422)]


def report(ok: bool, name: str, r: subprocess.CompletedProcess) -> int:
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        print(f"      rc={r.returncode} created={Fake.created}\n      stdout={r.stdout!r}\n      stderr={r.stderr!r}")
    return not ok


def static_checks(wf: dict) -> list[tuple[str, bool]]:
    on = wf.get("on", wf.get(True))
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["changelog"]
    cats = cfg["categories"]
    return [
        ("triggers: push of v* tags and workflow_dispatch with a required tag",
         set(on) == {"push", "workflow_dispatch"} and on["push"] == {"tags": ["v*"]}
         and on["workflow_dispatch"]["inputs"]["tag"]["required"] is True),
        ("permissions: contents write only", wf["permissions"] == {"contents": "write"}),
        ("release.yml: every category has a title and labels, and '*' comes last",
         all(c.get("title") and c.get("labels") for c in cats) and cats[-1]["labels"] == ["*"]
         and all("*" not in c["labels"] for c in cats[:-1])),
        ("release.yml: breaking changes are the first category", cats[0]["labels"] == ["breaking-change"]),
    ]


def main() -> int:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Fake.root = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    wf, script = extract()
    failed = 0

    checks = static_checks(wf)
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        failed += not ok

    for name, rk, kw, want_rc, want in CASES:
        reset(**rk)
        r = fire(script, **kw)
        failed += report(r.returncode == want_rc and Fake.created == want and "Traceback" not in r.stderr, name, r)

    for name, rk, kw, phrase in FAILS:
        reset(**rk)
        r = fire(script, **kw)
        failed += report(r.returncode == 1 and "::error::" in r.stdout and phrase in r.stdout and not Fake.created,
                         f"{name} -> fails, drafts nothing", r)

    for name, kind, status in FAULTS:
        reset()
        Fake.fail = {kind: status}
        r = fire(script)
        failed += report(r.returncode == 1 and "::error::" in r.stdout and not Fake.created
                         and "Traceback" not in r.stderr, f"{name} -> fails loudly", r)

    reset()
    r = fire(script, api="http://127.0.0.1:9")
    failed += report(r.returncode != 0 and "::error::" in r.stdout and "Traceback" not in r.stderr,
                     "transport failure -> fails loudly with ::error::", r)

    server.shutdown()
    total = len(checks) + len(CASES) + len(FAILS) + len(FAULTS) + 1
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

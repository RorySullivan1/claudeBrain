#!/usr/bin/env python3
"""Probe the accessibility checkers: python3 plugins/ui-quality/scripts/probes/probe_a11y.py

1. a11y_static.py on the accessibility-auditor eval fixture finds exactly its three planted
   defects, and none of its three correct patterns.
2. One small page per rule fires that rule, and a clean page fires nothing.
3. a11y_static.py runs with no node on PATH (the static fallback needs no browser).
4. If node and Playwright are installed: a11y_browser.mjs finds the fixture's keyboard trap, and
   exits 3 when it can't find Playwright. Skipped, and said so, otherwise.
Exit 0 when every probe holds.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
PLUGIN = SCRIPTS.parent
FIXTURE = PLUGIN / "evals" / "agents" / "accessibility-auditor-signup-page" / "project"
STATIC = SCRIPTS / "a11y_static.py"
BROWSER = SCRIPTS / "a11y_browser.mjs"
failures: list[str] = []


def static(paths: list[Path], env: dict | None = None) -> list[dict]:
    r = subprocess.run([sys.executable, "-I", str(STATIC), *map(str, paths), "--json"],
                       capture_output=True, text=True, env=env)
    if r.returncode:
        failures.append(f"a11y_static.py exited {r.returncode}: {r.stderr[-300:]}")
        return []
    return json.loads(r.stdout)["findings"]


def expect(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'ok  ' if ok else 'FAIL'} {name}{': ' + detail if detail and not ok else ''}")
    if not ok:
        failures.append(name)


# 1. the eval fixture
found = static([FIXTURE])
got = sorted((f["sc"], Path(f["file"]).name, f["line"]) for f in found)
expect("fixture: exactly the three planted defects",
       got == [("1.4.3", "index.html", 27), ("2.1.2", "app.js", 6), ("4.1.2", "index.html", 33)], str(got))

# 2. one page per rule
PAGES = {
    "1.1.1": '<img src="a.png">',
    "3.3.2": '<input id="q" placeholder="Search">',
    "4.1.2": '<button type="button"></button>',
    "2.4.3": '<a href="/x" tabindex="3">x</a>',
    "2.5.8": '<button style="width:16px;height:16px">x</button>',
    "1.4.3": '<p style="color: rgba(0,0,0,0.3)">faint</p>',
    "2.4.7": '<style>button:focus { outline: none; }</style><button>x</button>',
    "2.1.2": '<input id="a" onblur="this.focus()" aria-label="a">',
}
CLEAN = """<!doctype html><html lang="en"><head><title>ok</title>
<style>.muted{color:#595959} button:focus{outline:none} button:focus-visible{outline:2px solid #000}</style></head>
<body><img src="d.png" alt=""><label for="q">Search</label><input id="q" placeholder="e.g. oars">
<p class="muted">fine grey</p><h1 style="color:#8a8a8a;font-size:32px">large</h1>
<div id="dlg"><button>Close</button></div>
<script>dlg.addEventListener("keydown", (e) => { if (e.key === "Escape") close();
  if (e.key === "Tab") { e.preventDefault(); } });</script></body></html>"""
with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    for sc, body in PAGES.items():
        page = t / f"p{sc.replace('.', '_')}.html"
        page.write_text(f'<!doctype html><html lang="en"><head><title>t</title></head><body>{body}</body></html>')
        scs = {f["sc"] for f in static([page])}
        expect(f"rule {sc} fires", sc in scs, str(scs))
    clean = t / "clean.html"
    clean.write_text(CLEAN)
    noise = static([clean])
    expect("clean page fires nothing", not noise, str([(f["sc"], f["message"]) for f in noise]))

    # 3. no node on PATH
    bare = t / "bin"
    bare.mkdir()
    env = {"PATH": str(bare), "HOME": tmp}
    expect("static fallback runs with no node on PATH", len(static([FIXTURE], env=env)) == 3)

# 4. the browser checker, where it can run
node = shutil.which("node")
has_pw = node and subprocess.run([node, "-e", "require.resolve('playwright')"], capture_output=True).returncode == 0
if not has_pw:
    print("skip browser probes: node or Playwright is not installed here")
else:
    r = subprocess.run([node, str(BROWSER), str(FIXTURE / "index.html"), "--json"], capture_output=True, text=True,
                       timeout=180)
    if r.returncode == 3:
        print("skip browser probes: Playwright has no browser here")
    else:
        out = json.loads(r.stdout) if r.returncode == 0 else {"findings": []}
        scs = {f["sc"] for f in out["findings"]}
        expect("browser: keyboard trap found by the tab walk", "2.1.2" in scs, r.stderr[-300:] or str(scs))
        expect("browser: missing label and contrast found", {"4.1.2", "1.4.3"} <= {s.split(",")[0] for s in scs}
               or {"4.1.2", "1.4.3"} <= scs, str(scs))
    env = dict(os.environ, NODE_PATH=os.devnull)
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([node, str(BROWSER), str(FIXTURE / "index.html")], capture_output=True, text=True,
                           cwd=tmp, env=env, timeout=60)
    expect("browser: exit 3 when Playwright can't be found", r.returncode == 3, f"exit {r.returncode}")

print(f"\n{'FAILED: ' + ', '.join(failures) if failures else 'all probes hold'}")
sys.exit(1 if failures else 0)

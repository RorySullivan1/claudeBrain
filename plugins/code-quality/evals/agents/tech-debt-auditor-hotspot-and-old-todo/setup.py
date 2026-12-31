"""Build the fixture's history with dates relative to today, so the ages stay true on any run day.

billing/engine.py grows one function per commit (14 commits in six months); billing/rates_table.py
is committed once; the export TODO is committed 400 days ago; the dates TODO five days ago.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

proj = Path(sys.argv[1])
NOW = datetime.now().replace(microsecond=0)


def git(*args, days=0):
    when = (NOW - timedelta(days=days)).isoformat()
    env = {**os.environ, "GIT_AUTHOR_NAME": "fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
           "GIT_COMMITTER_NAME": "fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
           "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=proj, env=env, check=True, capture_output=True)


def commit(msg, days, *paths):
    git("add", *paths, days=days)
    git("commit", "-q", "-m", msg, days=days)


with tempfile.TemporaryDirectory() as tmp:
    final = Path(tmp) / "final"
    shutil.copytree(proj, final)
    for p in list(proj.iterdir()):
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    git("init", "-q", "-b", "main")

    def put(rel, text=None):
        (proj / rel).parent.mkdir(parents=True, exist_ok=True)
        (proj / rel).write_text((final / rel).read_text() if text is None else text)
        return rel

    commit("legacy monthly report", 500, put("legacy/__init__.py"), put("legacy/old_report.py"))
    export = (final / "reports/export.py").read_text()
    commit("export invoices as fixed-width text", 400, put("reports/__init__.py"),
           put("reports/export.py", export.replace("%Y-%m-%d %H:%M", "%Y-%m-%d")))
    commit("month-end summary", 380, put("reports/summary.py"))
    commit("unit rates by region", 300, put("billing/__init__.py"), put("billing/rates_table.py"))
    commit("export: include the time", 200, put("reports/export.py"))
    head, *fns = (final / "billing/engine.py").read_text().split("\n\n\ndef ")
    for i in range(len(fns)):
        text = "\n\n\ndef ".join([head, *fns[:i + 1]]).rstrip("\n") + "\n"
        name = fns[i].split("(", 1)[0]
        commit(f"billing: {name.replace('_', ' ')}", 170 - i * 12, put("billing/engine.py", text))
    commit("date helpers", 5, put("utils/__init__.py"), put("utils/dates.py"))
    commit("app entry point", 4, put("app.py"))

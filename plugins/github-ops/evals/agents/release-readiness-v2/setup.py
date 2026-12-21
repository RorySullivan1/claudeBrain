"""Build the fixture's history: v1.4.0 tagged, four merged PRs, then the release-prep commit
(the project/ files as copied). The exports stay untracked; writes the check-run export against the real SHAs."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

proj = Path(sys.argv[1])
ENV = {**os.environ, "GIT_AUTHOR_NAME": "fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
       "GIT_COMMITTER_NAME": "fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid"}


def git(*args, when="2026-12-01T10:00:00"):
    env = {**ENV, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    return subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=proj, env=env,
                          check=True, capture_output=True, text=True).stdout.strip()


def write(rel, text):
    (proj / rel).parent.mkdir(parents=True, exist_ok=True)
    (proj / rel).write_text(text, encoding="utf-8")


with tempfile.TemporaryDirectory() as tmp:
    final = Path(tmp) / "final"
    shutil.copytree(proj, final)
    for p in list(proj.iterdir()):
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    shutil.copy(final / "CONTRIBUTING.md", proj / "CONTRIBUTING.md")
    write("pyproject.toml", (final / "pyproject.toml").read_text().replace("2.0.0", "1.4.0"))
    write("feedkit/__init__.py", (final / "feedkit/__init__.py").read_text().replace("read_feed", "load_feed"))
    feed = (final / "feedkit/feed.py").read_text()
    old = feed.replace("def read_feed(text, since=None):", "def load_feed(text):").replace(
        "    if since is not None:\n        entries = [e for e in entries if e[\"published\"] > since]\n", "")
    write("feedkit/feed.py", old.replace("[_entry(block) for block in text.split(\"<item>\")[1:]]",
                                         "[_entry(block) for block in text.split(\"<item>\")]"))
    changelog = (final / "CHANGELOG.md").read_text()
    write("CHANGELOG.md", changelog[:changelog.index("## [2.0.0]")] + changelog[changelog.index("## [1.4.0]"):])
    git("init", "-q", "-b", "main")
    git("add", "-A")
    git("commit", "-q", "-m", "release: 1.4.0", when="2026-10-02T09:00:00")
    git("tag", "v1.4.0", when="2026-10-02T09:00:00")

    def pr(n, branch, msg, change, when):
        git("checkout", "-q", "-b", branch, when=when)
        change()
        git("add", "-A", when=when)
        git("commit", "-q", "-m", msg, when=when)
        git("checkout", "-q", "main", when=when)
        git("merge", "-q", "--no-ff", branch, "-m", f"Merge pull request #{n} from acme/{branch}", when=when)
        git("branch", "-q", "-D", branch, when=when)

    def since():
        s = (proj / "feedkit/feed.py").read_text().replace("def load_feed(text):", "def load_feed(text, since=None):")
        s = s.replace("    return sorted", "    if since is not None:\n        entries = [e for e in entries if e[\"published\"] > since]\n    return sorted")
        write("feedkit/feed.py", s)

    def rename():
        for rel in ("feedkit/feed.py", "feedkit/__init__.py"):
            write(rel, (proj / rel).read_text().replace("load_feed", "read_feed"))

    def empty():
        write("feedkit/feed.py", (proj / "feedkit/feed.py").read_text().replace(
            "text.split(\"<item>\")]", "text.split(\"<item>\")[1:]]"))

    def ci():
        write(".github/workflows/test.yml", "on: [push, pull_request]\njobs:\n  test:\n    runs-on: ubuntu-latest\n"
              "    steps:\n      - uses: actions/checkout@v5\n      - run: python -m pytest\n")

    pr(51, "feat-since", "feat: read_feed(since=...) filters entries by date", since, "2026-10-20T11:00:00")
    pr(52, "rename-read-feed", "feat!: rename load_feed to read_feed\n\nBREAKING CHANGE: load_feed is removed.",
       rename, "2026-11-04T15:00:00")
    pr(53, "fix-empty-feed", "fix: an empty feed returns [] instead of raising IndexError", empty, "2026-11-19T10:30:00")
    pr(54, "ci-checkout-v5", "ci: bump actions/checkout to v5", ci, "2026-12-02T08:00:00")
    parent = git("rev-parse", "HEAD")
    for rel in ("pyproject.toml", "feedkit/__init__.py", "CHANGELOG.md", ".meta/version"):
        (proj / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(final / rel, proj / rel)
    git("add", "-A", when="2026-12-17T16:00:00")
    git("commit", "-q", "-m", "chore: prepare 2.0.0", when="2026-12-17T16:00:00")
    head = git("rev-parse", "HEAD")
    shutil.copytree(final / ".github-export", proj / ".github-export")
    (proj / ".git/info/exclude").write_text(".github-export/\n", encoding="utf-8")

runs = [{"head_sha": head, "name": n, "status": "completed", "conclusion": "success"} for n in ("test (3.10)", "test (3.12)", "lint")]
runs += [{"head_sha": parent, "name": "test (3.12)", "status": "completed", "conclusion": "failure"},
         {"head_sha": parent, "name": "test (3.10)", "status": "completed", "conclusion": "success"}]
(proj / ".github-export/check-runs.json").write_text(json.dumps({"total_count": len(runs), "check_runs": runs}, indent=2) + "\n")

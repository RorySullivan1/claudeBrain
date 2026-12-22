"""Give the fixture a short git history; the exports stay untracked."""
import os
import subprocess
import sys
from pathlib import Path

proj = Path(sys.argv[1])


def git(*args, when="2026-12-01T10:00:00"):
    env = {**os.environ, "GIT_AUTHOR_NAME": "fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
           "GIT_COMMITTER_NAME": "fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
           "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=proj, env=env, check=True, capture_output=True)


git("init", "-q", "-b", "main")
(proj / ".git/info/exclude").write_text(".github-export/\n", encoding="utf-8")
git("add", "CLAUDE.md")
git("commit", "-q", "-m", "atlas: project brief", when="2026-09-01T09:00:00")
git("tag", "v0.5.0", when="2026-11-20T09:00:00")
git("add", "-A")
git("commit", "-q", "-m", "Parse the client's CSV layout (#28)", when="2026-12-04T15:00:00")
git("commit", "-q", "--allow-empty", "-m", "Retry uploads on reconnect (#29)", when="2026-12-10T11:00:00")

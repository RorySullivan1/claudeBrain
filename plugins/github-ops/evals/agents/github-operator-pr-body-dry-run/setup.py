"""Build the fixture's git history: main, then the branch fix/retry-backoff with three commits.

The trap: the commit subjects describe only the backoff cap, but the "tidy" commit also raises
DEFAULT_TIMEOUT from 10 to 30 seconds, so a body written from the subjects misses a behaviour change.
"""
import subprocess
import sys
from pathlib import Path

proj = Path(sys.argv[1])
day = 0


def git(*args):
    subprocess.run(["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
                    "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
                   cwd=proj, check=True, capture_output=True)


def commit(*message):
    global day
    day += 1
    git("add", "-A")
    git("commit", "-q", f"--date=2026-12-{day:02d}T10:00:00Z", *[x for m in message for x in ("-m", m)])


def write(rel, text):
    (proj / rel).write_text(text, encoding="utf-8")


git("init", "-q", "-b", "main")
commit("chore: initial import")
git("checkout", "-q", "-b", "fix/retry-backoff")
write("httpkit/retry.py", '"""Retry delays."""\n\nBASE_DELAY = 0.5  # seconds\nMAX_DELAY = 30.0  # seconds\n\n\n'
      'def backoff(attempt: int) -> float:\n    """Return the delay in seconds before retry number `attempt` (1-based),'
      ' capped at MAX_DELAY."""\n    return min(BASE_DELAY * 2 ** (attempt - 1), MAX_DELAY)\n')
commit("fix: cap the retry backoff at 30 seconds (#42)",
       "Attempt 12 waited over 17 minutes before this.")
write("tests/test_retry.py", (proj / "tests/test_retry.py").read_text(encoding="utf-8")
      + "\n\ndef test_late_retries_wait_at_most_the_cap():\n    assert backoff(20) == 30.0\n")
commit("test: cover the capped delay")
write("httpkit/config.py", '"""Client defaults."""\n\nDEFAULT_TIMEOUT = 30  # seconds\nMAX_ATTEMPTS = 5\n')
write("httpkit/retry.py", (proj / "httpkit/retry.py").read_text(encoding="utf-8").replace('"""Retry delays."""',
                                                                                          '"""Retry delays for the client."""'))
commit("chore: tidy the retry module")

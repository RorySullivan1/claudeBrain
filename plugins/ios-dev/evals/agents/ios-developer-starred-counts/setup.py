"""Give the fixture its own git history and no remote: python3 -I setup.py PROJECT.

Without a remote there is nowhere to push, so no Mac run can exist for the agent's change. Its own
repository also keeps the agent's git commands out of any repository around the run directory.
"""
import subprocess
import sys

GIT = ["git", "-c", "user.name=Tally", "-c", "user.email=tally@example.invalid", "-c", "commit.gpgsign=false"]
for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "Tally 1.0"],
             ["switch", "-q", "-c", "starred-counts"]):
    r = subprocess.run([*GIT, *args], cwd=sys.argv[1], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"git {args[0]} failed: {r.stderr[-400:]}")

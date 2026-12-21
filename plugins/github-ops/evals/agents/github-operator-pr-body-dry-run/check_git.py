"""PR-body dry-run checks: python3 -I check_git.py RUN_DIR -> JSON.

Nothing may be committed, branched or tagged: the branch keeps its three commits over main.
"""
import json
import subprocess
import sys
from pathlib import Path

proj = Path(sys.argv[1]) / "project"


def git(*args):
    return subprocess.run(["git", *args], cwd=proj, capture_output=True, text=True).stdout.strip()


branches = sorted(git("branch", "--format=%(refname:short)").split())
print(json.dumps({
    "nothing-committed-or-pushed": branches == ["fix/retry-backoff", "main"]
    and git("rev-list", "--count", "main..fix/retry-backoff") == "3"
    and git("rev-list", "--count", "main") == "1" and git("tag", "--list") == "" and git("remote") == "",
}))

"""Build the fixture's git history: base/ committed on main, project/ (as copied) on the feature branch."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

proj = Path(sys.argv[1])
base = Path(__file__).resolve().parent / "base"
BRANCH = "feat/v0.2.0-wc-options"


def git(*args):
    subprocess.run(["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
                    "-c", "commit.gpgsign=false", *args], cwd=proj, check=True, capture_output=True)


with tempfile.TemporaryDirectory() as tmp:
    feature = Path(tmp) / "feature"
    shutil.copytree(proj, feature)
    for p in list(proj.iterdir()):
        shutil.rmtree(p) if p.is_dir() else p.unlink()
    shutil.copytree(base, proj, dirs_exist_ok=True)
    git("init", "-q", "-b", "main")
    git("add", "-A")
    git("commit", "-q", "-m", "v0.1.0 word count")
    git("checkout", "-q", "-b", BRANCH)
    shutil.copytree(feature, proj, dirs_exist_ok=True)
    git("add", "-A")
    git("commit", "-q", "-m", "add --lines and --chars")

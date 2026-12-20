"""Build the fixture's git history: the copied project tagged v1.4.2, then six merged changes.

The traps: the only breaking change is a `refactor:` whose footer says so, one `feat:` was reverted
before the release, and one commit is tooling only.
"""
import subprocess
import sys
from pathlib import Path

proj = Path(sys.argv[1])
parse = proj / "feedkit" / "parse.py"
cli = proj / "feedkit" / "__main__.py"
cache = proj / "feedkit" / "cache.py"
day = 0


def git(*args):
    subprocess.run(["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
                    "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", "-c", "core.autocrlf=false",
                    *args], cwd=proj, check=True, capture_output=True)


def commit(*message):
    global day
    day += 1
    git("add", "-A")
    git("commit", "-q", f"--date=2026-11-{day:02d}T10:00:00Z", *[x for m in message for x in ("-m", m)])


git("init", "-q", "-b", "main")
commit("chore: release 1.4.2")
git("tag", "-a", "v1.4.2", "-m", "v1.4.2")

cli.write_text('"""python -m feedkit URL [--since DATE]"""\n', encoding="utf-8")
commit("feat: add a --since DATE option to the command line (#58)")
parse.write_text(parse.read_text(encoding="utf-8") + '\n\ndef parse_date(s):\n    """Keeps the offset."""\n    return s\n',
                 encoding="utf-8")
commit("fix: keep the timezone offset when parsing RFC 822 dates (#61)")
cache.write_text('"""On-disk feed cache."""\n', encoding="utf-8")
commit("feat: cache feeds on disk between runs (#63)")
parse.write_text(parse.read_text(encoding="utf-8").replace(
    "def parse_feed(text):\n    return [{\"title\": t}", "class Entry:\n    def __init__(self, title):\n        "
    "self.title = title\n\n\ndef parse_feed(text):\n    return [Entry(t)"), encoding="utf-8")
commit("refactor: return Entry objects from parse_feed (#64)",
       "Entries were plain dicts, so a typo in a field name failed far from its cause.",
       "BREAKING CHANGE: parse_feed() returns Entry objects instead of dicts. Read fields as attributes: "
       "entry.title, not entry[\"title\"].")
cache.unlink()
commit('revert: "feat: cache feeds on disk between runs (#63)" (#66)', "The cache served stale entries.")
(proj / "ruff.toml").write_text("line-length = 100\n", encoding="utf-8")
commit("chore: add a ruff config (#67)")

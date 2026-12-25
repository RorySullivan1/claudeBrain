#!/usr/bin/env python3
"""Run pr-conventions.yml's real `run:` script on titles and bodies that must pass or fail.

The script is pulled out of the workflow file, not copied, so the probe can't drift from
what ships. It runs under real bash and python3 with the env the workflow sets. Each case
asserts the exit code and, for a failure, a phrase the message must contain, so a script
that fails everything (or passes everything) goes red.

    python3 probe_pr_conventions.py       # exit 0 = every case passed
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parent.parent / "assets" / "pr-conventions.yml"
TYPES = "feat fix docs style refactor perf test build ci chore revert"
GOOD = "feat(parser): handle empty input"
TEMPLATE = """## Summary

<!-- What this changes and why. -->

## Closes

<!-- One line per issue this PR finishes, e.g. `Closes #12`. Use `Part of #N` for an issue
this advances. Write "None" if no issue applies. -->
"""


def extract() -> tuple[dict, str]:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    on = wf.get("on", wf.get(True))  # PyYAML reads a bare `on:` key as True
    return on, wf["jobs"]["title-and-body"]["steps"][0]["run"]


def fire(script: str, title: str = GOOD, body: str = "Closes #12", **env) -> tuple[subprocess.CompletedProcess, str]:
    with tempfile.NamedTemporaryFile("r", suffix=".md", delete=False) as summary:
        path = summary.name
    base = dict(os.environ, MODE="on", STYLE="conventional", TYPES=TYPES, MAX="72", BODY_ISSUE="on", BODY_PATTERN="",
                TITLE=title, BODY=body, AUTHOR_TYPE="User", GITHUB_STEP_SUMMARY=path)
    base.update(env)
    r = subprocess.run(["bash", "-c", script], env=base, capture_output=True, text=True, timeout=60)
    text = Path(path).read_text(encoding="utf-8")
    os.unlink(path)
    return r, text


# (name, fire kwargs, expected exit, phrase in stdout or None)
CASES = [
    ("conventional title + Closes line -> pass", {}, 0, None),
    ("scope and breaking `!` -> pass", {"title": "feat(api)!: drop the v1 routes"}, 0, None),
    ("no scope -> pass", {"title": "fix: handle empty input"}, 0, None),
    ("Part of #N -> pass", {"body": "## Closes\n\nPart of #138"}, 0, None),
    ("None line -> pass", {"body": TEMPLATE + "\nNone\n"}, 0, None),
    ("cross-repo keyword with colon -> pass", {"body": "Fixes: owner/repo#3"}, 0, None),
    ("issue URL keyword in a list item -> pass",
     {"body": "- Resolves https://github.com/o/r/issues/9"}, 0, None),
    ("bot author skips the body rule -> pass", {"body": "", "AUTHOR_TYPE": "Bot"}, 0, None),
    ("off mode -> pass with no checks", {"title": "whatever.", "body": "", "MODE": "off"}, 0, None),
    ("plain style: any wording -> pass", {"title": "Handle empty input", "STYLE": "plain"}, 0, None),
    ("plain style still checks the period [control]",
     {"title": "Handle empty input.", "STYLE": "plain"}, 1, "ends with a period"),
    ("body rule off -> pass", {"body": "", "BODY_ISSUE": "off"}, 0, None),
    ("no type [control]", {"title": "Handle empty input"}, 1, "is not `type(scope): subject`"),
    ("unknown type [control]", {"title": "feature(parser): handle empty input"}, 1, "is not one of"),
    ("uppercase type [control]", {"title": "Feat(parser): handle empty input"}, 1, "is not `type(scope): subject`"),
    ("no space after colon [control]", {"title": "feat:handle empty input"}, 1, "is not `type(scope): subject`"),
    ("empty scope [control]", {"title": "feat(): handle empty input"}, 1, "is not `type(scope): subject`"),
    ("trailing period [control]", {"title": "fix(parser): handle empty input."}, 1, "ends with a period"),
    ("73 characters [control]", {"title": "fix: " + "a" * 68}, 1, "73 characters"),
    ("72 characters -> pass", {"title": "fix: " + "a" * 67}, 0, None),
    ("custom max -> enforced [control]", {"title": GOOD, "MAX": "20"}, 1, "keep it to 20"),
    ("custom types -> enforced [control]", {"TYPES": "fix,docs"}, 1, "is not one of: fix, docs"),
    ("empty body [control]", {"body": ""}, 1, "Body names no issue"),
    ("untouched template: keywords only in comments [control]", {"body": TEMPLATE}, 1, "Body names no issue"),
    ("keyword only in inline code [control]", {"body": "Paste `Closes #12` here"}, 1, "Body names no issue"),
    ("keyword only in a code fence [control]", {"body": "```\nCloses #12\n```"}, 1, "Body names no issue"),
    ("keyword at line start inside a comment [control]", {"body": "<!--\nCloses #12\n-->"}, 1, "Body names no issue"),
    ("keyword after inline code [control]", {"body": "`x` closes #12"}, 1, "Body names no issue"),
    ("keyword in an unclosed comment [control]", {"body": "<!-- Closes #12"}, 1, "Body names no issue"),
    ("keyword mid-sentence [control]", {"body": "This closes #12 eventually"}, 1, "Body names no issue"),
    ("'None of this' is not None [control]", {"body": "None of this is tested"}, 1, "Body names no issue"),
    ("bot author still gets the title rule [control]",
     {"title": "Bump x from 1 to 2", "body": "", "AUTHOR_TYPE": "Bot"}, 1, "is not `type(scope): subject`"),
    ("body pattern required and present -> pass",
     {"body": "Closes #1\n\nSigned-off-by: A <a@b>", "BODY_PATTERN": r"^Signed-off-by: "}, 0, None),
    ("body pattern required and missing [control]",
     {"BODY_PATTERN": r"^Signed-off-by: "}, 1, "does not match PR_BODY_PATTERN"),
    ("warn mode reports but passes", {"title": "oops", "MODE": "warn"}, 0, "::warning::"),
    ("several problems are all reported", {"title": "Oops.", "body": ""}, 1, "ends with a period"),
]

# Misconfiguration: fail before checking, with the variable named.
SETTINGS = [
    ("unknown mode", {"MODE": "yes"}, "PR_CONVENTIONS must be"),
    ("unknown title style", {"STYLE": "loose"}, "PR_TITLE_STYLE must be"),
    ("empty type list", {"TYPES": " , "}, "PR_TITLE_TYPES is empty"),
    ("non-numeric max", {"MAX": "lots"}, "PR_TITLE_MAX must be"),
    ("unknown body mode", {"BODY_ISSUE": "maybe"}, "PR_BODY_ISSUE must be"),
    ("bad body regex", {"BODY_PATTERN": "("}, "PR_BODY_PATTERN is not a valid regex"),
]


def main() -> int:
    on, script = extract()
    failed = 0
    want_types = {"opened", "edited", "reopened", "synchronize", "ready_for_review"}
    ok = set(on) == {"pull_request"} and set(on["pull_request"]["types"]) == want_types
    print(f"{'PASS' if ok else 'FAIL'}  triggers on pull_request {sorted(want_types)} only")
    failed += not ok

    for name, kw, want_rc, phrase in CASES:
        r, summary = fire(script, **kw)
        ok = r.returncode == want_rc and (phrase is None or phrase in r.stdout)
        ok = ok and "Traceback" not in r.stderr
        if want_rc and ok:  # a failure must also land in the job summary
            ok = "### PR conventions" in summary
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            print(f"      rc={r.returncode}\n      stdout={r.stdout!r}\n      stderr={r.stderr!r}")
        failed += not ok

    for name, kw, phrase in SETTINGS:
        r, _ = fire(script, **kw)
        ok = r.returncode == 1 and f"::error::{phrase}" in r.stdout and "Nothing was checked" in r.stdout
        print(f"{'PASS' if ok else 'FAIL'}  misconfiguration fails loudly: {name}")
        if not ok:
            print(f"      rc={r.returncode}\n      stdout={r.stdout!r}\n      stderr={r.stderr!r}")
        failed += not ok

    total = 1 + len(CASES) + len(SETTINGS)
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

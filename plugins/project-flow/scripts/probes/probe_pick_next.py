#!/usr/bin/env python3
"""Probe the advance-issue workflow's pick-next rule:

    python3 plugins/project-flow/scripts/probes/probe_pick_next.py

Builds epics and sub-issues shaped like `gh api` output and checks that `pick_next.py`:
follows the epic's Sub-issues order, not GitHub's; skips a child whose `## Depends on` names an
open issue, and one whose epic line says `(depends on #M)`; treats a dependency it was not given
as blocking and names the call that fetches it; reads a dependency in another repository from
`--also`; says the epic is done when every child is closed; and exits 2 on unreadable input.
The (control) cases prove a pick is not just the first open child.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "pick_next.py"
REPO = "https://api.github.com/repos/acme/app"


def issue(n: int, state: str = "open", depends: str = "None", repo: str = REPO) -> dict:
    body = (f"Part of #1\n\n## Goal\n\nThing {n}.\n\n## Depends on\n\n{depends}\n\n"
            f"## Done when\n\nCloses #{n}\n")
    return {"number": n, "title": f"Child {n}", "state": state, "body": body,
            "repository_url": repo, "html_url": f"https://github.com/acme/app/issues/{n}"}


def epic(lines: list[str]) -> dict:
    body = ("## Problem\n\nx\n\n## Sub-issues (in dependency order)\n\n" + "\n".join(lines)
            + "\n\n## Acceptance\n\n- [ ] #99 is not a child\n")
    return {"number": 1, "title": "Epic: x", "state": "open", "body": body, "repository_url": REPO}


def run(tmp: Path, name: str, ep: dict, subs: list[dict], also: list[dict] | None = None):
    d = tmp / name
    d.mkdir()
    (d / "epic.json").write_text(json.dumps(ep))
    (d / "subs.json").write_text(json.dumps(subs))
    cmd = [sys.executable, str(SCRIPT), "--epic", str(d / "epic.json"), "--subs",
           str(d / "subs.json"), "--json"]
    for i, dep in enumerate(also or []):
        (d / f"also{i}.json").write_text(json.dumps(dep))
        cmd += ["--also", str(d / f"also{i}.json")]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    out = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, out


def picked(result) -> int | None:
    rc, out = result
    return (out.get("next") or {}).get("number") if rc == 0 else None


def cases(tmp: Path) -> dict:
    three = ["1. #2 — Child 2", "2. #3 — Child 3", "3. #4 — Child 4"]
    plain = run(tmp, "plain", epic(three), [issue(2), issue(3), issue(4)])
    first_closed = run(tmp, "first-closed", epic(three), [issue(2, "closed"), issue(3), issue(4)])
    # GitHub returns 4, 3, 2; the epic's list says 2, 3, 4.
    reordered = run(tmp, "reordered", epic(three), [issue(4), issue(3), issue(2, "closed")])
    body_dep = run(tmp, "body-dep", epic(three), [issue(2), issue(3, depends="#2"), issue(4)])
    body_dep_first = run(tmp, "body-dep-first", epic(three),
                         [issue(2, depends="#4"), issue(3, depends="#2 (Child 2)"), issue(4)])
    note_dep = run(tmp, "note-dep",
                   epic(["1. #2 — Child 2 (depends on #4)", "2. #3 — Child 3", "3. #4 — Child 4"]),
                   [issue(2), issue(3), issue(4)])
    dep_met = run(tmp, "dep-met", epic(three),
                  [issue(2, "closed"), issue(3, depends="#2"), issue(4)])
    unknown = run(tmp, "unknown", epic(["1. #2 — Child 2"]), [issue(2, depends="#50")])
    external = run(tmp, "external", epic(["1. #2 — Child 2", "2. #3 — Child 3"]),
                   [issue(2, depends="other/lib#7"), issue(3)],
                   also=[issue(7, "open", repo="https://api.github.com/repos/other/lib")])
    external_done = run(tmp, "external-done", epic(["1. #2 — Child 2"]),
                        [issue(2, depends="other/lib#7")],
                        also=[issue(7, "closed", repo="https://api.github.com/repos/other/lib")])
    done = run(tmp, "done", epic(three), [issue(2, "closed"), issue(3, "closed"), issue(4, "closed")])
    unlisted = run(tmp, "unlisted", epic(["1. #2 — Child 2"]), [issue(2, "closed"), issue(5)])
    bad = tmp / "bad.json"
    bad.write_text("{not json")
    bad_rc = subprocess.run([sys.executable, str(SCRIPT), "--epic", str(bad), "--subs", str(bad)],
                            capture_output=True, text=True, timeout=30).returncode
    reasons = " ".join(s["reason"] for s in body_dep_first[1].get("skipped", []))
    return {
        "first open child in list order is picked (control)": picked(plain) == 2,
        "a closed child is skipped (control)": picked(first_closed) == 3,
        "the epic's list order wins over GitHub's order": picked(reordered) == 3,
        "`## Depends on` naming an open child does not block an earlier one (control)":
            picked(body_dep) == 2,
        "a child whose `## Depends on` names an open issue is skipped": picked(body_dep_first) == 4,
        "the skip names the open dependency": "#4 (open)" in reasons,
        "a `(depends on #M)` note in the epic blocks the child": picked(note_dep) == 3,
        "a closed dependency unblocks the child (control)": picked(dep_met) == 3,
        "an unknown dependency blocks and exits 1": unknown[0] == 1 and unknown[1]["next"] is None,
        "an unknown dependency names the fetch call":
            any("issues/50" in c for c in unknown[1].get("fetch", [])),
        "an open dependency in another repository blocks": picked(external) == 3,
        "a closed dependency in another repository unblocks (control)": picked(external_done) == 2,
        "every child closed: no pick, the epic is done":
            done[0] == 1 and "epic is done" in done[1].get("summary", ""),
        "a sub-issue the list leaves out is still considered, and flagged":
            picked(unlisted) == 5 and unlisted[1]["next"]["unlisted"] is True,
        "the Acceptance's `#99` is not read as a child (control)":
            all(s["issue"] != "#99" for s in plain[1].get("skipped", [])),
        f"unreadable input exits 2 (exit {bad_rc})": bad_rc == 2,
    }


def main() -> int:
    failed = 0
    with tempfile.TemporaryDirectory() as t:
        for name, ok in cases(Path(t)).items():
            print(f"{'PASS' if ok else 'FAIL'}  {name}")
            failed += not ok
    print(f"\n{failed} failed" if failed else "\nall passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

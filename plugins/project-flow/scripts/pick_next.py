#!/usr/bin/env python3
"""Pick the next sub-issue of an epic to build: the advance-issue workflow's step 1.

    gh api repos/O/R/issues/E > epic.json
    gh api "repos/O/R/issues/E/sub_issues?per_page=100" > subs.json
    python3 pick_next.py --epic epic.json --subs subs.json [--also dep.json ...] [--json]

The order is the epic's `## Sub-issues` list (github-ops' epic template: numbered lines
`1. #N — title (depends on #M)`), because GitHub's sub-issue panel records no order. A sub-issue
the list leaves out is considered after the listed ones, in the order GitHub returned it.

A child's dependencies are every `#N` in its own `## Depends on` section plus every `#N` in the
`(depends on ...)` note on its line in the epic. The pick is the first open child whose
dependencies are all closed. A dependency outside the epic (say, a sibling epic's issue) is
read from an `--also` file; until one is given its state is unknown, the child counts as
blocked, and the output names the `gh api` call that fetches it. `owner/repo#N` refers to
another repository and is matched against each issue's `repository_url`.

Reads only the files it is given: no network, stdlib only. Exit 0 with a pick, 1 with none
(every child closed, or every open child blocked), 2 on unreadable input.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REF_RE = re.compile(r"(?<![\w/])(?:([\w.-]+/[\w.-]+))?#(\d+)\b")
HEADING_RE = re.compile(r"^#{1,6}\s")
LIST_LINE_RE = re.compile(r"^\s*\d+[.)]\s+.*?#(\d+)")
DEPENDS_NOTE_RE = re.compile(r"\(\s*depends on([^)]*)\)", re.IGNORECASE)


def load(path: str) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data if isinstance(data, list) else [data]


def repo_of(issue: dict) -> str:
    url = issue.get("repository_url") or ""
    return "/".join(url.rstrip("/").split("/")[-2:]).lower()


def section(body: str, title: str) -> str:
    """The text under the first heading that starts with `title`, up to the next heading."""
    out, inside = [], False
    for line in (body or "").splitlines():
        if HEADING_RE.match(line.strip()):
            if inside:
                break
            inside = line.strip().lstrip("#").strip().lower().startswith(title.lower())
            continue
        if inside:
            out.append(line)
    return "\n".join(out)


def refs(text: str, home: str) -> list[tuple[str, int]]:
    return [((repo or home).lower(), int(num)) for repo, num in REF_RE.findall(text or "")]


def plan(epic: dict, subs: list[dict], also: list[dict]) -> dict:
    home = repo_of(epic)
    known = {(repo_of(i) or home, i["number"]): i for i in also + subs}
    epic_key = (home, epic["number"])

    order: list[tuple[str, int]] = []
    noted: dict[tuple[str, int], list[tuple[str, int]]] = {}
    for line in section(epic.get("body", ""), "Sub-issues").splitlines():
        m = LIST_LINE_RE.match(line)
        if not m:
            continue
        key = (home, int(m.group(1)))
        if key not in order:
            order.append(key)
        note = DEPENDS_NOTE_RE.search(line)
        noted[key] = refs(note.group(1), home) if note else []
    unlisted = [(repo_of(s) or home, s["number"]) for s in subs]
    unlisted = [k for k in unlisted if k not in order]
    sub_keys = {(repo_of(s) or home, s["number"]) for s in subs}

    skipped, fetch, pick = [], [], None
    for key in order + unlisted:
        child = known.get(key)
        label = f"#{key[1]}"
        if child is None:
            skipped.append({"issue": label, "reason": "listed in the epic but not found among "
                            "its sub-issues"})
            continue
        title = child.get("title", "")
        if child.get("state") != "open":
            skipped.append({"issue": label, "title": title, "reason": "closed"})
            continue
        deps = noted.get(key, []) + refs(section(child.get("body", ""), "Depends on"), home)
        waits = []
        for dep in dict.fromkeys(deps):
            if dep in (key, epic_key):
                continue
            name = f"#{dep[1]}" if dep[0] == home else f"{dep[0]}#{dep[1]}"
            issue = known.get(dep)
            if issue is None:
                waits.append(f"{name} (state unknown)")
                fetch.append(f"gh api repos/{dep[0]}/issues/{dep[1]} > dep-{dep[1]}.json")
            elif issue.get("state") == "open":
                waits.append(f"{name} (open)")
        if waits:
            skipped.append({"issue": label, "title": title, "reason": "waits on " + ", ".join(waits)})
            continue
        pick = {"issue": label, "number": key[1], "title": title,
                "url": child.get("html_url", ""),
                "unlisted": key not in noted and key in sub_keys}
        break

    open_left = any(s["reason"] != "closed" for s in skipped)
    if pick:
        summary = f"next: {pick['issue']} {pick['title']}"
    elif not open_left:
        summary = "next: none. Every sub-issue is closed, so the epic is done."
    else:
        summary = "next: none. Every open sub-issue waits on a dependency."
    return {"next": pick, "skipped": skipped, "fetch": list(dict.fromkeys(fetch)),
            "summary": summary}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--epic", required=True, help="the epic, as `gh api repos/O/R/issues/E` returns it")
    ap.add_argument("--subs", required=True, help="its sub-issues, from `.../issues/E/sub_issues`")
    ap.add_argument("--also", action="append", default=[], help="a dependency outside the epic")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    args = ap.parse_args(argv)
    try:
        epic = load(args.epic)[0]
        subs = load(args.subs)
        also = [i for path in args.also for i in load(path)]
        result = plan(epic, subs, also)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        print(f"pick_next: unreadable input: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(result["summary"])
        if result["next"] and result["next"]["unlisted"]:
            print("  (not in the epic's Sub-issues list: its order there is unknown)")
        for s in result["skipped"]:
            print(f"  skipped {s['issue']} {s.get('title', '')}: {s['reason']}")
        for cmd in result["fetch"]:
            print(f"  to settle an unknown dependency: {cmd}, then pass it with --also")
    return 0 if result["next"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

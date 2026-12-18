# Probe kits

`probe_fixes.py` runs `asset_integrity.py` the way `hooks.json` wires it (launcher, payload on
stdin, `CLAUDE_PROJECT_DIR` set) and checks commit/push detection, frontmatter scalars (a
trailing `# comment`, an empty `description:`), `${CLAUDE_PLUGIN_ROOT}` citations in a plugin's
skills, commands and `hooks.json`, the launcher, and description sizes against the skill
listing. Every case not marked (control) failed on the hook it was added against. One control
runs the hook over this repository's own tree, which must stay clean. CI runs it.

## Run log — 2026-12-18 (0.1.0 → 0.2.0)

Against 0.1.0: 14 of 24 cases failed, all 6 controls passed.

| Defect in 0.1.0 | Effect |
|---|---|
| `"command": "python"` | No hook at all on stock macOS (no `python`), and a moved script exits 2, vetoing every Bash call. |
| `\bgit\s+(commit\|push)\b` over the raw text | Missed `git -C dir commit` and `git -c k=v commit`; fired on `echo`, `grep`, `git log --grep` and a PR body that mentioned a commit. |
| Scalar parsing | `name: foo # note` read as `foo # note` and reported a false folder mismatch; `description:` with no value counted as present. |
| No `${CLAUDE_PLUGIN_ROOT}` check | A skill, command or `hooks.json` that cited a moved plugin file passed silently. |

## Run log — 2026-12-18 (0.2.0 → 0.3.0)

New `listing` group: Claude Code lists every enabled skill's description in each session and
gives that listing 1% of the context window. Against 0.2.0: all 4 new cases failed, both new
controls passed; 0.2.0 had no length check at all.

| Gap in 0.2.0 | Effect |
|---|---|
| No per-entry check | `sharepoint-list-architecture` (1,799 chars) was cut at 1,536 in the listing with no warning. |
| No spec check | 27 more descriptions were over the Agent Skills spec's 1,024-char limit, silently. |
| No directory budget | `power-platform` listed 18,960 chars of descriptions, over twice the ~8,000 a 200k-token model gives the whole listing, and `vba-office` and `brand-publishing` were over it too, so descriptions dropped to bare names. |

The repo-tree control now also proves every shipped description fits: it failed until the
descriptions were trimmed (67,315 → 37,724 chars across 67 skills; the longest is now 788).

## Run log — 2026-12-18 (0.3.1 → 0.4.0)

New `enabled_set` group: the listing budget is shared by every plugin a project enables, but
0.3.1 measured each plugin alone, and counted a skill as name + description where Claude Code
lists `- plugin:name: description`. Against 0.3.1: all 3 new cases failed, both new controls
passed.

| Gap in 0.3.1 | Effect |
|---|---|
| No enabled-set check | `examples/consumer`'s 9 plugins list 22,647 chars together (283% of 8,000) and this repo's own 4 list 12,571 (157%), while every plugin passed alone. |
| Bare skill names | Each entry's `plugin:` prefix and line framing went uncounted, about 25 chars an entry. |

The repo-tree control now covers both sets too: it failed until every description was trimmed to
about 140 characters (consumer set 22,647 → 7,171 chars, this repo's 12,571 → 4,897).

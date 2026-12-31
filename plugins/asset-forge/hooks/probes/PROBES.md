# Probe kits

`probe_fixes.py` runs `asset_integrity.py` the way `hooks.json` wires it (launcher, payload on
stdin, `CLAUDE_PROJECT_DIR` set) and checks commit/push detection, frontmatter scalars (a
trailing `# comment`, an empty `description:`), `${CLAUDE_PLUGIN_ROOT}` citations in a plugin's
skills, commands and `hooks.json`, the launcher, and description sizes against the skill
listing, cross-plugin references, plugin READMEs against their assets, and the agent
description cap. Every case not marked (control) failed on the hook it was added against.
One control runs the hook over this repository's own tree, which must stay clean apart from
agent descriptions still over the cap. CI runs it.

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

## Run log — 2026-12-18 (0.4.1 → 0.5.0)

New `cross_refs` group: a plugin is installed on its own, so a skill, agent, command or workflow
that names a sibling plugin's asset must name that plugin in the same block (paragraph, list
item, table row) or declare it in `dependencies`. Against 0.4.1: all 5 new cases failed, all 4
new controls passed; 0.4.1 had no such check.

| Gap in 0.4.1 | Effect |
|---|---|
| No cross-plugin check | 116 references in 105 blocks across 10 plugins named another plugin's asset bare, such as outlook-email's `branding` and `contrast.py` (brand-publishing), vba-office's `**Routes to:**` `vsto-review`, and project-flow's workflows recording via `session-memory` (claudebrain). Installed alone, Claude looks for an asset that isn't there. |

The repo-tree control failed on the old tree until each reference named its plugin, with a
fallback where a step depends on it (contrast measured by the WCAG formula, a general subagent in
place of `token-manager`, a hand-written note in place of `knowledge-router`). No dependency was
added: each reference is a hand-off or an example, and a dependency would add the other plugin's
listing to every project that enables this one.

## Run log — 2026-12-19 (0.6.0 → 0.7.0)

New `readmes` group: each plugin README lists its skills, agents and commands, each agent with
its model, and nothing checked that list against the assets. Against 0.6.0: all 5 new cases
failed, all 3 new controls passed; 0.6.0 skipped `README.md` entirely.

| Gap in 0.6.0 | Effect |
|---|---|
| No README check | github-ops, outlook-email and vba-office listed their agents with no model while each runs on `sonnet`. A renamed or removed asset, or a re-tiered agent, would have left its README line stale with no warning. |

The repo-tree control now covers READMEs too: it failed until those three lines gave the model.
python-dev's `python-developer` line still described the `tools/` layout that PR #90 removed;
that is prose, which the check leaves alone, and it was fixed by hand.

## Run log — 2026-12-19 (0.7.0 → 0.8.0)

New `agent_descriptions` group: the Agent tool lists every enabled agent's description in every
session, and 0.7.0 measured skill descriptions only. Against 0.7.0: both new cases failed, the new
control passed.

| Gap in 0.7.0 | Effect |
|---|---|
| No agent description check | 15 agents ran 446 to 1,366 chars with no warning. The four dev agents alone (`software-architect`, `goal-auditor`, `prose-auditor`, `github-operator`) listed 3,811. |

The cap is 400, a house limit rather than a Claude Code one. The dev agents were trimmed under it
(those four to 316–341 chars, `python-developer` to 264), and a repo-tree case checks that none
of them is reported. The other 10 still ran over it, and the real-tree control tolerated that one
finding until they were trimmed.

## Run log — 2026-12-20 (0.8.0 → 0.8.1)

The remaining 10 agents (`presentation-architect`, `spend-auditor`, `token-manager`,
`outlook-html-designer`, `powerapp-canvas-developer`, `pre-paste-review`, `data-analyst`,
`finance-quantitative-developer`, `vba-developer`, `vsto-developer`) dropped from 461–1,400 chars
to 276–375, with boundaries the descriptions shed moved into their bodies. The real-tree control
no longer tolerates any finding, and the dev-agent case now checks every agent in the repository.

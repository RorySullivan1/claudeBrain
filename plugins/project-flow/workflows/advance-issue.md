# advance-issue

Drive **one sub-issue** of an epic from open to a ready-to-ship PR: the reiterative build
engine. Picks the next open sub-issue whose dependencies have landed, implements it, reviews
and re-works until it's clean, audits it against the issue's Acceptance, then **stops for the
user's approval before opening the PR**. The PR closes that sub-issue and never the epic.

**Inputs:** an epic number (or one sub-issue's number, to build that one), a GitHub remote the
session can read, the repo's developer agents and review skills, and `goal-auditor`.
**Output:** committed, reviewed, acceptance-passed work on the issue's branch, paused at an
approval gate; on approval, an open PR (via `ship-version`) whose body carries `Closes #n` for
the sub-issue.

## Steps

1. **Pick the issue.** If `.meta/version` is `in-progress` and names an `issue:` that is still
   open, resume that one: one unit of work in flight at a time. If the caller named a
   sub-issue, take it, but check its `## Depends on` first and say which dependency is still
   open rather than building on it. Otherwise pick from the epic:

   ```bash
   gh api repos/O/R/issues/E > epic.json
   gh api "repos/O/R/issues/E/sub_issues?per_page=100" > subs.json
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/pick_next.py --epic epic.json --subs subs.json
   ```

   The rule: the epic's `## Sub-issues` list gives the order (GitHub's panel keeps none); the
   pick is the first open child whose dependencies are all closed, where its dependencies are
   the `#N`s in its own `## Depends on` section and in the `(depends on #M)` note on its line in
   the epic. A child with an open dependency is skipped and named. A dependency outside the
   epic counts as open until it is fetched and passed with `--also` (the script prints the
   call). Without a shell, apply the same rule by hand to the two responses.

   Read the picked issue whole. Its **Goal**, **Scope** (In and Out) and **Acceptance** are the
   contract for this step. No pick means the epic is done, or every open child is blocked:
   **stop** and report which.

2. **Set the cursor.** Run **`/version-set`** with the issue (`/version-set vX.Y.Z #n`), so
   `.meta/version` takes its goals and acceptance from the issue, records `issue: #n`, and gets
   status `in-progress` and a branch `claude/<version>-<slug>`.

3. **Implement.** Delegate to the right executor for the work. Pick it via claudebrain's
   `agent-finder` (for example python-dev's `python-developer`, vba-office's `vba-developer`,
   or a `*-development` skill). Hand it the issue's Goal and Scope as the spec and its
   Acceptance as the bar. Keep the diff inside the issue's Scope: an `Out:` item is a sibling's
   work.

   **Hard redesign: plan first.** The issue is one when either is true: it changes how working
   code is built inside while callers must see the same behaviour, or it must meet a measured
   target (speed, memory, scale) that the current approach can't reach. Then, before the executor
   starts:
   1. Delegate to **`@agent-software-architect`** for an implementation plan, with the issue's
      Goal, Scope and Acceptance. It is read-only and returns the plan as its reply.
   2. Save the reply whole to a file the executor can read, and keep that file out of the commit.
   3. Give the executor the issue and the plan's path. The issue wins wherever the two differ.

   In the bench behind this rule (December 2026, Python only, 2 to 3 builds each), every build
   gave correct answers, and Sonnet met 16 of 16 speed targets from a Haiku plan, 17 of 24
   without one. Any other issue goes straight to the executor.

   **Open-ended tuning: Opus for this one issue.** The issue is one when the result can always be
   better and no fixed target ends it: an optimiser or solver, parameter tuning, or code that
   must run as fast as it can. Run the executor on Opus for that issue and skip the plan. This is
   a one-off override: the agent's own model stays as it is. Work with a right answer stays on
   that model, however large it is. In the same bench, Opus alone met 23 of the 24 speed targets.
   In a second one (3 builds each), Opus's solvers reached the best answer found on 23 of 24
   problems, against 12 for Sonnet's, which were at most 0.75% behind. Every build with a right
   answer was right on both models. Opus cost roughly 2 to 3 times as much (estimated from
   tokens).

4. **Review & reiterate (the loop).** Run review on the commits: the `code-review` skill or the
   stack's `*-review` skill. Read `.claude/context/verification-surface.md` first for which of
   this issue's surfaces the loop can actually close: an `agent-runnable` row is a check to
   run, a `human-gated` row is a gate to raise at step 6, and neither may be reported as passed
   on the strength of the other. If review finds must-fix issues, send them back to the
   executor and re-review. **Repeat until review is clean** or no progress is being made (then
   stop and report the blocker). This loop is the "reiterative" core; don't skip it.

   **UI work.** When the diff touches UI files (`.tsx`, `.jsx`, `.vue`, `.svelte`, `.html`,
   `.css`, a Power Apps `.pa.yaml`, an email or deck template) or the issue names a screen,
   page, form or flow, and ui-quality is enabled, the loop also runs ui-quality's
   `accessibility-auditor` and `ux-reviewer` agents on the changed files. Their must-fix
   findings (a WCAG 2.2 AA failure; a missing loading, empty or error state) go back to the
   executor like review findings. Both are read-only and can't see the screen as a person does,
   so **visual sign-off stays human-gated**: whether it looks right and matches the design is
   raised at step 6, never reported as passed. Without ui-quality, say that no accessibility
   or UX review ran, and raise both at step 6 too.

5. **Assess goal achievement.** Invoke **`@agent-goal-auditor`** with the issue number (or its
   body) and the diff. It judges whether the change satisfies each line of the issue's
   Acceptance, not line-level quality (that was step 4). If it returns gaps, route them back to
   step 3 or 4. Proceed only on a pass.

6. **Approval gate: STOP here.** Present a concise summary: the issue, what was built, the
   review outcome, the goal-auditor verdict, any `human-gated` surface still to check (for UI
   work, the visual sign-off), and the
   proposed PR title and body. **Do not open the PR yet.** Wait for the user's go-ahead.
   (This pause is intentional: opening a PR is outward-facing.)

7. **Ship (on approval).** Run **`/version-ship`** to branch, commit, push and open the PR from
   `.meta/version`. Its body carries `Closes #n` for this sub-issue only, **never the epic's
   number**: the epic closes when its last sub-issue does (github-ops' `epic-autoclose`
   workflow, if installed). It writes the PR URL back. If github-ops' `github-operator` agent is
   enabled, you may delegate the PR formatting to it.

8. **Hand off.** On merge, set `.meta/version` `status: shipped`; the next run of this workflow
   picks the next child. Then **record the step via claudebrain's `session-memory`** (a
   one-line Log entry and any decision worth keeping). This is the step's hand-off, not an
   optional extra.

## Control flow / stop conditions

- No pick (epic done, or every open child blocked) → **stop** and say which, naming the open
  dependencies.
- An issue with no Acceptance lines → **stop**: it can't be audited. Ask for the lines to be
  added to the issue rather than inventing them.
- Review can't reach clean, or the goal-auditor keeps failing, after a couple of passes →
  **stop and report** the specific blocker; don't ship work that fails its own acceptance.
- Step built, reviewed, acceptance-passed → **stop at the approval gate** (step 6). This is the
  normal terminal state for one invocation until the user approves.
- A scope question (does this still belong in this issue? should the epic be re-sliced?) is the
  caller's → ask. Re-slice by editing the issues (github-ops' `/issue --parent #E` adds a
  child); don't silently change the plan.

## Invokes

- Script: `${CLAUDE_PLUGIN_ROOT}/scripts/pick_next.py` (step 1); its probe is
  `scripts/probes/probe_pick_next.py`.
- Skills: `code-review` / `*-review` (step 4), claudebrain's `agent-finder` (pick the
  executor), claudebrain's `session-memory` (step 8).
- Agents: a developer agent (step 3), `../agents/software-architect.md` (step 3, hard redesigns
  only), `../agents/goal-auditor.md` (step 5); for UI work,
  ui-quality's `accessibility-auditor` and `ux-reviewer` agents in step 4, if enabled;
  optionally github-ops' `github-operator` agent for PR formatting in step 7, if enabled.
- Commands: `../commands/version-set.md` (step 2), `../commands/version-ship.md` (step 7).
- Workflow: `ship-version` is the shipping spine this reuses.
- Hooks: `../hooks/version_guard.py` (PreToolUse·Bash; advisory at push time when
  `.meta/version` lacks a label or goals).
- Context/references: `.claude/context/verification-surface.md` (what step 4 can close and what
  step 6 must gate), `../references/planned-features.md` (where the epic came from).
- State: `.meta/version` (the cursor, naming the issue), the epic and its sub-issues on GitHub.

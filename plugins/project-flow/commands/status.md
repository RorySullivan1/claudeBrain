---
description: >-
  Report where the project stands: Shipped, In flight, At risk and Next, from planned features,
  .meta/version, epics, PRs and CI. Read-only.
argument-hint: "[owner/repo] [--export DIR]"
disable-model-invocation: true
---

You are reporting the project's status. Change nothing.

The request: $ARGUMENTS

1. **Resolve the source.** Use `owner/repo` from the arguments, else `git remote get-url origin`.
   With `--export DIR`, GitHub's state is JSON exports in that directory.
2. **Delegate.** Start the `status-reporter` agent with the repo or the export directory. Don't
   gather the state yourself first; the agent's report is what this command returns.
3. **Show the report** as the agent returned it. If it names something at risk, offer the next
   step for it in one line (for a failing check, reading the run; for a stale sub-issue, asking
   its assignee), and do nothing until the user says so.

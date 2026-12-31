---
description: >-
  Triage the open backlog: the backlog-triager agent proposes labels, duplicates, stale issues and
  priorities; you approve rows; github-operator applies them.
argument-hint: "[owner/repo] [--export DIR] [--label L]"
disable-model-invocation: true
---

You are running a **backlog triage**. Nothing changes on GitHub until the user approves it.

The request: $ARGUMENTS

1. **Resolve the repo.** Use `owner/repo` from the arguments, else `git remote get-url origin`.
   With `--export DIR`, the backlog is JSON exports in that directory instead. If there's
   neither a reachable repo nor an export, stop and say so.
2. **Delegate the judgement.** Start the `backlog-triager` agent with the repo (or the export
   directory) and any `--label` filter. Don't read the issues yourself first: the agent's table
   is the point of this command, and reading them here costs the context it saves.
3. **Show the table** exactly as the agent returned it, with its Notes. Ask which rows to apply:
   all, some by issue number, or none. Edits to a row are fine; take them as given.
4. **Apply only what was approved.** Hand the approved rows, as a list of labels to add,
   duplicates to close with a pointer to their canonical issue, and questions to post as
   comments, to the `github-operator` agent. It confirms before publishing and returns links.
   Without approval, stop after step 3.

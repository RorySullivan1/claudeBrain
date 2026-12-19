# `.claude/` — this repo's own Claude Code setup

The assets this repo authors live in `../plugins/`. This directory holds only what the repo
needs to *use* them on itself:

- `settings.json` — permissions, and the plugins this repo runs while it works
  (`claudebrain`, `asset-forge`, `project-flow`, `github-ops`) via `extraKnownMarketplaces` +
  `enabledPlugins`. The committed marketplace source is the GitHub repo, so a fresh clone or a
  cloud session runs the published plugins. To run the working tree in place instead, register
  it once per machine with `claude plugin marketplace add ./ --scope local` (it writes the
  absolute path into the gitignored `settings.local.json`).
- `memory/` — the repo's session memory (claudebrain's `session-memory`): `INDEX.md` plus
  append-only `sessions/*.md`.
- `spend/log.jsonl` — the repo's spend record (claudebrain's `spend_record.py`, opt-in by the
  directory's presence). Committed on purpose: cloud sessions run in throwaway containers, and
  the commit is what keeps the history (#61).

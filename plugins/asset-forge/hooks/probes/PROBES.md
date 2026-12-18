# Probe kits

`probe_fixes.py` runs `asset_integrity.py` the way `hooks.json` wires it (launcher, payload on
stdin, `CLAUDE_PROJECT_DIR` set) and checks commit/push detection, frontmatter scalars (a
trailing `# comment`, an empty `description:`), `${CLAUDE_PLUGIN_ROOT}` citations in a plugin's
skills, commands and `hooks.json`, and the launcher. Every case not marked (control) failed on
the 0.1.0 hook. One control runs the hook over this repository's own tree, which must stay
clean. CI runs it.

## Run log — 2026-12-18 (0.1.0 → 0.2.0)

Against 0.1.0: 14 of 24 cases failed, all 6 controls passed.

| Defect in 0.1.0 | Effect |
|---|---|
| `"command": "python"` | No hook at all on stock macOS (no `python`), and a moved script exits 2, vetoing every Bash call. |
| `\bgit\s+(commit\|push)\b` over the raw text | Missed `git -C dir commit` and `git -c k=v commit`; fired on `echo`, `grep`, `git log --grep` and a PR body that mentioned a commit. |
| Scalar parsing | `name: foo # note` read as `foo # note` and reported a false folder mismatch; `description:` with no value counted as present. |
| No `${CLAUDE_PLUGIN_ROOT}` check | A skill, command or `hooks.json` that cited a moved plugin file passed silently. |

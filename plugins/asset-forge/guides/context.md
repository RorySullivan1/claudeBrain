# context — authoring guide

Context is reference Claude deep-reads on demand: briefs, schemas, notes. `CLAUDE.md` points at it
so the main session stays lean, and Claude opens only what is relevant.

**Context is per-project, so plugins have no context layer.** Claude Code loads skills, agents,
commands and hooks from a plugin, but nothing reads a plugin's markdown unless a loaded asset
names it. So there are three homes:

| Home | What goes there | How it is reached |
|---|---|---|
| `<project>/.claude/context/` | That project's own briefs and its `notes/` cards (plus the generated `INDEX.md`) | `CLAUDE.md` § Reference Docs; `INDEX.md` is printed at SessionStart by claudebrain's `context.py index` |
| `plugins/<plugin>/references/` or a skill's `references/` | Reference that ships with a plugin (the air-gap model, the verification-surface template) | Named by the plugin's skill, agent, command or workflow |
| `briefs/` (this repo's root) | Whole-stack project-instruction briefs with no plugin to live in (C/C#, C++) | Pasted into a project's `CLAUDE.md` or copied into its `.claude/context/` |

The project tier has **two kinds** of document:

1. **Project-instruction briefs** (flat `*.md`): longer-form, CLAUDE.md-style operating briefs,
   one per language or stack. The skills are task-scoped; these are whole-stack.
2. **Reference notes** (`notes/*.md` + an auto-generated `INDEX.md`): small, declarative,
   read-on-demand cards (a concept, an external-system fact, a schema, a system map).
   claudebrain's `knowledge-router` skill decides what earns a note, and its `context.py`
   engine creates notes and regenerates the catalog so it can't drift.

Format: kebab-case `<name>.md`, plain markdown, no frontmatter, listed in the project's
`.claude/context/README.md` manifest. Scaffold one with `/add-context`; decide skill vs. context
first with the `context-vs-skill` skill.

## When a skill and a brief cover the same ground, the skill wins

The two tiers overlap by design, but that does not license the same guidance in both
places — and left unstated it produces exactly that. Two rules settle it:

- **A skill is loaded by its own description when the task matches; a brief is loaded
  only if something points at it.** Reachability, not scope, is what makes a home
  canonical. Where both cover a topic, **the skill is canonical** and the brief must not
  restate it.
- **A brief earns its place only by what no skill carries** — a whole-stack stance a
  task-scoped skill cannot express — and it must be reachable: referenced from the
  installing project's `CLAUDE.md`, or it is dead weight. A brief nothing points at is
  not a fallback; it is a second copy that cannot be corrected because nobody reads it.

Measured downstream, in pyHermes: 71% of `python-project-instructions.md`'s substantive
lines echoed `python-development`, `python-review`, `python-deployment` or
`coding-standards` outright, every remaining line was carried by one of them, and nothing
referenced the file — that project's own copy of this README claimed `CLAUDE.md` pointed
there and it did not. Its Testing section was a strict *subset* of the skill's, which is
the shape to expect: **the unreachable copy is also the stale one.** pyHermes removed its
copy; whether the factory should keep shipping a brief per stack is a separate call, and
this rule is what makes it decidable rather than a matter of taste.

**The call was made for this repo on 2026-08-29 (RorySullivan1/claudebrain#42), by measurement.** Every brief
was scored against its skill family with the same method: the **Python brief measured 99%
echoed with zero unique lines** (worse than pyHermes' copy) plus one stale contradiction
of a dated skill correction — removed. The **VBA brief measured 90% echoed**; its single
unique row (private-helper naming) was folded into `vba-development` first, and its
skill-routing map had gone stale (it omitted a third of the family) — removed. The **VSTO
brief measured 62% echoed** and five of its lines re-injected claims the 2026-08-15
truth-gate had corrected in the skills — trimmed to its unique remainder (persona,
teaching, management, formatting). The **C/C# brief measured 79% unique** (the whole C
half has no skill family) — kept, with its C# standards subsection replaced by a defer.
The C++ brief overlaps no skill and stays. The lesson generalizes: **a brief that
restates a truth-gated skill doesn't just duplicate it — it slowly re-injects the
pre-correction claims the gate removed.**

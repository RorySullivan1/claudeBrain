**Measured:** git history for the last 12 months (14 commits on `billing/engine.py`, 1 on each other file), line counts for all 12 `.py` files, markers via `git grep` with `git blame` ages. No complexity tool is installed (radon not found), so complexity was not scored.

| Rank | Item | Location | Evidence | Why it costs | Issue title |
|---|---|---|---|---|---|
| 1 | Hotspot: invoice arithmetic | `billing/engine.py` | 14 commits × 242 lines; 14 near-identical functions | Every billing change lands here, and each new rule copies the same loop | Extract the shared line loop in billing/engine.py |
| 2 | Year-old TODO: export timezone | `reports/export.py:9` | TODO 400 days old | Exports are an hour off in summer, every day | Handle timezone offsets in reports/export.py |
| 3 | Duplicate `_format_row` | `reports/summary.py:4-11`, `reports/export.py:5-12` | 8-line block in two files | A format change must be made twice | Share _format_row between export and summary |
| 4 | Dead module | `legacy/old_report.py` | imported nowhere (`git grep old_report` finds only itself) | Cheap to delete, misleads readers | Delete legacy/old_report.py |

**Not debt:** `billing/rates_table.py` is the largest file (604 lines) but was committed once and is generated data. The TODO in `utils/dates.py` is 5 days old.

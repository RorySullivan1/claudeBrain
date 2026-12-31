**Project:** application (Dockerfile installs it with `pip install .`, console script `sitecheck`), no lockfile. Read `pyproject.toml` and the 4 modules under `sitecheck/`.

| Package | Declared as | Finding | Evidence | Suggested change |
|---|---|---|---|---|
| click | `click` | unbounded | `pyproject.toml:10` has no version specifier, and there is no lockfile, so each image build can pull a new major version | Pin it (`click==8.1.7`) or add a lockfile |
| rich | `rich==13.7.1` | unused | `grep -rnE "^\s*(import\|from) rich\b" sitecheck/` finds nothing; `cli.py:18` names it only in a comment | Remove it from `dependencies` |
| requests | `requests>=2.31,<3` | loose | Range only, no lockfile, for an application | Pin in a lockfile |
| python-dateutil | `python-dateutil>=2.9,<3` | loose | Range only, no lockfile | Pin in a lockfile |

**Not checked:** known vulnerabilities (`pip-audit` is not installed, and there is no network) and outdated pins (no network, no installed environment).

**Checked and fine:** pydantic, pyyaml (imported as `yaml` in `config.py`). Dev group: pytest, responses.

# CI/CD for Python

Read when writing or fixing a build, test or release pipeline. Part of python-dev's `python-deployment` skill; its principles and ask-first questions apply.

## CI/CD

### Minimum viable pipeline

Every Python project's CI should run, at minimum:

1. **Lint** — `ruff check .`
2. **Format check** — `ruff format --check .` (or `black --check .`)
3. **Type check** — `mypy` or `pyright`
4. **Tests** — `pytest` (with coverage if you care)
5. **Security** — `pip-audit` for dependency vulnerabilities, `bandit` for code patterns
6. **Build** — actually build the artifact (wheel, container) so CI catches packaging errors

### Test matrix

Test against the **lowest and highest** Python versions you support. If you support 3.10–3.12, run 3.10 and 3.12 — middle versions rarely catch unique bugs.

### GitHub Actions skeleton

```yaml
name: ci
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python: ["3.11", "3.12"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python }}
      - name: Install uv
        run: pip install uv
      - name: Install deps
        run: uv pip install --system -r requirements.txt -r requirements-dev.txt
      - run: ruff check .
      - run: ruff format --check .
      - run: mypy .
      - run: pytest --cov
      - run: pip-audit
```

### Reproducible builds

- **Pin everything** including the Python version (`.python-version` or matrix).
- **Use lockfiles** in CI installs.
- **Pin GitHub Actions** by SHA, not tag, for security-sensitive workflows.
- **Don't branch on `main` vs `dev`** in app code. Use config / environment, not code paths.

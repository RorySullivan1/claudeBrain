# Containerizing Python

Read when writing a Dockerfile or `.dockerignore` for a Python app. Part of python-dev's `python-deployment` skill; its principles and ask-first questions apply.

## Containerization

### Multi-stage Dockerfile (the pattern that matters)

```dockerfile
# syntax=docker/dockerfile:1.7

FROM python:3.12-slim AS builder
WORKDIR /app

# Install build deps only in the builder stage
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies into a venv that we'll copy to the runtime stage
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
# --require-hashes needs EVERY requirement — transitive ones included — pinned with ==
# and carrying a hash, so it only works against a fully-compiled lockfile (see uv pip
# compile --generate-hashes above). A partially-pinned file fails the install outright.
RUN pip install --no-cache-dir --require-hashes -r requirements.txt

COPY . .
RUN pip install --no-deps --no-cache-dir .

# --- Runtime stage ---
FROM python:3.12-slim AS runtime

# Create non-root user
RUN groupadd --system app && useradd --system --gid app --no-create-home app

# Copy the venv from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

USER app
WORKDIR /app

EXPOSE 8000
CMD ["python", "-m", "myapp"]
```

### Container rules of thumb

- **Pin base image tags.** `python:3.12-slim` is OK; a fully-pinned
  `python:3.12.14-slim-trixie` is better. Never `python:latest`. Note the distro moves under
  you: `python:3.12-slim` resolved to bookworm and now resolves to **trixie**, so pin the
  distro too if a base-OS change would break you. *(Tags current as of 2026-08-15 — check
  before copying; patch numbers go stale fast.)*
- **Run as non-root.** Always. Many compliance regimes require it; even when they don't, it's free defense in depth.
- **Don't write the app code into `/`.** Use `/app` or similar.
- **Set `PYTHONDONTWRITEBYTECODE=1`** to skip `.pyc` generation, and `PYTHONUNBUFFERED=1` so logs flush.
- **Use `.dockerignore`** to keep `.git`, `__pycache__`, `.venv`, `.env`, `tests/`, and IDE files out of the image.
- **Avoid Alpine for Python** unless you really need the size. `musl` causes obscure problems with manylinux wheels — `slim` (Debian-based) is usually a better default.
- **One process per container.** Don't run a database, a web server, and a cron in the same container.

### .dockerignore template

```
.git
.gitignore
.dockerignore
.venv
venv
__pycache__
*.pyc
*.pyo
.pytest_cache
.mypy_cache
.ruff_cache
.coverage
htmlcov
.env
.env.*
!.env.example
*.md
!README.md
tests/
docs/
```

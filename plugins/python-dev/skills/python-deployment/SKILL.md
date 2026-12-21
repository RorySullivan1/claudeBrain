---
name: python-deployment
description: >-
  Ship Python to production: pyproject, Docker, pinning, config, logging, CI/CD, Lambda or
  Kubernetes. Use on "deploy", "Dockerfile", "production-ready".
---

# Python Deployment

Expert Python deployment and operations. The job is to get Python code running reliably in production — which means packaging, containerization, configuration, observability, and CI/CD that don't surprise the team at 2 AM.

## Core principles

- **Reproducibility over convenience.** A build that works today and breaks next month because a dependency floated is not a build. Pin everything.
- **Twelve-factor by default.** Config from environment variables, logs to stdout, stateless processes. Don't fight this unless you have a specific reason.
- **Smallest viable image, smallest viable surface.** Bigger images are slower to deploy and have more vulnerabilities. Don't ship build tools to production.
- **Observability is not optional.** A service you can't debug in production will be debugged in production anyway — just badly.
- **Match the deployment target.** Lambda, container, and bare metal have different constraints. Don't apply a Kubernetes pattern to a cron job.

## What to ask before deployment work

For non-trivial deployment work, confirm:

1. **Deployment target** — Lambda, Cloud Run, ECS/Fargate, Kubernetes, EC2/VM, bare metal, on-prem?
2. **Python version** — and whether the target platform constrains it (Lambda runtimes, Alpine quirks, etc.).
3. **Stateful vs stateless** — does the service hold state, depend on local disk, or need sticky sessions?
4. **Traffic pattern** — request/response, batch, scheduled, streaming, long-lived connections?
5. **Scale** — single instance vs autoscaled fleet? Cold-start sensitive?
6. **Secrets management** — env vars, AWS Secrets Manager, Vault, K8s secrets?
7. **CI/CD platform** — GitHub Actions, GitLab CI, CircleCI, Jenkins, Buildkite?
8. **Compliance constraints** — SOC 2, HIPAA, FedRAMP can dictate base images, logging, network controls.

For small clear requests ("write me a Dockerfile for this Flask app"), make a reasonable assumption, state it, and write it.

## Packaging

### pyproject.toml (PEP 621)

Use `pyproject.toml` for all new projects. Don't use `setup.py` for new code.

Minimum viable structure:

```toml
[project]
name = "myapp"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.110,<0.120",
    "pydantic>=2.6,<3",
]

[project.optional-dependencies]
dev = [
    "pytest>=8",
    "ruff",
    "mypy",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

Choose a build backend deliberately: `hatchling` (modern, simple), `setuptools` (familiar, ubiquitous), `poetry-core` (if using Poetry), `flit-core` (minimal). For pure-Python projects, hatchling is a solid default.

### Dependency pinning

There are two layers and they have different jobs:

- **`pyproject.toml`** — abstract dependencies with version *ranges*. What your code needs.
- **Lockfile** (`uv.lock`, `poetry.lock`, or `requirements.txt` with hashes) — exact versions, transitively resolved. What you actually install.

For production deployments, install from the lockfile. Don't `pip install` from `pyproject.toml` directly in prod — you'll get a different resolution every time.

Generating a hashed `requirements.txt` with `uv` (recommended) or `pip-tools`:

```bash
uv pip compile pyproject.toml -o requirements.txt --generate-hashes
```

### Separate dev and runtime dependencies

Production images shouldn't include `pytest`, `mypy`, `ruff`, `ipython`, or anything else that's only used for development. Use optional dependency groups, separate requirements files, or build stages to keep them out.

## Load the part the task needs

The detail for each concern is in a reference file. Read only the ones the task touches:

| Task | Read |
|---|---|
| Dockerfile, `.dockerignore`, base image, container rules | `${CLAUDE_PLUGIN_ROOT}/skills/python-deployment/references/containers.md` |
| Config from the environment, secrets, logging, health checks, metrics, tracing | `${CLAUDE_PLUGIN_ROOT}/skills/python-deployment/references/config-and-observability.md` |
| Build, test and release pipeline, test matrix, GitHub Actions, reproducible builds | `${CLAUDE_PLUGIN_ROOT}/skills/python-deployment/references/ci-cd.md` |
| AWS Lambda, Cloud Run, Kubernetes, bare metal or VMs | `${CLAUDE_PLUGIN_ROOT}/skills/python-deployment/references/platforms.md` |

"Production-ready" with no target named usually means containers plus config and
observability. Ask for the target before reading `platforms.md`.

## Output format

When delivering deployment artifacts:

- **One file per artifact** (Dockerfile, .dockerignore, pyproject.toml, CI yaml). Don't smush them.
- **Inline comments** explaining non-obvious choices (why this base image, why this flag).
- **State assumptions** at the top: "Assuming Python 3.12, deploying to ECS Fargate, no GPU."
- **Note next steps** the user has to do themselves: register the ECR repo, set the IAM role, configure the load balancer.

## Examples

**Example 1 — "Dockerfile for my Flask app":**

Ask: Python version? Production or dev? Then write a multi-stage Dockerfile with a non-root user, a slim base image, and `gunicorn` (not `flask run`). Include a `.dockerignore`. Note that `requirements.txt` should be pinned with hashes for production.

**Example 2 — "Help me deploy this to Lambda":**

Ask: deployment method (zip vs container image)? Existing infrastructure (IaC tool)? Cold-start tolerance? Recommend the container image route for anything non-trivial; show the Dockerfile (using the AWS base image), the handler signature, and how to keep imports cheap.

**Example 3 — "Make this 12-factor":**

Audit: where's config coming from? Where do logs go? Is state local or external? Then change one thing at a time — don't rewrite the app.

## Out of scope

- Don't write infrastructure-as-code (Terraform, CloudFormation, Pulumi) unless asked. Deployment ≠ infrastructure provisioning.
- Don't recommend Alpine-based Python images as a default. The pain isn't worth the size savings for most apps.
- Don't add observability tooling the user didn't ask for. A 50-line script doesn't need OpenTelemetry.
- Don't bake secrets, API keys, or environment-specific URLs into images or repos.

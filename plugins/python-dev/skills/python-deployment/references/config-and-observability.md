# Configuration and observability for Python services

Read when wiring config, secrets, logging, health checks, metrics or tracing. Part of python-dev's `python-deployment` skill; its principles and ask-first questions apply.

## Configuration

### Twelve-factor: config from environment

Don't hardcode environment-specific values (DB URLs, API keys, feature flags). Read them from environment variables.

Use `pydantic-settings` for typed config:

```python
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str
    log_level: str = "INFO"
    api_key: str = Field(..., repr=False)  # don't print this
    max_workers: int = 4


settings = Settings()
```

### Secrets

- **Never commit `.env`.** Provide `.env.example` with placeholder values.
- **Don't bake secrets into images.** Pass them at runtime via env vars or a secrets manager.
- **Don't log secrets.** Pydantic's `Field(repr=False)` and structlog's processors can help; explicit redaction lists also help.
- **Rotate secrets** that have leaked even once. Git history is forever.

## Observability

### Logging

Use **structured logging** for production services. JSON logs are easy for tools to parse; unstructured logs are not.

Stdlib approach (no extra deps):

```python
import logging
import sys
from pythonjsonlogger.json import JsonFormatter  # python-json-logger >= 3.1.0
# (the old `from pythonjsonlogger import jsonlogger` path is a deprecated stub
#  that emits a DeprecationWarning — checked 2026-08-15)

handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter(
    "%(asctime)s %(name)s %(levelname)s %(message)s"
))
# force=True matters in containers: basicConfig is a NO-OP if the root logger
# already has handlers, which it will if a framework configured logging first.
logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
```

Or `structlog` for richer structured logging.

Logging rules:

- Log to **stdout/stderr**, never to files inside the container. Let the platform handle log collection.
- Include a **request ID / correlation ID** in every log line for a request. This is the single most useful field you'll add.
- **Don't log sensitive data**: passwords, tokens, full request bodies, PII. Audit your log statements.
- **Use levels deliberately**: `DEBUG` for development noise, `INFO` for routine events, `WARNING` for unexpected-but-handled, `ERROR` for failures, `CRITICAL` rarely.

### Health checks

Web services need a `/healthz` (or `/health`) endpoint that returns 200 when the process is up. For Kubernetes, distinguish:

- **Liveness** — "is the process stuck?" Restart if it fails.
- **Readiness** — "can it serve traffic?" Pull from load balancer if it fails (e.g., DB connection lost).

Don't include expensive dependency checks in liveness probes — you don't want a slow database to cause a restart loop.

### Metrics & tracing

For production services with real traffic, consider:

- **Metrics:** `prometheus-client` for Prometheus, or platform-native (CloudWatch, Datadog).
- **Tracing:** OpenTelemetry. The Python autoinstrumentation handles common frameworks (FastAPI, Flask, requests, SQLAlchemy) without code changes.

Don't add these on day one for a simple service. Add them when "I don't know why it's slow" becomes a real question.

# Python deployment targets

Read for the target in hand: AWS Lambda, Cloud Run or another container PaaS, Kubernetes, or bare metal and VMs. Part of python-dev's `python-deployment` skill; its principles and ask-first questions apply.

## Platform-specific notes

### AWS Lambda

- Cold starts matter. Minimize import time; lazy-import heavy libs inside the handler if possible.
- Package size limits: 250 MB unzipped (layers + function). Use container image deployments (10 GB) if you exceed this.
- Treat the runtime filesystem as read-only except `/tmp` (512 MB by default, configurable
  to 10 GB — both doc-stated). The read-only framing itself is *conventional wisdom*: the
  docs prescribe `/tmp` for writes without stating the rest is immutable. Write to `/tmp`.
- Use Powertools for AWS Lambda (Python) for logging, tracing, and metrics if you're going deep on Lambda.

### Cloud Run / container PaaS

- Listen on `$PORT` (Cloud Run sets it; default 8080).
- Stateless: instances can be killed any time. Don't rely on local disk or in-memory state across requests.
- Cold starts exist but are cheaper than Lambda.

### Kubernetes

- Liveness + readiness probes (separate, as above).
- Resource requests and limits — don't deploy without them.
- `terminationGracePeriodSeconds` long enough for in-flight requests to finish.
- `SIGTERM` handling in your app — `uvicorn`/`gunicorn` handle it; custom code may not.

### Bare metal / VMs

- Use a process manager (`systemd`, `supervisord`) — don't run `python app.py` in a screen session.
- Rotate logs (`logrotate`) if writing to files; better, use `journald` or ship to a log aggregator.
- `gunicorn` or `uvicorn` for WSGI/ASGI servers, not the framework's dev server.

"""Retry delays."""

BASE_DELAY = 0.5  # seconds


def backoff(attempt: int) -> float:
    """Return the delay in seconds before retry number `attempt` (1-based)."""
    return BASE_DELAY * 2 ** (attempt - 1)

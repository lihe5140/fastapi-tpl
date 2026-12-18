from datetime import UTC, datetime


def utcnow() -> datetime:
    """Return naive UTC for MySQL DATETIME columns."""
    return datetime.now(UTC).replace(tzinfo=None)

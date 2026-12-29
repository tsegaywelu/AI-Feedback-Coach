"""Event names and envelope. Must match services/core/learning/events/schemas.py."""

import uuid
from datetime import datetime, timezone

SUBMISSION_CREATED = "submission.created"
FEEDBACK_COMPLETED = "feedback.completed"
FEEDBACK_FAILED = "feedback.failed"

EVENT_VERSION = 1


def make_event(event_type: str, data: dict, correlation_id: str | None = None) -> dict:
    event_id = str(uuid.uuid4())
    return {
        "event_id": event_id,
        "event_type": event_type,
        "version": EVENT_VERSION,
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "correlation_id": correlation_id or event_id,
        "data": data,
    }

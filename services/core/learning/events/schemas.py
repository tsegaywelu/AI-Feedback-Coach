"""Event names and the shared envelope. The AI worker uses the same contract."""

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
        # Results copy this value, so logs can link a result back to the request that caused it.
        "correlation_id": correlation_id or event_id,
        "data": data,
    }


def submission_created_event(submission) -> dict:
    """Everything the worker needs, so it never reads our database.

    Privacy: no student name, email or ID is included, only the assignment and the text.
    """
    assignment = submission.assignment
    return make_event(
        SUBMISSION_CREATED,
        {
            "submission_id": submission.pk,
            "attempt": submission.attempt,
            "assignment": {
                "title": assignment.title,
                "instructions": assignment.instructions,
                "rubric": assignment.rubric,
            },
            "content": submission.content,
        },
    )

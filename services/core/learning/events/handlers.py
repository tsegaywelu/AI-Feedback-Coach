"""Applies feedback.completed / feedback.failed events from the AI worker to the database."""

import logging

from django.db import IntegrityError, transaction

from ..models import Feedback, ProcessedEvent, Submission
from .schemas import FEEDBACK_COMPLETED, FEEDBACK_FAILED

logger = logging.getLogger(__name__)


class InvalidEvent(ValueError):
    """The message can never be processed (bad JSON shape). Retrying would not help."""


def handle_event(event: dict) -> str:
    """Returns what happened: processed, duplicate, stale, unknown_submission or ignored."""
    try:
        event_id = str(event["event_id"])
        event_type = event["event_type"]
        data = event["data"]
        submission_id = int(data["submission_id"])
        attempt = int(data["attempt"])
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidEvent(f"Malformed event: {exc!r}") from exc

    if event_type not in (FEEDBACK_COMPLETED, FEEDBACK_FAILED):
        return "ignored"

    # One transaction: either the event is recorded AND applied, or neither happens.
    with transaction.atomic():
        try:
            with transaction.atomic():
                ProcessedEvent.objects.create(event_id=event_id, event_type=event_type)
        except IntegrityError:
            return "duplicate"  # already handled this exact event

        submission = Submission.objects.select_for_update().filter(pk=submission_id).first()
        if submission is None:
            return "unknown_submission"
        if attempt != submission.attempt:
            return "stale"  # result of an older attempt; the student has retried since

        if event_type == FEEDBACK_COMPLETED:
            _save_feedback(submission, data)
        else:
            _mark_failed(submission, data)
    return "processed"


def _save_feedback(submission: Submission, data: dict) -> None:
    try:
        feedback = data["feedback"]
        latency = data.get("latency_ms")
        values = {
            "total_score": float(feedback["total_score"]),
            "max_score": float(feedback["max_score"]),
            "criteria": list(feedback["criteria"]),
            "strengths": list(feedback.get("strengths", [])),
            "next_steps": list(feedback.get("next_steps", [])),
            "summary": str(feedback.get("summary", "")),
            "model_name": str(data.get("model", ""))[:100],
            "latency_ms": int(latency) if latency is not None else None,
        }
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidEvent(f"Malformed feedback: {exc!r}") from exc

    Feedback.objects.update_or_create(submission=submission, defaults=values)
    submission.status = Submission.Status.COMPLETED
    submission.error_message = ""
    submission.save(update_fields=["status", "error_message", "updated_at"])


def _mark_failed(submission: Submission, data: dict) -> None:
    message = str(data.get("error") or "Feedback could not be generated.")
    submission.status = Submission.Status.FAILED
    submission.error_message = message[:500]
    submission.save(update_fields=["status", "error_message", "updated_at"])

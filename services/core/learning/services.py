import logging

from .events.producer import PublishError, publish
from .events.schemas import SUBMISSION_CREATED, submission_created_event
from .models import Submission

logger = logging.getLogger(__name__)

QUEUE_FAILED_MESSAGE = "The feedback service is unavailable right now. Please try again."


def queue_submission(submission_id: int) -> None:
    """Send submission.created. Called only after the database commit (see views.py)."""
    submission = Submission.objects.select_related("assignment").get(pk=submission_id)
    event = submission_created_event(submission)
    try:
        # Keyed by submission ID: all events for one submission stay in order on one partition.
        publish(SUBMISSION_CREATED, key=str(submission.pk), event=event)
    except PublishError:
        logger.exception("Could not queue submission %s", submission.pk)
        # Mark it FAILED instead of leaving it PENDING forever, so the student can retry.
        Submission.objects.filter(pk=submission.pk, attempt=submission.attempt).update(
            status=Submission.Status.FAILED, error_message=QUEUE_FAILED_MESSAGE
        )

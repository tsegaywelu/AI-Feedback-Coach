"""Turns one submission.created event into feedback.completed or feedback.failed."""

import logging
import time
from collections.abc import Callable

from pydantic import BaseModel, Field, ValidationError

from .events import FEEDBACK_COMPLETED, FEEDBACK_FAILED, make_event
from .llm.base import LLMError, LLMProvider
from .prompt import build_prompt
from .schema import InvalidFeedback, validate_feedback

logger = logging.getLogger(__name__)

FAILURE_MESSAGE = "The AI tutor couldn't generate feedback right now. Please try again in a minute."


class RubricItem(BaseModel):
    name: str
    description: str = ""
    max_score: int = Field(ge=1)


class AssignmentData(BaseModel):
    title: str
    instructions: str
    rubric: list[RubricItem] = Field(min_length=1)


class SubmissionCreated(BaseModel):
    submission_id: int
    attempt: int
    assignment: AssignmentData
    content: str


class InvalidSubmissionEvent(ValueError):
    """The incoming event is broken. Retrying would not help."""


def process_submission(
    event: dict,
    provider: LLMProvider,
    max_retries: int = 3,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    try:
        data = SubmissionCreated.model_validate(event["data"])
    except (KeyError, TypeError, ValidationError) as exc:
        raise InvalidSubmissionEvent(f"Bad submission.created event: {exc}") from exc

    rubric = [item.model_dump() for item in data.assignment.rubric]
    system_prompt, user_prompt = build_prompt(
        data.assignment.title, data.assignment.instructions, rubric, data.content
    )
    correlation_id = event.get("correlation_id")
    ids = {"submission_id": data.submission_id, "attempt": data.attempt}

    for attempt in range(max_retries + 1):
        started = time.monotonic()
        try:
            raw = provider.complete_json(system_prompt, user_prompt)
            feedback = validate_feedback(raw, rubric)
        except (LLMError, InvalidFeedback) as exc:
            logger.warning("Submission %s: try %d failed: %s", data.submission_id, attempt + 1, exc)
            if attempt < max_retries:
                sleep(2**attempt)  # exponential backoff: 1s, 2s, 4s
            continue

        latency_ms = int((time.monotonic() - started) * 1000)
        logger.info("Submission %s: feedback ready in %d ms", data.submission_id, latency_ms)
        return make_event(
            FEEDBACK_COMPLETED,
            {**ids, "feedback": feedback, "model": provider.model_name, "latency_ms": latency_ms},
            correlation_id,
        )

    logger.error("Submission %s: giving up after %d tries", data.submission_id, max_retries + 1)
    return make_event(FEEDBACK_FAILED, {**ids, "error": FAILURE_MESSAGE}, correlation_id)

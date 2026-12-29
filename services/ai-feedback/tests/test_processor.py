import pytest

from app.llm.base import LLMError
from app.llm.mock import MockProvider
from app.processor import FAILURE_MESSAGE, InvalidSubmissionEvent, process_submission
from app.schema import validate_feedback

from .conftest import good_reply


class FakeProvider:
    """Returns (or raises) the given replies in order."""

    model_name = "fake"

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = 0

    def complete_json(self, system_prompt, user_prompt):
        self.calls += 1
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def test_success_produces_completed_event(submission_event):
    result = process_submission(submission_event, FakeProvider(good_reply()), sleep=lambda s: None)

    assert result["event_type"] == "feedback.completed"
    assert result["correlation_id"] == "corr-1"
    assert result["data"]["submission_id"] == 42
    assert result["data"]["attempt"] == 1
    assert result["data"]["feedback"]["total_score"] == 7
    assert result["data"]["model"] == "fake"


def test_retries_with_backoff_then_succeeds(submission_event):
    waits = []
    provider = FakeProvider(LLMError("timeout"), {"bad": "shape"}, good_reply())

    result = process_submission(submission_event, provider, sleep=waits.append)

    assert result["event_type"] == "feedback.completed"
    assert provider.calls == 3
    assert waits == [1, 2]


def test_gives_up_after_max_retries(submission_event):
    waits = []
    provider = FakeProvider(*[LLMError("down")] * 4)

    result = process_submission(submission_event, provider, max_retries=3, sleep=waits.append)

    assert result["event_type"] == "feedback.failed"
    assert result["data"]["error"] == FAILURE_MESSAGE
    assert provider.calls == 4
    assert waits == [1, 2, 4]


def test_broken_event_is_rejected(submission_event):
    del submission_event["data"]["assignment"]
    with pytest.raises(InvalidSubmissionEvent):
        process_submission(submission_event, FakeProvider())


def test_mock_provider_output_passes_validation(submission_event, rubric):
    result = process_submission(submission_event, MockProvider(), sleep=lambda s: None)
    assert result["event_type"] == "feedback.completed"
    assert validate_feedback(
        {k: result["data"]["feedback"][k] for k in ("criteria", "strengths", "next_steps", "summary")}, rubric
    )

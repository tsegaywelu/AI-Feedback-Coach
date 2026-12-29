import pytest

RUBRIC = [
    {"name": "Thesis", "description": "Clear main idea.", "max_score": 5},
    {"name": "Evidence", "description": "Specific examples.", "max_score": 5},
]


@pytest.fixture
def rubric():
    return [dict(item) for item in RUBRIC]


@pytest.fixture
def submission_event(rubric):
    return {
        "event_id": "evt-1",
        "event_type": "submission.created",
        "correlation_id": "corr-1",
        "data": {
            "submission_id": 42,
            "attempt": 1,
            "assignment": {"title": "Reflection", "instructions": "Write about a challenge.", "rubric": rubric},
            "content": "Last year I struggled with calculus until I explained each problem out loud to a friend.",
        },
    }


def good_reply(scores=(4, 3)):
    return {
        "criteria": [
            {"name": "Thesis", "score": scores[0], "comment": "Clear."},
            {"name": "Evidence", "score": scores[1], "comment": "Needs detail."},
        ],
        "strengths": ["Honest tone"],
        "next_steps": ["Add an example"],
        "summary": "Good start.",
    }

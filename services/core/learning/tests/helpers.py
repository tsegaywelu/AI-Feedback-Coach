"""Small factories shared by the tests. Fake data only."""

import uuid

from rest_framework.test import APIClient

from accounts.models import User
from learning.models import Assignment

RUBRIC = [
    {"name": "Thesis", "description": "Clear main idea.", "max_score": 5},
    {"name": "Evidence", "description": "Specific examples.", "max_score": 5},
]

GOOD_TEXT = (
    "Last year I struggled with calculus until I started explaining each problem out loud "
    "to a friend, which showed me exactly where my understanding broke down."
)


def make_user(username: str, role: str = User.Role.STUDENT) -> User:
    return User.objects.create_user(username=username, password="test-pass-123", role=role)


def make_assignment(instructor: User, **overrides) -> Assignment:
    values = {"title": "Reflection", "instructions": "Write about a challenge.", "rubric": RUBRIC}
    values.update(overrides)
    return Assignment.objects.create(instructor=instructor, **values)


def client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client


def completed_event(submission, attempt=None, scores=(4, 3), event_id=None) -> dict:
    criteria = [
        {"name": c["name"], "score": s, "max_score": c["max_score"], "comment": "ok"}
        for c, s in zip(submission.assignment.rubric, scores)
    ]
    return {
        "event_id": event_id or str(uuid.uuid4()),
        "event_type": "feedback.completed",
        "version": 1,
        "data": {
            "submission_id": submission.pk,
            "attempt": attempt or submission.attempt,
            "feedback": {
                "total_score": sum(scores),
                "max_score": sum(c["max_score"] for c in submission.assignment.rubric),
                "criteria": criteria,
                "strengths": ["Clear example"],
                "next_steps": ["Add a conclusion"],
                "summary": "Good start.",
            },
            "model": "mock",
            "latency_ms": 12,
        },
    }


def failed_event(submission, error="LLM timed out") -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": "feedback.failed",
        "version": 1,
        "data": {"submission_id": submission.pk, "attempt": submission.attempt, "error": error},
    }

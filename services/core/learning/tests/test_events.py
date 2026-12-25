from django.test import TestCase

from accounts.models import User
from learning.events.handlers import InvalidEvent, handle_event
from learning.models import Feedback, ProcessedEvent, Submission

from .helpers import GOOD_TEXT, completed_event, failed_event, make_assignment, make_user


class FeedbackEventTests(TestCase):
    def setUp(self):
        instructor = make_user("instructor1", User.Role.INSTRUCTOR)
        self.submission = Submission.objects.create(
            assignment=make_assignment(instructor), student=make_user("student1"), content=GOOD_TEXT
        )

    def test_completed_event_saves_feedback(self):
        self.assertEqual(handle_event(completed_event(self.submission)), "processed")

        self.submission.refresh_from_db()
        self.assertEqual(self.submission.status, Submission.Status.COMPLETED)
        self.assertEqual(self.submission.feedback.total_score, 7)
        self.assertEqual(self.submission.feedback.model_name, "mock")

    def test_duplicate_event_is_applied_once(self):
        event = completed_event(self.submission)
        self.assertEqual(handle_event(event), "processed")
        self.assertEqual(handle_event(event), "duplicate")
        self.assertEqual(Feedback.objects.count(), 1)

    def test_result_from_old_attempt_is_ignored(self):
        self.submission.attempt = 2
        self.submission.save()

        self.assertEqual(handle_event(completed_event(self.submission, attempt=1)), "stale")
        self.submission.refresh_from_db()
        self.assertEqual(self.submission.status, Submission.Status.PENDING)
        self.assertFalse(Feedback.objects.exists())

    def test_failed_event_marks_submission_failed(self):
        self.assertEqual(handle_event(failed_event(self.submission)), "processed")
        self.submission.refresh_from_db()
        self.assertEqual(self.submission.status, Submission.Status.FAILED)
        self.assertEqual(self.submission.error_message, "LLM timed out")

    def test_unknown_submission(self):
        event = completed_event(self.submission)
        event["data"]["submission_id"] = 99999
        self.assertEqual(handle_event(event), "unknown_submission")

    def test_malformed_event_is_rejected_and_not_recorded(self):
        with self.assertRaises(InvalidEvent):
            handle_event({"event_type": "feedback.completed"})

        event = completed_event(self.submission)
        del event["data"]["feedback"]["total_score"]
        with self.assertRaises(InvalidEvent):
            handle_event(event)
        # Rolled back: the event can be fixed and sent again.
        self.assertFalse(ProcessedEvent.objects.exists())

    def test_other_event_types_are_ignored(self):
        event = completed_event(self.submission)
        event["event_type"] = "something.else"
        self.assertEqual(handle_event(event), "ignored")

from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase

from accounts.models import User
from learning.events.producer import PublishError
from learning.models import Submission

from .helpers import GOOD_TEXT, client_for, make_assignment, make_user


@patch("learning.services.publish")
class SubmissionApiTests(TestCase):
    def setUp(self):
        cache.clear()  # reset rate-limit counters between tests
        self.instructor = make_user("instructor1", User.Role.INSTRUCTOR)
        self.student = make_user("student1")
        self.other_student = make_user("student2")
        self.assignment = make_assignment(self.instructor)

    def submit(self, user=None, content=GOOD_TEXT):
        return client_for(user or self.student).post(
            "/api/submissions/", {"assignment": self.assignment.pk, "content": content}, format="json"
        )

    def test_submit_returns_202_and_publishes_after_commit(self, publish):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.submit()

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.data["status"], "PENDING")
        self.assertIsNone(response.data["feedback"])

        publish.assert_called_once()
        topic = publish.call_args.args[0]
        event = publish.call_args.kwargs["event"]
        self.assertEqual(topic, "submission.created")
        self.assertEqual(publish.call_args.kwargs["key"], str(response.data["id"]))
        self.assertEqual(event["data"]["content"], GOOD_TEXT)
        self.assertEqual(event["data"]["assignment"]["rubric"], self.assignment.rubric)
        # Privacy: nothing that identifies the student is sent to the AI worker.
        self.assertNotIn("student", event["data"])
        self.assertNotIn("student1", str(event))

    def test_kafka_down_marks_submission_failed(self, publish):
        publish.side_effect = PublishError("broker unreachable")
        with self.captureOnCommitCallbacks(execute=True):
            response = self.submit()

        submission = Submission.objects.get(pk=response.data["id"])
        self.assertEqual(submission.status, Submission.Status.FAILED)
        self.assertIn("unavailable", submission.error_message)

    def test_instructor_cannot_submit(self, publish):
        self.assertEqual(self.submit(user=self.instructor).status_code, 403)
        publish.assert_not_called()

    def test_short_content_is_rejected(self, publish):
        response = self.submit(content="Too short.")
        self.assertEqual(response.status_code, 400)
        self.assertIn("content", response.data)

    def test_students_only_see_their_own_submissions(self, publish):
        mine = self.submit().data["id"]
        self.submit(user=self.other_student)

        listed = client_for(self.student).get("/api/submissions/").data
        self.assertEqual([s["id"] for s in listed], [mine])
        other_view = client_for(self.other_student).get(f"/api/submissions/{mine}/")
        self.assertEqual(other_view.status_code, 404)

    def test_instructor_sees_submissions_to_their_assignments_only(self, publish):
        self.submit()
        other_instructor = make_user("instructor2", User.Role.INSTRUCTOR)
        self.assertEqual(len(client_for(self.instructor).get("/api/submissions/").data), 1)
        self.assertEqual(len(client_for(other_instructor).get("/api/submissions/").data), 0)

    def test_filter_by_assignment(self, publish):
        self.submit()
        other = make_assignment(self.instructor, title="Other")
        client = client_for(self.student)
        self.assertEqual(len(client.get(f"/api/submissions/?assignment={other.pk}").data), 0)
        self.assertEqual(len(client.get(f"/api/submissions/?assignment={self.assignment.pk}").data), 1)
        self.assertEqual(client.get("/api/submissions/?assignment=abc").status_code, 400)

    def test_retry_failed_submission(self, publish):
        submission_id = self.submit().data["id"]
        Submission.objects.filter(pk=submission_id).update(status=Submission.Status.FAILED)

        with self.captureOnCommitCallbacks(execute=True):
            response = client_for(self.student).post(f"/api/submissions/{submission_id}/retry/")

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.data["status"], "PENDING")
        self.assertEqual(response.data["attempt"], 2)
        self.assertEqual(publish.call_args.kwargs["event"]["data"]["attempt"], 2)

    def test_retry_only_allowed_when_failed(self, publish):
        submission_id = self.submit().data["id"]
        response = client_for(self.student).post(f"/api/submissions/{submission_id}/retry/")
        self.assertEqual(response.status_code, 409)

    def test_submissions_are_rate_limited(self, publish):
        for _ in range(10):
            self.assertEqual(self.submit().status_code, 202)
        self.assertEqual(self.submit().status_code, 429)

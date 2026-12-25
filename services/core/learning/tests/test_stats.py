from django.test import TestCase

from accounts.models import User
from learning.events.handlers import handle_event
from learning.models import Submission

from .helpers import GOOD_TEXT, client_for, completed_event, make_assignment, make_user


class StatsTests(TestCase):
    def setUp(self):
        self.instructor = make_user("instructor1", User.Role.INSTRUCTOR)
        self.assignment = make_assignment(self.instructor)
        self.url = f"/api/assignments/{self.assignment.pk}/stats/"

    def add_submission(self, username, scores=None):
        submission = Submission.objects.create(
            assignment=self.assignment, student=make_user(username), content=GOOD_TEXT
        )
        if scores:
            handle_event(completed_event(submission, scores=scores))
        return submission

    def test_stats_show_averages_with_weakest_criterion_first(self):
        self.add_submission("s1", scores=(5, 2))  # Thesis 5, Evidence 2
        self.add_submission("s2", scores=(3, 4))  # Thesis 3, Evidence 4
        self.add_submission("s3")  # still pending

        data = client_for(self.instructor).get(self.url).data

        self.assertEqual(data["submission_count"], 3)
        self.assertEqual(data["student_count"], 3)
        self.assertEqual(data["status_counts"], {"PENDING": 1, "COMPLETED": 2, "FAILED": 0})
        self.assertEqual(data["average_score"], 7)
        self.assertEqual([c["name"] for c in data["criteria"]], ["Evidence", "Thesis"])
        self.assertEqual(data["criteria"][0]["average_score"], 3)
        self.assertEqual(data["criteria"][0]["average_percent"], 60.0)

    def test_stats_with_no_feedback_yet(self):
        data = client_for(self.instructor).get(self.url).data
        self.assertIsNone(data["average_score"])
        self.assertTrue(all(c["average_score"] is None for c in data["criteria"]))

    def test_students_cannot_see_stats(self):
        response = client_for(make_user("student1")).get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_instructor_cannot_see_another_instructors_stats(self):
        other = make_user("instructor2", User.Role.INSTRUCTOR)
        self.assertEqual(client_for(other).get(self.url).status_code, 404)

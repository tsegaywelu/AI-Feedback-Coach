from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User

from .helpers import RUBRIC, client_for, make_assignment, make_user


class AssignmentApiTests(TestCase):
    def setUp(self):
        self.instructor = make_user("instructor1", User.Role.INSTRUCTOR)
        self.other_instructor = make_user("instructor2", User.Role.INSTRUCTOR)
        self.student = make_user("student1")

    def payload(self, **overrides):
        data = {"title": "Essay", "instructions": "Write 200 words.", "rubric": RUBRIC}
        data.update(overrides)
        return data

    def test_login_is_required(self):
        self.assertEqual(APIClient().get("/api/assignments/").status_code, 401)

    def test_instructor_can_create_assignment(self):
        response = client_for(self.instructor).post("/api/assignments/", self.payload(), format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["instructor"], "instructor1")
        self.assertEqual(response.data["max_score"], 10)

    def test_student_cannot_create_assignment(self):
        response = client_for(self.student).post("/api/assignments/", self.payload(), format="json")
        self.assertEqual(response.status_code, 403)

    def test_rubric_is_validated(self):
        client = client_for(self.instructor)
        bad_rubrics = [
            [],  # empty
            [{"name": "A", "max_score": 0}],  # score too low
            [{"name": "A", "max_score": 5}, {"name": "a", "max_score": 5}],  # duplicate name
            "not a list",
        ]
        for rubric in bad_rubrics:
            with self.subTest(rubric=rubric):
                response = client.post("/api/assignments/", self.payload(rubric=rubric), format="json")
                self.assertEqual(response.status_code, 400)

    def test_students_see_all_and_instructors_see_their_own(self):
        make_assignment(self.instructor, title="Mine")
        make_assignment(self.other_instructor, title="Theirs")

        student_titles = {a["title"] for a in client_for(self.student).get("/api/assignments/").data}
        instructor_titles = {a["title"] for a in client_for(self.instructor).get("/api/assignments/").data}

        self.assertEqual(student_titles, {"Mine", "Theirs"})
        self.assertEqual(instructor_titles, {"Mine"})

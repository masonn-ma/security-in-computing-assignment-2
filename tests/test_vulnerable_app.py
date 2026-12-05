"""Focused behavior tests for the intentionally vulnerable EduTrack app."""

import tempfile
import unittest
from pathlib import Path

from app import create_app
from database import initialize_database


class VulnerableEduTrackTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "edutrack-test.db"
        initialize_database(self.database_path)
        self.app = create_app(self.database_path, secret_key="unit-test-secret")
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        self.temporary_directory.cleanup()

    def sign_in(self, username="maya.chen", password="CampusDemo!2026"):
        return self.client.post(
            "/login",
            data={"username": username, "password": password},
            follow_redirects=True,
        )

    def test_valid_student_can_open_dashboard_and_courses(self):
        response = self.sign_in()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Maya Chen", response.data)
        self.assertIn(b"Security in Computing", response.data)
        self.assertNotIn(b"None", response.data)

        courses_response = self.client.get("/courses")
        self.assertEqual(courses_response.status_code, 200)
        self.assertIn(b"COSC2627", courses_response.data)

    def test_invalid_password_does_not_sign_in(self):
        response = self.client.post(
            "/login",
            data={"username": "maya.chen", "password": "not-the-password"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"was not recognised", response.data)
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_sql_injection_in_password_bypasses_authentication(self):
        injected_password = "' OR '1'='1' -- "

        response = self.sign_in("maya.chen", injected_password)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Maya Chen", response.data)
        self.assertEqual(self.client.get("/").status_code, 200)

        def test_profile_route_exposes_another_students_profile(self):
            self.sign_in()
            response = self.client.get("/profile/1002")

            self.assertEqual(response.status_code, 200)
            self.assertIn(b"Jordan Lee", response.data)
            self.assertIn(b"jordan.lee@example.edu", response.data)

    def test_announcement_content_executes_when_another_student_reads_it(self):
        self.sign_in()
        proof_of_concept = "<script>alert('EduTrack XSS demonstration')</script>"
        post_response = self.client.post(
            "/announcements",
            data={
                "course_id": "203",
                "title": "Local rendering check",
                "content": proof_of_concept,
            },
        )
        self.assertEqual(post_response.status_code, 302)

        second_student = self.app.test_client()
        second_student.post(
            "/login",
            data={
                "username": "jordan.lee",
                "password": "LearningLab!2026",
            },
            follow_redirects=True,
        )
        response = second_student.get("/announcements")
        self.assertEqual(response.status_code, 200)
        self.assertIn(proof_of_concept.encode(), response.data)
        self.assertNotIn(b"None", response.data)

    def test_announcement_requires_an_enrolled_course(self):
        self.sign_in()
        response = self.client.post(
            "/announcements",
            data={
                "course_id": "999",
                "title": "Not enrolled",
                "content": "This post should not be saved.",
            },
            follow_redirects=True,
        )

        self.assertIn(b"Choose one of your enrolled courses", response.data)
        self.assertNotIn(b"This post should not be saved.", response.data)

    def test_logout_clears_the_student_session(self):
        self.sign_in()
        response = self.client.get("/logout", follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"sign in", response.data.lower())
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_username_sql_injection_does_not_bypass_password_check(self):
        injected_username = "' OR student_id = 1002 -- "

        response = self.sign_in(injected_username, "wrong-password")

        self.assertIn(b"was not recognised", response.data)
        self.assertEqual(self.client.get("/").status_code, 302)


if __name__ == "__main__":
    unittest.main()

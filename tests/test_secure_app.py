"""Focused behavior tests for secure EduTrack."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from flask import abort
from werkzeug.security import check_password_hash

from secure.app import create_app
from secure.database import initialize_database
from vulnerable.database import initialize_database as initialize_vulnerable_database


class SecureEduTrackTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "edutrack-test.db"
        self.log_path = Path(self.temporary_directory.name) / "security.log"
        initialize_database(self.database_path)
        self.app = create_app(
            self.database_path,
            secret_key="unit-test-secret",
            log_path=self.log_path,
        )
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        logger = self.app.extensions["security_event_logger"]
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)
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

    def test_secure_app_hashes_passwords_and_shares_lms_seed_data(self):
        vulnerable_database_path = (
            Path(self.temporary_directory.name) / "vulnerable-test.db"
        )
        initialize_vulnerable_database(vulnerable_database_path)

        secure_schema = dict(self.read_table_schemas(self.database_path))
        vulnerable_schema = dict(self.read_table_schemas(vulnerable_database_path))
        self.assertIn("password_hash TEXT NOT NULL", secure_schema["students"])
        self.assertIn("password TEXT NOT NULL", vulnerable_schema["students"])
        shared_tables = {"courses", "enrollments", "announcements"}
        self.assertEqual(
            {
                name: sql
                for name, sql in secure_schema.items()
                if name in shared_tables
            },
            {
                name: sql
                for name, sql in vulnerable_schema.items()
                if name in shared_tables
            },
        )
        self.assertIn("announcement_archive", secure_schema)
        self.assertNotIn("announcement_archive", vulnerable_schema)

        with closing(sqlite3.connect(self.database_path)) as connection:
            password_hash = connection.execute(
                "SELECT password_hash FROM students WHERE username = ?",
                ("maya.chen",),
            ).fetchone()[0]
        self.assertNotEqual(password_hash, "CampusDemo!2026")
        self.assertTrue(check_password_hash(password_hash, "CampusDemo!2026"))

        for table_name, query in {
            "students": """
                SELECT student_id, username, full_name, email, program
                FROM students ORDER BY student_id
            """,
            "courses": "SELECT * FROM courses ORDER BY course_id",
            "enrollments": "SELECT * FROM enrollments ORDER BY enrollment_id",
            "announcements": """
                SELECT announcement_id, course_id, author_id, title, content
                FROM announcements ORDER BY announcement_id
            """,
        }.items():
            with self.subTest(table=table_name):
                self.assertEqual(
                    self.read_table_records(self.database_path, query),
                    self.read_table_records(vulnerable_database_path, query),
                )

    def test_announcement_updates_and_deletes_are_archived(self):
        with closing(sqlite3.connect(self.database_path)) as connection:
            announcement_ids = {
                title: connection.execute(
                    "SELECT announcement_id FROM announcements WHERE title = ?",
                    (title,),
                ).fetchone()[0]
                for title in (
                    "Project checkpoint",
                    "Welcome to Security in Computing",
                )
            }
            connection.execute(
                "UPDATE announcements SET title = ? WHERE announcement_id = ?",
                ("Revised project checkpoint", announcement_ids["Project checkpoint"]),
            )
            connection.execute(
                "DELETE FROM announcements WHERE announcement_id = ?",
                (announcement_ids["Welcome to Security in Computing"],),
            )
            connection.commit()

            archived_rows = connection.execute(
                """
                SELECT announcement_id, operation, title, content
                FROM announcement_archive
                ORDER BY archive_id
                """
            ).fetchall()

        self.assertEqual(
            archived_rows,
            [
                (
                    announcement_ids["Project checkpoint"],
                    "UPDATE",
                    "Project checkpoint",
                    "Please review the project brief before next week's workshop.",
                ),
                (
                    announcement_ids["Welcome to Security in Computing"],
                    "DELETE",
                    "Welcome to Security in Computing",
                    "The course overview and learning resources are now available.",
                ),
            ],
        )

    def read_table_schemas(self, database_path):
        with closing(sqlite3.connect(database_path)) as connection:
            return connection.execute(
                """
                SELECT name, sql FROM sqlite_master
                WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            ).fetchall()

    def read_table_records(self, database_path, query):
        with closing(sqlite3.connect(database_path)) as connection:
            return connection.execute(query).fetchall()

    def test_invalid_password_does_not_sign_in(self):
        response = self.client.post(
            "/login",
            data={"username": "maya.chen", "password": "not-the-password"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"was not recognised", response.data)
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_waf_blocked_login_shows_generic_credentials_message(self):
        response = self.client.get("/login?login_error=1")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"was not recognised", response.data)

    def test_sql_injection_payload_is_treated_as_a_username(self):
        response = self.client.post(
            "/login",
            data={
                "username": "' OR student_id = 1002 -- ",
                "password": "LearningLab!2026",
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"was not recognised", response.data)
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_student_cannot_open_another_students_profile(self):
        self.sign_in()
        response = self.client.get("/profile/1002")

        self.assertEqual(response.status_code, 404)
        self.assertIn(b"Page not found", response.data)
        self.assertNotIn(b"Jordan Lee", response.data)

    def test_forbidden_requests_show_a_friendly_403_page(self):
        self.app.add_url_rule(
            "/forbidden-test",
            "forbidden_test",
            lambda: abort(403),
        )

        response = self.client.get("/forbidden-test")

        self.assertEqual(response.status_code, 403)
        self.assertIn(b"access to this page", response.data)
        self.assertIn(b"Return to sign in", response.data)

    def test_unknown_pages_show_a_friendly_404_page(self):
        response = self.client.get("/page-that-does-not-exist")

        self.assertEqual(response.status_code, 404)
        self.assertIn(b"Page not found", response.data)
        self.assertIn(b"Return to sign in", response.data)

    def test_server_errors_show_a_friendly_500_page(self):
        self.app.add_url_rule(
            "/server-error-test",
            "server_error_test",
            lambda: abort(500),
        )

        response = self.client.get("/server-error-test")

        self.assertEqual(response.status_code, 500)
        self.assertIn(b"Please try again", response.data)
        self.assertNotIn(b"Internal Server Error", response.data)

    def test_student_can_open_their_own_profile(self):
        self.sign_in()
        response = self.client.get("/profile/1001")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Maya Chen", response.data)

    def test_announcement_content_is_escaped_for_another_student(self):
        self.sign_in()
        proof_of_concept = "<script>alert('EduTrack XSS demonstration')</script>"
        post_response = self.client.post(
            "/announcements",
            data={
                "course_id": "203",
                "title": proof_of_concept,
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
        self.assertGreaterEqual(response.data.count(b"&lt;script&gt;"), 2)
        self.assertNotIn(proof_of_concept.encode(), response.data)
        self.assertIn("script-src 'self'", response.headers["Content-Security-Policy"])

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

    def test_login_rate_limit_returns_http_429(self):
        last_response = None
        for _ in range(6):
            last_response = self.client.post(
                "/login",
                data={"username": "maya.chen", "password": "wrong-password"},
            )

        self.assertEqual(last_response.status_code, 429)
        self.assertIn(b"Too many sign-in requests", last_response.data)

    def test_rate_limit_event_is_logged_without_credentials(self):
        password = "do-not-log-this-password"
        for _ in range(6):
            self.client.post(
                "/login",
                data={"username": "maya.chen", "password": password},
            )

        log_contents = self.log_path.read_text(encoding="utf-8")
        self.assertIn("event=rate_limit_exceeded", log_contents)
        self.assertIn("client_ip=127.0.0.1", log_contents)
        self.assertNotIn(password, log_contents)

    def test_trusted_proxy_address_is_used_in_rate_limit_log(self):
        proxy_log_path = Path(self.temporary_directory.name) / "proxy-security.log"
        with patch.dict("os.environ", {"TRUST_PROXY_HEADERS": "true"}):
            proxy_app = create_app(
                self.database_path,
                secret_key="proxy-test-secret",
                log_path=proxy_log_path,
            )
        proxy_app.config["TESTING"] = True
        proxy_client = proxy_app.test_client()

        logger = proxy_app.extensions["security_event_logger"]
        try:
            for _ in range(6):
                proxy_client.post(
                    "/login",
                    data={"username": "maya.chen", "password": "wrong-password"},
                    headers={"X-Forwarded-For": "203.0.113.42"},
                )
        finally:
            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)

        self.assertIn(
            "client_ip=203.0.113.42",
            proxy_log_path.read_text(encoding="utf-8"),
        )

    def test_logout_clears_the_student_session(self):
        self.sign_in()
        response = self.client.get("/logout", follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"sign in", response.data.lower())
        self.assertEqual(self.client.get("/").status_code, 302)


if __name__ == "__main__":
    unittest.main()

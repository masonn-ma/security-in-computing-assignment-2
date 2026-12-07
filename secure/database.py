"""SQLite setup and fictional sample data for secure EduTrack."""

import sqlite3
from contextlib import closing
from pathlib import Path

from werkzeug.security import generate_password_hash


DEFAULT_DATABASE_PATH = Path(__file__).parent / "database" / "edutrack.db"
PASSWORD_HASH_METHOD = "pbkdf2:sha256:600000"
PASSWORD_SALT_LENGTH = 16


def connect_to_database(database_path=DEFAULT_DATABASE_PATH):
    """Open a database connection with named columns and foreign keys enabled."""
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(database_path=DEFAULT_DATABASE_PATH):
    """Create the LMS schema and insert sample records when the database is empty."""
    with closing(connect_to_database(database_path)) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
                student_id INTEGER PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                program TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS courses (
                course_id INTEGER PRIMARY KEY,
                course_code TEXT NOT NULL UNIQUE,
                course_name TEXT NOT NULL,
                description TEXT NOT NULL,
                lecturer TEXT NOT NULL,
                semester TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS enrollments (
                enrollment_id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(student_id),
                course_id INTEGER NOT NULL REFERENCES courses(course_id),
                UNIQUE (student_id, course_id)
            );

            CREATE TABLE IF NOT EXISTS announcements (
                announcement_id INTEGER PRIMARY KEY,
                course_id INTEGER NOT NULL REFERENCES courses(course_id),
                author_id INTEGER NOT NULL REFERENCES students(student_id),
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS announcement_archive (
                archive_id INTEGER PRIMARY KEY,
                announcement_id INTEGER NOT NULL,
                course_id INTEGER NOT NULL,
                author_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                archived_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                operation TEXT NOT NULL CHECK (operation IN ('UPDATE', 'DELETE'))
            );

            CREATE TRIGGER IF NOT EXISTS archive_announcement_after_update
            AFTER UPDATE ON announcements
            BEGIN
                INSERT INTO announcement_archive (
                    announcement_id, course_id, author_id, title, content,
                    created_at, operation
                )
                VALUES (
                    OLD.announcement_id, OLD.course_id, OLD.author_id, OLD.title,
                    OLD.content, OLD.created_at, 'UPDATE'
                );
            END;

            CREATE TRIGGER IF NOT EXISTS archive_announcement_after_delete
            AFTER DELETE ON announcements
            BEGIN
                INSERT INTO announcement_archive (
                    announcement_id, course_id, author_id, title, content,
                    created_at, operation
                )
                VALUES (
                    OLD.announcement_id, OLD.course_id, OLD.author_id, OLD.title,
                    OLD.content, OLD.created_at, 'DELETE'
                );
            END;
            """
        )

        has_students = connection.execute(
            "SELECT 1 FROM students LIMIT 1"
        ).fetchone()
        if has_students:
            return

        students = [
            (
                1001,
                "maya.chen",
                "CampusDemo!2026",
                "Maya Chen",
                "maya.chen@example.edu",
                "Bachelor of Information Technology",
            ),
            (
                1002,
                "jordan.lee",
                "LearningLab!2026",
                "Jordan Lee",
                "jordan.lee@example.edu",
                "Bachelor of Cybersecurity",
            ),
        ]
        hashed_students = [
            (
                student_id,
                username,
                generate_password_hash(
                    password,
                    method=PASSWORD_HASH_METHOD,
                    salt_length=PASSWORD_SALT_LENGTH,
                ),
                full_name,
                email,
                program,
            )
            for (
                student_id,
                username,
                password,
                full_name,
                email,
                program,
            ) in students
        ]
        connection.executemany(
            """
            INSERT INTO students
                (student_id, username, password_hash, full_name, email, program)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            hashed_students,
        )

        connection.executemany(
            """
            INSERT INTO courses
                (course_id, course_code, course_name, description, lecturer, semester)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    201,
                    "COSC2391",
                    "Further Programming",
                    "Build practical programming skills through structured projects.",
                    "Dr. Erin Wallace",
                    "Semester 2, 2026",
                ),
                (
                    202,
                    "ISYS1055",
                    "Database Concepts",
                    "Explore relational data, SQL, and responsible data management.",
                    "Prof. Noah Bennett",
                    "Semester 2, 2026",
                ),
                (
                    203,
                    "COSC2627",
                    "Security in Computing",
                    "Study the foundations of application and information security.",
                    "Dr. Priya Nair",
                    "Semester 2, 2026",
                ),
            ],
        )
        connection.executemany(
            """
            INSERT INTO enrollments (student_id, course_id)
            VALUES (?, ?)
            """,
            [
                (1001, 201),
                (1001, 202),
                (1001, 203),
                (1002, 201),
                (1002, 203),
            ],
        )
        connection.executemany(
            """
            INSERT INTO announcements (course_id, author_id, title, content)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    203,
                    1001,
                    "Welcome to Security in Computing",
                    "The course overview and learning resources are now available.",
                ),
                (
                    201,
                    1002,
                    "Project checkpoint",
                    "Please review the project brief before next week's workshop.",
                ),
            ],
        )
        connection.commit()

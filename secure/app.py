"""Secure EduTrack Flask application for local security comparison."""

import logging
import os
import secrets
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from functools import wraps
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash

from secure.database import (
    DEFAULT_DATABASE_PATH,
    connect_to_database,
    initialize_database,
)

def add_display_dates(announcements):
    """Format SQLite timestamps for human-readable announcement dates."""
    formatted_announcements = []
    for announcement in announcements:
        formatted_announcement = dict(announcement)
        created_at = datetime.fromisoformat(formatted_announcement["created_at"])
        formatted_announcement["display_date"] = created_at.strftime("%d %b %Y")
        formatted_announcements.append(formatted_announcement)
    return formatted_announcements


def create_app(database_path=None, secret_key=None, log_path=None):
    """Create the standalone secure EduTrack application."""
    app = Flask(__name__)
    app.config["DATABASE_PATH"] = str(database_path or DEFAULT_DATABASE_PATH)
    app.config["RATELIMIT_STORAGE_URI"] = "memory://"
    app.config["RATELIMIT_HEADERS_ENABLED"] = True
    app.config["TRUST_PROXY_HEADERS"] = (
        os.environ.get("TRUST_PROXY_HEADERS", "").lower() == "true"
    )
    app.secret_key = (
        secret_key or os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
    )
    initialize_database(app.config["DATABASE_PATH"])

    security_log_path = Path(
        log_path
        or os.environ.get("SECURE_LOG_PATH")
        or Path(__file__).parent / "logs" / "security.log"
    )
    security_log_path.parent.mkdir(parents=True, exist_ok=True)
    app.config["SECURITY_LOG_PATH"] = str(security_log_path)
    security_logger = logging.getLogger(
        f"{app.logger.name}.security.{id(app)}"
    )
    security_logger.setLevel(logging.INFO)
    security_logger.propagate = False
    security_log_handler = RotatingFileHandler(
        security_log_path,
        maxBytes=1_048_576,
        backupCount=5,
        encoding="utf-8",
    )
    security_log_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    )
    security_logger.addHandler(security_log_handler)
    app.extensions["security_event_logger"] = security_logger

    if app.config["TRUST_PROXY_HEADERS"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)

    # This app uses a local in-memory counter, suitable for the educational demo.
    limiter = Limiter(
        get_remote_address,
        app=app,
        default_limits=[],
    )

    def login_required(view_function):
        @wraps(view_function)
        def wrapped_view(**kwargs):
            if "student_id" not in session:
                flash("Please sign in to view your learning space.", "error")
                return redirect(url_for("login"))
            return view_function(**kwargs)

        return wrapped_view

    def current_student():
        with closing(connect_to_database(app.config["DATABASE_PATH"])) as connection:
            student = connection.execute(
                "SELECT * FROM students WHERE student_id = ?",
                (session["student_id"],),
            ).fetchone()
        if student is None:
            session.clear()
            abort(401)
        return student

    def render_error_page(status_code, title, message):
        recovery_url = (
            url_for("dashboard")
            if "student_id" in session
            else url_for("login")
        )
        recovery_label = (
            "Back to your learning space"
            if "student_id" in session
            else "Return to sign in"
        )
        return (
            render_template(
                "error.html",
                status_code=status_code,
                error_title=title,
                error_message=message,
                recovery_url=recovery_url,
                recovery_label=recovery_label,
            ),
            status_code,
        )

    @app.route("/login", methods=["GET", "POST"])
    @limiter.limit("5 per minute", methods=["POST"])
    def login():
        if request.method == "GET":
            if request.args.get("login_error") == "1":
                flash("The username or password was not recognised.", "error")
            return render_template("login.html")

        username = request.form.get("username", "")
        password = request.form.get("password", "")

        # Binding values keeps submitted text separate from the SQL command.
        with closing(connect_to_database(app.config["DATABASE_PATH"])) as connection:
            student = connection.execute(
                "SELECT * FROM students WHERE username = ?",
                (username,),
            ).fetchone()

        if student and check_password_hash(student["password_hash"], password):
            session.clear()
            session["student_id"] = student["student_id"]
            flash("Welcome back to EduTrack.", "success")
            return redirect(url_for("dashboard"))

        flash("The username or password was not recognised.", "error")
        return redirect(url_for("login"))

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been signed out.", "success")
        return redirect(url_for("login"))

    @app.route("/")
    @login_required
    def dashboard():
        student = current_student()
        today = date.today()
        with closing(connect_to_database(app.config["DATABASE_PATH"])) as connection:
            courses = connection.execute(
                """
                SELECT courses.*
                FROM courses
                JOIN enrollments ON enrollments.course_id = courses.course_id
                WHERE enrollments.student_id = ?
                ORDER BY courses.course_code
                """,
                (student["student_id"],),
            ).fetchall()
            announcements = connection.execute(
                """
                SELECT announcements.*, students.full_name AS author_name,
                       courses.course_code
                FROM announcements
                JOIN students ON students.student_id = announcements.author_id
                JOIN courses ON courses.course_id = announcements.course_id
                JOIN enrollments
                  ON enrollments.course_id = announcements.course_id
                 AND enrollments.student_id = ?
                ORDER BY announcements.created_at DESC, announcements.announcement_id DESC
                LIMIT 3
                """,
                (student["student_id"],),
            ).fetchall()
            announcements = add_display_dates(announcements)

        return render_template(
            "dashboard.html",
            student=student,
            courses=courses,
            announcements=announcements,
            today=today.strftime("%A, %d %B %Y"),
            activities=[
                {
                    "day": (today + timedelta(days=4)).strftime("%d"),
                    "month": (today + timedelta(days=4)).strftime("%b").upper(),
                    "title": "Programming workshop",
                    "course_code": "COSC2391",
                    "time": "10:00 am",
                },
                {
                    "day": (today + timedelta(days=7)).strftime("%d"),
                    "month": (today + timedelta(days=7)).strftime("%b").upper(),
                    "title": "Database study group",
                    "course_code": "ISYS1055",
                    "time": "2:30 pm",
                },
            ],
            days_until_activity=4,
            active_page="dashboard",
            page_title="Dashboard",
        )

    @app.route("/courses")
    @login_required
    def courses():
        student = current_student()
        with closing(connect_to_database(app.config["DATABASE_PATH"])) as connection:
            enrolled_courses = connection.execute(
                """
                SELECT courses.*
                FROM courses
                JOIN enrollments ON enrollments.course_id = courses.course_id
                WHERE enrollments.student_id = ?
                ORDER BY courses.course_code
                """,
                (student["student_id"],),
            ).fetchall()

        return render_template(
            "courses.html",
            student=student,
            courses=enrolled_courses,
            active_page="courses",
            page_title="My Courses",
        )

    @app.route("/profile/<int:student_id>")
    @login_required
    def profile(student_id):
        authenticated_student_id = session["student_id"]
        if student_id != authenticated_student_id:
            abort(404)

        with closing(connect_to_database(app.config["DATABASE_PATH"])) as connection:
            profile_student = connection.execute(
                "SELECT * FROM students WHERE student_id = ?",
                (authenticated_student_id,),
            ).fetchone()
            if profile_student is None:
                abort(404)
            profile_courses = connection.execute(
                """
                SELECT courses.*
                FROM courses
                JOIN enrollments ON enrollments.course_id = courses.course_id
                WHERE enrollments.student_id = ?
                ORDER BY courses.course_code
                """,
                (authenticated_student_id,),
            ).fetchall()

        return render_template(
            "profile.html",
            student=current_student(),
            profile_student=profile_student,
            courses=profile_courses,
            active_page="profile",
            page_title="My Profile",
        )

    @app.route("/announcements", methods=["GET", "POST"])
    @login_required
    def announcements():
        student = current_student()
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            content = request.form.get("content", "").strip()
            try:
                course_id = int(request.form.get("course_id", ""))
            except ValueError:
                flash("Choose one of your enrolled courses.", "error")
                return redirect(url_for("announcements"))

            if not title or not content:
                flash("Add both a title and discussion text.", "error")
                return redirect(url_for("announcements"))
            if len(title) > 120 or len(content) > 3000:
                flash("The title or discussion text is too long.", "error")
                return redirect(url_for("announcements"))

            with closing(
                connect_to_database(app.config["DATABASE_PATH"])
            ) as connection:
                enrollment = connection.execute(
                    """
                    SELECT 1 FROM enrollments
                    WHERE student_id = ? AND course_id = ?
                    """,
                    (student["student_id"], course_id),
                ).fetchone()
                if enrollment is None:
                    flash("Choose one of your enrolled courses.", "error")
                    return redirect(url_for("announcements"))

                connection.execute(
                    """
                    INSERT INTO announcements (course_id, author_id, title, content)
                    VALUES (?, ?, ?, ?)
                    """,
                    (course_id, student["student_id"], title, content),
                )
                connection.commit()

            flash("Your discussion post has been published.", "success")
            return redirect(url_for("announcements"))

        with closing(connect_to_database(app.config["DATABASE_PATH"])) as connection:
            enrolled_courses = connection.execute(
                """
                SELECT courses.*
                FROM courses
                JOIN enrollments ON enrollments.course_id = courses.course_id
                WHERE enrollments.student_id = ?
                ORDER BY courses.course_code
                """,
                (student["student_id"],),
            ).fetchall()
            course_ids = [course["course_id"] for course in enrolled_courses]
            if course_ids:
                placeholders = ", ".join("?" for _ in course_ids)
                posts = connection.execute(
                    f"""
                    SELECT announcements.*, students.full_name AS author_name,
                           courses.course_code
                    FROM announcements
                    JOIN students ON students.student_id = announcements.author_id
                    JOIN courses ON courses.course_id = announcements.course_id
                    WHERE announcements.course_id IN ({placeholders})
                    ORDER BY announcements.created_at DESC,
                             announcements.announcement_id DESC
                    """,
                    course_ids,
                ).fetchall()
                posts = add_display_dates(posts)
            else:
                posts = []

        return render_template(
            "announcements.html",
            student=student,
            courses=enrolled_courses,
            posts=posts,
            active_page="announcements",
            page_title="Announcements",
        )

    @app.route("/settings")
    @login_required
    def settings():
        return render_template(
            "settings.html",
            student=current_student(),
            active_page="settings",
            page_title="Settings",
        )

    @app.after_request
    def add_content_security_policy(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        )
        return response

    @app.errorhandler(429)
    def handle_rate_limit(error):
        security_logger.warning(
            "event=rate_limit_exceeded client_ip=%s method=%s endpoint=%s",
            request.remote_addr,
            request.method,
            request.endpoint or "unknown",
        )
        return render_error_page(
            429,
            "Please slow down",
            "Too many sign-in requests. Please try again shortly.",
        )

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        error_details = {
            400: (
                "We couldn't understand that request",
                "Check the address or try submitting the request again.",
            ),
            401: (
                "Please sign in again",
                "Your sign-in may have expired. Sign in to continue.",
            ),
            403: (
                "You don't have access to this page",
                "Your account isn't allowed to view this page.",
            ),
            404: (
                "Page not found",
                "We couldn't find that page. Check the address and try again.",
            ),
        }
        title, message = error_details.get(
            error.code,
            (
                "We couldn't complete your request",
                "Please try again. If the problem continues, contact support.",
            ),
        )
        return render_error_page(error.code or 500, title, message)

    @app.errorhandler(sqlite3.Error)
    def handle_database_error(error):
        app.logger.error("SQLite operation failed: %s", error)
        return render_error_page(
            500,
            "Something went wrong",
            "We couldn't load this page. Please try again later.",
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)

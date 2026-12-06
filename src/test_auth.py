import hashlib
import json
import tempfile
import unittest
from http.cookies import SimpleCookie
from pathlib import Path

from fastapi import HTTPException, Request, Response

import app


def make_request(cookie=None, scheme="http"):
    headers = []
    if cookie:
        headers.append(
            (b"cookie", f"{app.SESSION_COOKIE}={cookie}".encode("utf-8"))
        )
    headers.append(
        (b"x-forwarded-proto", b"https" if scheme == "https" else b"http")
    )
    return Request({
        "type": "http",
        "method": "POST",
        "scheme": scheme,
        "path": "/",
        "headers": headers,
        "query_string": b"",
        "server": ("testserver", 443 if scheme == "https" else 80),
        "client": ("127.0.0.1", 12345),
    })


class TeacherAuthTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_teachers_file = app.TEACHERS_FILE
        app.TEACHERS_FILE = Path(self.temp_dir.name) / "teachers.json"
        self.password = "correct horse battery staple"
        salt = b"s" * 16
        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            self.password.encode("utf-8"),
            salt,
            app.PASSWORD_HASH_ITERATIONS,
        ).hex()
        app.TEACHERS_FILE.write_text(
            json.dumps({
                "teachers": {
                    "coach": {
                        "salt": salt.hex(),
                        "password_hash": password_hash,
                        "iterations": app.PASSWORD_HASH_ITERATIONS,
                    }
                }
            }),
            encoding="utf-8",
        )
        self.activity = "Chess Club"
        self.original_participants = list(
            app.activities[self.activity]["participants"]
        )

    def tearDown(self):
        app.TEACHERS_FILE = self.original_teachers_file
        app.activities[self.activity]["participants"] = self.original_participants
        self.temp_dir.cleanup()

    def login(self):
        response = Response()
        result = app.login(
            app.LoginRequest(username="coach", password=self.password),
            make_request(scheme="https"),
            response,
        )
        cookie = SimpleCookie()
        cookie.load(response.headers["set-cookie"])
        return result, cookie[app.SESSION_COOKIE]

    def test_anonymous_users_cannot_change_enrollments(self):
        with self.assertRaises(HTTPException) as signup_error:
            app.signup_for_activity(
                self.activity, "unauthorized@mergington.edu", make_request()
            )
        with self.assertRaises(HTTPException) as unregister_error:
            app.unregister_from_activity(
                self.activity,
                self.original_participants[0],
                make_request(),
            )

        self.assertEqual(signup_error.exception.status_code, 401)
        self.assertEqual(unregister_error.exception.status_code, 401)
        self.assertEqual(
            app.activities[self.activity]["participants"],
            self.original_participants,
        )

    def test_activity_listing_remains_public(self):
        self.assertIn(self.activity, app.get_activities())

    def test_teacher_login_allows_enrollment_changes(self):
        result, cookie = self.login()
        request = make_request(cookie.value)
        email = "authorized@mergington.edu"

        self.assertTrue(result["authenticated"])
        self.assertTrue(cookie["httponly"])
        self.assertTrue(cookie["secure"])
        self.assertTrue(cookie["samesite"])
        self.assertEqual(
            app.get_auth_status(request),
            {"authenticated": True, "username": "coach"},
        )
        app.signup_for_activity(self.activity, email, request)
        app.unregister_from_activity(self.activity, email, request)
        self.assertNotIn(email, app.activities[self.activity]["participants"])

    def test_invalid_password_and_tampered_session_are_rejected(self):
        with self.assertRaises(HTTPException) as login_error:
            app.login(
                app.LoginRequest(username="coach", password="incorrect"),
                make_request(),
                Response(),
            )
        self.assertEqual(login_error.exception.status_code, 401)

        _, cookie = self.login()
        tampered_token = cookie.value[:-1] + (
            "A" if cookie.value[-1] != "A" else "B"
        )
        self.assertFalse(
            app.get_auth_status(make_request(tampered_token))["authenticated"]
        )

    def test_missing_teacher_file_is_reported(self):
        app.TEACHERS_FILE = Path(self.temp_dir.name) / "missing.json"
        with self.assertRaises(HTTPException) as login_error:
            app.login(
                app.LoginRequest(username="coach", password=self.password),
                make_request(),
                Response(),
            )
        self.assertEqual(login_error.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()

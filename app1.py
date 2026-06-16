"""Backend for the Gym Nemesis login page.

Provides user registration and login backed by a SQLite database, with
passwords stored as one-way hashes. 

"""

from typing import Optional
from flask import Flask, request, jsonify, send_from_directory, Response
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
DB: str = "users.db"

VALID_GENDERS: set[str] = {"male", "female"}


def init_db() -> None:
    """Create the users table if it does not already exist.

    Safe to call repeatedly; the CREATE statement is a no-op when the
    table is present. Runs once at startup.
    """
    with sqlite3.connect(DB) as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                age           INTEGER NOT NULL,
                gender        TEXT NOT NULL
            )
            """
        )


def validate_registration(
    username: str, password: str, age: object, gender: str
) -> Optional[str]:
    """Validate registration input.

    Args:
        username: The desired username (must not be empty).
        password: The password (must be 8+ characters).
        age: The user's age, must be convertible to an int in 8-120.
        gender: Must be one of the values in ``VALID_GENDERS``.

    Returns:
        ``None`` if every field is valid, otherwise a human-readable
        string describing the first problem found. Returning a string
        (rather than raising) keeps this function easy to unit-test.
    """
    if not username:
        return "Username required"
    if len(password) < 8:
        return "Password must be 8+ characters"
    try:
        age_int = int(age)
    except (TypeError, ValueError):
        return "Age must be a number"
    if not 8 <= age_int <= 120:
        return "Age must be between 8 and 120"
    if gender not in VALID_GENDERS:
        return "Gender must be 'male' or 'female'"
    return None


def create_user(
    username: str, password: str, age: int, gender: str
) -> bool:
    """Insert a new user with a hashed password.

    Args:
        username: Unique username.
        password: Plain-text password; hashed before storage.
        age: The user's age in years.
        gender: The user's gender.

    Returns:
        ``True`` if the row was inserted, ``False`` if the username was
        already taken (the UNIQUE constraint fired).
    """
    try:
        with sqlite3.connect(DB) as con:
            con.execute(
                "INSERT INTO users (username, password_hash, age, gender) "
                "VALUES (?, ?, ?, ?)",
                (username, generate_password_hash(password), age, gender),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def verify_login(username: str, password: str) -> bool:
    """Check a username/password pair against stored credentials.

    Args:
        username: The username to look up.
        password: The plain-text password to verify.

    Returns:
        ``True`` if the user exists and the password matches the stored
        hash, ``False`` otherwise.
    """
    with sqlite3.connect(DB) as con:
        row = con.execute(
            "SELECT password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    return bool(row and check_password_hash(row[0], password))


# Routes

@app.route("/")
def home() -> Response:
    """Serve the login page."""
    return send_from_directory(".", "gymnemesislogin.html")


@app.route("/style.css")
def css() -> Response:
    """Serve the stylesheet."""
    return send_from_directory(".", "style.css")


@app.route("/api/register", methods=["POST"])
def register() -> tuple[Response, int]:
    """Register a new account from a JSON body.

    Expects JSON with ``username``, ``password``, ``age`` and ``gender``.

    Returns:
        A JSON response and HTTP status: 201 on success, 400 on invalid
        input, 409 if the username is taken.
    """
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    age = data.get("age")
    gender = (data.get("gender") or "").strip().lower()

    error = validate_registration(username, password, age, gender)
    if error:
        return jsonify(error=error), 400

    if create_user(username, password, int(age), gender):
        return jsonify(message="Account created"), 201
    return jsonify(error="Username already taken"), 409


@app.route("/api/login", methods=["POST"])
def login() -> tuple[Response, int]:
    """Log a user in from a JSON body.

    Expects JSON with ``username`` and ``password``.

    Returns:
        A JSON response and HTTP status: 200 on success, 401 otherwise.
        The error is deliberately vague so attackers cannot tell whether
        the username or the password was wrong.
    """
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if verify_login(username, password):
        return jsonify(message="Login successful"), 200
    return jsonify(error="Wrong username or password"), 401


if __name__ == "__main__":
    init_db()
    app.run(debug=True)

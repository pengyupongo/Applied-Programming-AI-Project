"""Automated tests for app1.py.

Run from the project folder with:  pytest -v

Every function in app1.py has at least one test here. Tests use a
temporary database so they never touch the real users.db, and they cover
both the "happy path" (valid input) and failure cases (bad input,
duplicate users, wrong passwords).
"""

import sqlite3
import pytest
import app1

@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch) -> None:
    """Point app1 at a fresh throwaway database for each test.

    ``tmp_path`` is a pytest-provided temporary directory unique to each
    test. We override app1.DB to a file inside it and re-create, so tests are isolated from each other and from real data.
    ``autouse=True`` means every test gets this automatically.
    """
    test_db = tmp_path / "test_users.db"
    monkeypatch.setattr(app1, "DB", str(test_db))
    app1.init_db()

# --- validate_registration -------------------------------------------

def test_validate_accepts_good_input() -> None:
    """Valid input returns None (no error)."""
    assert app1.validate_registration("juan", "trainhard123", 25, "male") is None


def test_validate_rejects_empty_username() -> None:
    assert app1.validate_registration("", "trainhard123", 25, "male") is not None


def test_validate_rejects_short_password() -> None:
    assert app1.validate_registration("juan", "short", 25, "male") is not None


def test_validate_rejects_nonnumeric_age() -> None:
    assert app1.validate_registration("juan", "trainhard123", "abc", "male") is not None


def test_validate_rejects_out_of_range_age() -> None:
    assert app1.validate_registration("juan", "trainhard123", 5, "male") is not None


def test_validate_rejects_bad_gender() -> None:
    assert app1.validate_registration("juan", "trainhard123", 25, "other") is not None


# --- create_user -----------------------------------------------------

def test_create_user_succeeds() -> None:
    """Creating a brand-new user returns True."""
    assert app1.create_user("juan", "trainhard123", 25, "male") is True


def test_create_user_rejects_duplicate() -> None:
    """The second user with the same name returns False."""
    app1.create_user("juan", "trainhard123", 25, "male")
    assert app1.create_user("juan", "different456", 30, "female") is False


def test_create_user_hashes_password() -> None:
    """The stored password must NOT be the plain text."""
    app1.create_user("juan", "trainhard123", 25, "male")
    with sqlite3.connect(app1.DB) as con:
        stored = con.execute(
            "SELECT password_hash FROM users WHERE username = ?", ("juan",)
        ).fetchone()[0]
    assert stored != "trainhard123"


# --- verify_login ----------------------------------------------------

def test_verify_login_correct_password() -> None:
    app1.create_user("juan", "trainhard123", 25, "male")
    assert app1.verify_login("juan", "trainhard123") is True


def test_verify_login_wrong_password() -> None:
    app1.create_user("juan", "trainhard123", 25, "male")
    assert app1.verify_login("juan", "wrongpassword") is False


def test_verify_login_unknown_user() -> None:
    assert app1.verify_login("nobody", "trainhard123") is False


# --- routes (using Flask's test client) ------------------------------

@pytest.fixture
def client():
    """A Flask test client that sends fake requests without a real server."""
    app1.app.config["TESTING"] = True
    with app1.app.test_client() as c:
        yield c


def test_register_route_success(client) -> None:
    res = client.post(
        "/api/register",
        json={"username": "juan", "password": "trainhard123",
              "age": 25, "gender": "male"},
    )
    assert res.status_code == 201


def test_register_route_bad_input(client) -> None:
    res = client.post(
        "/api/register",
        json={"username": "juan", "password": "x", "age": 25, "gender": "male"},
    )
    assert res.status_code == 400


def test_login_route_success(client) -> None:
    client.post(
        "/api/register",
        json={"username": "juan", "password": "trainhard123",
              "age": 25, "gender": "male"},
    )
    res = client.post(
        "/api/login", json={"username": "juan", "password": "trainhard123"}
    )
    assert res.status_code == 200


def test_login_route_failure(client) -> None:
    res = client.post(
        "/api/login", json={"username": "ghost", "password": "trainhard123"}
    )
    assert res.status_code == 401
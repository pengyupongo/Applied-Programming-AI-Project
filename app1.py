from flask import Flask, request, jsonify, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
DB = "users.db" 

def init_db():
    with sqlite3.connect(DB) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)


@app.route("/")
def home():
    return send_from_directory(".", "gymnemesislogin.html")


@app.route("/style.css")
def css():
    return send_from_directory(".", "style.css")


# API Routes

@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json()  # the JSON body sent by fetch()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or len(password) < 8:
        return jsonify(error="Username required, password must be 8+ characters"), 400

    try:
        with sqlite3.connect(DB) as con:
            con.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, generate_password_hash(password)),
            )
        return jsonify(message="Account created"), 201
    except sqlite3.IntegrityError:
        return jsonify(error="Username already taken"), 409


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    with sqlite3.connect(DB) as con:
        row = con.execute(
            "SELECT password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()

    # The real password is never stored anywhere
    if row and check_password_hash(row[0], password):
        return jsonify(message="Login successful"), 200

    # Vague on purpose, better security since harder to guess password
    return jsonify(error="Wrong username or password"), 401


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
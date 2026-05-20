from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g
)
import mysql.connector
import os
import hashlib
import secrets
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(32))

# ── DB connection ─────────────────────────────────────────────────────────────

DB_CONFIG = {
    "host":     os.environ.get("DB_HOST",     "localhost"),
    "user":     os.environ.get("DB_USER",     "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME",     "quizapp"),
}


def get_db():
    if "db" not in g:
        g.db = mysql.connector.connect(**DB_CONFIG)
        g.db.autocommit = False
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db and db.is_connected():
        db.close()


# ── Auth helpers ──────────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ── Auth routes ───────────────────────────────────────────────────────────────

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        if not username or not password:
            flash("Username and password are required.", "danger")
            return render_template("register.html")

        db = get_db()
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cur.fetchone():
            flash("Username already taken.", "danger")
            return render_template("register.html")

        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
            (username, hash_password(password)),
        )
        db.commit()
        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        db = get_db()
        cur = db.cursor(dictionary=True)
        cur.execute(
            "SELECT * FROM users WHERE username = %s AND password_hash = %s",
            (username, hash_password(password)),
        )
        user = cur.fetchone()
        if not user:
            flash("Invalid credentials.", "danger")
            return render_template("login.html")

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        flash(f"Welcome back, {user['username']}!", "success")
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("login"))


# ── Dashboard ─────────────────────────────────────────────────────────────────

@app.route("/")
@login_required
def dashboard():
    db = get_db()
    cur = db.cursor(dictionary=True)

    # All quizzes with creator name
    cur.execute("""
        SELECT q.id, q.title, q.description, u.username AS creator,
               COUNT(DISTINCT qu.id) AS question_count
        FROM quizzes q
        JOIN users u ON u.id = q.created_by
        LEFT JOIN questions qu ON qu.quiz_id = q.id
        GROUP BY q.id
        ORDER BY q.created_at DESC
    """)
    quizzes = cur.fetchall()

    # User's past attempts
    cur.execute("""
        SELECT a.id, q.title, a.score, a.total, a.taken_at
        FROM attempts a
        JOIN quizzes q ON q.id = a.quiz_id
        WHERE a.user_id = %s
        ORDER BY a.taken_at DESC
        LIMIT 5
    """, (session["user_id"],))
    recent_attempts = cur.fetchall()

    return render_template("dashboard.html", quizzes=quizzes, recent=recent_attempts)


# ── Quiz creation ─────────────────────────────────────────────────────────────

@app.route("/quiz/create", methods=["GET", "POST"])
@login_required
def create_quiz():
    if request.method == "POST":
        title       = request.form["title"].strip()
        description = request.form.get("description", "").strip()

        # Dynamic questions from form
        questions = []
        i = 1
        while f"question_{i}" in request.form:
            q_text  = request.form[f"question_{i}"].strip()
            options = [request.form.get(f"option_{i}_{j}", "").strip() for j in range(1, 5)]
            correct = int(request.form.get(f"correct_{i}", 1))
            questions.append((q_text, options, correct))
            i += 1

        if not title or not questions:
            flash("A title and at least one question are required.", "danger")
            return render_template("create_quiz.html")

        db = get_db()
        cur = db.cursor()

        cur.execute(
            "INSERT INTO quizzes (title, description, created_by) VALUES (%s, %s, %s)",
            (title, description, session["user_id"]),
        )
        quiz_id = cur.lastrowid

        for q_text, options, correct in questions:
            cur.execute(
                "INSERT INTO questions (quiz_id, question_text, correct_option) VALUES (%s, %s, %s)",
                (quiz_id, q_text, correct),
            )
            q_id = cur.lastrowid
            for j, opt_text in enumerate(options, start=1):
                cur.execute(
                    "INSERT INTO options (question_id, option_number, option_text) VALUES (%s, %s, %s)",
                    (q_id, j, opt_text),
                )

        db.commit()
        flash("Quiz created!", "success")
        return redirect(url_for("dashboard"))

    return render_template("create_quiz.html")


# ── Taking a quiz ─────────────────────────────────────────────────────────────

@app.route("/quiz/<int:quiz_id>")
@login_required
def take_quiz(quiz_id):
    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("SELECT * FROM quizzes WHERE id = %s", (quiz_id,))
    quiz = cur.fetchone()
    if not quiz:
        flash("Quiz not found.", "danger")
        return redirect(url_for("dashboard"))

    cur.execute(
        "SELECT * FROM questions WHERE quiz_id = %s ORDER BY id", (quiz_id,)
    )
    questions = cur.fetchall()

    for q in questions:
        cur.execute(
            "SELECT * FROM options WHERE question_id = %s ORDER BY option_number",
            (q["id"],),
        )
        q["options"] = cur.fetchall()

    return render_template("take_quiz.html", quiz=quiz, questions=questions)


@app.route("/quiz/<int:quiz_id>/submit", methods=["POST"])
@login_required
def submit_quiz(quiz_id):
    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute(
        "SELECT id, correct_option FROM questions WHERE quiz_id = %s", (quiz_id,)
    )
    questions = cur.fetchall()

    score = 0
    for q in questions:
        user_answer = request.form.get(f"answer_{q['id']}")
        if user_answer and int(user_answer) == q["correct_option"]:
            score += 1

    total = len(questions)
    cur.execute(
        "INSERT INTO attempts (user_id, quiz_id, score, total, taken_at) VALUES (%s, %s, %s, %s, %s)",
        (session["user_id"], quiz_id, score, total, datetime.utcnow()),
    )
    db.commit()
    attempt_id = cur.lastrowid

    return redirect(url_for("quiz_result", attempt_id=attempt_id))


# ── Results ───────────────────────────────────────────────────────────────────

@app.route("/result/<int:attempt_id>")
@login_required
def quiz_result(attempt_id):
    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("""
        SELECT a.score, a.total, a.taken_at, q.title
        FROM attempts a
        JOIN quizzes q ON q.id = a.quiz_id
        WHERE a.id = %s AND a.user_id = %s
    """, (attempt_id, session["user_id"]))
    result = cur.fetchone()

    if not result:
        flash("Result not found.", "danger")
        return redirect(url_for("dashboard"))

    result["percentage"] = round(result["score"] / result["total"] * 100)
    return render_template("result.html", result=result)


# ── Leaderboard ───────────────────────────────────────────────────────────────

@app.route("/quiz/<int:quiz_id>/leaderboard")
@login_required
def leaderboard(quiz_id):
    db = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("SELECT title FROM quizzes WHERE id = %s", (quiz_id,))
    quiz = cur.fetchone()

    cur.execute("""
        SELECT u.username,
               MAX(a.score) AS best_score,
               a.total,
               COUNT(a.id) AS attempts
        FROM attempts a
        JOIN users u ON u.id = a.user_id
        WHERE a.quiz_id = %s
        GROUP BY u.id
        ORDER BY best_score DESC
        LIMIT 10
    """, (quiz_id,))
    board = cur.fetchall()

    return render_template("leaderboard.html", quiz=quiz, board=board)


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True)

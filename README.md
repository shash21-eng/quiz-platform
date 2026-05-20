# Online Quiz Platform

A full-stack multi-user quiz application built with **Flask**, **MySQL**, and **server-side sessions**. Users can register, create quizzes, take quizzes, see their results, and compete on per-quiz leaderboards.

## Features

- User registration & login with hashed passwords
- Session-based authentication with `@login_required` decorator
- Create quizzes with multiple-choice questions (4 options each)
- Take any quiz with instant scoring on submission
- Personal attempt history on the dashboard
- Per-quiz leaderboard ranked by best score
- Relational DB design with foreign-key constraints and cascading deletes

## Tech Stack

| Layer        | Technology                    |
|--------------|-------------------------------|
| Backend      | Python 3, Flask               |
| Database     | MySQL (via `mysql-connector-python`) |
| Auth         | Session-based, SHA-256 hashed passwords |
| Templating   | Jinja2                        |

## Project Structure

```
quiz-platform/
├── app.py          # Routes, auth, DB logic
├── schema.sql      # Full DB schema (run once)
├── requirements.txt
├── templates/
│   ├── dashboard.html
│   ├── register.html
│   ├── login.html
│   ├── create_quiz.html
│   ├── take_quiz.html
│   ├── result.html
│   └── leaderboard.html
└── README.md
```

## Setup & Run

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/quiz-platform.git
cd quiz-platform
```

### 2. Create the MySQL database

```bash
mysql -u root -p < schema.sql
```

### 3. Set environment variables

```bash
export DB_HOST=localhost
export DB_USER=root
export DB_PASSWORD=your_password
export DB_NAME=quizapp
export SECRET_KEY=your_random_secret
```

### 4. Install dependencies & run

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
# → Running on http://127.0.0.1:5000
```

## Database Schema

```
users      ─┐
             ├─< quizzes ─┐
             |             ├─< questions ──< options
             └─< attempts <┘
```

- `users` → own many `quizzes` and `attempts`
- `quizzes` → contain many `questions`
- `questions` → each have exactly 4 `options`
- `attempts` → record a user's score on a quiz at a point in time

## Key Routes

| Method | Route                        | Description                    |
|--------|------------------------------|--------------------------------|
| GET/POST | `/register`               | Create an account              |
| GET/POST | `/login`                  | Log in                         |
| GET      | `/logout`                 | End session                    |
| GET      | `/`                       | Dashboard (quizzes + history)  |
| GET/POST | `/quiz/create`            | Create a new quiz              |
| GET      | `/quiz/<id>`              | Take a quiz                    |
| POST     | `/quiz/<id>/submit`       | Submit answers, record attempt |
| GET      | `/result/<attempt_id>`    | View score & percentage        |
| GET      | `/quiz/<id>/leaderboard`  | Top 10 scores for a quiz       |

## Key Implementation Details

- **`g` object for DB connections** — one connection per request, closed in `teardown_appcontext`
- **`@login_required` decorator** — wraps protected routes cleanly using `functools.wraps`
- **Dynamic quiz builder** — `create_quiz` reads `question_1`, `question_2`… from form data without a fixed limit
- **Atomic scoring** — all attempt inserts happen in a single transaction; `db.commit()` only after all rows are written
- **Leaderboard query** — uses `MAX(score)` + `GROUP BY user` in a single SQL query, no application-side sorting

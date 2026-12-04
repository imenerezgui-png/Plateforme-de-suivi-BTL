import sqlite3

from flask import current_app, g
from werkzeug.security import generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('agent', 'client'))
);

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    priority INTEGER,
    task TEXT,
    briefing_date TEXT,
    debriefing_date TEXT,
    deadline TEXT,
    status TEXT NOT NULL DEFAULT 'a_venir',
    remarks_3sg TEXT DEFAULT '',
    remarks_client TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    ended_at TEXT,
    created_by INTEGER REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS photos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    location TEXT NOT NULL,
    taken_at TEXT NOT NULL,
    uploaded_at TEXT NOT NULL DEFAULT (datetime('now')),
    uploaded_by INTEGER REFERENCES users(id)
);
"""

DEFAULT_USERS = [
    ("agent", "agent123", "Agent 3SG", "agent"),
    ("client", "client123", "Client", "client"),
]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    with app.app_context():
        db = get_db()
        db.executescript(SCHEMA)
        if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            for username, password, display_name, role in DEFAULT_USERS:
                db.execute(
                    "INSERT INTO users (username, password_hash, display_name, role)"
                    " VALUES (?, ?, ?, ?)",
                    (username, generate_password_hash(password), display_name, role),
                )
        db.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    init_db(app)

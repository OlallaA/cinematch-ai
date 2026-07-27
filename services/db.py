import sqlite3
from pathlib import Path

from flask import current_app, g
from werkzeug.security import check_password_hash, generate_password_hash


def get_db():
    if "db" not in g:
        db_path = Path(current_app.config["DATABASE_PATH"])
        db_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            tmdb_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            year TEXT,
            overview TEXT,
            rating REAL,
            poster_url TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, tmdb_id),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """
    )
    db.commit()


def create_user(username, password):
    username = username.strip().lower()
    db = get_db()
    db.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        (username, generate_password_hash(password)),
    )
    db.commit()
    return get_user_by_username(username)


def get_user_by_username(username):
    db = get_db()
    return db.execute(
        "SELECT * FROM users WHERE username = ?",
        (username.strip().lower(),),
    ).fetchone()


def get_user_by_id(user_id):
    db = get_db()
    return db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def verify_user(username, password):
    user = get_user_by_username(username)
    if user is None:
        return None
    if not check_password_hash(user["password_hash"], password):
        return None
    return user


def add_favorite(user_id, movie):
    db = get_db()
    db.execute(
        """
        INSERT OR IGNORE INTO favorites
        (user_id, tmdb_id, title, year, overview, rating, poster_url)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            movie["tmdb_id"],
            movie["title"],
            movie.get("year"),
            movie.get("overview"),
            movie.get("rating"),
            movie.get("poster_url"),
        ),
    )
    db.commit()


def remove_favorite(user_id, tmdb_id):
    db = get_db()
    db.execute(
        "DELETE FROM favorites WHERE user_id = ? AND tmdb_id = ?",
        (user_id, tmdb_id),
    )
    db.commit()


def list_favorites(user_id):
    db = get_db()
    rows = db.execute(
        """
        SELECT tmdb_id, title, year, overview, rating, poster_url
        FROM favorites
        WHERE user_id = ?
        ORDER BY created_at DESC
        """,
        (user_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_favorite_ids(user_id):
    db = get_db()
    rows = db.execute(
        "SELECT tmdb_id FROM favorites WHERE user_id = ?",
        (user_id,),
    ).fetchall()
    return {row["tmdb_id"] for row in rows}


def is_favorite(user_id, tmdb_id):
    db = get_db()
    row = db.execute(
        "SELECT 1 FROM favorites WHERE user_id = ? AND tmdb_id = ? LIMIT 1",
        (user_id, tmdb_id),
    ).fetchone()
    return row is not None

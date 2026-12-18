"""
core/database.py
SQLite-backed storage for sessions and student interactions.
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "profex_data.db")


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            filename    TEXT NOT NULL,
            created_at  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS interactions (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id   INTEGER NOT NULL,
            role         TEXT NOT NULL,
            content      TEXT NOT NULL,
            timestamp    TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        );
    """)
    conn.commit()
    conn.close()


def create_session(filename: str) -> int:
    """Create a new teaching session and return its ID."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO sessions (filename, created_at) VALUES (?, ?)",
        (filename, datetime.now().isoformat())
    )
    session_id = cur.lastrowid
    conn.commit()
    conn.close()
    return session_id


def log_interaction(session_id: int, role: str, content: str) -> None:
    """Log a single message (role = 'student' | 'professor' | 'system')."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO interactions (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
        (session_id, role, content, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def get_session_history(session_id: int) -> List[Dict]:
    """Return all interactions for a session as list of dicts."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT role, content, timestamp FROM interactions WHERE session_id = ? ORDER BY id",
        (session_id,)
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_all_sessions() -> List[Dict]:
    """Return summary of all past sessions."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT s.id, s.filename, s.created_at,
               COUNT(i.id) as message_count
        FROM sessions s
        LEFT JOIN interactions i ON i.session_id = s.id
        GROUP BY s.id
        ORDER BY s.id DESC
    """)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

from sqlite3 import Connection

from app.database import get_connection


def find_user(username: str) -> dict | None:
    con = get_connection()
    try:
        row = con.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def insert_user(
    con: Connection, username: str, password_hash: str, is_staff: bool
) -> None:
    con.execute(
        "INSERT INTO users (username, password_hash, is_staff) VALUES (?, ?, ?)",
        (username, password_hash, int(is_staff)),
    )


def create_session(
    con: Connection, token_hash: str, user_id: int, csrf_token: str,
    expires_at: int, now: int,
) -> None:
    con.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
    con.execute(
        "INSERT INTO sessions VALUES (?, ?, ?, ?)",
        (token_hash, user_id, csrf_token, expires_at),
    )


def find_session(token_hash: str, now: int) -> dict | None:
    con = get_connection()
    try:
        row = con.execute(
            """
            SELECT users.id, users.username, users.is_staff,
                   sessions.csrf_token, sessions.expires_at
            FROM sessions JOIN users ON sessions.user_id = users.id
            WHERE sessions.token_hash = ? AND sessions.expires_at > ?
            """,
            (token_hash, now),
        ).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


def delete_session(con: Connection, token_hash: str) -> None:
    con.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))

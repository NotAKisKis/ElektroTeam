import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.getenv(
    "ELEKTRO_DB_PATH",
    str(Path(__file__).resolve().parent.parent / "elektromanager.sqlite3"),
))

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema.sql"

def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row

    return connection



def init_db():
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    connection = get_connection()
    try:
        connection.executescript(sql)
        connection.execute("BEGIN IMMEDIATE")
        columns = connection.execute("PRAGMA table_info(products)").fetchall()
        if not any(column["name"] == "archived" for column in columns):
            connection.execute(
                "ALTER TABLE products ADD COLUMN archived INTEGER "
                "NOT NULL DEFAULT 0 CHECK (archived IN (0, 1))"
            )
        order_columns = connection.execute("PRAGMA table_info(orders)").fetchall()
        if not any(column["name"] == "completed_at" for column in order_columns):
            connection.execute("ALTER TABLE orders ADD COLUMN completed_at TEXT")
        connection.execute(
            """
            INSERT OR IGNORE INTO order_events (order_id, completed_at, total_grosz)
            SELECT id, completed_at, total_grosz FROM orders
            WHERE status = 'completed' AND completed_at IS NOT NULL
            """
        )
        connection.commit()
    finally:
        connection.close()

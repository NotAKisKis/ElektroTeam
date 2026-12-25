import os
import sqlite3
from pathlib import Path

from event_contract import OrderCompleted

DB_PATH = Path(os.getenv("ELEKTRO_STATISTICS_DB_PATH", "statistics.sqlite3"))


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH, timeout=10)


def init_db():
    con = get_connection()
    try:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS completed_sales (
                order_id INTEGER PRIMARY KEY,
                completed_at TEXT NOT NULL,
                total_grosz INTEGER NOT NULL CHECK (total_grosz >= 0)
            ) STRICT
            """
        )
        con.commit()
    finally:
        con.close()


def record_sale(event: OrderCompleted) -> bool:
    con = get_connection()
    try:
        completed_at = event.completed_at.isoformat()
        cursor = con.execute(
            """
            INSERT INTO completed_sales (order_id, completed_at, total_grosz)
            VALUES (?, ?, ?)
            ON CONFLICT(order_id) DO NOTHING
            """,
            (event.order_id, completed_at, event.total_grosz),
        )
        created = cursor.rowcount == 1
        if not created:
            previous = con.execute(
                "SELECT completed_at, total_grosz FROM completed_sales WHERE order_id = ?",
                (event.order_id,),
            ).fetchone()
            if previous != (completed_at, event.total_grosz):
                raise ValueError("Conflicting completion event")
        con.commit()
        return created
    finally:
        con.close()


def get_report() -> dict:
    con = get_connection()
    try:
        count = revenue = 0
        for (total,) in con.execute("SELECT total_grosz FROM completed_sales"):
            count += 1
            revenue += total
        return {"completed_count": count, "revenue_grosz": revenue}
    finally:
        con.close()

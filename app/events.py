from datetime import datetime, timezone
from sqlite3 import Connection
from typing import Protocol

from app.database import get_connection
from app.services.products import write_transaction
from event_contract import OrderCompleted


class EventPublisher(Protocol):
    def publish(self, event: OrderCompleted) -> None: ...


def record_completion(con: Connection, order_id: int) -> None:
    cursor = con.execute(
        """
        INSERT INTO order_events (order_id, completed_at, total_grosz)
        SELECT id, completed_at, total_grosz FROM orders
        WHERE id = ? AND status = 'completed' AND completed_at IS NOT NULL
        """,
        (order_id,),
    )
    if cursor.rowcount != 1:
        raise RuntimeError("Completion event could not be recorded")


def pending_events(limit: int = 100) -> list[OrderCompleted]:
    con = get_connection()
    try:
        rows = con.execute(
            """
            SELECT order_id, completed_at, total_grosz FROM order_events
            WHERE published_at IS NULL ORDER BY order_id LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [
            OrderCompleted(
                event="order.completed",
                order_id=row["order_id"],
                completed_at=datetime.fromisoformat(row["completed_at"]).replace(
                    tzinfo=timezone.utc
                ),
                total_grosz=row["total_grosz"],
            )
            for row in rows
        ]
    finally:
        con.close()


def mark_published(order_id: int) -> None:
    with write_transaction() as con:
        con.execute(
            "UPDATE order_events SET published_at = CURRENT_TIMESTAMP "
            "WHERE order_id = ? AND published_at IS NULL",
            (order_id,),
        )


def publish_pending(publisher: EventPublisher) -> int:
    count = 0
    for event in pending_events():
        publisher.publish(event)
        mark_published(event.order_id)
        count += 1
    return count

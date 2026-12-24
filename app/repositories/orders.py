from sqlite3 import Connection

from app.order_schemas import OrderCreate


def find_by_request_id(con: Connection, request_id: str) -> dict | None:
    row = con.execute(
        "SELECT id, request_hash, status, total_grosz FROM orders "
        "WHERE request_id = ?",
        (request_id,),
    ).fetchone()
    return dict(row) if row is not None else None


def insert_order(
    con: Connection, order: OrderCreate, fingerprint: str, total: int
) -> int:
    cursor = con.execute(
        """
        INSERT INTO orders (
            request_id, request_hash, contact_name, contact_email,
            address, total_grosz
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            order.request_id, fingerprint, order.contact.name,
            order.contact.email, order.address, total,
        ),
    )
    if cursor.lastrowid is None:
        raise RuntimeError("Order ID was not generated")
    return cursor.lastrowid


def insert_item(con: Connection, order_id: int, item: dict) -> None:
    con.execute(
        """
        INSERT INTO order_items (
            order_id, product_id, product_name, unit_price_grosz, quantity
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            order_id, item["product_id"], item["name"],
            item["unit_price_grosz"], item["quantity"],
        ),
    )


def decrease_stock(con: Connection, product_id: int, quantity: int) -> bool:
    cursor = con.execute(
        """
        UPDATE products
        SET stock = stock - ?
        WHERE id = ? AND archived = 0 AND stock >= ?
        """,
        (quantity, product_id, quantity),
    )
    return cursor.rowcount == 1

from sqlite3 import Connection

from app.order_schemas import MAX_SQLITE_INTEGER, OrderCreate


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


def list_orders(con: Connection, status: str | None = None) -> list[dict]:
    sql = "SELECT id, created_at, completed_at, status, total_grosz FROM orders"
    if status is None:
        rows = con.execute(sql + " ORDER BY id DESC").fetchall()
    else:
        rows = con.execute(
            sql + " WHERE status = ? ORDER BY id DESC", (status,)
        ).fetchall()
    return [dict(row) for row in rows]


def find_order(con: Connection, order_id: int) -> dict | None:
    row = con.execute(
        """
        SELECT id, contact_name, contact_email, address, total_grosz,
               status, created_at, completed_at
        FROM orders WHERE id = ?
        """,
        (order_id,),
    ).fetchone()
    return dict(row) if row is not None else None


def get_order_items(con: Connection, order_id: int) -> list[dict]:
    rows = con.execute(
        """
        SELECT product_id, product_name, unit_price_grosz, quantity
        FROM order_items WHERE order_id = ? ORDER BY product_id
        """,
        (order_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def update_status(
    con: Connection, order_id: int, old_status: str, new_status: str
) -> bool:
    cursor = con.execute(
        """
        UPDATE orders
        SET status = ?,
            completed_at = CASE WHEN ? = 'completed'
                THEN CURRENT_TIMESTAMP ELSE completed_at END
        WHERE id = ? AND status = ?
        """,
        (new_status, new_status, order_id, old_status),
    )
    return cursor.rowcount == 1


def increase_stock(con: Connection, product_id: int, quantity: int) -> bool:
    # Also restore stock for archived products, without unarchiving them.
    cursor = con.execute(
        """
        UPDATE products
        SET stock = stock + ?
        WHERE id = ? AND stock <= ?
        """,
        (quantity, product_id, MAX_SQLITE_INTEGER - quantity),
    )
    return cursor.rowcount == 1

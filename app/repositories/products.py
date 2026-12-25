from sqlite3 import Connection

from app.database import get_connection
from app.schemas import ProductCreate


def get_all_products() -> list[dict]:
    con = get_connection()
    try:
        rows = con.execute("SELECT * FROM products WHERE archived = 0").fetchall()
        return [dict(row) for row in rows]
    finally:
        con.close()


def find_product_by_id(con: Connection, product_id: int) -> dict | None:
    row = con.execute(
        "SELECT * FROM products WHERE id = ? AND archived = 0", (product_id,)
    ).fetchone()
    return dict(row) if row is not None else None


def get_product_by_id(product_id: int) -> dict | None:
    con = get_connection()
    try:
        return find_product_by_id(con, product_id)
    finally:
        con.close()


def product_values(product: ProductCreate) -> tuple:
    return (
        product.name,
        product.description,
        product.price_grosz,
        product.stock,
        product.category_id,
        product.discount_type,
        product.discount_value,
        product.image_url,
    )


def insert_product(con: Connection, product: ProductCreate) -> int:
    cursor = con.execute(
        """
        INSERT INTO products (
            name, description, price_grosz, stock,
            category_id, discount_type, discount_value, image_url
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        product_values(product),
    )
    if cursor.lastrowid is None:
        raise RuntimeError("Product ID was not generated")
    return cursor.lastrowid


def update_product(
    con: Connection, product_id: int, product: ProductCreate
) -> bool:
    cursor = con.execute(
        """
        UPDATE products
        SET name = ?, description = ?, price_grosz = ?, stock = ?,
            category_id = ?, discount_type = ?, discount_value = ?,
            image_url = ?
        WHERE id = ? AND archived = 0
        """,
        (*product_values(product), product_id),
    )
    return cursor.rowcount > 0


def delete_product(con: Connection, product_id: int) -> bool:
    cursor = con.execute(
        "UPDATE products SET archived = 1 WHERE id = ? AND archived = 0", (product_id,)
    )
    return cursor.rowcount > 0

def get_archived_products() -> list[dict]:
    con = get_connection()
    try:
        rows = con.execute("SELECT * FROM products WHERE archived = 1").fetchall()
        return [dict(row) for row in rows]
    finally:
        con.close()


def restore_product(con: Connection, product_id: int) -> bool:
    cursor = con.execute(
        "UPDATE products SET archived = 0 WHERE id = ? AND archived = 1",
        (product_id,),
    )
    return cursor.rowcount > 0

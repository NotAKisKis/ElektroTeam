from app.database import get_connection

def get_all_products():
    con = get_connection()
    try:
        rows = con.execute("SELECT * FROM products").fetchall()
        products = [dict(row) for row in rows]
    finally:
        con.close()
    return products


def get_product_by_id(product_id: int):
    con = get_connection()
    
    try:
        row = con.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone()

        if row is None:
            return None

        return dict(row)
    
    finally:
        con.close()


def category_exists(con, category_id: int) -> bool:
    row = con.execute(
        "SELECT id FROM categories WHERE id = ?",
        (category_id,)
    ).fetchone()

    return row is not None
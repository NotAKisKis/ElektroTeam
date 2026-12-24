from app.database import get_connection


def get_all_categories():
    con = get_connection()
    try:
        rows = con.execute(
            "SELECT * FROM categories"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        con.close()

def category_exists(con, category_id: int) -> bool:
    row = con.execute(
        "SELECT id FROM categories WHERE id = ?",
        (category_id,)
    ).fetchone()

    return row is not None
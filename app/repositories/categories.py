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
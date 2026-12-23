from fastapi import APIRouter
from app.database import get_connection

router = APIRouter()

#список категорий
@router.get("/api/categories")
def get_categories():
    con = get_connection()
    try:
        rows = con.execute(
            "SELECT * FROM categories"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        con.close()
from fastapi import APIRouter
from app.repositories.categories import get_all_categories

router = APIRouter()

#список категорий
@router.get("/api/categories")
def get_categories():
    return get_all_categories()
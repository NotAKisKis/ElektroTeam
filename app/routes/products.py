from fastapi import APIRouter, HTTPException, Response

from app.schemas import ProductCreate
from app.services import products as service

router = APIRouter()


@router.get("/api/products")
def get_products():
    return service.get_products()


@router.get("/api/products/{id}")
def get_product_by_id(id: int):
    try:
        return service.get_product(id)
    except service.ProductNotFoundError as exc:
        raise HTTPException(404, "Product not found") from exc


@router.post("/api/products", status_code=201)
def create_product(product: ProductCreate):
    try:
        return service.create_product(product)
    except service.CategoryNotFoundError as exc:
        raise HTTPException(422, "Category not found") from exc


@router.put("/api/products/{id}")
def update_product(id: int, product: ProductCreate):
    try:
        return service.update_product(id, product)
    except service.CategoryNotFoundError as exc:
        raise HTTPException(422, "Category not found") from exc
    except service.ProductNotFoundError as exc:
        raise HTTPException(404, "Product not found") from exc


@router.delete("/api/products/{id}", status_code=204)
def delete_product(id: int):
    try:
        service.delete_product(id)
    except service.ProductNotFoundError as exc:
        raise HTTPException(404, "Product not found") from exc
    return Response(status_code=204)

from fastapi import APIRouter, Depends, HTTPException, Response

from app.schemas import ProductCreate
from app.services.auth import require_staff, require_staff_write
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


@router.post(
    "/api/products", status_code=201, dependencies=[Depends(require_staff_write)]
)
def create_product(product: ProductCreate):
    try:
        return service.create_product(product)
    except service.CategoryNotFoundError as exc:
        raise HTTPException(422, "Category not found") from exc


@router.put("/api/products/{id}", dependencies=[Depends(require_staff_write)])
def update_product(id: int, product: ProductCreate):
    try:
        return service.update_product(id, product)
    except service.CategoryNotFoundError as exc:
        raise HTTPException(422, "Category not found") from exc
    except service.ProductNotFoundError as exc:
        raise HTTPException(404, "Product not found") from exc


@router.delete(
    "/api/products/{id}", status_code=204, dependencies=[Depends(require_staff_write)]
)
def delete_product(id: int):
    try:
        service.delete_product(id)
    except service.ProductNotFoundError as exc:
        raise HTTPException(404, "Product not found") from exc
    return Response(status_code=204)


@router.get("/api/admin/products/archived", dependencies=[Depends(require_staff)])
def get_archived_products():
    return service.get_archived_products()


@router.post(
    "/api/admin/products/{id}/restore",
    dependencies=[Depends(require_staff_write)],
)
def restore_product(id: int):
    try:
        return service.restore_product(id)
    except service.ProductNotFoundError as exc:
        raise HTTPException(404, "Archived product not found") from exc

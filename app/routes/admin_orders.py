from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response

from app.order_schemas import MAX_SQLITE_INTEGER, OrderStatus, OrderStatusUpdate
from app.services import admin_orders as service
from app.services.auth import require_staff, require_staff_write

router = APIRouter(prefix="/api/admin/orders", tags=["admin orders"])
OrderId = Annotated[int, Path(ge=1, le=MAX_SQLITE_INTEGER)]


@router.get("", dependencies=[Depends(require_staff)])
def list_orders(response: Response, status: OrderStatus | None = None):
    response.headers["Cache-Control"] = "no-store"
    return service.list_orders(status)


@router.get("/{order_id}", dependencies=[Depends(require_staff)])
def get_order(order_id: OrderId, response: Response):
    try:
        detail = service.get_order(order_id)
    except service.OrderNotFoundError as exc:
        raise HTTPException(404, "Order not found") from exc
    response.headers["Cache-Control"] = "no-store"
    return detail


@router.patch("/{order_id}", dependencies=[Depends(require_staff_write)])
def change_status(order_id: OrderId, data: OrderStatusUpdate, response: Response):
    try:
        detail = service.change_status(order_id, data.status)
    except service.OrderNotFoundError as exc:
        raise HTTPException(404, "Order not found") from exc
    except service.OrderConflict as exc:
        raise HTTPException(409, exc.detail) from exc
    response.headers["Cache-Control"] = "no-store"
    return detail

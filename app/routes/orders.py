from fastapi import APIRouter, Depends, HTTPException, Response

from app.order_schemas import CartRequest, OrderCreate, OrderReceipt
from app.services import orders
from app.services.auth import require_origin

router = APIRouter(tags=["orders"])


@router.post("/api/cart/quote")
def quote_cart(cart: CartRequest):
    try:
        return orders.quote_cart(cart.items)
    except orders.CartConflict as exc:
        raise HTTPException(409, exc.detail) from exc


@router.post(
    "/api/orders",
    status_code=201,
    response_model=OrderReceipt,
    responses={200: {"model": OrderReceipt, "description": "Already accepted"}},
    dependencies=[Depends(require_origin)],
)
def create_order(order: OrderCreate, response: Response):
    try:
        receipt, created = orders.create_order(order)
    except orders.CartConflict as exc:
        raise HTTPException(409, exc.detail) from exc
    if not created:
        response.status_code = 200
    response.headers["Cache-Control"] = "no-store"
    return receipt

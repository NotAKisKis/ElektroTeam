import hashlib
import json
from sqlite3 import Connection

from app.database import get_connection
from app.order_schemas import (
    MAX_QUANTITY, MAX_SQLITE_INTEGER, CartItem, OrderCreate,
)
from app.repositories import orders as repository
from app.repositories.products import find_product_by_id
from app.services.pricing import calculate_final_price
from app.services.products import write_transaction


class CartConflict(Exception):
    def __init__(self, code: str, **details):
        super().__init__(code)
        self.detail = {"code": code, **details}


def merge_items(items: list[CartItem]) -> dict[int, int]:
    quantities: dict[int, int] = {}
    for item in items:
        product_id = item.product_id
        quantities[product_id] = quantities.get(product_id, 0) + item.quantity
        if quantities[product_id] > MAX_QUANTITY:
            raise CartConflict("quantity_limit", product_id=product_id)
    return dict(sorted(quantities.items()))


def _quote(con: Connection, quantities: dict[int, int]) -> dict:
    lines = []
    total = 0
    for product_id, quantity in quantities.items():
        product = find_product_by_id(con, product_id)
        if product is None:
            raise CartConflict("product_unavailable", product_id=product_id)
        if quantity > product["stock"]:
            raise CartConflict(
                "insufficient_stock", product_id=product_id,
                available=product["stock"], requested=quantity,
            )
        unit_price = calculate_final_price(
            product["price_grosz"],
            product["discount_type"],
            product["discount_value"],
        )
        subtotal = unit_price * quantity
        total += subtotal
        if total > MAX_SQLITE_INTEGER:
            raise CartConflict("total_too_large")
        lines.append({
            "product_id": product_id,
            "name": product["name"],
            "quantity": quantity,
            "unit_price_grosz": unit_price,
            "subtotal_grosz": subtotal,
        })
    return {"items": lines, "total_grosz": total}


def quote_cart(items: list[CartItem]) -> dict:
    quantities = merge_items(items)
    con = get_connection()
    try:
        # Keep all prices and stocks in one read snapshot.
        con.execute("BEGIN")
        return _quote(con, quantities)
    finally:
        con.close()


def request_fingerprint(order: OrderCreate, quantities: dict[int, int]) -> str:
    payload = order.model_dump(exclude={"items", "request_id"})
    payload["items"] = sorted(quantities.items())
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def create_order(order: OrderCreate) -> tuple[dict, bool]:
    quantities = merge_items(order.items)
    fingerprint = request_fingerprint(order, quantities)

    with write_transaction() as con:
        previous = repository.find_by_request_id(con, order.request_id)
        if previous is not None:
            if previous["request_hash"] != fingerprint:
                raise CartConflict("request_id_conflict")
            return {
                "order_id": previous["id"],
                "status": previous["status"],
                "total_grosz": previous["total_grosz"],
            }, False

        quote = _quote(con, quantities)
        total = quote["total_grosz"]
        if total != order.expected_total_grosz:
            raise CartConflict("price_changed", new_total_grosz=total)

        order_id = repository.insert_order(con, order, fingerprint, total)
        for item in quote["items"]:
            repository.insert_item(con, order_id, item)
            if not repository.decrease_stock(
                con, item["product_id"], item["quantity"]
            ):
                raise CartConflict(
                    "insufficient_stock", product_id=item["product_id"]
                )

        return {"order_id": order_id, "status": "new", "total_grosz": total}, True

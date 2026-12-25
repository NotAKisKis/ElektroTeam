from sqlite3 import Connection

from app.database import get_connection
from app.repositories import orders as repository
from app.events import record_completion
from app.services.products import write_transaction

TRANSITIONS = {
    "new": ("processing", "cancelled"),
    "processing": ("shipped", "cancelled"),
    "shipped": ("completed",),
    "completed": (),
    "cancelled": (),
}


class OrderNotFoundError(Exception):
    pass


class OrderConflict(Exception):
    def __init__(self, code: str, **details):
        super().__init__(code)
        self.detail = {"code": code, **details}


def _with_allowed_statuses(order: dict) -> dict:
    return {**order, "allowed_statuses": list(TRANSITIONS[order["status"]])}


def list_orders(status: str | None = None) -> list[dict]:
    con = get_connection()
    try:
        return [
            _with_allowed_statuses(row)
            for row in repository.list_orders(con, status)
        ]
    finally:
        con.close()


def _get_order_detail(con: Connection, order_id: int) -> dict:
    order = repository.find_order(con, order_id)
    if order is None:
        raise OrderNotFoundError
    items = repository.get_order_items(con, order_id)
    for item in items:
        item["subtotal_grosz"] = item["unit_price_grosz"] * item["quantity"]
    return {**_with_allowed_statuses(order), "items": items}


def get_order(order_id: int) -> dict:
    con = get_connection()
    try:
        con.execute("BEGIN")
        return _get_order_detail(con, order_id)
    finally:
        con.close()


def change_status(order_id: int, new_status: str) -> dict:
    with write_transaction() as con:
        order = repository.find_order(con, order_id)
        if order is None:
            raise OrderNotFoundError
        old_status = order["status"]
        if new_status not in TRANSITIONS[old_status]:
            raise OrderConflict(
                "invalid_status_transition", current_status=old_status,
                allowed_statuses=list(TRANSITIONS[old_status]),
            )

        if not repository.update_status(con, order_id, old_status, new_status):
            raise OrderConflict("status_changed")

        if new_status == "completed":
            record_completion(con, order_id)

        if new_status == "cancelled":
            for item in repository.get_order_items(con, order_id):
                if not repository.increase_stock(
                    con, item["product_id"], item["quantity"]
                ):
                    raise OrderConflict(
                        "stock_restore_failed", product_id=item["product_id"]
                    )

        return _get_order_detail(con, order_id)

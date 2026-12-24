from concurrent.futures import ThreadPoolExecutor
import sqlite3

import pytest

from app import database
from app.services import admin_orders as service
from app.services.auth import create_user


@pytest.fixture
def placed_order(client, product_payload):
    product = client.post("/api/products", json=product_payload).json()
    payload = {
        "contact": {"name": "Jan Testowy", "email": "jan@example.com"},
        "address": "ul. Testowa 1",
        "items": [{"product_id": product["id"], "quantity": 2}],
        "expected_total_grosz": 2 * product["final_price_grosz"],
        "request_id": "admin-test-order",
    }
    receipt = client.post("/api/orders", json=payload).json()
    return client, product, receipt, payload


def stock(product_id):
    con = database.get_connection()
    try:
        return con.execute(
            "SELECT stock FROM products WHERE id = ?", (product_id,)
        ).fetchone()[0]
    finally:
        con.close()


def change(client, order_id, status):
    return client.patch(f"/api/admin/orders/{order_id}", json={"status": status})


def test_empty_list(client):
    assert client.get("/api/admin/orders").json() == []


def test_list_summary_filter_and_sort(placed_order):
    client, _, receipt, payload = placed_order
    other = client.post(
        "/api/orders", json={**payload, "request_id": "second-order"}
    ).json()
    response = client.get("/api/admin/orders")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    rows = response.json()
    assert [row["id"] for row in rows] == [other["order_id"], receipt["order_id"]]
    assert "contact_email" not in rows[0]
    assert "request_hash" not in rows[0]
    assert rows[0]["allowed_statuses"] == ["processing", "cancelled"]
    assert change(client, other["order_id"], "processing").status_code == 200
    assert len(client.get("/api/admin/orders?status=processing").json()) == 1
    assert client.get("/api/admin/orders?status=invalid").status_code == 422


def test_detail_keeps_snapshot(placed_order, product_payload):
    client, product, receipt, payload = placed_order
    path = f"/api/admin/orders/{receipt['order_id']}"
    response = client.get(path)
    assert response.status_code == 200
    order = response.json()
    assert order["contact_name"] == payload["contact"]["name"]
    assert order["contact_email"] == payload["contact"]["email"]
    assert order["address"] == payload["address"]
    assert order["items"][0]["product_name"] == product["name"]
    assert order["items"][0]["unit_price_grosz"] == product["final_price_grosz"]
    assert order["items"][0]["subtotal_grosz"] == receipt["total_grosz"]
    assert "request_id" not in order and "request_hash" not in order
    assert client.put(
        f"/api/products/{product['id']}",
        json={**product_payload, "name": "Changed", "price_grosz": 9999},
    ).status_code == 200
    assert client.get(path).json() == order


def test_missing_order(client):
    assert client.get("/api/admin/orders/999999").status_code == 404
    assert change(client, 999999, "processing").status_code == 404
    assert client.get("/api/admin/orders/0").status_code == 422


def test_guest_denied(placed_order):
    client, _, receipt, _ = placed_order
    client.cookies.clear()
    assert client.get("/api/admin/orders").status_code == 401
    assert client.get(f"/api/admin/orders/{receipt['order_id']}").status_code == 401
    assert change(client, receipt["order_id"], "processing").status_code == 401


def test_nonstaff_denied(placed_order):
    client, _, receipt, _ = placed_order
    create_user("ordinary", "test-only-password")
    response = client.post("/api/auth/login", json={
        "username": "ordinary", "password": "test-only-password"
    })
    client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    assert client.get("/api/admin/orders").status_code == 403
    assert client.get(f"/api/admin/orders/{receipt['order_id']}").status_code == 403
    assert change(client, receipt["order_id"], "processing").status_code == 403


def test_csrf_required(placed_order):
    client, _, receipt, _ = placed_order
    del client.headers["X-CSRF-Token"]
    assert change(client, receipt["order_id"], "processing").status_code == 403
    assert client.get("/api/admin/orders").status_code == 200


def test_status_lifecycle(placed_order):
    client, product, receipt, _ = placed_order
    oid = receipt["order_id"]
    for state, allowed in [
        ("processing", ["shipped", "cancelled"]),
        ("shipped", ["completed"]),
        ("completed", []),
    ]:
        response = change(client, oid, state)
        assert response.status_code == 200
        assert response.json()["status"] == state
        assert response.json()["allowed_statuses"] == allowed
        assert bool(response.json()["completed_at"]) == (state == "completed")
    assert stock(product["id"]) == 13
    assert change(client, oid, "cancelled").status_code == 409
    assert change(client, oid, "completed").status_code == 409


@pytest.mark.parametrize("old_state,target", [
    ("new", "new"), ("new", "shipped"), ("new", "completed"),
    ("processing", "new"), ("processing", "completed"),
    ("shipped", "cancelled"), ("shipped", "processing"),
    ("completed", "processing"), ("cancelled", "new"),
])
def test_invalid_transitions(placed_order, old_state, target):
    client, product, receipt, _ = placed_order
    oid = receipt["order_id"]
    # Set the starting fixture state directly to exercise the matrix.
    with sqlite3.connect(database.DB_PATH) as con:
        con.execute("UPDATE orders SET status=? WHERE id=?", (old_state, oid))
    response = change(client, oid, target)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "invalid_status_transition"
    assert client.get(f"/api/admin/orders/{oid}").json()["status"] == old_state
    assert stock(product["id"]) == 13


def test_unknown_status(placed_order):
    client, _, receipt, _ = placed_order
    assert change(client, receipt["order_id"], "invalid").status_code == 422


@pytest.mark.parametrize("processing", [True, False])
def test_cancel_restores_stock_once(placed_order, processing):
    client, product, receipt, _ = placed_order
    oid = receipt["order_id"]
    if processing:
        assert change(client, oid, "processing").status_code == 200
    assert change(client, oid, "cancelled").status_code == 200
    assert stock(product["id"]) == 15
    assert change(client, oid, "cancelled").status_code == 409
    assert stock(product["id"]) == 15


def test_cancel_archived_product(placed_order):
    client, product, receipt, _ = placed_order
    assert client.delete(f"/api/products/{product['id']}").status_code == 204
    assert change(client, receipt["order_id"], "cancelled").status_code == 200
    assert stock(product["id"]) == 15
    assert client.get(f"/api/products/{product['id']}").status_code == 404


def test_cancel_rollback_when_stock_restore_fails(placed_order, monkeypatch):
    client, product, receipt, _ = placed_order

    def fail(*args):
        return False

    monkeypatch.setattr("app.repositories.orders.increase_stock", fail)
    response = change(client, receipt["order_id"], "cancelled")
    assert response.status_code == 409
    assert client.get(f"/api/admin/orders/{receipt['order_id']}").json()["status"] == "new"
    assert stock(product["id"]) == 13


def test_concurrent_cancel_once(placed_order):
    _, product, receipt, _ = placed_order

    def cancel(_):
        try:
            service.change_status(receipt["order_id"], "cancelled")
            return True
        except service.OrderConflict:
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(cancel, range(2)))
    assert sorted(results) == [False, True]
    assert stock(product["id"]) == 15


def test_migrate_orders_completed_at(tmp_path, monkeypatch):
    path = tmp_path / "old.sqlite3"
    monkeypatch.setattr(database, "DB_PATH", path)
    previous_schema = database.SCHEMA_PATH.read_text().replace(
        "    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,\n"
        "    completed_at TEXT\n",
        "    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP\n",
    )
    with sqlite3.connect(path) as con:
        con.executescript(previous_schema)
        con.execute(
            "INSERT INTO orders (request_id, request_hash, contact_name, "
            "contact_email, address, total_grosz) VALUES (?, ?, ?, ?, ?, ?)",
            ("old-order", "hash", "Old", "old@example.com", "Test", 100),
        )
    database.init_db()
    database.init_db()
    with sqlite3.connect(path) as con:
        assert con.execute(
            "SELECT request_id, completed_at FROM orders"
        ).fetchone() == ("old-order", None)


def test_cancel_multi_item_rollback(client, product_payload, monkeypatch):
    first = client.post("/api/products", json=product_payload).json()
    second = client.post("/api/products", json={
        **product_payload, "name": "Second"
    }).json()
    receipt = client.post("/api/orders", json={
        "contact": {"name": "Jan Testowy", "email": "jan@example.com"},
        "address": "Test address",
        "items": [
            {"product_id": first["id"], "quantity": 2},
            {"product_id": second["id"], "quantity": 2},
        ],
        "expected_total_grosz": 4 * first["final_price_grosz"],
        "request_id": "multi-restore-test",
    }).json()
    from app.repositories import orders as repository

    original = repository.increase_stock

    def fail_second(con, product_id, quantity):
        if product_id == second["id"]:
            return False
        return original(con, product_id, quantity)

    monkeypatch.setattr(repository, "increase_stock", fail_second)
    assert change(client, receipt["order_id"], "cancelled").status_code == 409
    assert stock(first["id"]) == 13
    assert stock(second["id"]) == 13
    assert client.get(
        f"/api/admin/orders/{receipt['order_id']}"
    ).json()["status"] == "new"

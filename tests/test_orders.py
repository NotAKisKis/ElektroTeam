from concurrent.futures import ThreadPoolExecutor

import pytest

from app import database
from app.order_schemas import OrderCreate
from app.repositories import orders as repository
from app.services import orders as service


@pytest.fixture
def checkout(client, product_payload):
    product = client.post("/api/products", json=product_payload).json()
    payload = {
        "contact": {"name": "Jan Testowy", "email": "jan@example.com"},
        "address": "ul. Testowa 1",
        "items": [{"product_id": product["id"], "quantity": 2}],
        "expected_total_grosz": 2 * product["final_price_grosz"],
        "request_id": "test-order-001",
    }
    return client, product, payload


def rows(table):
    # Table names come only from literal strings in these tests.
    con = database.get_connection()
    try:
        return [dict(row) for row in con.execute(f"SELECT * FROM {table}")]
    finally:
        con.close()


def make_second_product(client, product_payload, stock=15):
    return client.post(
        "/api/products", json={**product_payload, "name": "Cable", "stock": stock}
    ).json()


def assert_no_order(stock=15):
    assert rows("orders") == []
    assert rows("order_items") == []
    assert rows("products")[0]["stock"] == stock


def test_quote_merges_duplicates_and_does_not_change_stock(checkout):
    client, product, payload = checkout
    item = {"product_id": product["id"], "quantity": 1}
    response = client.post("/api/cart/quote", json={"items": [item, item]})
    assert response.status_code == 200
    quote = response.json()
    assert len(quote["items"]) == 1
    assert quote["items"][0]["quantity"] == 2
    assert quote["total_grosz"] == payload["expected_total_grosz"]
    assert_no_order()


def test_guest_creates_order_and_price_snapshot(checkout, product_payload):
    client, product, payload = checkout
    client.cookies.clear()
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 201
    receipt = response.json()
    assert set(receipt) == {"order_id", "total_grosz", "status"}
    assert receipt["status"] == "new"
    assert receipt["total_grosz"] == payload["expected_total_grosz"]
    assert rows("products")[0]["stock"] == 13
    saved = rows("order_items")[0]
    assert saved["unit_price_grosz"] == product["final_price_grosz"]
    assert saved["product_name"] == product_payload["name"]
    assert saved["quantity"] == 2
    con = database.get_connection()
    try:
        con.execute("UPDATE products SET name = 'Changed', price_grosz = 9999")
        con.commit()
    finally:
        con.close()
    assert rows("order_items")[0] == saved


@pytest.mark.parametrize("quantity", [0, -1, 1.5, True, "2", 100001])
def test_bad_quantity(checkout, quantity):
    client, product, payload = checkout
    payload["items"][0]["quantity"] = quantity
    assert client.post("/api/orders", json=payload).status_code == 422
    assert_no_order()


def test_empty_cart(checkout):
    client, _, payload = checkout
    payload["items"] = []
    assert client.post("/api/orders", json=payload).status_code == 422
    assert_no_order()


def test_invalid_contact(checkout):
    client, _, payload = checkout
    payload["contact"]["email"] = "not-an-email"
    assert client.post("/api/orders", json=payload).status_code == 422
    assert_no_order()


def test_price_change_conflict(checkout):
    client, _, payload = checkout
    payload["expected_total_grosz"] -= 1
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 409
    assert response.json()["detail"] == {
        "code": "price_changed",
        "new_total_grosz": payload["expected_total_grosz"] + 1,
    }
    assert_no_order()


def test_missing_product(checkout):
    client, _, payload = checkout
    payload["items"][0]["product_id"] = 999999
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "product_unavailable"
    assert_no_order()


def test_archived_product(checkout):
    client, product, payload = checkout
    assert client.delete(f"/api/products/{product['id']}").status_code == 204
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "product_unavailable"
    assert_no_order()


def test_second_product_insufficient_stock(checkout, product_payload):
    client, _, payload = checkout
    second = make_second_product(client, product_payload, stock=1)
    payload["items"].append({"product_id": second["id"], "quantity": 2})
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "insufficient_stock"
    assert_no_order()
    assert rows("products")[1]["stock"] == 1


def test_repeated_idempotent_request(checkout):
    client, product, payload = checkout
    first = client.post("/api/orders", json=payload)
    item = {"product_id": product["id"], "quantity": 1}
    payload["items"] = [item, item]
    second = client.post("/api/orders", json=payload)
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json() == second.json()
    assert len(rows("orders")) == 1
    assert rows("products")[0]["stock"] == 13


def test_reused_key_different_payload(checkout):
    client, _, payload = checkout
    assert client.post("/api/orders", json=payload).status_code == 201
    payload["address"] = "Different address"
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "request_id_conflict"
    assert len(rows("orders")) == 1
    assert rows("products")[0]["stock"] == 13


def test_rollback_after_first_stock_update(checkout, product_payload, monkeypatch):
    client, _, payload = checkout
    second = make_second_product(client, product_payload)
    payload["items"].append({"product_id": second["id"], "quantity": 1})
    payload["expected_total_grosz"] += second["final_price_grosz"]
    original = repository.decrease_stock

    def fail_second(con, product_id, quantity):
        if product_id == second["id"]:
            raise RuntimeError("Simulated database failure")
        return original(con, product_id, quantity)

    monkeypatch.setattr(repository, "decrease_stock", fail_second)
    with pytest.raises(RuntimeError, match="Simulated database failure"):
        service.create_order(OrderCreate(**payload))
    assert_no_order()
    assert rows("products")[1]["stock"] == 15


def test_two_buyers_last_unit(checkout):
    _, product, payload = checkout
    con = database.get_connection()
    try:
        con.execute("UPDATE products SET stock = 1")
        con.commit()
    finally:
        con.close()
    payload["items"][0]["quantity"] = 1
    payload["expected_total_grosz"] = product["final_price_grosz"]

    def submit(request_id):
        try:
            service.create_order(OrderCreate(**{**payload, "request_id": request_id}))
            return "created"
        except service.CartConflict as exc:
            return exc.detail["code"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(submit, ["buyer-1", "buyer-2"]))
    assert sorted(results) == ["created", "insufficient_stock"]
    assert len(rows("orders")) == 1
    assert rows("products")[0]["stock"] == 0


def test_concurrent_same_key(checkout):
    _, _, payload = checkout
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(
            lambda _: service.create_order(OrderCreate(**payload)), range(2)
        ))
    assert sorted(created for _, created in results) == [False, True]
    assert results[0][0] == results[1][0]
    assert len(rows("orders")) == 1
    assert rows("products")[0]["stock"] == 13


def test_zero_price_order(checkout):
    client, _, payload = checkout
    con = database.get_connection()
    try:
        con.execute("UPDATE products SET discount_value = 100")
        con.commit()
    finally:
        con.close()
    payload["expected_total_grosz"] = 0
    response = client.post("/api/orders", json=payload)
    assert response.status_code == 201
    assert response.json()["total_grosz"] == 0
    assert rows("products")[0]["stock"] == 13


def test_quote_combined_quantity_over_limit(checkout):
    client, product, _ = checkout
    item = {"product_id": product["id"], "quantity": 60000}
    response = client.post("/api/cart/quote", json={"items": [item, item]})
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "quantity_limit"
    assert_no_order()


def test_order_disallowed_origin(checkout):
    client, _, payload = checkout
    response = client.post(
        "/api/orders", json=payload,
        headers={"Origin": "https://untrusted.example"},
    )
    assert response.status_code == 403
    assert_no_order()

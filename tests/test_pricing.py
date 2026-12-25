import pytest

from app.services.pricing import calculate_final_price


@pytest.mark.parametrize(
    "price,discount_type,discount_value,expected",
    [
        (10000, "none", 0, 10000),
        (10000, "percent", 20, 8000),
        (10000, "fixed", 1500, 8500),
        (10000, "percent", 100, 0),
        (10000, "fixed", 10000, 0),
        (1, "percent", 50, 1),
        (2999, "percent", 10, 2699),
        (0, "none", 0, 0),
    ],
)
def test_final_price(price, discount_type, discount_value, expected):
    assert calculate_final_price(price, discount_type, discount_value) == expected


@pytest.mark.parametrize(
    "price,discount_type,discount_value",
    [
        (100, "percent", 101),
        (100, "fixed", 101),
        (100, "none", 1),
        (100, "percent", -1),
        (100, "unknown", 0),
        (-1, "none", 0),
    ],
)
def test_invalid_discount(price, discount_type, discount_value):
    with pytest.raises(ValueError):
        calculate_final_price(price, discount_type, discount_value)


def test_api_discount_on_create_read_update(client, product_payload):
    data = {
        **product_payload,
        "price_grosz": 10000,
        "discount_type": "percent",
        "discount_value": 20,
    }
    created = client.post("/api/products", json=data)
    assert created.status_code == 201
    product = created.json()
    assert product["price_grosz"] == 10000
    assert product["final_price_grosz"] == 8000
    assert client.get("/api/products").json() == [product]
    path = f"/api/products/{product['id']}"
    assert client.get(path).json() == product
    changed = client.put(
        path, json={**data, "discount_type": "fixed", "discount_value": 10000}
    )
    assert changed.status_code == 200
    assert changed.json()["final_price_grosz"] == 0
    assert client.get(path).json() == changed.json()
    removed = client.put(
        path, json={**data, "discount_type": "none", "discount_value": 0}
    )
    assert removed.status_code == 200
    assert removed.json()["final_price_grosz"] == 10000

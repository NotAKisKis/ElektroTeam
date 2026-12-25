import pytest

from app.repositories import products as repository
from app.schemas import ProductCreate
from app.services import products as service


def test_insert_is_rolled_back_if_read_fails(client, product_payload, monkeypatch):
    def fail(_con, _id):
        raise RuntimeError("Simulated failure before commit")

    monkeypatch.setattr(repository, "find_product_by_id", fail)
    with pytest.raises(RuntimeError, match="Simulated failure"):
        service.create_product(ProductCreate(**product_payload))
    assert client.get("/api/products").json() == []


def test_update_is_rolled_back_if_read_fails(client, product_payload, monkeypatch):
    created = service.create_product(ProductCreate(**product_payload))

    def fail(_con, _id):
        raise RuntimeError("Simulated failure before commit")

    with monkeypatch.context() as patch:
        patch.setattr(repository, "find_product_by_id", fail)
        changed = ProductCreate(**{**product_payload, "stock": 99})
        with pytest.raises(RuntimeError, match="Simulated failure"):
            service.update_product(created["id"], changed)
    assert service.get_product(created["id"]) == created

import sqlite3
from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient

from app import database, events
from app.services import admin_orders
from event_contract import OrderCompleted
from statistics_service import database as stats_db, worker
from statistics_service.main import app as stats_app


@pytest.fixture
def stats(tmp_path, monkeypatch):
    monkeypatch.setattr(stats_db, "DB_PATH", tmp_path / "statistics.sqlite3")
    stats_db.init_db()
    return stats_db


@pytest.fixture
def sale(client, product_payload):
    product = client.post("/api/products", json=product_payload).json()
    payload = {
        "contact": {"name": "Jan Testowy", "email": "jan@example.com"},
        "address": "Test address",
        "items": [{"product_id": product["id"], "quantity": 2}],
        "expected_total_grosz": product["final_price_grosz"] * 2,
        "request_id": "statistics-test",
    }
    receipt = client.post("/api/orders", json=payload).json()
    oid = receipt["order_id"]
    for state in ("processing", "shipped"):
        assert client.patch(
            f"/api/admin/orders/{oid}", json={"status": state}
        ).status_code == 200
    return client, receipt


def complete(sale):
    client, receipt = sale
    assert client.patch(
        f"/api/admin/orders/{receipt['order_id']}", json={"status": "completed"}
    ).status_code == 200


def sample_event():
    return OrderCompleted(
        event="order.completed", order_id=7,
        completed_at="2026-12-24T12:00:00Z", total_grosz=12999,
    )


def test_completion_records_event(sale):
    assert events.pending_events() == []
    complete(sale)
    _, receipt = sale
    pending = events.pending_events()
    assert len(pending) == 1
    assert pending[0].order_id == receipt["order_id"]
    assert pending[0].total_grosz == receipt["total_grosz"]
    assert set(pending[0].model_dump()) == {
        "event", "order_id", "completed_at", "total_grosz",
    }


def test_event_failure_rolls_back_completion(sale, monkeypatch):
    _, receipt = sale

    def fail(*args):
        raise RuntimeError("event insert failed")

    monkeypatch.setattr(admin_orders, "record_completion", fail)
    with pytest.raises(RuntimeError):
        admin_orders.change_status(receipt["order_id"], "completed")
    assert admin_orders.get_order(receipt["order_id"])["status"] == "shipped"
    assert events.pending_events() == []


def test_publish_failure_retains_event_then_retry(sale):
    complete(sale)
    publisher = Mock()
    publisher.publish.side_effect = OSError("broker unavailable")
    with pytest.raises(OSError):
        events.publish_pending(publisher)
    assert len(events.pending_events()) == 1
    publisher.publish.side_effect = None
    assert events.publish_pending(publisher) == 1
    assert events.pending_events() == []
    assert events.publish_pending(publisher) == 0


def test_migration_backfills_completed_orders(sale):
    complete(sale)
    with sqlite3.connect(database.DB_PATH) as con:
        con.execute("DELETE FROM order_events")
    database.init_db()
    database.init_db()
    assert len(events.pending_events()) == 1


def test_repeated_delivery_not_counted_twice(stats):
    event = sample_event()
    assert stats.record_sale(event) is True
    assert stats.record_sale(event) is False
    assert stats.get_report() == {"completed_count": 1, "revenue_grosz": 12999}


def test_conflicting_duplicate_rejected(stats):
    event = sample_event()
    stats.record_sale(event)
    with pytest.raises(ValueError):
        stats.record_sale(event.model_copy(update={"total_grosz": 1}))
    assert stats.get_report()["revenue_grosz"] == 12999


def test_worker_acks_after_recording(stats):
    channel = Mock()

    def verify_ack(**kwargs):
        assert stats.get_report()["completed_count"] == 1

    channel.basic_ack.side_effect = verify_ack
    method = Mock(delivery_tag=1)
    worker.handle_message(channel, method, None, sample_event().model_dump_json())
    channel.basic_ack.assert_called_once_with(delivery_tag=1)


def test_worker_does_not_ack_failed_db(monkeypatch):
    channel = Mock()
    monkeypatch.setattr(worker, "record_sale", Mock(side_effect=sqlite3.OperationalError()))
    with pytest.raises(sqlite3.OperationalError):
        worker.handle_message(
            channel, Mock(delivery_tag=1), None, sample_event().model_dump_json()
        )
    channel.basic_ack.assert_not_called()


def test_worker_rejects_bad_event(stats):
    channel = Mock()
    worker.handle_message(channel, Mock(delivery_tag=1), None, b"{}")
    channel.basic_nack.assert_called_once_with(delivery_tag=1, requeue=False)
    channel.basic_ack.assert_not_called()


def test_full_flow_with_fake_transport(sale, stats, monkeypatch):
    complete(sale)
    client, receipt = sale

    class FakePublisher:
        def publish(self, event):
            stats.record_sale(event)

    assert events.publish_pending(FakePublisher()) == 1
    with TestClient(stats_app) as internal:
        monkeypatch.setattr(
            httpx, "get", lambda *args, **kwargs: internal.get("/statistics")
        )
        response = client.get("/api/admin/statistics")
        assert response.status_code == 200
        assert response.json() == {
            "completed_count": 1, "revenue_grosz": receipt["total_grosz"],
        }


def test_statistics_zero_and_unavailable(client, stats, monkeypatch):
    with TestClient(stats_app) as internal:
        monkeypatch.setattr(
            httpx, "get", lambda *args, **kwargs: internal.get("/statistics")
        )
        assert client.get("/api/admin/statistics").json() == {
            "completed_count": 0, "revenue_grosz": 0,
        }
    monkeypatch.setattr(httpx, "get", Mock(side_effect=httpx.ConnectError("offline")))
    assert client.get("/api/admin/statistics").status_code == 503


def test_statistics_guest_denied(guest_client):
    assert guest_client.get("/api/admin/statistics").status_code == 401


def test_statistics_nonstaff_denied(guest_client):
    from app.services.auth import create_user

    create_user("ordinary", "test-only-password")
    assert guest_client.post("/api/auth/login", json={
        "username": "ordinary", "password": "test-only-password"
    }).status_code == 200
    assert guest_client.get("/api/admin/statistics").status_code == 403


def test_rabbit_adapter_persistent_message():
    from app.publisher import RabbitPublisher

    channel = Mock()
    RabbitPublisher(channel).publish(sample_event())
    kwargs = channel.basic_publish.call_args.kwargs
    assert kwargs["routing_key"] == "elektro.order.completed"
    assert kwargs["mandatory"] is True
    assert kwargs["properties"].delivery_mode == 2
    assert OrderCompleted.model_validate_json(kwargs["body"]) == sample_event()

import sqlite3

import pytest

from app import database
from app.services.auth import COOKIE_NAME, create_user, token_hash


def login(client, username="staff", password="test-only-password"):
    return client.post(
        "/api/auth/login", json={"username": username, "password": password}
    )


def test_login_logout_and_session(guest_client):
    create_user("staff", "test-only-password", True)
    assert guest_client.get("/api/auth/me").status_code == 401
    result = login(guest_client)
    assert result.status_code == 200
    assert "HttpOnly" in result.headers["set-cookie"]
    assert "SameSite=lax" in result.headers["set-cookie"]
    assert "password_hash" not in result.json()
    session = result.json()
    assert session["is_staff"] is True
    assert guest_client.get("/api/auth/me").json() == session
    token = guest_client.cookies[COOKIE_NAME]
    con = database.get_connection()
    try:
        assert con.execute("SELECT token_hash FROM sessions").fetchone()[0] == token_hash(token)
        assert con.execute("SELECT password_hash FROM users").fetchone()[0].startswith("$argon2id$")
    finally:
        con.close()
    assert guest_client.post("/api/auth/logout").status_code == 403
    assert guest_client.post(
        "/api/auth/logout", headers={"X-CSRF-Token": session["csrf_token"]}
    ).status_code == 204
    guest_client.cookies.set(COOKIE_NAME, token)
    assert guest_client.get("/api/auth/me").status_code == 401


@pytest.mark.parametrize("username,password", [
    ("staff", "incorrect"),
    ("unknown", "test-only-password"),
])
def test_bad_credentials(guest_client, username, password):
    create_user("staff", "test-only-password", True)
    assert login(guest_client, username, password).status_code == 401
    assert COOKIE_NAME not in guest_client.cookies


def test_expired_session(client):
    with sqlite3.connect(database.DB_PATH) as con:
        con.execute("UPDATE sessions SET expires_at = 0")
    assert client.get("/api/auth/me").status_code == 401


def test_staff_permission(guest_client):
    create_user("customer", "test-only-password")
    response = login(guest_client, "customer")
    assert response.status_code == 200
    guest_client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    assert guest_client.delete("/api/products/1").status_code == 403
    assert guest_client.get("/api/admin/products/archived").status_code == 403


def test_guest_can_read_but_cannot_write(guest_client):
    assert guest_client.get("/api/products").status_code == 200
    assert guest_client.delete("/api/products/1").status_code == 401
    assert guest_client.put("/api/products/1", json={}).status_code == 401
    assert guest_client.post("/api/products", json={}).status_code == 401


def test_wrong_csrf_and_origin(client, product_payload):
    assert client.post(
        "/api/products", json=product_payload,
        headers={"X-CSRF-Token": "invalid"},
    ).status_code == 403
    assert client.post(
        "/api/products", json=product_payload,
        headers={"Origin": "https://untrusted.example"},
    ).status_code == 403
    del client.headers["X-CSRF-Token"]
    assert client.post("/api/products", json=product_payload).status_code == 403


def test_login_origin(guest_client):
    create_user("staff", "test-only-password", True)
    assert guest_client.post(
        "/api/auth/login",
        json={"username": "staff", "password": "test-only-password"},
        headers={"Origin": "https://untrusted.example"},
    ).status_code == 403


def test_archive_and_restore(client, product_payload):
    product_payload["stock"] = 0
    created = client.post("/api/products", json=product_payload).json()
    product_id = created["id"]
    assert client.get(f"/api/products/{product_id}").status_code == 200
    assert client.delete(f"/api/products/{product_id}").status_code == 204
    assert client.get("/api/products").json() == []
    archived = client.get("/api/admin/products/archived").json()
    assert len(archived) == 1 and archived[0]["id"] == product_id
    assert archived[0]["archived"] == 1
    assert client.put(
        f"/api/products/{product_id}", json=product_payload
    ).status_code == 404
    assert client.post(
        f"/api/admin/products/{product_id}/restore"
    ).json() == created
    assert client.get("/api/admin/products/archived").json() == []


def test_migration_existing_products(tmp_path, monkeypatch):
    path = tmp_path / "old.sqlite3"
    monkeypatch.setattr(database, "DB_PATH", path)
    previous_schema = database.SCHEMA_PATH.read_text().replace(
        "    archived INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1)),\n",
        "",
    ).split("CREATE TABLE IF NOT EXISTS users")[0]
    with sqlite3.connect(path) as con:
        con.executescript(previous_schema)
        con.execute("INSERT INTO categories (name) VALUES ('Test')")
        con.execute(
            "INSERT INTO products (name, price_grosz, stock, category_id) "
            "VALUES ('Existing', 100, 1, 1)"
        )
    database.init_db()
    database.init_db()
    con = database.get_connection()
    try:
        assert tuple(con.execute(
            "SELECT name, archived FROM products"
        ).fetchone()) == ("Existing", 0)
    finally:
        con.close()


def test_relogin_revokes_previous_session(client):
    old_token = client.cookies[COOKIE_NAME]
    response = login(client)
    assert response.status_code == 200
    assert client.cookies[COOKIE_NAME] != old_token
    client.cookies.clear()
    client.cookies.set(COOKIE_NAME, old_token)
    assert client.get("/api/auth/me").status_code == 401


def test_frontend_cors_preflight(guest_client):
    response = guest_client.options(
        "/api/products",
        headers={
            "Origin": "http://127.0.0.1:5000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-csrf-token",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-credentials"] == "true"
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5000"

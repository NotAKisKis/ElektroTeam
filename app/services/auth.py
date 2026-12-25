import hashlib
import os
import secrets
import time
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException, Request

from app.repositories import auth as repository
from app.services.products import write_transaction

ALLOWED_ORIGINS = [
    origin.strip() for origin in os.getenv(
        "ELEKTRO_ALLOWED_ORIGINS",
        "http://127.0.0.1:5000,http://localhost:5000,"
        "http://127.0.0.1:8000,http://localhost:8000",
    ).split(",") if origin.strip()
]
COOKIE_NAME = "elektro_session"
COOKIE_SECURE = os.getenv("ELEKTRO_COOKIE_SECURE", "0") == "1"
SESSION_TTL = 8 * 60 * 60
hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(32))


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_user(username: str, password: str, is_staff: bool = False) -> None:
    username = username.strip()
    if not 1 <= len(username) <= 100:
        raise ValueError("Username must contain 1–100 characters")
    if not 12 <= len(password) <= 256:
        raise ValueError("Password must contain 12–256 characters")
    password_hash = hasher.hash(password)
    with write_transaction() as con:
        repository.insert_user(con, username, password_hash, is_staff)


def authenticate(username: str, password: str) -> dict:
    user = repository.find_user(username)
    try:
        hasher.verify(user["password_hash"] if user else DUMMY_HASH, password)
    except VerifyMismatchError:
        raise HTTPException(401, "Invalid username or password") from None
    if user is None:
        raise HTTPException(401, "Invalid username or password")
    return user


def start_session(user: dict, previous_token: str | None) -> str:
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    with write_transaction() as con:
        if previous_token:
            repository.delete_session(con, token_hash(previous_token))
        repository.create_session(
            con, token_hash(token), user["id"], secrets.token_urlsafe(32),
            now + SESSION_TTL, now,
        )
    return token


def end_session(token: str) -> None:
    with write_transaction() as con:
        repository.delete_session(con, token_hash(token))


def session_for_token(token: str | None) -> dict:
    session = repository.find_session(
        token_hash(token), int(time.time())
    ) if token else None
    if session is None:
        raise HTTPException(401, "Authentication required")
    session["is_staff"] = bool(session["is_staff"])
    return session


def require_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin is not None and origin not in ALLOWED_ORIGINS:
        raise HTTPException(403, "Origin not allowed")


def require_session(request: Request) -> dict:
    return session_for_token(request.cookies.get(COOKIE_NAME))


def require_staff(session: Annotated[dict, Depends(require_session)]) -> dict:
    if not session["is_staff"]:
        raise HTTPException(403, "Staff permission required")
    return session


def require_csrf(
    request: Request, session: Annotated[dict, Depends(require_session)]
) -> dict:
    require_origin(request)
    supplied = request.headers.get("X-CSRF-Token", "")
    if not secrets.compare_digest(
        supplied.encode(), session["csrf_token"].encode()
    ):
        raise HTTPException(403, "Invalid CSRF token")
    return session


def require_staff_write(
    session: Annotated[dict, Depends(require_staff)],
    csrf: Annotated[dict, Depends(require_csrf)],
) -> dict:
    return session

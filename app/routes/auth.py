from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from app.services import auth

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=256, repr=False)


@router.post("/login", dependencies=[Depends(auth.require_origin)])
def login(data: LoginRequest, request: Request, response: Response):
    user = auth.authenticate(data.username, data.password)
    token = auth.start_session(user, request.cookies.get(auth.COOKIE_NAME))
    response.set_cookie(
        auth.COOKIE_NAME, token, max_age=auth.SESSION_TTL,
        httponly=True, secure=auth.COOKIE_SECURE, samesite="lax", path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return auth.session_for_token(token)


@router.get("/me")
def me(response: Response, session: dict = Depends(auth.require_session)):
    response.headers["Cache-Control"] = "no-store"
    return session


@router.post("/logout", status_code=204, dependencies=[Depends(auth.require_csrf)])
def logout(request: Request):
    auth.end_session(request.cookies[auth.COOKIE_NAME])
    response = Response(status_code=204)
    response.delete_cookie(
        auth.COOKIE_NAME, path="/", httponly=True,
        secure=auth.COOKIE_SECURE, samesite="lax",
    )
    return response

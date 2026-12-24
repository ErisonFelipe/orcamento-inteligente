"""
Endpoints REST de login. São as únicas rotas da API que não exigem sessão.
"""

import ipaddress
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core import security
from app.db.session import get_db
from app.models import LoginFailure

router = APIRouter(prefix="/auth", tags=["auth"])

MAX_FAILURES = 5
FAILURE_WINDOW = timedelta(minutes=15)


class LoginRequest(BaseModel):
    password: Annotated[str, Field(min_length=1, max_length=256)]


class SessionStatus(BaseModel):
    authenticated: bool
    login_required: bool


def _client(request: Request) -> str:
    """
    Endereço de quem está acessando.

    O último item de X-Forwarded-For é o que o nosso proxy acrescentou; os
    anteriores podem ter sido inventados pelo visitante.
    """
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()
    raw = forwarded or (request.client.host if request.client else "")
    try:
        address = ipaddress.ip_address(raw)
    except ValueError:
        return "desconhecido"
    if address.version == 6:
        # Uma conexão IPv6 comum recebe uma rede /64 inteira de endereços.
        return str(ipaddress.ip_network(f"{address}/64", strict=False))
    return str(address)


@router.get("/session", response_model=SessionStatus, summary="Situação da sessão")
def get_session(request: Request):
    required = security.login_required()
    valid = not required or security.is_valid_session(request.cookies.get(security.COOKIE_NAME))
    return SessionStatus(authenticated=valid, login_required=required)


@router.post("/login", status_code=status.HTTP_204_NO_CONTENT, summary="Entrar")
def login(
    payload: LoginRequest, request: Request, response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> None:
    client = _client(request)
    now = datetime.now(timezone.utc)
    db.execute(delete(LoginFailure).where(LoginFailure.created_at < now - FAILURE_WINDOW))
    failures = db.scalar(select(func.count()).select_from(LoginFailure).where(LoginFailure.client == client))
    if failures >= MAX_FAILURES:
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitas tentativas. Espere 15 minutos e tente de novo.",
        )

    if not security.check_password(payload.password):
        db.add(LoginFailure(client=client, created_at=now))
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Senha incorreta.")

    db.execute(delete(LoginFailure).where(LoginFailure.client == client))
    db.commit()
    response.set_cookie(
        security.COOKIE_NAME, security.create_session(), max_age=security.SESSION_SECONDS,
        httponly=True, samesite="strict", path="/api",
        secure=request.headers.get("x-forwarded-proto") == "https",
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Sair")
def logout(response: Response) -> None:
    response.delete_cookie(security.COOKIE_NAME, path="/api")

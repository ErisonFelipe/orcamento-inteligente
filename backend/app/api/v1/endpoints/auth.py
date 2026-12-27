"""
Endpoints REST de login e cadastro. São as únicas rotas da API que não exigem sessão.
"""

import hashlib
import ipaddress
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import settings
from app.db.session import get_db
from app.models import LoginFailure, User

router = APIRouter(prefix="/auth", tags=["auth"])

# Erros por endereço com o mesmo e-mail, e por endereço ao todo.
MAX_FAILURES = 5
MAX_CLIENT_FAILURES = 20
FAILURE_WINDOW = timedelta(minutes=15)

Email = Annotated[str, StringConstraints(
    strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
)]


class LoginRequest(BaseModel):
    email: Email
    password: Annotated[str, Field(min_length=1, max_length=256)]


class RegisterRequest(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    email: Email
    password: Annotated[str, Field(min_length=security.MIN_PASSWORD, max_length=256)]
    code: Annotated[str, Field(max_length=256)] = ""


class SessionUser(BaseModel):
    name: str
    email: str


class SessionStatus(BaseModel):
    user: SessionUser | None
    # Ninguém se cadastrou ainda: a tela já abre no cadastro.
    first_access: bool
    code_required: bool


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


class _Attempts:
    """Limita as tentativas erradas de login e de cadastro."""

    def __init__(self, db: Session, request: Request, email: str):
        self.db = db
        self.now = datetime.now(timezone.utc)
        self.client = _client(request)
        # O e-mail digitado não fica legível no banco.
        self.pair = hashlib.sha256(f"{self.client} {email}".encode()).hexdigest()

    def check(self) -> None:
        self.db.execute(delete(LoginFailure).where(LoginFailure.created_at < self.now - FAILURE_WINDOW))
        self.db.commit()
        for key, limit in ((self.pair, MAX_FAILURES), (self.client, MAX_CLIENT_FAILURES)):
            count = select(func.count()).select_from(LoginFailure).where(LoginFailure.client == key)
            if self.db.scalar(count) >= limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Muitas tentativas. Espere 15 minutos e tente de novo.",
                )

    def fail(self, detail: str) -> HTTPException:
        self.db.add_all(LoginFailure(client=key, created_at=self.now) for key in (self.pair, self.client))
        self.db.commit()
        return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)

    def succeed(self) -> None:
        # Os erros do endereço continuam contando: senão, quem tem uma conta
        # entraria nela para zerar a conta de erros e seguir tentando outras.
        self.db.execute(delete(LoginFailure).where(LoginFailure.client == self.pair))
        self.db.commit()


def _start_session(request: Request, response: Response, user: User) -> None:
    response.set_cookie(
        security.COOKIE_NAME, security.create_session(user), max_age=security.SESSION_SECONDS,
        httponly=True, samesite="strict", path="/api",
        secure=request.headers.get("x-forwarded-proto") == "https",
    )


@router.get("/session", response_model=SessionStatus, summary="Situação da sessão")
def get_session(request: Request, db: Annotated[Session, Depends(get_db)]):
    user = security.session_user(db, request.cookies.get(security.COOKIE_NAME))
    return SessionStatus(
        user=user and SessionUser(name=user.name, email=user.email),
        first_access=db.scalar(select(User.id).where(User.password_hash.isnot(None)).limit(1)) is None,
        code_required=bool(settings.APP_PASSWORD),
    )


@router.post("/login", status_code=status.HTTP_204_NO_CONTENT, summary="Entrar")
def login(
    payload: LoginRequest, request: Request, response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> None:
    attempts = _Attempts(db, request, payload.email)
    attempts.check()
    user = db.scalar(select(User).where(User.email == payload.email))
    if not security.check_password(payload.password, user and user.password_hash):
        raise attempts.fail("E-mail ou senha incorretos.")
    attempts.succeed()
    _start_session(request, response, user)


@router.post("/register", status_code=status.HTTP_204_NO_CONTENT, summary="Criar conta")
def register(
    payload: RegisterRequest, request: Request, response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> None:
    attempts = _Attempts(db, request, payload.email)
    attempts.check()
    if not security.check_registration_code(payload.code):
        raise attempts.fail("Código de cadastro incorreto.")

    # Os dados de antes de existirem contas ficam com a primeira pessoa.
    user = db.scalar(select(User).where(User.password_hash.is_(None)).with_for_update()) or User()
    user.name, user.email = payload.name, payload.email
    user.password_hash = security.hash_password(payload.password)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Já existe uma conta com este e-mail.")
    attempts.succeed()
    _start_session(request, response, user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Sair")
def logout(response: Response) -> None:
    response.delete_cookie(security.COOKIE_NAME, path="/api")

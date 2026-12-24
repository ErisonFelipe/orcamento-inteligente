"""
Login de usuário único.

A senha vem de `APP_PASSWORD`. A sessão é um cookie assinado, com validade, que
o JavaScript da página não consegue ler. A chave da assinatura é derivada da
senha: trocar a senha encerra todas as sessões abertas.
"""

import hashlib
import hmac
import time
from functools import lru_cache

from fastapi import HTTPException, Request, status

from app.core.config import settings

COOKIE_NAME = "session"
SESSION_SECONDS = 30 * 24 * 60 * 60


@lru_cache
def _signing_key(password: str, salt: str) -> bytes:
    return hashlib.scrypt(password.encode(), salt=f"session:{salt}".encode(), n=2**14, r=8, p=1)


def _sign(expires: str) -> str:
    key = _signing_key(settings.APP_PASSWORD, settings.DB_PASSWORD)
    return hmac.new(key, expires.encode(), hashlib.sha256).hexdigest()


def login_required() -> bool:
    return bool(settings.APP_PASSWORD)


def check_password(password: str) -> bool:
    return hmac.compare_digest(password.encode(), settings.APP_PASSWORD.encode())


def create_session() -> str:
    expires = str(int(time.time()) + SESSION_SECONDS)
    return f"{expires}.{_sign(expires)}"


def is_valid_session(token: str | None) -> bool:
    expires, _, signature = (token or "").partition(".")
    # A assinatura é conferida antes de o conteúdo ser interpretado.
    if not hmac.compare_digest(signature.encode(), _sign(expires).encode()):
        return False
    return int(expires) > time.time()


def require_session(request: Request) -> None:
    """Dependência aplicada a todas as rotas de dados."""
    if login_required() and not is_valid_session(request.cookies.get(COOKIE_NAME)):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Entre para continuar.")

"""
Senhas e sessões.

A sessão é um cookie assinado, com validade, que o JavaScript da página não
consegue ler. A assinatura inclui a senha gravada da conta: trocar a senha
encerra as sessões abertas dessa conta.
"""

import base64
import hashlib
import hmac
import secrets
import time
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.ownership import set_current_user
from app.db.session import get_db
from app.models import User

COOKIE_NAME = "session"
SESSION_SECONDS = 30 * 24 * 60 * 60
MIN_PASSWORD = 10


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=5)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return ".".join(base64.b64encode(part).decode() for part in (salt, _scrypt(password, salt)))


# Conferida quando a conta não existe, para a resposta demorar o mesmo tempo e
# não revelar quais e-mails têm conta.
_NO_ACCOUNT = hash_password(secrets.token_hex())


def check_password(password: str, password_hash: str | None) -> bool:
    salt, expected = (base64.b64decode(part) for part in (password_hash or _NO_ACCOUNT).split("."))
    return hmac.compare_digest(_scrypt(password, salt), expected) and password_hash is not None


def check_registration_code(code: str) -> bool:
    return hmac.compare_digest(code.encode(), settings.APP_PASSWORD.encode())


@lru_cache
def _signing_key(password: str, salt: str) -> bytes:
    return hashlib.scrypt(password.encode(), salt=f"session:{salt}".encode(), n=2**14, r=8, p=1)


def _sign(user: User, expires: str) -> str:
    key = _signing_key(settings.APP_PASSWORD, settings.DB_PASSWORD)
    return hmac.new(key, f"{user.id}.{expires}.{user.password_hash}".encode(), hashlib.sha256).hexdigest()


def create_session(user: User) -> str:
    expires = str(int(time.time()) + SESSION_SECONDS)
    return f"{user.id}.{expires}.{_sign(user, expires)}"


def session_user(db: Session, token: str | None) -> User | None:
    user_id, _, rest = (token or "").partition(".")
    expires, _, signature = rest.partition(".")
    if not (user_id.isascii() and user_id.isdigit() and len(user_id) < 10):
        return None
    user = db.get(User, int(user_id))
    if user is None or user.password_hash is None:
        return None
    # A assinatura é conferida antes de a validade ser interpretada.
    if not hmac.compare_digest(signature.encode(), _sign(user, expires).encode()):
        return None
    return user if int(expires) > time.time() else None


def require_session(request: Request, db: Annotated[Session, Depends(get_db)]) -> None:
    """Dependência aplicada a todas as rotas de dados."""
    user = session_user(db, request.cookies.get(COOKIE_NAME))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Entre para continuar.")
    set_current_user(db, user.id)

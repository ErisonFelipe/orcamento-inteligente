"""
Troca a senha de uma conta, para quem esqueceu. Só funciona na máquina do app:

    docker compose exec backend python -m app.reset_password maria@exemplo.com
"""

import sys
from getpass import getpass

from sqlalchemy import select

from app.core.security import MIN_PASSWORD, hash_password
from app.db.session import SessionLocal
from app.models import User


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Uso: python -m app.reset_password EMAIL")
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == sys.argv[1].strip().lower()))
        if user is None:
            sys.exit("Não há conta com este e-mail.")
        password = getpass("Senha nova: ")
        if len(password) < MIN_PASSWORD:
            sys.exit(f"A senha precisa ter pelo menos {MIN_PASSWORD} caracteres.")
        if getpass("Repita a senha: ") != password:
            sys.exit("As senhas não são iguais.")
        user.password_hash = hash_password(password)
        db.commit()
    print("Senha trocada. Os aparelhos conectados precisarão entrar de novo.")


if __name__ == "__main__":
    main()

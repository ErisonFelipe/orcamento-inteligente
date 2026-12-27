import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import sessionmaker

from app.core import security
from app.core.config import Settings, settings
from app.db.session import get_db
from app.main import app
from app.models import User

CODE = "um-codigo-bem-longo"
PASSWORD = "uma-senha-longa"


@pytest.fixture
def visitor(engine, monkeypatch):
    """Alguém sem conta, em um app recém-instalado."""
    monkeypatch.setattr(settings, "APP_PASSWORD", CODE)

    def session():
        with sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)() as db:
            yield db

    app.dependency_overrides[get_db] = session
    yield TestClient(app)
    app.dependency_overrides.clear()


def register(client, email="ana@exemplo.com", password=PASSWORD, code=CODE, name="Ana", **headers):
    return client.post(
        "/api/v1/auth/register", json={"name": name, "email": email, "password": password, "code": code},
        headers={k.replace("_", "-"): v for k, v in headers.items()},
    )


def login(client, password=PASSWORD, email="ana@exemplo.com", **headers):
    return client.post(
        "/api/v1/auth/login", json={"email": email, "password": password},
        headers={k.replace("_", "-"): v for k, v in headers.items()},
    )


def test_todas_as_rotas_de_dados_exigem_login(visitor):
    routes = [
        (method, route.path) for route in app.routes if route.path.startswith("/api/")
        and "/auth/" not in route.path for method in route.methods
    ]
    assert len(routes) > 25
    for method, path in routes:
        for name in ("transaction_id", "category_id", "investment_id", "item_id", "account_id", "name"):
            path = path.replace(f"{{{name}}}", "1")
        assert visitor.request(method, path).status_code == 401, (method, path)


def test_cadastro_ja_entra_e_logout_encerra(visitor):
    assert visitor.get("/api/v1/auth/session").json() == {
        "user": None, "first_access": True, "code_required": True,
    }
    assert register(visitor, email=" Ana@Exemplo.com ").status_code == 204
    assert visitor.get("/api/v1/categories").status_code == 200
    assert visitor.get("/api/v1/auth/session").json() == {
        "user": {"name": "Ana", "email": "ana@exemplo.com"}, "first_access": False, "code_required": True,
    }
    visitor.post("/api/v1/auth/logout")
    assert visitor.get("/api/v1/categories").status_code == 401
    assert login(visitor, email="ANA@exemplo.com").status_code == 204
    assert visitor.get("/api/v1/categories").status_code == 200


def test_cadastro_exige_o_codigo(visitor):
    response = register(visitor, code="errado")
    assert response.status_code == 401 and "Código" in response.json()["detail"]
    assert visitor.get("/api/v1/auth/session").json()["first_access"] is True


@pytest.mark.parametrize("data", [{"email": "ana"}, {"password": "curta"}, {"name": "  "}])
def test_cadastro_invalido(visitor, data):
    assert register(visitor, **data).status_code == 422


def test_email_repetido(visitor):
    register(visitor)
    assert register(visitor, password="outra-senha-longa").status_code == 409
    assert login(visitor).status_code == 204  # a senha original não mudou


def test_senha_errada_e_conta_inexistente_dao_a_mesma_resposta(visitor):
    register(visitor)
    wrong, missing = login(visitor, "errada"), login(visitor, email="bia@exemplo.com")
    assert wrong.status_code == missing.status_code == 401
    assert wrong.json() == missing.json()


def test_primeira_pessoa_assume_os_dados_anteriores(visitor, engine):
    with sessionmaker(bind=engine)() as db:
        db.add(User(name="Dados anteriores", email=""))
        db.commit()
    assert login(visitor, "qualquer").status_code == 401
    assert visitor.get("/api/v1/auth/session").json()["first_access"] is True
    register(visitor)
    register(visitor, email="bia@exemplo.com", name="Bia")
    with sessionmaker(bind=engine)() as db:
        assert [(u.id, u.name) for u in db.query(User).order_by(User.id)] == [(1, "Ana"), (2, "Bia")]


def test_senha_nao_fica_legivel_no_banco(visitor, engine):
    register(visitor)
    with sessionmaker(bind=engine)() as db:
        assert PASSWORD not in db.query(User).one().password_hash


def test_cookie_protegido(visitor):
    cookie = register(visitor, x_forwarded_proto="https").headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "secure" in cookie


@pytest.mark.parametrize("token", [
    None, "", "abc", "1", "1.9999999999", "1.9999999999.abc", "1.9999999999.", "x.y.z", "1.9999999999.ç",
    "9.9999999999.abc", "²1.9999999999.abc", "99999999999999999999.1.a",
])
def test_sessao_forjada(db, token):
    assert security.session_user(db, token) is None


def test_sessao_expirada_ou_de_senha_antiga(db, monkeypatch):
    user = db.query(User).one()
    token = security.create_session(user)
    assert security.session_user(db, token) is user
    # A sessão de uma conta não serve para outra.
    other = User(name="Bia", email="bia@exemplo.com", password_hash=user.password_hash)
    db.add(other)
    db.commit()
    assert security.session_user(db, f"{other.id}.{token.partition('.')[2]}") is None

    now = security.time.time()
    with monkeypatch.context() as patch:
        patch.setattr(security.time, "time", lambda: now + security.SESSION_SECONDS + 1)
        assert security.session_user(db, token) is None
    user.password_hash = "outra"
    assert security.session_user(db, token) is None


def test_bloqueia_depois_de_cinco_erros(visitor):
    register(visitor)
    for _ in range(5):
        assert login(visitor, "errada", x_forwarded_for="1.1.1.1").status_code == 401
    # Nem a senha certa passa durante o bloqueio, nem inventando outro endereço.
    assert login(visitor, x_forwarded_for="1.1.1.1").status_code == 429
    assert login(visitor, x_forwarded_for="9.9.9.9, 1.1.1.1").status_code == 429
    assert login(visitor, x_forwarded_for="2.2.2.2").status_code == 204


def test_entrar_na_propria_conta_nao_zera_os_erros_do_endereco(visitor):
    register(visitor)
    for i in range(20):
        assert login(visitor, "errada", email=f"alvo{i}@exemplo.com").status_code == 401
        if i < 19:
            assert login(visitor).status_code == 204
    assert login(visitor).status_code == 429


def test_sem_codigo_em_desenvolvimento_cadastra_direto(visitor, monkeypatch):
    monkeypatch.setattr(settings, "APP_PASSWORD", "")
    assert visitor.get("/api/v1/auth/session").json()["code_required"] is False
    assert register(visitor, code="").status_code == 204


@pytest.mark.parametrize("password", ["", "curta"])
def test_producao_exige_codigo_forte(password):
    with pytest.raises(ValidationError):
        Settings(APP_ENV="production", APP_PASSWORD=password)


def test_senha_do_banco_com_caracteres_especiais():
    url = Settings(DB_PASSWORD="a@b/c:d#").database_url
    assert url.password == "a@b/c:d#" and url.host == "banco-de-teste.invalid"

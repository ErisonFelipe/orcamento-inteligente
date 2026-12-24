import pytest
from pydantic import ValidationError

from app.core import security
from app.core.config import Settings, settings
from app.main import app

PASSWORD = "uma-senha-bem-longa"


@pytest.fixture
def secured(client, monkeypatch):
    monkeypatch.setattr(settings, "APP_PASSWORD", PASSWORD)
    return client


def login(client, password=PASSWORD, **headers):
    return client.post(
        "/api/v1/auth/login", json={"password": password},
        headers={k.replace("_", "-"): v for k, v in headers.items()},
    )


def test_todas_as_rotas_de_dados_exigem_login(secured):
    routes = [
        (method, route.path) for route in app.routes if route.path.startswith("/api/")
        and "/auth/" not in route.path for method in route.methods
    ]
    assert len(routes) > 25
    for method, path in routes:
        for name in ("transaction_id", "category_id", "investment_id", "item_id", "account_id", "name"):
            path = path.replace(f"{{{name}}}", "1")
        assert secured.request(method, path).status_code == 401, (method, path)


def test_login_libera_o_acesso_e_logout_encerra(secured):
    assert secured.get("/api/v1/auth/session").json() == {"authenticated": False, "login_required": True}
    assert login(secured).status_code == 204
    assert secured.get("/api/v1/categories").status_code == 200
    assert secured.get("/api/v1/auth/session").json()["authenticated"] is True
    secured.post("/api/v1/auth/logout")
    assert secured.get("/api/v1/categories").status_code == 401


def test_cookie_protegido(secured):
    cookie = login(secured, x_forwarded_proto="https").headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "secure" in cookie


@pytest.mark.parametrize("token", ["", "abc", "9999999999.abc", "9999999999.", "x.y.z", "9999999999.ç"])
def test_sessao_forjada(secured, token):
    assert not security.is_valid_session(token)


def test_sessao_expirada(secured, monkeypatch):
    token = security.create_session()
    assert security.is_valid_session(token)
    now = security.time.time()
    monkeypatch.setattr(security.time, "time", lambda: now + security.SESSION_SECONDS + 1)
    assert not security.is_valid_session(token)


def test_trocar_a_senha_encerra_as_sessoes(secured, monkeypatch):
    token = security.create_session()
    monkeypatch.setattr(settings, "APP_PASSWORD", "outra-senha-bem-longa")
    assert not security.is_valid_session(token)


def test_bloqueia_depois_de_cinco_erros(secured):
    for _ in range(5):
        assert login(secured, "errada", x_forwarded_for="1.1.1.1").status_code == 401
    # Nem a senha certa passa durante o bloqueio, nem inventando outro endereço.
    assert login(secured, x_forwarded_for="1.1.1.1").status_code == 429
    assert login(secured, x_forwarded_for="9.9.9.9, 1.1.1.1").status_code == 429
    assert login(secured, x_forwarded_for="2.2.2.2").status_code == 204


def test_sem_senha_em_desenvolvimento_nao_pede_login(client):
    assert client.get("/api/v1/auth/session").json() == {"authenticated": True, "login_required": False}
    assert client.get("/api/v1/categories").status_code == 200


@pytest.mark.parametrize("password", ["", "curta"])
def test_producao_exige_senha_forte(password):
    with pytest.raises(ValidationError):
        Settings(APP_ENV="production", APP_PASSWORD=password)


def test_senha_do_banco_com_caracteres_especiais():
    url = Settings(DB_PASSWORD="a@b/c:d#").database_url
    assert url.password == "a@b/c:d#" and url.host == "banco-de-teste.invalid"

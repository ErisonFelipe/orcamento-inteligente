"""
Configurações centrais da aplicação.

Este módulo lê o arquivo `.env` (na raiz do backend/) usando a biblioteca
`pydantic-settings`. Toda a aplicação deve importar as configurações daqui:

    from app.core.config import settings

Nunca leia `os.getenv("...")` diretamente em outros módulos — sempre use
`settings.NOME_DA_VARIAVEL`.
"""

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    """Configurações tipadas, carregadas do arquivo .env."""

    # --- Aplicação ---
    APP_NAME: str = "Orçamento Inteligente"
    APP_ENV: str = "development"
    DEBUG: bool = True

    # Código pedido para criar uma conta. Vazio, qualquer um cria (só em desenvolvimento).
    APP_PASSWORD: str = ""

    # --- Banco de dados ---
    DB_USER: str
    DB_PASSWORD: str
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str

    # Configuração do Pydantic: onde procurar o .env e como se comportar
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    @model_validator(mode="after")
    def check_password(self):
        if self.APP_ENV != "development" and len(self.APP_PASSWORD) < 12:
            raise ValueError("Fora do desenvolvimento, APP_PASSWORD precisa ter pelo menos 12 caracteres.")
        return self

    @property
    def database_url(self) -> URL:
        """
        Monta a URL de conexão do SQLAlchemy com o PostgreSQL.

        Formato: postgresql+psycopg2://USUARIO:SENHA@HOST:PORTA/DATABASE

        O trecho "+psycopg2" diz ao SQLAlchemy qual driver usar.
        """
        # URL.create escapa os caracteres especiais da senha.
        return URL.create(
            "postgresql+psycopg2", username=self.DB_USER, password=self.DB_PASSWORD,
            host=self.DB_HOST, port=self.DB_PORT, database=self.DB_NAME,
        )


# Instância única (singleton) — importe sempre `settings`, não `Settings`.
settings = Settings()

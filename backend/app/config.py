import os
from enum import StrEnum
from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class DatabaseTarget(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


def active_target() -> DatabaseTarget:
    return DatabaseTarget(os.environ.get("BOOKING_DB_TARGET", "development"))


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="POSTGRES_",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    host: str = Field(default="127.0.0.1", min_length=1)
    port: int = Field(ge=1, le=65535)
    db: str = Field(min_length=1)
    user: str = Field(min_length=1)
    password: Annotated[SecretStr, Field(min_length=1)]

    @property
    def connection_options(self) -> dict[str, str]:
        return {}

    @property
    def url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.user,
            password=self.password.get_secret_value(),
            host=self.host,
            port=self.port,
            database=self.db,
            query=self.connection_options,
        )


class ProductionSettings(DatabaseSettings):
    host: str = Field(min_length=1)

    @property
    def connection_options(self) -> dict[str, str]:
        return {"sslmode": "require", "connect_timeout": "5"}


def load_settings(target: DatabaseTarget) -> DatabaseSettings:
    if active_target() == DatabaseTarget.TEST and target != DatabaseTarget.TEST:
        raise ValueError("A test process cannot select the development database")
    if DatabaseTarget.PRODUCTION in (target, active_target()):
        if target != active_target():
            raise ValueError(
                "Production requires matching process and database targets"
            )
        settings = ProductionSettings()
        if settings.db.endswith("_test") or settings.host in {
            "localhost",
            "127.0.0.1",
            "::1",
        }:
            raise ValueError("Expected a remote production database")
        return settings
    is_test = target == DatabaseTarget.TEST
    env_file = PROJECT_ROOT / (".env.test" if is_test else ".env")
    settings = DatabaseSettings(_env_file=env_file)
    if is_test and not (
        settings.db.endswith("_test") and settings.user.endswith("_test")
    ):
        raise ValueError("The test database name and user must end in _test")
    if not is_test and settings.db.endswith("_test"):
        raise ValueError("Development cannot select a test database")
    return settings


class JwtSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True
    )
    signing_secret: SecretStr

    @field_validator("signing_secret")
    @classmethod
    def validate_key(cls, value: SecretStr) -> SecretStr:
        key = value.get_secret_value()
        if len(key) != 64 or any(c not in "0123456789abcdefABCDEF" for c in key):
            raise ValueError(
                "JWT signing secret requires 32 bytes encoded as 64 hex digits"
            )
        return value


def jwt_settings() -> JwtSettings:
    if active_target() == DatabaseTarget.PRODUCTION:
        return JwtSettings(_env_prefix="JWT_")
    is_test = active_target() == DatabaseTarget.TEST
    return JwtSettings(
        _env_prefix="TEST_JWT_" if is_test else "JWT_",
        _env_file=PROJECT_ROOT / (".env.test" if is_test else ".env"),
    )

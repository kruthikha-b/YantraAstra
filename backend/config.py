"""
YANTRAASTRA Backend Configuration Module
Supports environment-based configuration for Development, Testing, and Production.
Defaults safely to SQLite for local development and testing, and PostgreSQL for production.
"""

import os
from datetime import timedelta
from typing import Optional


def _normalize_db_url(url: Optional[str]) -> Optional[str]:
    """Normalize PostgreSQL URLs to explicitly use the installed psycopg2 driver."""
    if not url:
        return None
    cleaned = url.strip()
    if not cleaned:
        return None
    for prefix in ("postgres://", "postgresql://", "postgresql+psycopg://"):
        if cleaned.startswith(prefix):
            return "postgresql+psycopg2://" + cleaned[len(prefix):]
    return cleaned


class BaseConfig:
    """Base configuration shared across all environments."""
    SECRET_KEY = os.getenv("SECRET_KEY", "yantraastra-production-standard-secure-secret-key-2026-minimum-32-chars")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", os.getenv("SECRET_KEY", "yantraastra-jwt-standard-secure-secret-key-2026-minimum-32-chars"))
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        seconds=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES_SECONDS", 3600 * 8))  # 8 hours default
    )
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_BYTES", 16 * 1024 * 1024))  # 16 MB max upload
    UPLOAD_EXTENSIONS = [".csv", ".json"]
    
    JSON_SORT_KEYS = False
    PROPAGATE_EXCEPTIONS = False


class DevelopmentConfig(BaseConfig):
    """Development configuration using local SQLite database."""
    DEBUG = True
    TESTING = False
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(os.getenv("DATABASE_URL")) or (
        f"sqlite:///{os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'yantraastra_dev.db'))}"
    )


class TestingConfig(BaseConfig):
    """Testing configuration using an in-memory SQLite database."""
    DEBUG = False
    TESTING = True
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(os.getenv("TEST_DATABASE_URL")) or "sqlite:///:memory:"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(seconds=3600)


class ProductionConfig(BaseConfig):
    """Production configuration supporting PostgreSQL (DATABASE_URL) or local SQLite fallback."""
    DEBUG = False
    TESTING = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(os.getenv("DATABASE_URL")) or (
        f"sqlite:///{os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'yantraastra_prod.db'))}"
    )

    @classmethod
    def init_app(cls, app):
        if cls.SECRET_KEY == "yantraastra-default-insecure-dev-key-change-in-prod":
            raise ValueError("SECRET_KEY must be overridden with a secure secret in production.")


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}

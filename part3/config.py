"""Environment-specific application settings."""

import os


class Config:
    """Settings shared by every environment.

    ``flask-jwt-extended`` signs tokens with ``JWT_SECRET_KEY`` and falls back
    to ``SECRET_KEY`` when it is not set, so the one key below covers both.
    """

    # The fallback is a development placeholder, not a secret: anyone with a
    # copy of this repository can forge a token signed with it, so a real
    # deployment must set SECRET_KEY in the environment. It is 64 characters
    # because HMAC-SHA256 wants at least 32 bytes of key (RFC 7518 §3.2).
    SECRET_KEY = os.getenv(
        'SECRET_KEY',
        'dev-only-insecure-key-replace-me-in-production-0123456789abcdef')
    DEBUG = False
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    #: Origins the browser may read API responses from. The Part 4 client is
    #: served separately, so its origin has to be named here. Comma-separated
    #: in the environment; '*' disables the restriction entirely.
    CORS_ORIGINS = os.getenv(
        'CORS_ORIGINS',
        'http://127.0.0.1:8000,http://localhost:8000'
    ).split(',')


class DevelopmentConfig(Config):
    """Local development: SQLite in a file, debug server."""

    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL', 'sqlite:///development.db')


class TestingConfig(Config):
    """Test runs: a throwaway in-memory database and cheap password hashing.

    Bcrypt's default cost is deliberately slow, which would make the suite
    take minutes; four rounds keeps the same code path at a usable speed.
    """

    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    BCRYPT_LOG_ROUNDS = 4


class ProductionConfig(Config):
    """Production: MySQL, credentials supplied through the environment."""

    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL', 'mysql+mysqlconnector://hbnb:hbnb@localhost/hbnb_prod')


config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}

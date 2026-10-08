"""
YANTRAASTRA JWT and Cryptography Utilities
Provides secure token creation and decoding with expiration checks.
"""

import time
from typing import Dict, Any, Optional
import jwt
from flask import current_app
from backend.errors.handlers import UnauthorizedError


def generate_token(user_id: int, role: str, company_id: int, expires_in_seconds: Optional[int] = None) -> str:
    """Generates an HMAC-SHA256 signed JWT for the user."""
    secret = current_app.config.get("JWT_SECRET_KEY", current_app.config["SECRET_KEY"])
    if expires_in_seconds is None:
        delta = current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES")
        expires_in_seconds = int(delta.total_seconds()) if delta else 28800

    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "user_id": user_id,
        "role": role,
        "company_id": company_id,
        "iat": now,
        "exp": now + expires_in_seconds,
    }
    token = jwt.encode(payload, secret, algorithm="HS256")
    if isinstance(token, bytes):
        token = token.decode("utf-8")
    return token


def decode_token(token: str) -> Dict[str, Any]:
    """Decodes and validates a JWT token."""
    secret = current_app.config.get("JWT_SECRET_KEY", current_app.config["SECRET_KEY"])
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Authentication token has expired.")
    except jwt.InvalidTokenError:
        raise UnauthorizedError("Invalid authentication token.")

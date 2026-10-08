"""
YANTRAASTRA Authentication and Role Authorization Middleware
Enforces strict server-side authentication and role-based access control.
"""

from functools import wraps
from typing import List, Union
from flask import request, g
from backend.utils.auth import decode_token
from backend.models.auth import User
from backend.errors.handlers import UnauthorizedError, ForbiddenError
from backend.extensions import db


def get_token_from_header() -> str:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header:
        raise UnauthorizedError("Missing Authorization header.")
    parts = auth_header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise UnauthorizedError("Authorization header must be 'Bearer <token>'.")
    return parts[1]


def require_auth(f):
    """Decorator requiring a valid JWT and an active user."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = get_token_from_header()
        payload = decode_token(token)
        user_id = payload.get("user_id")
        if not user_id:
            raise UnauthorizedError("Invalid token payload: missing user_id.")
        
        user = db.session.get(User, user_id)
        if not user:
            raise UnauthorizedError("User associated with token does not exist.")
        if not user.is_active:
            raise ForbiddenError("User account is inactive.")
            
        g.current_user = user
        return f(*args, **kwargs)
    return decorated


def require_roles(*roles: str):
    """
    Decorator requiring the authenticated user to hold one of the specified roles.
    Must be applied after or in conjunction with @require_auth.
    """
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not hasattr(g, "current_user") or g.current_user is None:
                token = get_token_from_header()
                payload = decode_token(token)
                user = db.session.get(User, payload.get("user_id"))
                if not user or not user.is_active:
                    raise UnauthorizedError("Authentication required.")
                g.current_user = user
                
            user_role = g.current_user.role.name if g.current_user.role else ""
            if user_role not in roles:
                raise ForbiddenError(f"Access forbidden: role '{user_role}' lacks required permissions.")
            return f(*args, **kwargs)
        return decorated
    return decorator

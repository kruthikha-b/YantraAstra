"""
WSGI Production Entrypoint for Gunicorn (Render, Railway, Fly.io, Docker).
"""

import os

os.environ.setdefault("APP_ENV", "production")

from backend.app import create_app

app = create_app()

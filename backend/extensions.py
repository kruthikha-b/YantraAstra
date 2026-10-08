"""
YANTRAASTRA Flask Extensions
Provides shared singleton instances for SQLAlchemy, Flask-Migrate, and other extensions.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()

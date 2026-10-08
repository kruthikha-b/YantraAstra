"""
YANTRAASTRA Application Factory
Provides create_app() to instantiate and configure the Flask REST backend.
"""

import os
from flask import Flask
from flask_cors import CORS
from backend.config import config_by_name
from backend.extensions import db, migrate
from backend.errors.handlers import register_error_handlers
from backend.routes import register_blueprints
from backend.services.auth_service import AuthService
from backend.services.ml_prediction_service import MLPredictionService


def create_app(config_name: str = None) -> Flask:
    """
    Application factory initializing configuration, extensions, routes, and error handling.
    """
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", os.getenv("APP_ENV", "development"))

    app = Flask(__name__)
    config_cls = config_by_name.get(config_name, config_by_name["default"])
    app.config.from_object(config_cls)

    # Initialize CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Initialize Database Extension & Migrations
    db.init_app(app)
    migrate.init_app(app, db)

    # Register JSON Error Handlers
    register_error_handlers(app)

    # Register API Blueprints (/api/v1/)
    register_blueprints(app, url_prefix="/api/v1")

    # Create tables and bootstrap initial state within application context
    with app.app_context():
        db.create_all()
        # Seed default roles idempotently
        AuthService.seed_roles()
        # Sync ML model versions into registry table
        try:
            MLPredictionService.sync_model_versions()
        except Exception as e:
            app.logger.warning(f"Model registry sync warning: {e}")

    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.getenv("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=True)

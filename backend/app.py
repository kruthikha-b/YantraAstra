"""
YANTRAASTRA Application Factory
Provides create_app() to instantiate and configure the Flask REST backend.
"""

import os
from flask import Flask, jsonify
from flask_cors import CORS
from backend.config import _normalize_db_url, config_by_name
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
    if config_name != "testing":
        env_db_url = _normalize_db_url(os.getenv("DATABASE_URL"))
        if env_db_url:
            app.config["SQLALCHEMY_DATABASE_URI"] = env_db_url
    if app.config.get("SQLALCHEMY_DATABASE_URI"):
        app.config["SQLALCHEMY_DATABASE_URI"] = _normalize_db_url(app.config["SQLALCHEMY_DATABASE_URI"])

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
        # Ensure schema columns exist on existing SQLite databases
        if db.engine.dialect.name == "sqlite":
            try:
                with db.engine.connect() as conn:
                    res = conn.exec_driver_sql("PRAGMA table_info(users)")
                    user_cols = [r[1] for r in res.fetchall()]
                    if "phone_number" not in user_cols:
                        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN phone_number VARCHAR(50)")
                    if "notification_preferences" not in user_cols:
                        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN notification_preferences JSON")

                    res_n = conn.exec_driver_sql("PRAGMA table_info(notifications)")
                    notif_cols = [r[1] for r in res_n.fetchall()]
                    if "is_read" not in notif_cols:
                        conn.exec_driver_sql("ALTER TABLE notifications ADD COLUMN is_read BOOLEAN DEFAULT 0")
                    if "read_at" not in notif_cols:
                        conn.exec_driver_sql("ALTER TABLE notifications ADD COLUMN read_at DATETIME")
                    if "event_type" not in notif_cols:
                        conn.exec_driver_sql("ALTER TABLE notifications ADD COLUMN event_type VARCHAR(100) DEFAULT 'ALERT_TRIGGERED'")
                    conn.commit()
            except Exception:
                pass

        # Seed default roles idempotently
        try:
            AuthService.seed_roles()
        except Exception as e:
            db.session.rollback()
            app.logger.warning(f"Role seed warning: {e}")
        # Seed default operational data if database is empty and not testing
        if not app.config.get("TESTING"):
            try:
                from backend.services.seed_service import SeedService
                SeedService.seed_all_if_empty()
            except Exception as e:
                db.session.rollback()
                app.logger.warning(f"Database seeder warning: {e}")
        # Sync ML model versions into registry table
        try:
            MLPredictionService.sync_model_versions()
        except Exception as e:
            db.session.rollback()
            app.logger.warning(f"Model registry sync warning: {e}")

    # Optionally serve compiled frontend SPA if dist exists
    frontend_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))
    if os.path.isdir(frontend_dist):
        from flask import send_from_directory
        @app.route("/", defaults={"path": ""})
        @app.route("/<path:path>")
        def serve_frontend(path):
            if path.startswith("api/"):
                return jsonify({"error": {"code": "NOT_FOUND", "message": "API endpoint not found"}}), 404
            file_path = os.path.join(frontend_dist, path)
            if path and os.path.exists(file_path):
                return send_from_directory(frontend_dist, path)
            return send_from_directory(frontend_dist, "index.html")

    return app


if __name__ == "__main__":
    app = create_app()
    port = int(os.getenv("PORT", 5001))
    is_dev = os.getenv("FLASK_ENV", os.getenv("APP_ENV", "development")) == "development"
    app.run(host="0.0.0.0", port=port, debug=is_dev)

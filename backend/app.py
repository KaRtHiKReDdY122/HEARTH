import logging
from pathlib import Path

from flask import Flask, jsonify, send_from_directory
from werkzeug.exceptions import HTTPException

from backend.config import Config
from backend.database.db import initialize_sqlite
from backend.routes.analytics import bp as analytics_bp
from backend.routes.budgets import bp as budgets_bp
from backend.routes.common import APIError
from backend.routes.goals import bp as goals_bp
from backend.routes.transactions import bp as transactions_bp


def create_app(test_config=None):
    frontend = Path(__file__).resolve().parents[1] / "frontend"
    app = Flask(__name__, static_folder=str(frontend), static_url_path="/assets")
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    logging.basicConfig(level=logging.INFO)

    if app.config["DATABASE_DRIVER"] == "sqlite":
        with app.app_context():
            initialize_sqlite()

    app.register_blueprint(transactions_bp)
    app.register_blueprint(budgets_bp)
    app.register_blueprint(goals_bp)
    app.register_blueprint(analytics_bp)

    @app.get("/")
    def index():
        return send_from_directory(frontend, "index.html")

    @app.get("/api/health")
    def health():
        from backend.database.db import query_one

        query_one("SELECT 1 AS database_connected")
        return jsonify({
            "status": "ok",
            "database": app.config["DATABASE_DRIVER"],
            "currency": app.config["CURRENCY_CODE"],
        })

    @app.errorhandler(APIError)
    def handle_api_error(error):
        return jsonify({"error": error.message}), error.status

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if isinstance(error, HTTPException):
            return jsonify({"error": error.description}), error.code
        if type(error).__name__ == "IntegrityError":
            app.logger.info("Rejected conflicting or invalid database write: %s", error)
            return jsonify({"error": "That change conflicts with existing data or a database constraint."}), 409
        app.logger.exception("Unhandled HEARTH request failure")
        return jsonify({"error": "The request could not be completed. Check the server configuration and logs."}), 500

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        host="127.0.0.1",
        port=5000,
        debug=application.config.get("DEBUG", False),
    )

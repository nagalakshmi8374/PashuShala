import os
import logging
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException
from config import get_config
from app.extensions import db, migrate
from app.utils.responses import APIError, error_response


def create_app(env_name: str | None = None) -> Flask:
    app = Flask(__name__)
    cfg = get_config(env_name)
    app.config.from_object(cfg)

    logging.basicConfig(level=getattr(logging, app.config.get("LOG_LEVEL", "INFO"), logging.INFO))
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    CORS(
        app,
        origins=app.config["CORS_ALLOWED_ORIGINS"],
        supports_credentials=True,
        allow_headers=["Content-Type", "Authorization", "X-FarmConnect-Signature"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    # Register models for SQLAlchemy / Flask-Migrate discovery
    from app import models as _models  # noqa: F401

    # Register blueprints
    from app.routes.public import public_bp
    from app.routes.auth import auth_bp
    from app.routes.profile import profile_bp
    from app.routes.categories import categories_bp
    from app.routes.listings import listings_bp
    from app.routes.buyer import buyer_bp
    from app.routes.seller import seller_bp
    from app.routes.orders import orders_bp
    from app.routes.payments import payments_bp
    from app.routes.advertisements import ads_bp
    from app.routes.communication import comm_bp
    from app.routes.feedback import feedback_bp
    from app.routes.admin import admin_bp

    for bp in (
        public_bp, auth_bp, profile_bp, categories_bp, listings_bp,
        buyer_bp, seller_bp, orders_bp, payments_bp, ads_bp,
        comm_bp, feedback_bp, admin_bp,
    ):
        app.register_blueprint(bp)

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.errorhandler(APIError)
    def handle_api_error(err: APIError):
        return error_response(err.message, err.error_code, err.status_code, err.field_errors)

    @app.errorhandler(HTTPException)
    def handle_http_error(err: HTTPException):
        return error_response(err.description or "Request error", f"HTTP_{err.code}", err.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        app.logger.exception("Unhandled error: %s", err)
        db.session.rollback()
        return error_response("An unexpected server error occurred.", "INTERNAL_ERROR", 500)

    @app.get("/")
    def root():
        return jsonify({
            "service": "FarmConnect API",
            "version": "1.0.0",
            "docs": "/api/v1/health",
            "environment": app.config.get("APP_ENV"),
        })

    return app

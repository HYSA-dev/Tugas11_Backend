import os
import logging
from flask_cors import CORS
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from app.utils.error_handlers import register_error_handlers
from app.utils.response_helper import fail_response

# 1. Inisialisasi db & jwt DULUAN di atas sebelum import routes/models agar tidak Circular Import
db = SQLAlchemy()
jwt = JWTManager()


def configure_logging():
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler("logs/app_error.log", encoding="utf-8"),
            logging.StreamHandler()
        ]
    )


def register_jwt_callbacks(jwt_manager):
    @jwt_manager.unauthorized_loader
    def missing_token_callback(reason):
        return fail_response(
            errors={"authorization": reason},
            message=f"Token otorisasi diperlukan: {reason}",
            code=401
        )

    @jwt_manager.invalid_token_loader
    def invalid_token_callback(reason):
        return fail_response(
            errors={"token": reason},
            message=f"Token JWT tidak valid: {reason}",
            code=401
        )

    @jwt_manager.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return fail_response(
            errors={"token": "Token kedaluwarsa"},
            message="Token JWT telah kedaluwarsa, silakan login ulang",
            code=401
        )


def create_app():
    # 2. Panggil configure_logging() agar folder logs & app_error.log aktif
    configure_logging()

    app = Flask(__name__)
    app.config.from_object("app.config.Config")

    db.init_app(app)
    jwt.init_app(app)
    register_jwt_callbacks(jwt)
    CORS(app)

    # 3. Pastikan model User terdaftar sebelum db.create_all() berjalan
    from app.models.user_model import User

    # 4. Import seluruh Blueprint DI DALAM create_app() setelah db & jwt siap
    from app.routes.owner_routes import owner_bp
    from app.routes.land_routes import land_bp
    from app.routes.crop_routes import crop_bp
    from app.routes.advanced_routes import advanced_bp
    from app.routes.mongo_log_routes import mongo_bp
    from app.routes.validation_routes import val_bp
    from app.routes.auth_jwt_routes import auth_bp

    app.register_blueprint(owner_bp)
    app.register_blueprint(land_bp)
    app.register_blueprint(crop_bp)
    app.register_blueprint(advanced_bp)
    app.register_blueprint(mongo_bp)
    app.register_blueprint(val_bp)
    app.register_blueprint(auth_bp)

    # 5. Aktifkan Global Error Handlers (400, 404, 405, 500) secara terpusat
    register_error_handlers(app)

    with app.app_context():
        db.create_all()

    return app
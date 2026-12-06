import datetime
import logging
from flask import jsonify, request
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from werkzeug.exceptions import HTTPException
from app.config import Config

logger = logging.getLogger("backend_error_logger")


def log_500_to_mongodb(method, path, error_type, error_message):
    """Nilai tambah: Mencatat kejadian HTTP 500 ke koleksi MongoDB system_error_logs"""
    try:
        client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=2000)
        db = client[Config.MONGO_DB_NAME]
        db["system_error_logs"].insert_one({
            "level": "ERROR",
            "http_status": 500,
            "method": method,
            "path": path,
            "error_type": error_type,
            "error_message": error_message,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
        })
    except PyMongoError:
        pass


def register_error_handlers(app):
    @app.errorhandler(400)
    def bad_request_handler(error):
        return jsonify({
            "status": "fail",
            "code": 400,
            "message": getattr(error, "description", "Permintaan tidak valid atau sintaksis JSON rusak")
        }), 400

    @app.errorhandler(404)
    def not_found_handler(error):
        return jsonify({
            "status": "error",
            "code": 404,
            "message": f"Endpoint URI '{request.path}' tidak ditemukan pada server"
        }), 404

    @app.errorhandler(405)
    def method_not_allowed_handler(error):
        return jsonify({
            "status": "error",
            "code": 405,
            "message": f"Metode HTTP '{request.method}' tidak diizinkan untuk endpoint '{request.path}'"
        }), 405

    @app.errorhandler(Exception)
    def unhandled_exception_handler(error):
        if isinstance(error, HTTPException):
            return jsonify({
                "status": "error",
                "code": error.code,
                "message": error.description
            }), error.code

        # 1. Catat stack trace lengkap ke berkas logs/app_error.log
        logger.exception(f"Unhandled Server Error pada {request.method} {request.path}: {str(error)}")

        # 2. Catat ringkasan error 500 ke MongoDB (Nilai Tambah)
        log_500_to_mongodb(
            method=request.method,
            path=request.path,
            error_type=type(error).__name__,
            error_message=str(error)
        )

        # 3. Kembalikan respons JSON aman tanpa membocorkan stack trace ke klien
        return jsonify({
            "status": "error",
            "code": 500,
            "message": "Terjadi kesalahan internal pada server. Silakan hubungi administrator."
        }), 500
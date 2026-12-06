import datetime

from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app.config import Config
from app.routes.auth_jwt_routes import role_required
from app.schemas.farm_schemas import FarmLogSchema
from app.utils.response_helper import (
    error_response,
    fail_response,
    parse_json_body,
    success_response,
)

mongo_bp = Blueprint('mongo_logs', __name__, url_prefix='/api/v1/farm/logs')

client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=5000)
db = client[Config.MONGO_DB_NAME]
log_collection = db['farm_activity_logs']

log_schema = FarmLogSchema()
log_update_schema = FarmLogSchema(partial=True)


@mongo_bp.route('', methods=['GET'])
@jwt_required()
def get_all_logs():
    logs = list(log_collection.find().sort("timestamp", -1).limit(20))
    for log in logs:
        log['_id'] = str(log['_id'])

    return success_response(
        data={"total": len(logs), "items": logs},
        message="Berhasil mengambil daftar log aktivitas pertanian",
        code=200
    )


@mongo_bp.route('/<string:log_id>', methods=['GET'])
@jwt_required()
def get_log_by_id(log_id):
    try:
        log = log_collection.find_one({"_id": ObjectId(log_id)})
        if not log:
            return fail_response(errors={"message": "Dokumen log tidak ditemukan"}, code=404)

        log['_id'] = str(log['_id'])
        return success_response(data=log, message="Detail dokumen log ditemukan", code=200)
    except InvalidId:
        return fail_response(
            errors={"log_id": "Format ObjectId tidak valid (harus 24 karakter heksadesimal)"},
            code=400
        )


@mongo_bp.route('', methods=['POST'])
@jwt_required()
@role_required('admin')
def create_log():
    raw_data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    try:
        validated_data = log_schema.load(raw_data)
    except ValidationError as err:
        return fail_response(errors=err.messages, message="Validasi log aktivitas gagal", code=422)

    log_document = {
        **validated_data,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }

    result = log_collection.insert_one(log_document)
    log_document['_id'] = str(result.inserted_id)

    return success_response(
        data=log_document,
        message="Log aktivitas pertanian berhasil disimpan ke MongoDB",
        code=201
    )


@mongo_bp.route('/<string:log_id>', methods=['PUT'])
@jwt_required()
@role_required('admin')
def update_log(log_id):
    raw_data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    if not raw_data:
        return fail_response(errors={"body": "Request body JSON tidak boleh kosong"}, code=422)

    try:
        validated_data = log_update_schema.load(raw_data)
    except ValidationError as err:
        return fail_response(errors=err.messages, message="Validasi pembaruan log gagal", code=422)

    if not validated_data:
        return fail_response(errors={"fields": "Tidak ada field valid untuk diperbarui"}, code=422)

    validated_data["updated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()

    try:
        res = log_collection.update_one(
            {"_id": ObjectId(log_id)},
            {"$set": validated_data}
        )
        if res.matched_count == 0:
            return fail_response(errors={"message": "Dokumen log tidak ditemukan"}, code=404)

        return success_response(message="Dokumen log pertanian berhasil diperbarui", code=200)
    except InvalidId:
        return fail_response(
            errors={"log_id": "Format ObjectId tidak valid (harus 24 karakter heksadesimal)"},
            code=400
        )


@mongo_bp.route('/<string:log_id>', methods=['DELETE'])
@jwt_required()
@role_required('admin')
def delete_log(log_id):
    try:
        res = log_collection.delete_one({"_id": ObjectId(log_id)})
        if res.deleted_count == 0:
            return fail_response(errors={"message": "Dokumen log tidak ditemukan"}, code=404)

        return success_response(message="Dokumen log pertanian berhasil dihapus", code=200)
    except InvalidId:
        return fail_response(
            errors={"log_id": "Format ObjectId tidak valid (harus 24 karakter heksadesimal)"},
            code=400
        )
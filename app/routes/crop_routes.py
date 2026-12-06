from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from app.services.crop_service import CropService
from app.schemas.farm_schemas import CropSchema
from app.routes.auth_jwt_routes import role_required
from app.utils.response_helper import success_response, fail_response, parse_json_body

crop_bp = Blueprint("crops", __name__, url_prefix="/api/v1/farm")
crop_schema = CropSchema()
crop_update_schema = CropSchema(partial=True)


@crop_bp.route("/crops", methods=["GET"])
@jwt_required()
def get_crops():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 5, type=int)
    search = request.args.get('search', '', type=str)

    result = CropService.get_paginated_crops(page, per_page, search)
    return success_response(
        data={"items": result["items"], "pagination": result["pagination"]},
        message="Berhasil mengambil data tanaman",
        code=200
    )


@crop_bp.route("/crops", methods=["POST"])
@jwt_required()
@role_required("admin")
def create_crop():
    raw_data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    try:
        validated_data = crop_schema.load(raw_data)
    except ValidationError as err:
        return fail_response(errors=err.messages, message="Validasi data tanaman gagal", code=422)

    result, _ = CropService.create_crop(validated_data)
    return success_response(
        data={"id": result.id, "name": result.name, "season": result.season, "land_id": result.land_id},
        message="Data tanaman berhasil ditambahkan",
        code=201
    )


@crop_bp.route("/crops/<int:crop_id>", methods=["PUT"])
@jwt_required()
@role_required("admin")
def update_crop(crop_id):
    raw_data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    if not raw_data:
        return fail_response(errors={"body": "Minimal satu field harus diisi untuk pembaruan"}, code=422)

    try:
        validated_data = crop_update_schema.load(raw_data)
    except ValidationError as err:
        return fail_response(errors=err.messages, message="Validasi pembaruan tanaman gagal", code=422)

    result, status_code = CropService.update_crop(crop_id, validated_data)
    if status_code == 404:
        return fail_response(errors={"crop_id": "Data tanaman tidak ditemukan"}, code=404)

    return success_response(
        data={"id": result.id, "name": result.name, "season": result.season, "land_id": result.land_id},
        message="Data tanaman berhasil diperbarui",
        code=200
    )


@crop_bp.route("/crops/<int:id>", methods=["DELETE"])
@jwt_required()
@role_required("admin")
def delete_crop(id):
    crop = CropService.delete_crop(id)
    if not crop:
        return fail_response(errors={"message": "Data tanaman tidak ditemukan"}, code=404)
    return success_response(message="Data tanaman berhasil dihapus", code=200)
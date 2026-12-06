from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from app.services.land_service import LandService
from app.schemas.farm_schemas import LandSchema
from app.routes.auth_jwt_routes import role_required
from app.utils.response_helper import success_response, fail_response, parse_json_body

land_bp = Blueprint("lands", __name__, url_prefix="/api/v1/farm")
land_schema = LandSchema()
land_update_schema = LandSchema(partial=True)


@land_bp.route("/lands", methods=["GET"])
@jwt_required()
def get_lands():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 5, type=int)
    search = request.args.get('search', '', type=str)

    result = LandService.get_paginated_lands(page, per_page, search)
    return success_response(
        data={"items": result["items"], "pagination": result["pagination"]},
        message="Berhasil mengambil data lahan",
        code=200
    )


@land_bp.route("/lands", methods=["POST"])
@jwt_required()
@role_required("admin")
def create_land():
    raw_data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    try:
        validated_data = land_schema.load(raw_data)
    except ValidationError as err:
        return fail_response(errors=err.messages, message="Validasi data lahan gagal", code=422)

    result, _ = LandService.create_land(validated_data)
    return success_response(
        data={"id": result.id, "name": result.name, "area": result.area, "owner_id": result.owner_id},
        message="Data lahan berhasil ditambahkan",
        code=201
    )


@land_bp.route("/lands/<int:land_id>", methods=["PUT"])
@jwt_required()
@role_required("admin")
def update_land(land_id):
    raw_data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    if not raw_data:
        return fail_response(errors={"body": "Minimal satu field harus diisi untuk pembaruan"}, code=422)

    try:
        validated_data = land_update_schema.load(raw_data)
    except ValidationError as err:
        return fail_response(errors=err.messages, message="Validasi pembaruan lahan gagal", code=422)

    result, status_code = LandService.update_land(land_id, validated_data)
    if status_code == 404:
        return fail_response(errors={"land_id": "Data lahan tidak ditemukan"}, code=404)

    return success_response(
        data={"id": result.id, "name": result.name, "area": result.area, "owner_id": result.owner_id},
        message="Data lahan berhasil diperbarui",
        code=200
    )


@land_bp.route("/lands/<int:id>", methods=["DELETE"])
@jwt_required()
@role_required("admin")
def delete_land(id):
    land = LandService.delete_land(id)
    if not land:
        return fail_response(errors={"message": "Data lahan tidak ditemukan"}, code=404)
    return success_response(message="Data lahan berhasil dihapus", code=200)
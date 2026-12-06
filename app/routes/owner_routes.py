from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from app.services.owner_service import OwnerService
from app.schemas.farm_schemas import OwnerSchema
from app.routes.auth_jwt_routes import role_required
from app.utils.response_helper import success_response, fail_response, parse_json_body

owner_bp = Blueprint("owners", __name__, url_prefix="/api/v1/farm")
owner_schema = OwnerSchema()
owner_update_schema = OwnerSchema(partial=True)


@owner_bp.route("/owners", methods=["GET"])
@jwt_required()
def get_owners():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 5, type=int)
    search = request.args.get('search', '', type=str)

    result = OwnerService.get_paginated_owners(page, per_page, search)
    return success_response(
        data={"items": result["items"], "pagination": result["pagination"]},
        message="Berhasil mengambil data pemilik",
        code=200
    )


@owner_bp.route("/owners", methods=["POST"])
@jwt_required()
@role_required("admin")
def create_owner():
    raw_data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    try:
        validated_data = owner_schema.load(raw_data)
    except ValidationError as err:
        return fail_response(errors=err.messages, message="Validasi data pemilik gagal", code=422)

    result, _ = OwnerService.create_owner(validated_data)
    return success_response(
        data={"id": result.id, "name": result.name, "contact": result.contact},
        message="Data pemilik berhasil ditambahkan",
        code=201
    )


@owner_bp.route("/owners/<int:owner_id>", methods=["PUT"])
@jwt_required()
@role_required("admin")
def update_owner(owner_id):
    raw_data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    if not raw_data:
        return fail_response(errors={"body": "Minimal satu field harus diisi untuk pembaruan"}, code=422)

    try:
        validated_data = owner_update_schema.load(raw_data)
    except ValidationError as err:
        return fail_response(errors=err.messages, message="Validasi pembaruan pemilik gagal", code=422)

    result, status_code = OwnerService.update_owner(owner_id, validated_data)
    if status_code == 404:
        return fail_response(errors={"owner_id": "Data pemilik tidak ditemukan"}, code=404)

    return success_response(
        data={"id": result.id, "name": result.name, "contact": result.contact},
        message="Data pemilik berhasil diperbarui",
        code=200
    )


@owner_bp.route("/owners/<int:id>", methods=["DELETE"])
@jwt_required()
@role_required("admin")
def delete_owner(id):
    owner = OwnerService.delete_owner(id)
    if not owner:
        return fail_response(errors={"message": "Data pemilik tidak ditemukan"}, code=404)
    return success_response(message="Data pemilik berhasil dihapus", code=200)
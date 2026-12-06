from flask import Blueprint
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from pymongo.errors import PyMongoError
from app import db
from app.models.owner import Owner
from app.models.land import Land
from app.routes.auth_jwt_routes import role_required
from app.routes.mongo_log_routes import log_collection
from app.schemas.farm_schemas import OwnerWithLandSchema
from app.utils.response_helper import success_response, fail_response, error_response, parse_json_body
import datetime

advanced_bp = Blueprint('advanced_api', __name__, url_prefix='/api/v1/farm/advanced')
owner_with_land_schema = OwnerWithLandSchema()


def record_audit_log(action, status, metadata):
    try:
        log_collection.insert_one({
            "actor": "SYSTEM_TRANSACTION",
            "action": action,
            "metadata": {"transaction_status": status, **metadata},
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
        })
    except PyMongoError:
        pass


@advanced_bp.route('/owner-with-land', methods=['POST'])
@jwt_required()
@role_required('admin')
def create_owner_with_land_transaction():
    raw_data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    try:
        data = owner_with_land_schema.load(raw_data)
    except ValidationError as err:
        return fail_response(errors=err.messages, message="Validasi transaksi owner & land gagal", code=422)

    try:
        new_owner = Owner(name=data["owner_name"], contact=data["contact"])
        db.session.add(new_owner)
        db.session.flush()

        new_land = Land(name=data["land_name"], area=data["area"], owner_id=new_owner.id)
        db.session.add(new_land)
        db.session.commit()

        record_audit_log(
            action="TRANSACTION_OWNER_WITH_LAND",
            status="COMMITTED",
            metadata={
                "owner_id": new_owner.id,
                "owner_name": new_owner.name,
                "land_id": new_land.id,
                "land_name": new_land.name,
                "area_hectare": new_land.area
            }
        )

        return success_response(
            data={
                "owner": {"id": new_owner.id, "name": new_owner.name},
                "land": {"id": new_land.id, "name": new_land.name, "area": new_land.area}
            },
            message="Transaksi berhasil: Pemilik dan Lahan baru berhasil disimpan",
            code=201
        )
    except SQLAlchemyError as e:
        db.session.rollback()
        record_audit_log(
            action="TRANSACTION_OWNER_WITH_LAND",
            status="ROLLBACK",
            metadata={"reason": str(e), "attempted_payload": data}
        )
        return error_response(message=f"Transaksi dibatalkan (Rollback): {str(e)}", code=500)


@advanced_bp.route('/simulate-error-500', methods=['GET'])
def simulate_internal_server_error():
    """Endpoint khusus pengujian Global Error Handler 500, app_error.log, & MongoDB system_error_logs"""
    _ = 100 / 0
    return success_response(message="Tidak akan pernah tercapai")
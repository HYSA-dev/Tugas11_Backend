import datetime
from functools import wraps
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, get_jwt
from marshmallow import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.models.user_model import User
from app.schemas.user_schema import UserRegisterSchema, UserLoginSchema
from app.utils.response_helper import parse_json_body, success_response, fail_response, error_response

auth_bp = Blueprint('auth_jwt', __name__, url_prefix='/api/v1/auth')

register_schema = UserRegisterSchema()
login_schema = UserLoginSchema()


# Helper pencatat aktivitas login ke MongoDB (Nilai Tambah Tugas Terstruktur 7)
def _write_auth_audit(username, status, reason):
    try:
        from app.routes.mongo_log_routes import log_collection
        audit_col = log_collection.database["auth_audit_logs"]
        audit_col.insert_one({
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "event": "USER_LOGIN",
            "username": username,
            "status": status,
            "reason": reason,
            "ip_address": request.remote_addr
        })
    except Exception:
        pass


# Custom Decorator Multi-Role: Role-Based Access Control (RBAC)
def role_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            user_role = claims.get("role")
            if user_role not in allowed_roles:
                return fail_response(
                    errors={"authorization": f"Peran '{user_role}' tidak memiliki izin akses."},
                    message=f"Akses ditolak: Memerlukan hak akses {list(allowed_roles)}",
                    code=403
                )
            return fn(*args, **kwargs)
        return wrapper
    return decorator


# 1. REGISTER: Pendaftaran Akun Baru ke MySQL dengan Validasi Marshmallow
@auth_bp.route('/register', methods=['POST'])
def register():
    raw_data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    try:
        valid_data = register_schema.load(raw_data)
    except ValidationError as err:
        return fail_response(errors=err.messages, message="Validasi registrasi gagal", code=422)

    if User.query.filter((User.username == valid_data['username']) | (User.email == valid_data['email'])).first():
        return fail_response(
            errors={"account": "Username atau email sudah terdaftar"},
            message="Akun sudah ada",
            code=409
        )

    try:
        new_user = User(
            username=valid_data['username'],
            email=valid_data['email'],
            role=valid_data['role']
        )
        new_user.set_password(valid_data['password'])
        db.session.add(new_user)
        db.session.commit()

        return success_response(
            data=new_user.to_dict(),
            message="Registrasi akun berhasil",
            code=201
        )
    except SQLAlchemyError as e:
        db.session.rollback()
        return error_response(message=f"Gagal menyimpan akun: {str(e)}", code=500)


# 2. LOGIN: Verifikasi Kredensial & Penerbitan JWT Bearer Token
@auth_bp.route('/login', methods=['POST'])
def login():
    raw_data, err_resp = parse_json_body()
    if err_resp:
        return err_resp

    try:
        valid_data = login_schema.load(raw_data)
    except ValidationError as err:
        return fail_response(errors=err.messages, message="Validasi login gagal", code=422)

    user = User.query.filter_by(username=valid_data['username']).first()
    if not user or not user.check_password(valid_data['password']):
        _write_auth_audit(valid_data['username'], "FAILED", "Username tidak ditemukan atau password salah")
        return fail_response(
            errors={"credentials": "Username atau password tidak sesuai"},
            message="Kredensial username atau password salah",
            code=401
        )

    additional_claims = {"username": user.username, "role": user.role}
    access_token = create_access_token(
        identity=str(user.id),
        additional_claims=additional_claims
    )

    _write_auth_audit(user.username, "SUCCESS", f"Login berhasil sebagai role '{user.role}'")

    return jsonify({
        "status": "success",
        "message": "Login berhasil",
        "access_token": access_token,
        "token_type": "Bearer",
        "user": user.to_dict()
    }), 200


# 3. PROFILE: Endpoint Terproteksi untuk Semua Pengguna Terautentikasi (User & Admin)
@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def user_profile():
    user_id = get_jwt_identity()
    claims = get_jwt()
    return success_response(
        data={
            "user_id": user_id,
            "username": claims.get("username"),
            "role": claims.get("role")
        },
        message="Profil pengguna terautentikasi",
        code=200
    )


# 4. ADMIN PANEL: Endpoint Terproteksi Khusus Role 'admin'
@auth_bp.route('/admin-only', methods=['GET', 'POST'])
@jwt_required()
@role_required('admin')
def admin_dashboard():
    return success_response(
        data={"role": "admin"},
        message="Selamat datang di Panel Kontrol Administrator",
        code=200
    )
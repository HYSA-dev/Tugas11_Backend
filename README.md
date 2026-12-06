# LAPORAN TUGAS TERSTRUKTUR 7
## Pengamanan RESTful API Farm Management System Menggunakan Autentikasi Stateless JWT (RFC 7519), Persistence User MySQL, dan Otorisasi Role-Based Access Control (RBAC)

* **Nama:** Galing Surya Nuralif Alamsya
* **NIM:** 1125102206
* **Program Studi:** S1 Teknik Informatika — STIKOM PGRI Banyuwangi

---

## 1. Pendahuluan & Arsitektur Keamanan
Pada Tugas Terstruktur 7 ini, sistem backend **Farm Management System** yang sebelumnya menerapkan arsitektur *Polyglot Persistence* (**MySQL** via SQLAlchemy untuk data master `owners`, `lands`, `crops`, serta **MongoDB** via PyMongo untuk audit log aktivitas dan log galat sistem) ditingkatkan dengan lapisan keamanan autentikasi dan otorisasi modern:

1. **Autentikasi Stateless JWT (`Flask-JWT-Extended`):** Server tidak menyimpan status sesi login di memori RAM, melainkan menerbitkan token mandiri berformat `Header.Payload.Signature` yang dikirim klien pada setiap permintaan melalui header `Authorization: Bearer <token>`.
2. **Persistence User & Password Hashing (`Werkzeug Security`):** Akun pengguna disimpan secara permanen pada tabel `users` di database MySQL `db_uts_backend`. Password tidak pernah disimpan dalam teks asli, melainkan di-hash satu arah menggunakan `generate_password_hash()` (PBKDF2-HMAC-SHA256 + *salt*) dan divalidasi dengan `check_password_hash()`.
3. **Validasi Skema Deklaratif (`Marshmallow`):** Seluruh input pendaftaran (`/register`) dan masuk (`/login`) divalidasi menggunakan `UserRegisterSchema` dan `UserLoginSchema` sebelum menyentuh basis data.
4. **Otorisasi Multi-Peran (`@role_required`):** Seluruh operasi baca (`GET`) dapat diakses oleh pengguna terautentikasi berstatus `user` maupun `admin` (`@jwt_required()`), sedangkan seluruh operasi mutasi data (`POST`, `PUT`, `DELETE`) pada modul MySQL (`owners`, `lands`, `crops`, `advanced`) maupun modul MongoDB (`logs`) dikunci khusus untuk peran `admin` menggunakan decorator `@role_required('admin')`.
5. **Custom JWT Error Loaders & Audit Log Login MongoDB:** Seluruh galat autentikasi (tanpa token, token invalid, atau kedaluwarsa) mengembalikan format JSON terstandar dengan kode status HTTP `401 Unauthorized`, serta setiap upaya login berhasil (`SUCCESS`) maupun gagal (`FAILED`) otomatis dicatat ke koleksi `auth_audit_logs` pada MongoDB.

---

## 2. Implementasi Kode Inti

### A. Model Pengguna Persisten MySQL (`app/models/user_model.py`)
```python
import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(30), nullable=False, unique=True)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')
    created_at = db.Column(db.DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role
        }
```

### B. Decorator RBAC & Audit Log Login (`app/routes/auth_jwt_routes.py`)
```python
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
```

### C. Penerapan Proteksi CRUD Lintas Modul (`@jwt_required` & `@role_required('admin')`)
```python
@owner_bp.route("/owners", methods=["GET"])
@jwt_required()
def get_owners():
    # Diizinkan untuk role 'user' dan 'admin'
    ...

@owner_bp.route("/owners", methods=["POST"])
@jwt_required()
@role_required("admin")
def create_owner():
    # Dikunci khusus untuk role 'admin' (HTTP 403 bagi role 'user')
    ...
```

---

## 3. Matriks Hasil Pengujian Keamanan & Dokumentasi

| No | Skenario Pengujian | Method & Endpoint | Status HTTP | Hasil & Analisis | File Bukti |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Registrasi akun operasional (`petani_bwi`) | `POST /api/v1/auth/register` | `201 Created` | Akun tersimpan di MySQL dengan role default `user` dan password ter-hash. | `01_register_User.png` |
| 2 | Registrasi akun administrator (`admin_farm`) | `POST /api/v1/auth/register` | `201 Created` | Akun administrator tersimpan di MySQL dengan role `admin`. | `02_register_Admin.png` |
| 3 | Login kredensial valid | `POST /api/v1/auth/login` | `200 OK` | Server menerbitkan `access_token` JWT memuat klaim `username` dan `role`. | `03_login.png` |
| 4 | Akses tanpa token / token tidak valid | `GET /api/v1/farm/owners` | `401 Unauthorized` | Ditolak oleh `JWTManager` error loader dengan respons JSON standar. | `04_no_token_401.png` |
| 5 | Akun `user` mencoba operasi mutasi data | `POST /api/v1/farm/owners` | `403 Forbidden` | Token valid terautentikasi, namun otorisasi ditolak `@role_required('admin')`. | `05_user_forbidden_403.png` |
| 6 | Akun `admin` mengeksekusi CRUD MySQL | `POST /api/v1/farm/owners` | `201 Created` | Administrator memiliki izin penuh menambah data pemilik lahan ke MySQL. | `06_admin_crud_201_mysql.png` |
| 7 | Akun `admin` mengeksekusi CRUD MongoDB | `POST /api/v1/farm/logs` | `201 Created` | Administrator berhasil menyimpan dokumen log aktivitas ke MongoDB. | `07_admin_crud_201_mongodb.png` |
| 8 | Verifikasi audit log autentikasi | MongoDB `auth_audit_logs` | `Recorded` | Seluruh riwayat login pengguna terekam otomatis beserta timestamp dan IP. | `08_mongodb_auth_audit_logs.png` |

### Tangkapan Layar Pengujian

#### 1. Register Akun `user` (`201 Created`)
![Register User](screenshots/01_register_User.png)

#### 2. Register Akun `admin` (`201 Created`)
![Register Admin](screenshots/02_register_Admin.png)

#### 3. Login & Penerbitan JWT Bearer Token (`200 OK`)
![Login JWT](screenshots/03_login.png)

#### 4. Akses Tanpa Token / Token Tidak Valid (`401 Unauthorized`)
![Unauthorized 401](screenshots/04_no_token_401.png)

#### 5. Akun `user` Mengakses Endpoint Admin (`403 Forbidden`)
![User Forbidden 403](screenshots/05_user_forbidden_403.png)

#### 6. Akun `admin` Sukses Eksekusi CRUD MySQL (`201 Created`)
![Admin CRUD MySQL](screenshots/06_admin_crud_201_mysql.png)

#### 7. Akun `admin` Sukses Eksekusi CRUD MongoDB (`201 Created`)
![Admin CRUD MongoDB](screenshots/07_admin_crud_201_mongodb.png)

#### 8. Audit Log Aktivitas Login pada MongoDB (`auth_audit_logs`)
![MongoDB Auth Audit Logs](screenshots/08_mongodb_auth_audit_logs.png)

---

## 4. Kesimpulan & Tautan Repositori GitHub
Implementasi autentikasi stateless berbasis JWT dan otorisasi RBAC berhasil memisahkan tanggung jawab verifikasi identitas (`401 Unauthorized`) dengan pembatasan hak akses berbasis peran (`403 Forbidden`) di seluruh endpoint RESTful API proyek baik pada basis data relasional MySQL maupun NoSQL MongoDB.

* **Link Repositori GitHub:** `<TEMPEL_LINK_REPO_GITHUB_TUGAS11_KAMU_DI_SINI>`
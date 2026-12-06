import re
from marshmallow import Schema, fields, validate, validates, ValidationError, EXCLUDE


class OwnerSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.Str(
        required=True,
        validate=validate.Length(min=3, max=100, error="Nama pemilik harus 3 hingga 100 karakter."),
        error_messages={"required": "Field 'name' wajib diisi.", "invalid": "Field 'name' harus berupa teks."}
    )
    contact = fields.Str(
        required=True,
        validate=validate.Length(min=8, max=50, error="Nomor kontak minimal 8 karakter."),
        error_messages={"required": "Field 'contact' wajib diisi.", "invalid": "Field 'contact' harus berupa teks."}
    )

    @validates("contact")
    def validate_indonesian_phone(self, value, **kwargs):
        # Custom Validator 1: Validasi format nomor telepon/HP Indonesia (08... atau +628...)
        cleaned = value.replace(" ", "").replace("-", "")
        if not re.match(r'^(\+62|62|0)8[1-9][0-9]{6,10}$', cleaned):
            raise ValidationError("Format kontak harus berupa nomor HP Indonesia yang valid (contoh: 081234567890).")


class LandSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.Str(
        required=True,
        validate=validate.Length(min=3, max=100, error="Nama lahan harus 3 hingga 100 karakter."),
        error_messages={"required": "Field 'name' wajib diisi.", "invalid": "Field 'name' harus berupa teks."}
    )
    area = fields.Float(
        required=True,
        validate=validate.Range(min=0.01, max=100000, error="Luas lahan (area) harus lebih dari 0 hektar."),
        error_messages={"required": "Field 'area' wajib diisi.", "invalid": "Field 'area' harus berupa angka."}
    )
    owner_id = fields.Int(
        required=True,
        strict=False,
        validate=validate.Range(min=1, error="owner_id harus berupa bilangan bulat positif."),
        error_messages={"required": "Field 'owner_id' wajib diisi.", "invalid": "Field 'owner_id' harus berupa angka integer."}
    )


class CropSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=100, error="Nama tanaman harus 2 hingga 100 karakter."),
        error_messages={"required": "Field 'name' wajib diisi.", "invalid": "Field 'name' harus berupa teks."}
    )
    season = fields.Str(
        required=True,
        validate=validate.Length(min=3, max=50, error="Musim tanam harus 3 hingga 50 karakter."),
        error_messages={"required": "Field 'season' wajib diisi.", "invalid": "Field 'season' harus berupa teks."}
    )
    land_id = fields.Int(
        required=True,
        validate=validate.Range(min=1, error="land_id harus berupa bilangan bulat positif."),
        error_messages={"required": "Field 'land_id' wajib diisi.", "invalid": "Field 'land_id' harus berupa angka integer."}
    )

    @validates("season")
    def validate_season_name(self, value, **kwargs):
        # Custom Validator 2: Membatasi musim tanam sesuai kategori agronomi
        allowed_seasons = {"hujan", "kemarau", "pancaroba", "sepanjang tahun"}
        if value.strip().lower() not in allowed_seasons:
            raise ValidationError("Musim tanam hanya diperbolehkan: 'Hujan', 'Kemarau', 'Pancaroba', atau 'Sepanjang Tahun'.")


class OwnerWithLandSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    owner_name = fields.Str(
        required=True,
        validate=validate.Length(min=3, max=100, error="Nama pemilik harus 3 hingga 100 karakter."),
        error_messages={"required": "Field 'owner_name' wajib diisi."}
    )
    contact = fields.Str(
        load_default="081200000000",
        validate=validate.Length(min=8, max=50, error="Nomor kontak minimal 8 karakter.")
    )
    land_name = fields.Str(
        required=True,
        validate=validate.Length(min=3, max=100, error="Nama lahan harus 3 hingga 100 karakter."),
        error_messages={"required": "Field 'land_name' wajib diisi."}
    )
    area = fields.Float(
        required=True,
        validate=validate.Range(min=0.01, error="Luas lahan (area) harus lebih dari 0 hektar."),
        error_messages={"required": "Field 'area' wajib diisi.", "invalid": "Field 'area' harus berupa angka."}
    )


class FarmLogSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    actor = fields.Str(
        required=True,
        validate=validate.Length(min=3, max=100, error="Nama actor harus 3 hingga 100 karakter."),
        error_messages={"required": "Field 'actor' wajib diisi.", "invalid": "Field 'actor' harus berupa teks."}
    )
    action = fields.Str(
        required=True,
        validate=validate.Length(min=3, max=100, error="Field 'action' minimal 3 karakter."),
        error_messages={"required": "Field 'action' wajib diisi.", "invalid": "Field 'action' harus berupa teks."}
    )
    land_id = fields.Int(
        required=False,
        allow_none=True,
        validate=validate.Range(min=1, error="land_id harus bilangan bulat positif."),
        error_messages={"invalid": "Field 'land_id' harus berupa angka integer."}
    )
    crop_name = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.Length(max=100, error="Nama tanaman maksimal 100 karakter.")
    )
    metadata = fields.Dict(
        load_default=dict,
        error_messages={"invalid": "Field 'metadata' harus berupa objek JSON (dictionary)."}
    )

    @validates("action")
    def validate_action_code(self, value, **kwargs):
        # Custom Validator 3: Kode action harus huruf kapital & underscore (SNAKE_CASE)
        if not re.match(r'^[A-Z0-9_]+$', value):
            raise ValidationError("Format 'action' harus huruf kapital dan underscore tanpa spasi (contoh: OBSERVASI_LAHAN).")
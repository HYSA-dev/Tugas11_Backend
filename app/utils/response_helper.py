from flask import jsonify, request


def success_response(data=None, message=None, code=200):
    payload = {"status": "success"}
    if message:
        payload["message"] = message
    if data is not None:
        payload["data"] = data
    return jsonify(payload), code


def fail_response(errors, code=400, message=None):
    payload = {"status": "fail", "errors": errors}
    if message:
        payload["message"] = message
    return jsonify(payload), code


def error_response(message="Terjadi kesalahan internal server", code=500):
    return jsonify({"status": "error", "message": message}), code


def parse_json_body():
    """Mengurai JSON dengan aman: mengembalikan (data, None) atau (None, response_400)"""
    if not request.is_json:
        return None, fail_response(
            errors={"content_type": "Header Content-Type wajib application/json"},
            message="Format permintaan tidak valid",
            code=400
        )
    raw_payload = request.get_json(silent=True)
    if raw_payload is None:
        return None, fail_response(
            errors={"json": "Sintaksis JSON pada request body rusak atau kosong"},
            message="Sintaksis JSON rusak",
            code=400
        )
    return raw_payload, None
from flask import request


def data_response(data, status=200, **meta):
    body = {"data": data}
    if meta:
        body["meta"] = meta
    return body, status


def error_response(code, message, status, fields=None):
    error = {"code": code, "message": message}
    if fields:
        error["fields"] = fields
    return {"error": error}, status


def json_body():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else {}


def as_text(value):
    """Dates and ids in a form JSON can hold."""
    if value is None:
        return None
    return value.isoformat() if hasattr(value, "isoformat") else str(value)

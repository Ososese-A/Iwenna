"""Request boundaries: safe headers, plain errors and serving the built website."""

import logging
from pathlib import Path

from flask import jsonify, request, send_from_directory
from pymongo.errors import PyMongoError
from werkzeug.exceptions import HTTPException

# Some Windows computers say that .js files are plain text, and browsers then refuse to run them,
# which leaves an empty page. So the types are fixed here and not looked up on the computer.
FILE_TYPES = {
    ".html": "text/html",
    ".js": "text/javascript",
    ".css": "text/css",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
}


def send_site_file(folder, path):
    # Always the whole file, so that a browser never keeps an old copy with a wrong type.
    return send_from_directory(
        folder,
        path,
        mimetype=FILE_TYPES.get(Path(path).suffix.lower(), "application/octet-stream"),
        conditional=False,
        etag=False,
    )


def configure_http(app):
    app.logger.setLevel(logging.INFO)

    @app.after_request
    def response_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "font-src 'self' data:; frame-ancestors 'none'"
        )
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        elif response.mimetype == "text/html":
            # The page names the newest files, so an old copy would show the old website.
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(
            error={"code": error.name.upper().replace(" ", "_"), "message": error.name}
        ), error.code

    @app.errorhandler(PyMongoError)
    def database_error(error):
        app.logger.error("database_failure kind=%s", type(error).__name__)
        return jsonify(
            error={
                "code": "DATABASE_UNAVAILABLE",
                "message": "MongoDB is not answering. Check that the MongoDB service is running.",
            }
        ), 503

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def website(path):
        dist = Path(app.config["FRONT_DIST"])
        if path.startswith("api/"):
            return jsonify(error={"code": "NOT_FOUND", "message": "Not Found"}), 404
        if not (dist / "index.html").exists():
            return "The website is not built yet. Run setup.ps1, then start.ps1.", 503
        if path and (dist / path).is_file():
            return send_site_file(dist, path)
        return send_site_file(dist, "index.html")

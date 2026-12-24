from flask import current_app
from flask_jwt_extended import jwt_required
from flask_restful import Resource

from app.models import run as run_model
from app.models import setting
from app.routes.common import data_response, error_response, json_body
from app.services import ai, digest, model_files


def settings_data():
    return {
        **setting.read(),
        "models": model_files.describe(),
        "engine_ready": ai.find_server() is not None,
        "mail_ready": current_app.config["MAIL_READY"],
        "digest_to": current_app.config["DIGEST_TO"],
    }


class Settings(Resource):
    @jwt_required()
    def get(self):
        return data_response(settings_data())

    @jwt_required()
    def patch(self):
        body = json_body()
        changes = {}
        if "model" in body:
            if not isinstance(body["model"], str) or body["model"] not in model_files.MODELS:
                return error_response("INVALID", "Choose one of the models.", 422)
            changes["model"] = body["model"]
        if "digest_enabled" in body:
            changes["digest_enabled"] = body["digest_enabled"] is True
        if changes:
            setting.update(**changes)
        return data_response(settings_data())


class Model_Download(Resource):
    @jwt_required()
    def post(self, key):
        if key not in model_files.MODELS:
            return error_response("NOT_FOUND", "There is no such model.", 404)
        try:
            model_files.start_download(key)
        except model_files.Download_Error as error:
            return error_response("NO_SPACE", str(error), 409)
        return data_response(settings_data(), 202)

    @jwt_required()
    def delete(self, key):
        """Pause. What has arrived so far is kept."""
        model_files.stop_download(key)
        return data_response(settings_data())


class Model_File(Resource):
    @jwt_required()
    def delete(self, key):
        if key not in model_files.MODELS:
            return error_response("NOT_FOUND", "There is no such model.", 404)
        if run_model.is_running():
            return error_response("BUSY", "Wait until the run has finished.", 409)
        try:
            model_files.remove(key)
        except (model_files.Download_Error, OSError) as error:
            message = str(error) if isinstance(error, model_files.Download_Error) else "In use."
            return error_response("BUSY", message, 409)
        return data_response(settings_data())


class Test_Email(Resource):
    @jwt_required()
    def post(self):
        if not current_app.config["MAIL_READY"]:
            return error_response("MAIL_OFF", "Fill in the email lines in .env first.", 409)
        if not digest.send_test():
            message = "The email did not leave. Check the address and app password in .env."
            return error_response("MAIL_FAILED", message, 502)
        return data_response({"sent": True})


def register_routes(api):
    api.add_resource(Settings, "/api/settings")
    api.add_resource(Test_Email, "/api/settings/test-email")
    api.add_resource(Model_File, "/api/models/<string:key>")
    api.add_resource(Model_Download, "/api/models/<string:key>/download")

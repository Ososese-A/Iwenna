from flask_restful import Resource

from app.models import user
from app.routes.common import data_response, error_response, json_body
from app.services import auth


class Account_Status(Resource):
    def get(self):
        return data_response({"has_account": user.has_owner()})


class Sign_Up(Resource):
    def post(self):
        body = json_body()
        email = auth.clean_email(body.get("email"))
        password = body.get("password")
        fields = {}
        if not email:
            fields["email"] = "Enter an email address."
        if not isinstance(password, str) or not 10 <= len(password) <= 200:
            fields["password"] = "Use at least 10 characters."
        if fields:
            return error_response("INVALID", "Check the form.", 422, fields)
        token = auth.sign_up(email, password)
        if not token:
            return error_response("ACCOUNT_EXISTS", "There is already an account. Log in.", 409)
        return data_response({"token": token}, 201)


class Log_In(Resource):
    def post(self):
        if auth.too_many_tries():
            return error_response("TOO_MANY_TRIES", "Too many tries. Wait 15 minutes.", 429)
        body = json_body()
        password = body.get("password")
        token = auth.log_in(
            auth.clean_email(body.get("email")), password if isinstance(password, str) else ""
        )
        if not token:
            return error_response("WRONG_LOGIN", "The email or password is wrong.", 401)
        return data_response({"token": token})


def register_routes(api):
    api.add_resource(Account_Status, "/api/auth/status")
    api.add_resource(Sign_Up, "/api/auth/sign-up")
    api.add_resource(Log_In, "/api/auth/log-in")

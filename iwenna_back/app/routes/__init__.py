from app.routes.auth.auth import register_routes as register_auth_routes
from app.routes.lead.lead import register_routes as register_lead_routes
from app.routes.run.run import register_routes as register_run_routes
from app.routes.setting.setting import register_routes as register_setting_routes


def register_routes(api):
    register_auth_routes(api)
    register_lead_routes(api)
    register_run_routes(api)
    register_setting_routes(api)

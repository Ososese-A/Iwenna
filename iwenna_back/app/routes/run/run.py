from flask_jwt_extended import jwt_required
from flask_restful import Resource

from app.models import run as run_model
from app.routes.common import as_text, data_response, error_response
from app.services import jobs


def run_data(run):
    return {
        "id": str(run["_id"]),
        "trigger": run["trigger"],
        "status": run["status"],
        "step": run["step"],
        "started_at": as_text(run["started_at"]),
        "finished_at": as_text(run.get("finished_at")),
        "sources": run["sources"],
        "model": run.get("model"),
        "reads_done": run["reads_done"],
        "reads_total": run["reads_total"],
        "digest": run.get("digest"),
        "problems": [
            run[name] for name in ("error", "ai_problem", "backup_problem") if run.get(name)
        ],
    }


class Run_List(Resource):
    @jwt_required()
    def get(self):
        return data_response(
            [run_data(run) for run in run_model.latest()], running=run_model.is_running()
        )

    @jwt_required()
    def post(self):
        if run_model.is_running():
            return error_response("ALREADY_RUNNING", "A run is already going.", 409)
        jobs.start_in_background()
        return data_response({"started": True}, 202)


def register_routes(api):
    api.add_resource(Run_List, "/api/runs")

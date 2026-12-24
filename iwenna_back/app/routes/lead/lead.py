from bson import ObjectId
from bson.errors import InvalidId
from flask import Response, request
from flask_jwt_extended import jwt_required
from flask_restful import Resource

from app.models import lead as lead_model
from app.routes.common import as_text, data_response, error_response, json_body
from app.services.export import leads_csv
from app.services.scoring import best_per_company
from app.utils.prompt_action import OFFERS

PAGE_SIZE = 25
NOTE_LIMIT = 2000


def lead_summary(lead):
    reading = lead["reading"] or {}
    offer = reading.get("offer")
    return {
        "id": str(lead["_id"]),
        **{
            name: lead[name]
            for name in (
                "kind",
                "source_label",
                "company",
                "country",
                "title",
                "signal",
                "notice_type",
                "score",
                "verdict",
                "source_url",
                "status",
            )  # fmt: skip
        },
        "company_contracts": lead.get("company_contracts", 1),
        "signal_date": as_text(lead["signal_date"]),
        "ends_at": as_text(lead["ends_at"]),
        "work_type": reading.get("work_type"),
        "offer": OFFERS.get(offer),
        "has_offer": bool(offer and offer != "none"),
        "is_read": bool(reading),
    }


def lead_detail(lead):
    return {
        **lead_summary(lead),
        **{
            name: lead[name]
            for name in (
                "place",
                "project",
                "reference",
                "amount",
                "currency",
                "note",
                "score_reasons",
            )  # fmt: skip
        },
        "quote": (lead["reading"] or {}).get("quote", ""),
        "same_company": [lead_summary(other) for other in lead_model.same_company(lead)],
    }


def matching_leads(args):
    """
    The open leads for one list, best first. `show` is one of:
    best (fits an offer, or not read yet), all, or one of the verdicts.
    """
    kind = args.get("kind") if args.get("kind") in lead_model.KINDS else "company"
    show = args.get("show", "best")
    search = args.get("search", "").strip().lower()[:100]
    filters = {"kind": kind}
    if show in lead_model.VERDICTS:
        filters["verdict"] = show
    leads = lead_model.open_leads(**filters)
    if show == "best":
        leads = [lead for lead in leads if is_best(lead)]
    if search:
        leads = [lead for lead in leads if search in search_text(lead)]
    return best_per_company(leads) if kind == "company" else leads


def is_best(lead):
    if lead["verdict"] == "not_worth_it":
        return False
    if not lead["reading"]:
        return True
    if lead["kind"] == "tender":
        return lead["reading"]["work_type"] == "software"
    return lead["reading"]["offer"] != "none"


def search_text(lead):
    names = ("company", "title", "project", "place", "country", "reference")
    return " ".join(lead[name] for name in names).lower()


def find_lead(lead_id):
    try:
        return lead_model.find(ObjectId(lead_id))
    except InvalidId:
        return None


def not_found():
    return error_response("NOT_FOUND", "This lead does not exist.", 404)


class Lead_List(Resource):
    @jwt_required()
    def get(self):
        leads = matching_leads(request.args)
        page = max(1, request.args.get("page", 1, type=int))
        start = (page - 1) * PAGE_SIZE
        return data_response(
            [lead_summary(lead) for lead in leads[start : start + PAGE_SIZE]],
            total=len(leads),
            page=page,
            pages=max(1, -(-len(leads) // PAGE_SIZE)),
        )


class Lead_Export(Resource):
    @jwt_required()
    def get(self):
        return Response(
            leads_csv(matching_leads(request.args)),
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=iwenna-leads.csv"},
        )


class Lead_Item(Resource):
    @jwt_required()
    def get(self, lead_id):
        lead = find_lead(lead_id)
        return data_response(lead_detail(lead)) if lead else not_found()

    @jwt_required()
    def patch(self, lead_id):
        lead = find_lead(lead_id)
        if not lead:
            return not_found()
        body = json_body()
        verdict, note = body.get("verdict", lead["verdict"]), body.get("note", lead["note"])
        if verdict not in lead_model.VERDICTS:
            return error_response("INVALID", "Choose one of the verdicts.", 422)
        if not isinstance(note, str) or len(note) > NOTE_LIMIT:
            return error_response("INVALID", f"Keep the note under {NOTE_LIMIT} characters.", 422)
        if "verdict" in body:
            lead_model.set_verdict(lead, verdict)
        if "note" in body:
            lead_model.set_fields(lead["_id"], note=note.strip())
        return data_response(lead_detail(find_lead(lead_id)))


def register_routes(api):
    api.add_resource(Lead_List, "/api/leads")
    api.add_resource(Lead_Export, "/api/leads/export")
    api.add_resource(Lead_Item, "/api/leads/<string:lead_id>")

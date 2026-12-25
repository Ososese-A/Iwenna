from bson import ObjectId
from bson.errors import InvalidId
from flask import Response, request
from flask_jwt_extended import jwt_required
from flask_restful import Resource

from app.models import lead as lead_model
from app.models import run as run_model
from app.routes.common import as_text, data_response, error_response, json_body
from app.services import ai, today
from app.services.export import leads_csv
from app.services.scoring import best_per_company
from app.utils.guide_action import headline, make_guide
from app.utils.offers import OFFERS, offer_name
from app.utils.score_action import is_match, match_word
from app.utils.text_action import short_money

PAGE_SIZE = 20
TEXT_LIMITS = {"note": 2000, "contact": 200}


def lead_summary(lead):
    names = ("kind", "source", "company", "country", "stage", "follow_ups", "status")
    return {
        "id": str(lead["_id"]),
        **{name: lead[name] for name in names},
        "headline": headline(lead),
        "money": short_money(lead["amount"], lead["currency"]),
        "offer": offer_name(lead["reading"]),
        "match": match_word(lead["score"]),
        "is_read": bool(lead["reading"]),
        "ends_at": as_text(lead["ends_at"]),
        "follow_up_at": as_text(lead["follow_up_at"]),
    }


def lead_detail(lead):
    names = (
        "place", "title", "amount", "currency", "project", "reference", "notice_type", "source_url", "source_label",
        "note", "contact", "score", "score_reasons",
    )  # fmt: skip
    return {
        **lead_summary(lead),
        **{name: lead[name] for name in names},
        "signal_date": as_text(lead["signal_date"]),
        "quote": (lead["reading"] or {}).get("quote", ""),
        "guide": make_guide(lead),
        "same_company": [lead_summary(other) for other in lead_model.same_company(lead)],
    }


def matching_leads(args):
    """The open leads for one list, best first. `show` is a stage, or "all"."""
    kind = args.get("kind") if args.get("kind") in lead_model.KINDS else "company"
    show = args.get("show", "new")
    search = args.get("search", "").strip().lower()[:100]
    filters = {"kind": kind}
    if show in lead_model.STAGES[kind]:
        filters["stage"] = show
    leads = lead_model.open_leads(**filters)
    if show == "new":
        leads = [lead for lead in leads if not lead["reading"] or is_match(lead["reading"])]
    if search:
        leads = [lead for lead in leads if search in search_text(lead)]
    return best_per_company(leads)


def search_text(lead):
    names = ("company", "title", "project", "place", "country", "reference")
    return " ".join([headline(lead), *(lead[name] for name in names)]).lower()


def find_lead(lead_id):
    try:
        return lead_model.find(ObjectId(lead_id))
    except InvalidId:
        return None


def not_found():
    return error_response("NOT_FOUND", "This lead does not exist.", 404)


class Today(Resource):
    @jwt_required()
    def get(self):
        return data_response(
            {
                **{
                    name: [lead_summary(lead) for lead in leads]
                    for name, leads in today.pick().items()
                },
                "progress": today.progress(),
                "model_ready": ai.chosen_model() is not None,
                "running": run_model.is_running(),
            }
        )


class Offer_List(Resource):
    @jwt_required()
    def get(self):
        return data_response([{"key": key, **offer} for key, offer in OFFERS.items()])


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
        texts = {name: body[name] for name in TEXT_LIMITS if name in body}
        for name, value in texts.items():
            if not isinstance(value, str) or len(value) > TEXT_LIMITS[name]:
                message = f"Keep the {name} under {TEXT_LIMITS[name]} characters."
                return error_response("INVALID", message, 422)
        if "stage" in body:
            if body["stage"] not in lead_model.STAGES[lead["kind"]]:
                return error_response("INVALID", "This step does not exist.", 422)
            lead_model.set_stage(lead, body["stage"])
        if texts:
            lead_model.save_own_work(lead, **{name: value.strip() for name, value in texts.items()})
        return data_response(lead_detail(find_lead(lead_id)))


def register_routes(api):
    api.add_resource(Today, "/api/today")
    api.add_resource(Offer_List, "/api/offers")
    api.add_resource(Lead_List, "/api/leads")
    api.add_resource(Lead_Export, "/api/leads/export")
    api.add_resource(Lead_Item, "/api/leads/<string:lead_id>")

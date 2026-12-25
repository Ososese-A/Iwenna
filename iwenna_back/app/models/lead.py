from datetime import timedelta

from app.extensions import mongo
from app.utils.time_action import utcnow

KINDS = ("company", "tender")
# How far Umaemi has got with a lead.
STAGES = {
    "company": ("new", "contacted", "talking", "won", "lost", "skipped"),
    "tender": ("new", "preparing", "sent", "won", "lost", "skipped"),
}
# Work in these stages stays on the lists even after the contract or deadline has passed.
ACTIVE = ("contacted", "talking", "sent", "won")
FOLLOW_UP_AFTER = timedelta(days=5)

# What Umaemi writes on a lead. A company keeps these when it wins another contract.
OWN_WORK = {
    "stage": "new",
    "stage_at": None,
    "follow_up_at": None,
    "follow_ups": 0,
    "contact": "",
    "note": "",
}


def create_indexes():
    mongo.db.leads.create_index("key", unique=True)
    mongo.db.leads.create_index([("kind", 1), ("status", 1), ("score", -1)])
    mongo.db.leads.create_index("company_key")
    add_stages()


def add_stages():
    """Leads from the first version had a verdict. Turn it into a stage, and keep the notes."""
    old = {"stage": {"$exists": False}}
    fields = {name: value for name, value in OWN_WORK.items() if name != "note"}
    mongo.db.leads.update_many(
        {**old, "verdict": "not_worth_it"},
        {"$set": {**fields, "stage": "skipped"}, "$unset": {"verdict": ""}},
    )
    mongo.db.leads.update_many(old, {"$set": fields, "$unset": {"verdict": ""}})


def exists(key):
    return mongo.db.leads.find_one({"key": key}, {"_id": 1}) is not None


def save(lead):
    """
    Add a lead, or refresh its facts. Umaemi's own work and the AI reading are never overwritten.
    Returns True when the lead is new.
    """
    now = utcnow()
    result = mongo.db.leads.update_one(
        {"key": lead["key"]},
        {
            "$set": {**lead, "updated_at": now},
            "$setOnInsert": {
                **own_work_so_far(lead),
                "reading": None,
                "read_failures": 0,
                "score": 0,
                "score_reasons": [],
                "emailed_at": None,
                "reminded_at": None,
                "created_at": now,
            },
        },
        upsert=True,
    )
    return result.upserted_id is not None


def own_work_so_far(lead):
    found = None
    if lead["kind"] == "company" and lead["company_key"]:
        query = {"kind": "company", "company_key": lead["company_key"]}
        found = mongo.db.leads.find_one(query, dict.fromkeys(OWN_WORK, 1))
    return {name: (found or {}).get(name, value) for name, value in OWN_WORK.items()}


def close_finished():
    """Take finished contracts and past deadlines off the lists. They stay in the database."""
    return mongo.db.leads.update_many(
        {"status": "open", "ends_at": {"$lt": utcnow()}, "stage": {"$nin": ACTIVE}},
        {"$set": {"status": "closed"}},
    ).modified_count


def open_leads(**filters):
    return list(mongo.db.leads.find({"status": "open", **filters}).sort("score", -1))


def unread(limit):
    """
    What the AI should read next. Tenders have deadlines and filings are few, so they go first,
    but only up to half the limit. The best companies fill the rest.
    """
    query = {
        "status": "open",
        # Leads read by the first version have no summary, so they are read once more.
        "reading.summary": {"$exists": False},
        "read_failures": {"$lt": 3},
        "stage": {"$ne": "skipped"},
    }
    leads = list(mongo.db.leads.find(query).sort("score", -1))
    first = [lead for lead in leads if is_urgent(lead)][: max(1, limit // 2)]
    rest = [lead for lead in leads if not is_urgent(lead)]
    return (first + rest)[:limit]


def is_urgent(lead):
    return lead["kind"] == "tender" or lead["source"] == "sec"


def find(lead_id):
    return mongo.db.leads.find_one({"_id": lead_id})


def same_company(lead):
    if not lead["company_key"] or lead["kind"] != "company":
        return []
    query = {"kind": "company", "company_key": lead["company_key"], "_id": {"$ne": lead["_id"]}}
    return list(mongo.db.leads.find(query).sort("signal_date", -1).limit(50))


def set_fields(lead_id, **fields):
    mongo.db.leads.update_one({"_id": lead_id}, {"$set": fields})


def count_failure(lead_id):
    mongo.db.leads.update_one({"_id": lead_id}, {"$inc": {"read_failures": 1}})


def save_own_work(lead, **fields):
    """What Umaemi writes about a company counts for all of its contracts."""
    query = {"_id": lead["_id"]}
    if lead["kind"] == "company" and lead["company_key"]:
        query = {"kind": "company", "company_key": lead["company_key"]}
    mongo.db.leads.update_many(query, {"$set": fields})


def set_stage(lead, stage):
    """Move a lead on. Choosing "contacted" again means that a follow-up was sent."""
    now = utcnow()
    waiting = stage in ("contacted", "sent")
    again = stage == "contacted" and lead["stage"] == "contacted"
    save_own_work(
        lead,
        stage=stage,
        stage_at=now,
        follow_up_at=now + FOLLOW_UP_AFTER if waiting else None,
        follow_ups=lead["follow_ups"] + 1 if again else 0,
    )


def chosen():
    """Leads that Umaemi acted on or skipped, which teach the score."""
    return list(
        mongo.db.leads.find(
            {"stage": {"$ne": "new"}, "reading": {"$ne": None}},
            {"kind": 1, "reading.work_type": 1, "stage": 1, "company_key": 1},
        )
    )

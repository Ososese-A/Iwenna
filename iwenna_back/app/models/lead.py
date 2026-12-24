from app.extensions import mongo
from app.utils.time_action import utcnow

VERDICTS = ("to_mark", "worth_it", "maybe", "not_worth_it")
KINDS = ("company", "tender")


def create_indexes():
    mongo.db.leads.create_index("key", unique=True)
    mongo.db.leads.create_index([("kind", 1), ("status", 1), ("score", -1)])
    mongo.db.leads.create_index("company_key")


def exists(key):
    return mongo.db.leads.find_one({"key": key}, {"_id": 1}) is not None


def save(lead):
    """
    Add a lead, or refresh its facts. The verdict, note and AI reading are never overwritten.
    Returns True when the lead is new.
    """
    now = utcnow()
    result = mongo.db.leads.update_one(
        {"key": lead["key"]},
        {
            "$set": {**lead, "updated_at": now},
            "$setOnInsert": {
                "verdict": inherited_verdict(lead),
                "note": "",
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


def inherited_verdict(lead):
    """A company marked "not worth it" does not come back with its next contract."""
    refused = {
        "kind": "company",
        "company_key": lead["company_key"],
        "verdict": "not_worth_it",
    }
    if lead["kind"] == "company" and mongo.db.leads.find_one(refused, {"_id": 1}):
        return "not_worth_it"
    return "to_mark"


def close_finished():
    """Take finished contracts and past deadlines off the lists. They stay in the database."""
    return mongo.db.leads.update_many(
        {"status": "open", "ends_at": {"$lt": utcnow()}}, {"$set": {"status": "closed"}}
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
        "reading": None,
        "read_failures": {"$lt": 3},
        "verdict": {"$ne": "not_worth_it"},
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


def set_verdict(lead, verdict):
    """A verdict on a company counts for all of its contracts."""
    query = {"_id": lead["_id"]}
    if lead["kind"] == "company" and lead["company_key"]:
        query = {"kind": "company", "company_key": lead["company_key"]}
    mongo.db.leads.update_many(query, {"$set": {"verdict": verdict, "marked_at": utcnow()}})


def marked():
    return list(
        mongo.db.leads.find(
            {"verdict": {"$in": ["worth_it", "not_worth_it"]}, "reading": {"$ne": None}},
            {"kind": 1, "reading.work_type": 1, "verdict": 1, "company_key": 1},
        )
    )

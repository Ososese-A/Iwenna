from datetime import timedelta

from pymongo.errors import DuplicateKeyError

from app.extensions import mongo
from app.utils.time_action import utcnow

STALE_AFTER = timedelta(minutes=15)


def create_indexes():
    mongo.db.runs.create_index([("started_at", -1)])
    # Only one run can hold the lock at a time.
    mongo.db.runs.create_index("lock", unique=True, partialFilterExpression={"lock": "running"})


def start(trigger):
    now = utcnow()
    mongo.db.runs.update_many(
        {"lock": "running", "heartbeat_at": {"$lt": now - STALE_AFTER}},
        {
            "$set": {"status": "failed", "error": "The run stopped before finishing."},
            "$unset": {"lock": ""},
        },
    )
    try:
        return mongo.db.runs.insert_one(
            {
                "trigger": trigger,
                "status": "running",
                "lock": "running",
                "step": "Starting",
                "started_at": now,
                "heartbeat_at": now,
                "sources": [],
                "reads_done": 0,
                "reads_total": 0,
            }
        ).inserted_id
    except DuplicateKeyError:
        return None


def update(run_id, **fields):
    mongo.db.runs.update_one({"_id": run_id}, {"$set": {**fields, "heartbeat_at": utcnow()}})


def finish(run_id, status, **fields):
    mongo.db.runs.update_one(
        {"_id": run_id},
        {
            "$set": {**fields, "status": status, "step": "Finished", "finished_at": utcnow()},
            "$unset": {"lock": ""},
        },
    )


def latest(limit=14):
    return list(mongo.db.runs.find().sort("started_at", -1).limit(limit))


def last_success(source):
    """When this source last worked, or None if it never has."""
    row = mongo.db.runs.find_one(
        {"sources": {"$elemMatch": {"name": source, "status": "ok"}}}, sort=[("started_at", -1)]
    )
    return row["started_at"] if row else None


def find(run_id):
    return mongo.db.runs.find_one({"_id": run_id})


def is_running():
    return (
        mongo.db.runs.find_one(
            {"lock": "running", "heartbeat_at": {"$gte": utcnow() - STALE_AFTER}}, {"_id": 1}
        )
        is not None
    )

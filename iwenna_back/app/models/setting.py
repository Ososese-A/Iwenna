from app.extensions import mongo

DEFAULTS = {"model": "large", "digest_enabled": True}


def read():
    return {**DEFAULTS, **(mongo.db.settings.find_one({"_id": "app"}, {"_id": 0}) or {})}


def update(**fields):
    mongo.db.settings.update_one({"_id": "app"}, {"$set": fields}, upsert=True)
    return read()

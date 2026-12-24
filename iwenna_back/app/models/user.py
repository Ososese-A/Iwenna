from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import mongo
from app.utils.time_action import utcnow

OWNER = "owner"
DUMMY_HASH = generate_password_hash("not-a-real-password")


def create_indexes():
    mongo.db.users.create_index("email", unique=True)


def has_owner():
    return mongo.db.users.find_one({"_id": OWNER}, {"_id": 1}) is not None


def create_owner(email, password):
    """The app has one account. A fixed _id means two sign-ups can never both succeed."""
    try:
        mongo.db.users.insert_one(
            {
                "_id": OWNER,
                "email": email,
                "password_hash": generate_password_hash(password),
                "created_at": utcnow(),
            }
        )
    except DuplicateKeyError:
        return False
    return True


def set_password(password):
    result = mongo.db.users.update_one(
        {"_id": OWNER}, {"$set": {"password_hash": generate_password_hash(password)}}
    )
    return result.matched_count == 1


def password_matches(email, password):
    user = mongo.db.users.find_one({"_id": OWNER})
    matches = check_password_hash(user["password_hash"] if user else DUMMY_HASH, password)
    return bool(user) and user["email"] == email and matches

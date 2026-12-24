import os
import uuid

import pytest
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app import create_app
from app.extensions import mongo

URI = os.getenv("TEST_MONGO_URI", "mongodb://127.0.0.1:27017")


@pytest.fixture(scope="session")
def client_for_tests():
    client = MongoClient(URI, serverSelectionTimeoutMS=2000, tz_aware=True)
    try:
        client.admin.command("ping")
    except PyMongoError:
        pytest.exit("Start MongoDB before running the tests.", returncode=2)
    return client


@pytest.fixture
def app(client_for_tests, tmp_path):
    """A real app on its own empty database, which is dropped afterwards."""
    name = f"iwenna_test_{uuid.uuid4().hex[:10]}"
    app = create_app(
        {
            "TESTING": True,
            "MONGO_CLIENT": client_for_tests,
            "MONGO_DB": name,
            "JWT_SECRET_KEY": "test-only-secret-that-is-long-enough",
            "DATA_DIR": str(tmp_path),
            "MODELS_DIR": str(tmp_path / "models"),
            "BACKUPS_DIR": str(tmp_path / "backups"),
            "FRONT_DIST": str(tmp_path / "dist"),
            "LLAMA_SERVER": str(tmp_path / "no-server"),
            "MAIL_READY": True,
            "MAIL_DEFAULT_SENDER": "contact@umaemi.com",
            "DIGEST_TO": "contact@umaemi.com",
        }
    )
    with app.app_context():
        yield app
    client_for_tests.drop_database(name)


@pytest.fixture
def db(app):
    return mongo.db


@pytest.fixture
def http(app):
    return app.test_client()


@pytest.fixture(autouse=True)
def fresh_login_limit():
    from app.services import auth

    auth._failures.clear()


@pytest.fixture
def headers(http):
    answer = http.post(
        "/api/auth/sign-up", json={"email": "s@example.com", "password": "long password 1"}
    )
    return {"Authorization": f"Bearer {answer.json['data']['token']}"}

import re
import threading
import time
from collections import deque

from flask_jwt_extended import create_access_token

from app.models import user

MOST_TRIES = 5
WINDOW_SECONDS = 15 * 60

_lock = threading.Lock()
_failures = deque()


def too_many_tries():
    with _lock:
        while _failures and _failures[0] < time.monotonic() - WINDOW_SECONDS:
            _failures.popleft()
        return len(_failures) >= MOST_TRIES


def clean_email(value):
    email = value.strip().lower() if isinstance(value, str) else ""
    return email if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) else ""


def sign_up(email, password):
    """Make the one account. Returns a token, or None when the account already exists."""
    return new_token() if user.create_owner(email, password) else None


def log_in(email, password):
    if user.password_matches(email, password):
        with _lock:
            _failures.clear()
        return new_token()
    with _lock:
        _failures.append(time.monotonic())
    return None


def new_token():
    return create_access_token(identity=user.OWNER)

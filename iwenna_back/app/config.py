import os
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "iwenna_data"

PLACEHOLDER_MAIL = {"", "your-gmail-address", "your-app-password"}


def _as_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def _secret(name, overrides):
    value = overrides.get(name) or os.getenv(name)
    if not value or len(value) < 32:
        raise RuntimeError(f"{name} is missing or shorter than 32 characters. Run setup.ps1 first.")
    return value


def load_config(app, overrides=None):
    overrides = overrides or {}
    port = int(os.getenv("PORT", "5050"))
    data_dir = Path(os.getenv("DATA_DIR") or DATA_DIR)
    username = os.getenv("MAIL_USERNAME", "").strip()
    password = os.getenv("MAIL_PASSWORD", "").replace(" ", "")
    app.config.from_mapping(
        PORT=port,
        # Only this computer may open the app. Naming the hosts also blocks DNS rebinding.
        TRUSTED_HOSTS=["localhost", "127.0.0.1"],
        MAX_CONTENT_LENGTH=64 * 1024,
        CREATE_INDEXES=True,
        MONGO_URI=os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017"),
        MONGO_DB=os.getenv("MONGO_DB", "iwenna"),
        JWT_SECRET_KEY=_secret("JWT_SECRET_KEY", overrides),
        JWT_ACCESS_TOKEN_EXPIRES=timedelta(hours=12),
        DATA_DIR=str(data_dir),
        MODELS_DIR=str(data_dir / "models"),
        BACKUPS_DIR=str(data_dir / "backups"),
        FRONT_DIST=str(ROOT / "iwenna_front" / "dist"),
        LLAMA_SERVER=os.getenv("LLAMA_SERVER", ""),
        LLAMA_PORT=int(os.getenv("LLAMA_PORT", "5051")),
        AI_THREADS=int(os.getenv("AI_THREADS", "0")),
        AI_MAX_READS=int(os.getenv("AI_MAX_READS", "120")),
        CONTACT_EMAIL=os.getenv("CONTACT_EMAIL", "contact@umaemi.com"),
        DIGEST_TO=os.getenv("DIGEST_TO", "contact@umaemi.com"),
        MAIL_SERVER=os.getenv("MAIL_SERVER", "smtp.gmail.com"),
        MAIL_PORT=int(os.getenv("MAIL_PORT", "587")),
        MAIL_USE_TLS=_as_bool(os.getenv("MAIL_USE_TLS"), True),
        MAIL_USE_SSL=_as_bool(os.getenv("MAIL_USE_SSL")),
        MAIL_USERNAME=username,
        MAIL_PASSWORD=password,
        MAIL_DEFAULT_SENDER=os.getenv("MAIL_DEFAULT_SENDER") or username or None,
        MAIL_READY=username not in PLACEHOLDER_MAIL and password not in PLACEHOLDER_MAIL,
    )
    app.config.update(overrides)

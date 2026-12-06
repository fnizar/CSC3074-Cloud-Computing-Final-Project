"""Application settings.

Every setting comes from environment variables. Locally they are loaded from the
.env file; on AWS the start-up script loads them from Parameter Store.
"""
import os

from dotenv import load_dotenv

load_dotenv()


def _database_uri():
    user = os.environ.get("DB_USER", "")
    password = os.environ.get("DB_PASSWORD", "")
    host = os.environ.get("DB_HOST", "127.0.0.1")
    port = os.environ.get("DB_PORT", "3306")
    name = os.environ.get("DB_NAME", "cer")
    return f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}"


def _engine_options():
    options = {
        # Check a pooled connection is still alive before using it (RDS closes idle ones).
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }
    ca_bundle = os.environ.get("DB_SSL_CA")
    if ca_bundle:
        # Encrypt the connection to RDS and verify the server's certificate and host name
        # against the Amazon RDS certificate bundle (downloaded by deploy/load_env.sh).
        options["connect_args"] = {"ssl": {"ca": ca_bundle, "check_hostname": True}}
    return options


class Config:
    SECRET_KEY = os.environ.get("APP_SECRET_KEY", "dev-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or _database_uri()
    # "safe" (default) or "naive" – naive is only for the concurrency experiment.
    REGISTRATION_MODE = os.environ.get("REGISTRATION_MODE", "safe")
    # S3 bucket for posters, tickets and exports. Empty = save files locally.
    S3_BUCKET = os.environ.get("S3_BUCKET", "")
    AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
    SQS_QUEUE_URL = os.environ.get("SQS_QUEUE_URL", "")  # empty = make tickets straight away
    # Optional path to a campus plan JSON file. Empty = the bundled app/static/campus/campus.json.
    CAMPUS_CONFIG = os.environ.get("CAMPUS_CONFIG", "")
    PRESIGNED_URL_EXPIRY = 300  # seconds
    MAX_CONTENT_LENGTH = 6 * 1024 * 1024  # largest request accepted (matches Nginx)
    MAX_POSTER_BYTES = 5 * 1024 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    SQLALCHEMY_ENGINE_OPTIONS = _engine_options()

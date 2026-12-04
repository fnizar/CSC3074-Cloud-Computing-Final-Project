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


class Config:
    SECRET_KEY = os.environ.get("APP_SECRET_KEY", "dev-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or _database_uri()
    # Check a pooled connection is still alive before using it (RDS closes idle ones).
    # "safe" (default) or "naive" – naive is only for the concurrency experiment.
    REGISTRATION_MODE = os.environ.get("REGISTRATION_MODE", "safe")
    # S3 bucket for posters, tickets and exports. Empty = save files locally.
    S3_BUCKET = os.environ.get("S3_BUCKET", "")
    AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
    SQS_QUEUE_URL = os.environ.get("SQS_QUEUE_URL", "")  # empty = make tickets straight away
    PRESIGNED_URL_EXPIRY = 300  # seconds
    MAX_CONTENT_LENGTH = 6 * 1024 * 1024  # largest request accepted (matches Nginx)
    MAX_POSTER_BYTES = 5 * 1024 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}

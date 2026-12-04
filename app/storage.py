"""File storage for posters, tickets and exports.

On AWS (S3_BUCKET is set) files go to the private S3 bucket and users only ever
get short-lived presigned links. On a laptop without AWS (S3_BUCKET empty) files
are saved in the instance/uploads folder instead, so the app still works.
"""
import mimetypes
import os
import uuid

import boto3
from botocore.config import Config as BotoConfig
from flask import current_app, url_for

ALLOWED_IMAGE_TYPES = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}


def _s3():
    # Signature Version 4 is required for presigned links (the older version is deprecated).
    return boto3.client(
        "s3",
        region_name=current_app.config["AWS_REGION"],
        config=BotoConfig(signature_version="s3v4", s3={"addressing_style": "virtual"}),
    )


def _bucket():
    return current_app.config.get("S3_BUCKET")


def poster_key(event_id, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"posters/{event_id}/{uuid.uuid4().hex}.{ext}"


def save(key, data, content_type=None):
    content_type = content_type or mimetypes.guess_type(key)[0] or "application/octet-stream"
    if _bucket():
        _s3().put_object(Bucket=_bucket(), Key=key, Body=data, ContentType=content_type)
    else:
        path = _local_path(key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)


def delete(key):
    """Best effort: a missing file is not an error."""
    if not key:
        return
    try:
        if _bucket():
            _s3().delete_object(Bucket=_bucket(), Key=key)
        elif os.path.exists(_local_path(key)):
            os.remove(_local_path(key))
    except Exception:
        current_app.logger.exception("Could not delete stored file %s", key)


def url_for_key(key, download_name=None):
    """A link the browser can use. On S3 it is presigned and expires."""
    if not key:
        return None
    if _bucket():
        params = {"Bucket": _bucket(), "Key": key}
        if download_name:
            params["ResponseContentDisposition"] = f'attachment; filename="{download_name}"'
        return _s3().generate_presigned_url(
            "get_object", Params=params, ExpiresIn=current_app.config["PRESIGNED_URL_EXPIRY"]
        )
    return url_for("local_file", key=key)


def _local_path(key):
    root = os.path.join(current_app.instance_path, "uploads")
    path = os.path.abspath(os.path.join(root, key))
    if not path.startswith(os.path.abspath(root) + os.sep):
        raise ValueError("Invalid storage key")
    return path


def local_root():
    return os.path.join(current_app.instance_path, "uploads")

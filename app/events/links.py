"""Checks for the organiser's contact details and social links (public input shown to everyone).

Only ``https://`` links are accepted, so ``javascript:``, ``data:``, ``http:`` and every other
scheme are refused. Each social link must point at its own site (the domain itself or its
``www.`` subdomain); the website link may be any ``https://`` address.
"""

import re
from urllib.parse import urlsplit

from wtforms.validators import ValidationError

# field name -> (label shown on the page, allowed host names; None = any host)
SOCIAL_SITES = {
    "instagram_url": ("Instagram", {"instagram.com"}),
    "facebook_url": ("Facebook", {"facebook.com"}),
    "tiktok_url": ("TikTok", {"tiktok.com"}),
    "x_url": ("X", {"x.com", "twitter.com"}),
    "linkedin_url": ("LinkedIn", {"linkedin.com"}),
    "website_url": ("Website", None),
}

PHONE_PATTERN = re.compile(r"^[0-9 +\-()]+$")
_HOST_PATTERN = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")


def check_https_url(value, domains=None):
    """Return the cleaned URL, or raise ValueError saying what is wrong with it."""
    url = value.strip()
    if any(ch.isspace() or ord(ch) < 32 or ch in '<>"\\' for ch in url):
        raise ValueError("The link must not contain spaces or special characters.")
    parts = urlsplit(url)
    if parts.scheme.lower() != "https":
        raise ValueError("The link must start with https://")
    if parts.username or parts.password or parts.port is not None:
        raise ValueError("The link must be a plain https:// address.")
    host = (parts.hostname or "").lower()
    if not _HOST_PATTERN.match(host):
        raise ValueError("The link needs a real site name, e.g. https://example.com")
    if domains is not None and host not in domains | {f"www.{d}" for d in domains}:
        allowed = " or ".join(sorted(domains))
        raise ValueError(f"This link must be on {allowed}.")
    return url


def https_link(domains=None):
    """WTForms validator for an optional https:// link (on ``domains`` if given)."""

    def _validate(form, field):
        if not field.data:
            return
        try:
            field.data = check_https_url(field.data, domains)
        except ValueError as error:
            raise ValidationError(str(error)) from None

    return _validate


def phone_number(form, field):
    if field.data and not PHONE_PATTERN.match(field.data.strip()):
        raise ValidationError("Use digits, spaces, +, -, ( and ) only.")
    if field.data and sum(ch.isdigit() for ch in field.data) < 6:
        raise ValidationError("This phone number looks too short.")

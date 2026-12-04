"""Which EC2 instance and Availability Zone is serving this request.

Read once at start-up from the EC2 instance metadata service, using IMDSv2 (a
session token is required first; Jaime's launch template enforces IMDSv2).
On a laptop the metadata service does not exist, so the footer shows "local".
"""
import os
import urllib.request

METADATA = "http://169.254.169.254/latest"


def _fetch(path, token):
    req = urllib.request.Request(f"{METADATA}/{path}", headers={"X-aws-ec2-metadata-token": token})
    with urllib.request.urlopen(req, timeout=0.5) as resp:
        return resp.read().decode()


def detect():
    try:
        token_req = urllib.request.Request(
            f"{METADATA}/api/token", method="PUT",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"},
        )
        with urllib.request.urlopen(token_req, timeout=0.5) as resp:
            token = resp.read().decode()
        return _fetch("meta-data/instance-id", token), _fetch("meta-data/placement/availability-zone", token)
    except Exception:
        return "local", "local"


def app_version():
    """Release version written by scripts/build_release.sh, or "dev"."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "VERSION")
    try:
        with open(path) as f:
            return f.read().strip() or "dev"
    except OSError:
        return "dev"

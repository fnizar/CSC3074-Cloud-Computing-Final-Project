"""Security headers are sent on every kind of response."""
from app.security_headers import HEADERS
from helpers import add_event


def test_headers_on_pages_errors_and_health(client):
    event = add_event()
    for url in ["/", f"/events/{event.id}", "/login", "/health", "/does-not-exist"]:
        response = client.get(url)
        for name, value in HEADERS.items():
            assert response.headers.get(name) == value, (url, name)


def test_policy_blocks_framing_and_plugins_but_allows_s3_images(client):
    csp = client.get("/").headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in csp
    assert "object-src 'none'" in csp
    assert "https://*.amazonaws.com" in csp


def test_poster_preview_blob_images_are_allowed(client):
    assert "blob:" in client.get("/").headers["Content-Security-Policy"].split("img-src")[1].split(";")[0]

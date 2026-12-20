"""Browser security headers added to every response."""

# Everything the site loads comes from itself. Posters and QR tickets are S3 links
# (https://<bucket>.s3.<region>.amazonaws.com), so images may come from amazonaws.com. blob: is for the poster preview on the event form.
# The base template has one small inline script and some style attributes, so inline
# script and style are allowed; plugins, framing and foreign form targets are not.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "img-src 'self' data: blob: https://*.amazonaws.com; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)

HEADERS = {
    "Content-Security-Policy": CONTENT_SECURITY_POLICY,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def init_app(app):
    @app.after_request
    def add_security_headers(response):
        for name, value in HEADERS.items():
            response.headers.setdefault(name, value)
        return response

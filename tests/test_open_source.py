"""Open-source readiness: every setting is documented, and the community files exist."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def settings_read_by_the_code():
    names = set()
    for folder in ("app", "worker"):
        for path in (ROOT / folder).rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            names.update(re.findall(r'os\.(?:environ\.get|getenv)\(\s*"([A-Z0-9_]+)"', text))
            names.update(re.findall(r'os\.environ\[\s*"([A-Z0-9_]+)"\s*\]', text))
    return names


def settings_in_env_example():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    return set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]+)=", text, flags=re.MULTILINE))


def test_env_example_lists_every_setting_the_code_reads():
    used = settings_read_by_the_code()
    assert {"CAMPUS_CONFIG", "APP_SECRET_KEY", "S3_BUCKET", "SQS_QUEUE_URL"} <= used
    missing = used - settings_in_env_example()
    assert not missing, f"add these to .env.example: {sorted(missing)}"


def test_env_example_keeps_registration_safe():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert not re.search(r"^REGISTRATION_MODE=(?!safe\b)", text, flags=re.MULTILINE)


def test_license_is_mit_with_both_authors():
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert text.startswith("MIT License")
    assert "Nuha Nizar and Jaimelynn Wong" in text


def test_community_files_exist():
    for name in ("CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md",
                 ".github/pull_request_template.md",
                 ".github/ISSUE_TEMPLATE/bug_report.md",
                 ".github/ISSUE_TEMPLATE/feature_request.md"):
        assert (ROOT / name).is_file(), name
    assert "additive" in (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")

"""flask safe-upgrade: the migration step every web server runs before it starts."""
from pathlib import Path

from sqlalchemy import create_engine, inspect

from app import create_app
from app.extensions import db
from conftest import TestConfig

ROOT = Path(__file__).resolve().parent.parent


def app_with_file_db(tmp_path):
    class FileDbConfig(TestConfig):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{(tmp_path / 'fresh.db').as_posix()}"
    return create_app(FileDbConfig)


def tables(app):
    engine = create_engine(app.config["SQLALCHEMY_DATABASE_URI"])
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def run_safe_upgrade(app):
    with app.app_context():
        result = app.test_cli_runner().invoke(args=["safe-upgrade"])
        db.engine.dispose()
    return result


def test_safe_upgrade_creates_every_table_on_an_empty_database(tmp_path):
    app = app_with_file_db(tmp_path)
    result = run_safe_upgrade(app)
    assert result.exit_code == 0, result.output
    assert "up to date" in result.output
    assert {"users", "events", "registrations", "alembic_version"} <= tables(app)
    # Every model table exists, so a new model without a migration would fail here.
    assert set(db.metadata.tables) <= tables(app)


def test_running_it_twice_is_harmless(tmp_path):
    app = app_with_file_db(tmp_path)
    assert run_safe_upgrade(app).exit_code == 0
    second = run_safe_upgrade(app)
    assert second.exit_code == 0, second.output
    assert {"users", "events", "registrations"} <= tables(app)


def test_web_service_runs_it_before_gunicorn():
    service = (ROOT / "deploy" / "cer-web.service").read_text()
    lines = [line.strip() for line in service.splitlines()]
    pre = "ExecStartPre=/opt/cer/venv/bin/flask --app app:create_app safe-upgrade"
    assert pre in lines
    # After load_env.sh (which writes the settings), before the app starts, as the cer user.
    assert lines.index("ExecStartPre=+/opt/cer/deploy/load_env.sh") < lines.index(pre)
    assert lines.index(pre) < next(i for i, l in enumerate(lines) if l.startswith("ExecStart="))
    assert "User=cer" in lines


def test_worker_does_not_migrate():
    assert "safe-upgrade" not in (ROOT / "deploy" / "cer-worker.service").read_text()

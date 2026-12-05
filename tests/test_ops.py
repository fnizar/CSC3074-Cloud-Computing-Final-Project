import zipfile

from app import create_app
from conftest import TestConfig


def test_health_reports_instance(client):
    body = client.get("/health").get_json()
    assert body["status"] == "ok" and body["instance"] == "local"


def test_request_is_logged_with_instance(client, caplog, app):
    app.logger.propagate = True
    with caplog.at_level("INFO"):
        client.get("/login")
    assert any("instance=local" in r.message and "path=/login" in r.message for r in caplog.records)


def test_friendly_500_page(app):
    @app.get("/boom")
    def boom():
        raise RuntimeError("test")
    app.config["PROPAGATE_EXCEPTIONS"] = False
    response = app.test_client().get("/boom")
    assert response.status_code == 500 and b"Something went wrong" in response.data
    assert b"RuntimeError" not in response.data


def test_release_zip_has_what_the_servers_need(tmp_path, monkeypatch):
    import scripts.build_release as br
    monkeypatch.setattr(br, "ROOT", br.ROOT)
    br.main()
    zips = sorted((br.ROOT / "build").glob("app-*.zip"))
    with zipfile.ZipFile(zips[-1]) as zf:
        names = set(zf.namelist())
        assert {"requirements.txt", "VERSION", "app/__init__.py", "worker/worker.py",
                "deploy/load_env.sh", "deploy/cer-web.service", "deploy/nginx-cer.conf",
                "deploy/cloudwatch.json"} <= names
        assert any(n.startswith("migrations/versions/") for n in names)
        assert b"\r\n" not in zf.read("deploy/load_env.sh")
        assert (zf.getinfo("deploy/load_env.sh").external_attr >> 16) & 0o111


def test_database_tls_is_used_when_ca_bundle_is_set(monkeypatch):
    from app import config
    monkeypatch.setenv("DB_SSL_CA", "/etc/cer/rds-global-bundle.pem")
    options = config._engine_options()
    assert options["connect_args"]["ssl"] == {"ca": "/etc/cer/rds-global-bundle.pem", "check_hostname": True}
    monkeypatch.delenv("DB_SSL_CA")
    assert "connect_args" not in config._engine_options()

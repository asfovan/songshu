"""Dashboard token persistence tests."""

import stat


def test_dashboard_token_is_persisted(monkeypatch, tmp_path):
    import zhenguo_cli.web_server as web_server

    token_path = tmp_path / "dashboard_token"

    monkeypatch.delenv("SONGSHU_DASHBOARD_TOKEN", raising=False)
    monkeypatch.setattr(web_server, "get_dashboard_token_path", lambda: token_path)

    token = web_server._load_or_create_session_token()

    assert token
    assert token_path.read_text(encoding="utf-8").strip() == token
    assert stat.S_IMODE(token_path.stat().st_mode) == 0o600
    assert web_server._load_or_create_session_token() == token


def test_dashboard_token_env_override(monkeypatch, tmp_path):
    import zhenguo_cli.web_server as web_server

    monkeypatch.setenv("SONGSHU_DASHBOARD_TOKEN", "from-env")
    monkeypatch.setattr(web_server, "get_dashboard_token_path", lambda: tmp_path / "dashboard_token")

    assert web_server._load_or_create_session_token() == "from-env"
    assert not (tmp_path / "dashboard_token").exists()


def test_dashboard_service_mode_requires_token(monkeypatch):
    from fastapi.testclient import TestClient
    import zhenguo_cli.web_server as web_server

    monkeypatch.setenv("SONGSHU_DASHBOARD_REQUIRE_TOKEN", "1")
    client = TestClient(web_server.app)

    blocked = client.get("/")
    assert blocked.status_code == 401
    assert "token required" in blocked.text

    allowed = client.get(f"/?token={web_server._SESSION_TOKEN}")
    assert allowed.status_code == 200
    assert "window.__SONGSHU_SESSION_TOKEN__" in allowed.text
    assert "songshu_dashboard_token" in allowed.headers.get("set-cookie", "")

    cookie_only = client.get("/")
    assert cookie_only.status_code == 200

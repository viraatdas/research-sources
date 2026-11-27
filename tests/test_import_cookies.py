import importlib.util
import json
import stat
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "import_cookies.py"
spec = importlib.util.spec_from_file_location("import_cookies", SCRIPT)
import_cookies = importlib.util.module_from_spec(spec)
spec.loader.exec_module(import_cookies)


def cookie(name, value, domain):
    return {"name": name, "value": value, "domain": domain, "path": "/", "secure": True}


def test_x_writes_both_cookies_keeps_other_lines_and_is_private(tmp_path):
    env_file = tmp_path / "x.env"
    env_file.write_text("RSRC_X_SEARCH=x-graphql\nCT0=old\n")
    export = [cookie("auth_token", "synthetic-auth", ".x.com"), cookie("ct0", "synthetic-ct0", ".x.com"),
              cookie("guest_id", "ignored", ".x.com"), cookie("auth_token", "other-site", ".example.com")]

    saved = import_cookies.import_x(export, env_file)

    assert saved == ["AUTH_TOKEN", "CT0"]
    assert env_file.read_text() == "RSRC_X_SEARCH=x-graphql\nAUTH_TOKEN=synthetic-auth\nCT0=synthetic-ct0\n"
    assert stat.S_IMODE(env_file.stat().st_mode) == 0o600


def test_x_accepts_twitter_domain(tmp_path):
    env_file = tmp_path / "x.env"
    export = [cookie("auth_token", "a", "twitter.com"), cookie("ct0", "c", ".twitter.com")]
    import_cookies.import_x(export, env_file)
    assert "AUTH_TOKEN=a" in env_file.read_text()


def test_x_missing_cookie_names_it_without_values(tmp_path):
    env_file = tmp_path / "x.env"
    with pytest.raises(import_cookies.CookieImportError) as error:
        import_cookies.import_x([cookie("auth_token", "synthetic-auth", ".x.com")], env_file)
    assert "ct0" in str(error.value)
    assert "synthetic-auth" not in str(error.value)
    assert not env_file.exists()


def test_reddit_keeps_session_cookies_only(tmp_path):
    credential = tmp_path / "rdt" / "credential.json"
    export = [cookie("reddit_session", "synthetic-session", ".reddit.com"), cookie("token_v2", "synthetic-token", ".reddit.com"),
              cookie("ajs_user_id", "ignored", ".reddit.com")]

    saved = import_cookies.import_reddit(export, credential)

    assert saved == ["reddit_session", "token_v2"]
    record = json.loads(credential.read_text())
    assert record["cookies"] == {"reddit_session": "synthetic-session", "token_v2": "synthetic-token"}
    assert stat.S_IMODE(credential.stat().st_mode) == 0o600


def test_reddit_without_session_fails(tmp_path):
    with pytest.raises(import_cookies.CookieImportError, match="reddit_session"):
        import_cookies.import_reddit([cookie("token_v2", "t", ".reddit.com")], tmp_path / "credential.json")


def test_export_must_be_a_list(tmp_path):
    with pytest.raises(import_cookies.CookieImportError, match="JSON list"):
        import_cookies.import_x({"auth_token": "a"}, tmp_path / "x.env")


def test_main_prints_names_not_values(tmp_path, monkeypatch, capsys):
    export_file = tmp_path / "export.json"
    export_file.write_text(json.dumps([cookie("auth_token", "synthetic-auth", ".x.com"), cookie("ct0", "synthetic-ct0", ".x.com")]))
    monkeypatch.setenv("RSRC_X_ENV", str(tmp_path / "x.env"))

    assert import_cookies.main(["x", str(export_file)]) == 0

    out = capsys.readouterr().out
    assert "AUTH_TOKEN, CT0" in out
    assert "synthetic" not in out

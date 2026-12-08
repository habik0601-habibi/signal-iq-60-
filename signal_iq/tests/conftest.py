import pytest

# libsumo ships a newer sqlite3 DLL than Python's; if Python's loads first (the server's
# traffic log uses sqlite3), libsumo then fails to load.  Only the test process uses both,
# so load libsumo first here.  (The server never imports SUMO; the edge never imports sqlite3.)
try:
    import libsumo  # noqa: F401
except ImportError:
    pass

from signal_iq.api import main as api  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_server_files(tmp_path, monkeypatch):
    """Every test gets its own traffic log and accounts; login is off unless a test turns it on."""
    monkeypatch.setattr(api, "DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setattr(api, "USERS_PATH", str(tmp_path / "users.json"))
    monkeypatch.setattr(api, "SECRET_PATH", str(tmp_path / "secret.key"))
    monkeypatch.setattr(api, "SETTINGS_PATH", str(tmp_path / "settings.json"))
    monkeypatch.setattr(api, "LANE_REGIONS_PATH", str(tmp_path / "lane_regions.json"))
    monkeypatch.setattr(api, "AUTH_ENABLED", False)
    api.app_state.__init__()
    yield
    if api.app_state._log is not None:
        api.app_state._log.close()

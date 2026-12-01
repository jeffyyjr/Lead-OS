import pytest

from app import store


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "test-admin-key")
    for name in ("ANTHROPIC_API_KEY", "GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "MESSAGING_WEBHOOK_URL", "CRM_WEBHOOK_URL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(store, "DATABASE_URL", None)
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "test.db")
    store.init_db()

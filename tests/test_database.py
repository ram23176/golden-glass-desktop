"""ডেটাবেস Migration ও সেটিংস সংরক্ষণের টেস্ট।"""

from app.database.connection import Database
from app.database.migrations import MIGRATIONS, run_migrations
from app.services.settings_service import DEFAULTS, SettingsService


def make_db(tmp_path):
    db = Database(tmp_path / "test.db")
    run_migrations(db)
    return db


def test_migrations_create_tables(tmp_path):
    db = make_db(tmp_path)
    tables = {r["name"] for r in db.fetchall("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "app_settings" in tables
    assert "schema_migrations" in tables


def test_migrations_are_idempotent(tmp_path):
    db = make_db(tmp_path)
    latest = max(v for v, _, _ in MIGRATIONS)
    assert run_migrations(db) == latest          # দ্বিতীয়বার চালালেও কিছু ভাঙবে না
    count = db.fetchone("SELECT COUNT(*) AS c FROM schema_migrations")["c"]
    assert count == len(MIGRATIONS)


def test_settings_defaults(tmp_path):
    s = SettingsService(make_db(tmp_path))
    assert s.get("language") == "bn"
    assert s.get("wallpaper_interval_minutes") == 5
    assert s.get("dark_mode") is True
    assert s.get("unknown_key", "x") == "x"


def test_settings_persist_after_reopen(tmp_path):
    path = tmp_path / "persist.db"
    db = Database(path)
    run_migrations(db)
    s = SettingsService(db)
    s.set("language", "en")
    s.set("dark_mode", False)
    s.set("wallpaper_interval_minutes", 15)
    db.close()

    # অ্যাপ আবার চালু করার মতো — নতুন সংযোগ
    db2 = Database(path)
    run_migrations(db2)
    s2 = SettingsService(db2)
    assert s2.get("language") == "en"
    assert s2.get("dark_mode") is False
    assert s2.get("wallpaper_interval_minutes") == 15


def test_settings_reset(tmp_path):
    s = SettingsService(make_db(tmp_path))
    s.set("language", "en")
    s.reset_all()
    assert s.get("language") == DEFAULTS["language"]

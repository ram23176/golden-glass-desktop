"""Phase 8: ব্যাকআপ/রিস্টোর, Windows স্টার্টআপ, single-instance নাম ও নতুন সেটিংসের টেস্ট।
রেজিস্ট্রির টেস্ট একটি আলাদা পরীক্ষামূলক নামে হয় — আসল স্টার্টআপ সেটিং ছোঁয়া হয় না।"""

import ctypes
import json
import sqlite3
import sys
import zipfile
from pathlib import Path

import pytest

from app.database.connection import Database
from app.database.migrations import MIGRATIONS, run_migrations
from app.services import backup_service as bs
from app.services.settings_service import SettingsService

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="শুধু Windows")
LATEST = max(v for v, _, _ in MIGRATIONS)


def make_db(path: Path, language: str) -> Database:
    db = Database(path)
    run_migrations(db)
    SettingsService(db).set("language", language)
    return db


@pytest.fixture
def env(tmp_path):
    live = make_db(tmp_path / "live.db", "bn")
    walls = tmp_path / "walls"
    (walls / "my_photos").mkdir(parents=True)
    (walls / "my_photos" / "a.jpg").write_bytes(b"\xff\xd8fake-jpeg")
    return live, walls, tmp_path


# ---------------- ব্যাকআপ / রিস্টোর ----------------
def test_backup_restore_roundtrip(env):
    live, walls, tmp = env
    SettingsService(live).set("language", "en")
    result = bs.create_backup(live.path, walls, tmp / "b.ggbackup", include_wallpapers=True)
    m = result["manifest"]
    assert m["format"] == bs.BACKUP_FORMAT and m["schema_version"] == LATEST and m["wallpaper_count"] == 1

    SettingsService(live).set("language", "bn")              # ব্যাকআপের পরে বদল
    restored_walls = tmp / "restored_walls"
    out = bs.restore_backup(tmp / "b.ggbackup", live.conn, restored_walls, LATEST)
    assert SettingsService(live).get("language") == "en"      # ব্যাকআপের মান ফিরেছে
    assert out["restored_images"] == 1
    assert (restored_walls / "my_photos" / "a.jpg").read_bytes() == b"\xff\xd8fake-jpeg"


def test_backup_without_images(env):
    live, walls, tmp = env
    bs.create_backup(live.path, walls, tmp / "s.ggbackup", include_wallpapers=False)
    with zipfile.ZipFile(tmp / "s.ggbackup") as zf:
        assert sorted(zf.namelist()) == ["goldenglass.db", "manifest.json"]


def test_inspect_rejects_bad_files(env):
    live, walls, tmp = env
    (tmp / "junk.ggbackup").write_bytes(b"not a zip")
    with pytest.raises(bs.BackupError, match="bk_err_format"):
        bs.inspect_backup(tmp / "junk.ggbackup", LATEST)
    with pytest.raises(bs.BackupError, match="bk_err_missing"):
        bs.inspect_backup(tmp / "nope.ggbackup", LATEST)
    with zipfile.ZipFile(tmp / "wrong.ggbackup", "w") as zf:
        zf.writestr("manifest.json", json.dumps({"format": "something-else"}))
        zf.writestr("goldenglass.db", b"")
    with pytest.raises(bs.BackupError, match="bk_err_format"):
        bs.inspect_backup(tmp / "wrong.ggbackup", LATEST)


def test_newer_backup_is_rejected(env):
    live, walls, tmp = env
    bs.create_backup(live.path, walls, tmp / "n.ggbackup", False)
    with pytest.raises(bs.BackupError, match="bk_err_newer"):
        bs.inspect_backup(tmp / "n.ggbackup", LATEST - 1)     # পুরনো অ্যাপ নতুন ব্যাকআপ পড়বে না


def test_corrupt_database_is_not_restored(env):
    live, walls, tmp = env
    with zipfile.ZipFile(tmp / "c.ggbackup", "w") as zf:
        zf.writestr("manifest.json", json.dumps({"format": bs.BACKUP_FORMAT, "schema_version": 1}))
        zf.writestr("goldenglass.db", b"this is not sqlite" * 100)
    with pytest.raises(bs.BackupError, match="bk_err_corrupt"):
        bs.restore_backup(tmp / "c.ggbackup", live.conn, tmp / "w", LATEST)
    assert SettingsService(live).get("language") == "bn"      # কিছুই বদলায়নি


def test_zip_slip_is_blocked(env):
    live, walls, tmp = env
    bs.create_backup(live.path, walls, tmp / "z.ggbackup", False)
    with zipfile.ZipFile(tmp / "z.ggbackup", "a") as zf:
        zf.writestr("wallpapers/../../evil.txt", "pwned")
        zf.writestr("wallpapers/C:/evil2.txt", "pwned")
        zf.writestr("wallpapers/ok/fine.jpg", "fine")
    target = tmp / "safe_walls"
    bs.restore_backup(tmp / "z.ggbackup", live.conn, target, LATEST)
    assert not (tmp / "evil.txt").exists() and not (tmp.parent / "evil.txt").exists()
    assert (target / "ok" / "fine.jpg").exists()
    assert [p.name for p in target.rglob("*") if p.is_file()] == ["fine.jpg"]


def test_old_backup_gets_migrated(env):
    """পুরনো ভার্সনের (কম টেবিলের) ব্যাকআপ রিস্টোর করলে নতুন টেবিল যোগ হয়।"""
    live, walls, tmp = env
    old = sqlite3.connect(str(tmp / "old.db"))
    old.execute("CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, name TEXT, applied_at TEXT)")
    old.execute("INSERT INTO schema_migrations VALUES (1, 'create_app_settings', 'x')")
    old.execute("CREATE TABLE app_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL)")
    old.execute("""INSERT INTO app_settings VALUES ('language', '"en"', 'x')""")
    old.commit()
    old.close()
    with zipfile.ZipFile(tmp / "old.ggbackup", "w") as zf:
        zf.writestr("manifest.json", json.dumps({"format": bs.BACKUP_FORMAT, "schema_version": 1}))
        zf.write(tmp / "old.db", "goldenglass.db")
    bs.restore_backup(tmp / "old.ggbackup", live.conn, tmp / "w", LATEST)
    assert run_migrations(live) == LATEST
    tables = {r[0] for r in live.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"wallpapers", "themes", "widget_settings", "backup_history"} <= tables
    assert SettingsService(live).get("language") == "en"


def test_prune_auto_backups(tmp_path):
    for i in range(5):
        (tmp_path / f"GoldenGlass-Auto-2026010{i}-000000.ggbackup").write_bytes(b"x")
    (tmp_path / "GoldenGlass-Backup-manual.ggbackup").write_bytes(b"x")    # হাতে তৈরি — মোছা হবে না
    removed = bs.prune_auto_backups(tmp_path, keep=3)
    assert len(removed) == 2
    names = sorted(p.name for p in tmp_path.iterdir())
    assert "GoldenGlass-Backup-manual.ggbackup" in names and len(names) == 4


# ---------------- Windows স্টার্টআপ ----------------
@windows_only
def test_startup_enable_disable(monkeypatch):
    import winreg
    from app.services import startup_service as ss
    monkeypatch.setattr(ss, "VALUE_NAME", "GoldenGlassDesktop_PYTEST")
    try:
        assert ss.status() == "off"
        ss.enable()
        assert ss.status() == "on"
        assert ss._read(ss.RUN_KEY, ss.VALUE_NAME).endswith("--startup")
        # Task Manager থেকে বন্ধ করার মতো চিহ্ন
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, ss.APPROVED_KEY) as k:
            winreg.SetValueEx(k, ss.VALUE_NAME, 0, winreg.REG_BINARY, bytes([3] + [0] * 11))
        assert ss.status() == "disabled_by_user"
        ss.enable()                                      # ব্যবহারকারী আবার চালু করলে চিহ্ন সরে
        assert ss.status() == "on"
        ss.disable()
        assert ss.status() == "off"
    finally:
        ss.disable()


@windows_only
def test_startup_refresh_skipped_in_sandbox(monkeypatch):
    """টেস্ট/bundle যাচাইয়ের সময় আসল স্টার্টআপ কমান্ড বদলানো যাবে না।"""
    import winreg
    from app.core import paths
    from app.services import startup_service as ss
    monkeypatch.setattr(ss, "VALUE_NAME", "GoldenGlassDesktop_PYTEST")
    try:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, ss.RUN_KEY) as k:
            winreg.SetValueEx(k, ss.VALUE_NAME, 0, winreg.REG_SZ, '"C:\\old\\GoldenGlass.exe" --startup')
        monkeypatch.setattr(paths, "SANDBOX", True)
        ss.refresh_command()
        assert ss._read(ss.RUN_KEY, ss.VALUE_NAME) == '"C:\\old\\GoldenGlass.exe" --startup'
        monkeypatch.setattr(paths, "SANDBOX", False)
        ss.refresh_command()
        assert ss._read(ss.RUN_KEY, ss.VALUE_NAME) == ss.command()
    finally:
        ss.disable()


# ---------------- Explorer Right-click মেনু ----------------
@windows_only
def test_context_menu_refresh_fixes_stale_command(monkeypatch, qapp):
    """মেনু ভুল প্রোগ্রাম বা মুছে যাওয়া আইকনের দিকে থাকলে অ্যাপ চালু হলে নিজেই ঠিক হয়।"""
    import winreg
    from app.core import paths
    from app.core.i18n import get_strings
    from app.services import shell_integration as si
    # আসল Directory\shell নয় — Explorer-এ দেখা যায় না এমন আলাদা key
    monkeypatch.setattr(si, "KEY_PATH", r"Software\GoldenGlassPytest\FolderColor")
    monkeypatch.setattr(paths, "SANDBOX", False)
    strings = get_strings("en")
    first = si.FOLDER_COLORS[0][0]
    cmd_key = f"{si.KEY_PATH}\\shell\\00_{first}\\command"
    try:
        assert si.refresh(strings) is False                 # মেনু বন্ধ → কিছুই করা হয় না
        si.register(strings)
        assert si.is_current() and si.refresh(strings) is False

        # build-এর পুরনো বাগের মতো: main.py ছাড়া python.exe
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, cmd_key) as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, f'"python.exe" "--folder-color" "{first}" "%1"')
        assert not si.is_current()
        monkeypatch.setattr(paths, "SANDBOX", True)
        assert si.refresh(strings) is False                 # টেস্ট/যাচাইয়ে ছোঁয়া হয় না
        monkeypatch.setattr(paths, "SANDBOX", False)
        assert si.refresh(strings) is True and si.is_current()

        (si.SHELL_ICON_DIR / "golden-glass.ico").unlink()  # আইকন মুছে গেলেও আবার লেখা হয়
        assert not si.is_current()
        assert si.refresh(strings) is True and si.is_current()
    finally:
        si.unregister()
        si._delete_tree(winreg.HKEY_CURRENT_USER, r"Software\GoldenGlassPytest")


# ---------------- Single instance নাম ----------------
@windows_only
def test_server_name_same_for_short_and_long_paths(tmp_path, monkeypatch):
    from app.core import single_instance as si
    long_dir = tmp_path / "LongFolderName With Space"
    long_dir.mkdir()
    buf = ctypes.create_unicode_buffer(1024)
    ctypes.windll.kernel32.GetShortPathNameW(str(long_dir), buf, 1024)
    short = buf.value
    monkeypatch.setattr(si, "USER_DATA_DIR", Path(long_dir))
    a = si.server_name()
    monkeypatch.setattr(si, "USER_DATA_DIR", Path(short))
    assert si.server_name() == a


# ---------------- নতুন সেটিংস ----------------
def test_notifications_and_start_minimized_persist(tmp_path, qapp):
    from app.controllers.app_controller import AppController
    db = make_db(tmp_path / "s.db", "bn")
    settings = SettingsService(db)
    a = AppController(settings)
    assert a.notificationsEnabled is True and a.startMinimized is True       # ডিফল্ট
    a.setProperty("notificationsEnabled", False)
    a.setProperty("startMinimized", False)
    b = AppController(settings)
    assert b.notificationsEnabled is False and b.startMinimized is False


def test_backup_controller_rejects_bad_file(tmp_path, qapp):
    from app.controllers.backup_controller import BackupController
    db = make_db(tmp_path / "bc.db", "bn")
    ctrl = BackupController(db, SettingsService(db))
    got = []
    ctrl.notify.connect(lambda key, args: got.append(key))
    (tmp_path / "bad.ggbackup").write_text("nope")
    ctrl.inspectRestore(str(tmp_path / "bad.ggbackup"))
    assert got == ["bk_err_format"] and ctrl.pending == {}

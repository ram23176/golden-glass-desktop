"""Error handling: নষ্ট ডেটাবেস, বন্ধ সংযোগ, নষ্ট সেটিং, হারিয়ে যাওয়া ফাইল, দুর্বল কম্পিউটার।"""

import pytest

from app.database.connection import Database, open_database
from app.database.migrations import run_migrations
from app.services.settings_service import SettingsService


def test_corrupt_database_is_moved_aside(tmp_path):
    db_path = tmp_path / "goldenglass.db"
    db_path.write_bytes(b"A" * 4096)                      # ডেটাবেস নয় — নষ্ট ফাইল
    db, moved = open_database(db_path)
    assert moved is not None and moved.exists()
    assert moved.read_bytes() == b"A" * 4096              # পুরনো ফাইল মোছা হয়নি, শুধু সরানো
    run_migrations(db)
    SettingsService(db).set("language", "en")            # নতুন ডেটাবেস কাজ করে
    assert SettingsService(db).get("language") == "en"
    db.close()


def test_healthy_database_is_untouched(tmp_path):
    db_path = tmp_path / "goldenglass.db"
    db = Database(db_path)
    run_migrations(db)
    SettingsService(db).set("language", "en")
    db.close()
    db2, moved = open_database(db_path)
    assert moved is None and SettingsService(db2).get("language") == "en"
    db2.close()


def test_closed_database_is_safe(tmp_path):
    db = Database(tmp_path / "x.db")
    run_migrations(db)
    db.close()
    assert db.fetchall("SELECT * FROM app_settings") == []
    assert db.fetchone("SELECT 1") is None
    assert db.execute("DELETE FROM app_settings") is None
    db.close()                                             # দুবার বন্ধ করলেও সমস্যা নেই


def test_broken_setting_value_falls_back(tmp_path):
    db = Database(tmp_path / "s.db")
    run_migrations(db)
    db.execute("INSERT INTO app_settings (key, value, updated_at) VALUES ('language', '{broken', 'x')")
    assert SettingsService(db).get("language") == "bn"
    assert SettingsService(db).has("language") and not SettingsService(db).has("nope")


def test_missing_wallpaper_file_is_reported_not_crashing(tmp_path, qapp, monkeypatch):
    from PySide6.QtGui import QColor, QImage
    from app.controllers import wallpaper_controller as wc
    from app.services.wallpaper_library import WallpaperLibrary
    from app.utils.thumbnail_provider import ThumbnailProvider
    monkeypatch.setattr(wc.windows_wallpaper, "apply_wallpaper", lambda *a, **k: True)
    monkeypatch.setattr(wc.windows_wallpaper, "list_monitors", lambda: [])
    img_dir = tmp_path / "bundled" / "space"
    img_dir.mkdir(parents=True)
    img = QImage(1920, 1080, QImage.Format.Format_RGB32)
    img.fill(QColor("#123456"))
    img.save(str(img_dir / "a.png"))
    db = Database(tmp_path / "w.db")
    run_migrations(db)
    ctrl = wc.WallpaperController(WallpaperLibrary(db, tmp_path / "bundled", tmp_path / "user"),
                                  SettingsService(db), ThumbnailProvider(tmp_path / "thumbs"))
    got = []
    ctrl.notify.connect(lambda key, args: got.append(key))
    (img_dir / "a.png").unlink()                           # ব্যবহারকারী ফাইলটি মুছে ফেলেছেন
    ctrl.applyWallpaper(ctrl.model.ids()[0], -1)
    assert got == ["n_file_missing"]


def test_missing_icon_gives_empty_image_not_crash(qapp, tmp_path):
    from PySide6.QtCore import QSize
    from app.utils.icon_provider import IconImageProvider
    provider = IconImageProvider(tmp_path)
    img = provider.requestImage("does-not-exist/ffffff", QSize(), QSize(32, 32))
    assert img.width() == 32                              # স্বচ্ছ ফাঁকা ছবি
    img2 = provider.requestImage("../../etc/passwd/ffffff", QSize(), QSize(16, 16))
    assert img2.width() == 16                             # পাথ ট্রিক কাজ করে না


@pytest.mark.parametrize("ram_gb,cores,expected", [(4, 8, True), (16, 4, True), (16, 12, False)])
def test_auto_performance_mode_on_first_run(tmp_path, qapp, monkeypatch, ram_gb, cores, expected):
    import psutil

    import main

    class FakeMem:
        total = ram_gb * 1024 ** 3

    monkeypatch.setattr(psutil, "virtual_memory", lambda: FakeMem())
    monkeypatch.setattr(psutil, "cpu_count", lambda logical=True: cores)
    db = Database(tmp_path / f"p{ram_gb}{cores}.db")
    run_migrations(db)
    holder = type("H", (), {})()
    holder.settings = SettingsService(db)
    main.GoldenGlassApp._auto_performance_mode(holder)
    assert holder.settings.get("performance_mode") is expected
    # ব্যবহারকারী পরে বদলালে আর বদলানো হয় না
    holder.settings.set("performance_mode", not expected)
    main.GoldenGlassApp._auto_performance_mode(holder)
    assert holder.settings.get("performance_mode") is (not expected)

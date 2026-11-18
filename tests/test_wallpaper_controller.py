"""WallpaperController-এর টেস্ট — ইমপোর্ট থ্রেড, ফিল্টার, Auto Changer টাইমার ও সেটিংস সংরক্ষণ।
Windows-এর আসল ওয়ালপেপার যেন না বদলায়, তাই apply_wallpaper নকল (mock) করা হয়েছে।"""

import time

import pytest
from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QColor, QImage

from app.controllers import wallpaper_controller as wc
from app.database.connection import Database
from app.database.migrations import run_migrations
from app.services.settings_service import SettingsService
from app.services.wallpaper_library import WallpaperLibrary
from app.utils.thumbnail_provider import ThumbnailProvider


def make_image(path, color):
    path.parent.mkdir(parents=True, exist_ok=True)
    img = QImage(1920, 1080, QImage.Format.Format_RGB32)
    img.fill(QColor(color))
    img.save(str(path))
    return path


@pytest.fixture
def env(tmp_path, qapp, monkeypatch):
    applied = []
    monkeypatch.setattr(wc.windows_wallpaper, "apply_wallpaper",
                        lambda path, fit="fill", monitor_id=None: applied.append(path) or True)
    monkeypatch.setattr(wc.windows_wallpaper, "apply_fit", lambda fit: True)
    monkeypatch.setattr(wc.windows_wallpaper, "list_monitors", lambda: [])

    for i, cat in enumerate(["hanuman", "hanuman", "sunset"]):
        make_image(tmp_path / "bundled" / cat / f"img{i}.png", f"#{i}0{i}0{i}0")

    db = Database(tmp_path / "c.db")
    run_migrations(db)
    settings = SettingsService(db)
    ctrl = wc.WallpaperController(
        WallpaperLibrary(db, tmp_path / "bundled", tmp_path / "user"),
        settings, ThumbnailProvider(tmp_path / "thumbs"),
    )
    return ctrl, settings, applied, tmp_path, db


def wait_for(cond, timeout=10.0):
    end = time.time() + timeout
    while not cond() and time.time() < end:
        QCoreApplication.processEvents()
        time.sleep(0.02)
    assert cond(), "সময়ের মধ্যে শেষ হয়নি"


def test_initial_state(env):
    ctrl, *_ = env
    assert ctrl.totalCount == 3
    assert ctrl.model.count == 3
    assert ctrl.autoEnabled is False          # অনুমতি ছাড়া অটো চালু হয় না
    assert ctrl.intervalMinutes == 5          # ডিফল্ট ৫ মিনিট


def test_filter_and_search(env):
    ctrl, *_ = env
    ctrl.setFilter("hanuman")
    assert ctrl.model.count == 2
    ctrl.setFilter("all")
    ctrl.setSearch("সূর্যাস্ত")                 # বাংলা ক্যাটাগরি নামে সার্চ
    assert ctrl.model.count == 1


def test_apply_next_previous(env):
    ctrl, settings, applied, *_ = env
    ids = ctrl.model.ids()
    ctrl.applyWallpaper(ids[0], -1)
    assert ctrl.currentId == ids[0]
    ctrl.next()
    assert ctrl.currentId == ids[1]
    ctrl.previous()
    assert ctrl.currentId == ids[0]
    assert len(applied) == 3
    assert settings.get("wallpaper_current_id") == ids[0]


def test_auto_timer_and_pause(env):
    ctrl, settings, applied, *_ = env
    ctrl.setAutoEnabled(True)
    assert ctrl.nextChangeAt > time.time() * 1000
    assert settings.get("wallpaper_auto_enabled") is True
    ctrl._on_timer()                           # টাইমার ফুরিয়েছে এমন ভান
    assert len(applied) == 1
    ctrl.togglePause()
    assert ctrl.paused and ctrl.nextChangeAt == 0
    ctrl.togglePause()
    assert not ctrl.paused and ctrl.nextChangeAt > 0


def test_interval_is_clamped_and_saved(env):
    ctrl, settings, *_ = env
    ctrl.setIntervalMinutes(0)
    assert ctrl.intervalMinutes == 1
    ctrl.setIntervalMinutes(99999)
    assert ctrl.intervalMinutes == 1440
    ctrl.setIntervalMinutes(15)
    assert settings.get("wallpaper_interval_minutes") == 15


def test_favorites_only_rotation(env):
    ctrl, _, applied, *_ = env
    ids = ctrl.model.ids()
    ctrl.toggleFavorite(ids[2])
    ctrl.setFavoritesOnly(True)
    assert ctrl.poolSize == 1
    ctrl.next()
    assert ctrl.currentId == ids[2]


def test_import_in_background_thread(env):
    ctrl, _, _, tmp_path, _ = env
    a = make_image(tmp_path / "pics" / "new1.png", "#123456")
    b = make_image(tmp_path / "pics" / "new2.png", "#654321")
    ctrl.importFiles([str(a), str(b), str(a)], "space")   # তৃতীয়টি ডুপ্লিকেট
    wait_for(lambda: not ctrl.importing)
    assert ctrl.totalCount == 5
    assert ctrl.filterCategory == "all"        # "সব" দেখা হচ্ছিল, তাই সেখানেই থাকে
    ctrl.setFilter("space")
    assert ctrl.model.count == 2


def test_import_switches_to_target_category(env):
    ctrl, _, _, tmp_path, _ = env
    ctrl.setFilter("hanuman")                  # অন্য ক্যাটাগরি খোলা ছিল
    a = make_image(tmp_path / "pics" / "n.png", "#ABCDEF")
    ctrl.importFiles([str(a)], "river")
    wait_for(lambda: not ctrl.importing)
    assert ctrl.filterCategory == "river"      # নতুন ছবি যেন সঙ্গে সঙ্গে দেখা যায়
    assert ctrl.model.count == 1


def test_settings_survive_restart(env):
    ctrl, settings, _, tmp_path, db = env
    ctrl.setOrder("random")
    ctrl.setFitMode("fit")
    ctrl.setRotationCategory("sunset")
    again = wc.WallpaperController(
        WallpaperLibrary(db, tmp_path / "bundled", tmp_path / "user"),
        settings, ThumbnailProvider(tmp_path / "thumbs"),
    )
    assert (again.order, again.fitMode, again.rotationCategory) == ("random", "fit", "sunset")

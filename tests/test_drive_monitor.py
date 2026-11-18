"""Drive Monitor-এর টেস্ট।
Explorer আইকনের রেজিস্ট্রি টেস্ট এমন একটি ড্রাইভ অক্ষরে হয় যা কম্পিউটারে নেই — তাই Explorer-এ কিছু দেখা যায় না।"""

import string
import sys

import pytest

from app.database.connection import Database
from app.database.migrations import run_migrations
from app.services.drive_icon_service import DriveIconService
from app.services.drive_service import DriveInfo, band_for, format_bytes, list_drives
from app.services.settings_service import SettingsService

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="শুধু Windows")


def unused_letter() -> str:
    used = {d.letter for d in list_drives()}
    return next(ch for ch in reversed(string.ascii_uppercase) if ch not in used)


def fake_drive(letter, free_percent, kind="ssd"):
    total = 100 * 1024 ** 3
    free = int(total * free_percent / 100)
    return DriveInfo(letter, f"{letter}:\\", "Test", "NTFS", "fixed", kind, "nvme", "", True, False,
                     total, total - free, free)


# ---------------- নিয়ম ----------------
@pytest.mark.parametrize("free,band", [
    (100, "good"), (50, "good"), (49.9, "warn"), (20, "warn"),
    (19.9, "low"), (10, "low"), (9.9, "critical"), (0, "critical"),
])
def test_band_thresholds_match_spec(free, band):
    assert band_for(free) == band


def test_format_bytes():
    assert format_bytes(0) == "0 B"
    assert format_bytes(1536) == "2 KB"
    assert format_bytes(81.4 * 1024 ** 3) == "81.4 GB"
    assert format_bytes(231 * 1024 ** 3) == "231 GB"
    assert format_bytes(2 * 1024 ** 4) == "2.0 TB"


def test_drive_percentages():
    d = fake_drive("X", 35)
    assert round(d.free_percent) == 35 and round(d.used_percent) == 65 and d.band == "warn"


# ---------------- আসল ড্রাইভ শনাক্তকরণ ----------------
def test_detects_system_drive():
    drives = list_drives()
    assert drives, "কোনো ড্রাইভ পাওয়া যায়নি"
    system = [d for d in drives if d.is_system]
    assert len(system) == 1
    s = system[0]
    assert s.ready and s.total > 0 and 0 <= s.free <= s.total
    assert s.kind in ("ssd", "hdd", "fixed", "usb")


# ---------------- File Explorer ড্রাইভ আইকন ----------------
@pytest.fixture
def icon_service(qapp, tmp_path):
    db = Database(":memory:")
    run_migrations(db)
    return DriveIconService(db, tmp_path / "icons")


@windows_only
def test_explorer_icon_apply_and_restore(icon_service):
    letter = unused_letter()
    svc = icon_service
    assert svc.read_registry_icon(letter) is None
    try:
        assert svc.apply(letter, "color", "#EF4444", "ssd") is None
        path = svc.read_registry_icon(letter)
        assert path and path.endswith(".ico")
        assert len(list(svc.icons_dir.glob("*.ico"))) == 1

        assert svc.apply(letter, "color", "#22C55E", "ssd") is None     # রং বদলালে পুরনো ফাইল মোছে
        assert len(list(svc.icons_dir.glob("*.ico"))) == 1
        assert svc.read_registry_icon(letter) != path

        assert svc.restore(letter) is None
        assert svc.read_registry_icon(letter) is None
        assert list(svc.icons_dir.glob("*.ico")) == []
        assert svc.restore(letter) == "dr_err_not_customized"
    finally:
        svc._delete_registry_icon(letter)


@windows_only
def test_explorer_icon_keeps_original_value(icon_service):
    """আগে থেকে অন্য কোনো কাস্টম আইকন থাকলে Restore-এর পর সেটিই ফিরে আসে।"""
    letter = unused_letter()
    svc = icon_service
    original = r"C:\Windows\System32\imageres.dll,30"
    try:
        svc._write_registry_icon(letter, original)
        svc.apply(letter, "color", "#9B5CFF", "usb")
        assert svc.read_registry_icon(letter) != original
        svc.restore(letter)
        assert svc.read_registry_icon(letter) == original
    finally:
        svc._delete_registry_icon(letter)


@windows_only
def test_auto_icon_follows_free_space(icon_service):
    letter = unused_letter()
    svc = icon_service
    colors = {"good": "#22C55E", "warn": "#FACC15", "low": "#FF8C00", "critical": "#EF4444"}
    try:
        svc.apply(letter, "auto", colors["good"], "ssd")
        assert svc.update_auto([fake_drive(letter, 80)], colors) is False      # একই অবস্থা → কিছু বদলায় না
        assert svc.update_auto([fake_drive(letter, 5)], colors) is True        # জায়গা কমেছে → লাল
        assert svc.get(letter)["color_hex"] == colors["critical"]
        assert svc.get(letter)["mode"] == "auto"
    finally:
        svc.restore(letter)
        svc._delete_registry_icon(letter)


# ---------------- Controller (অ্যাপের মনিটর) ----------------
def test_monitor_color_and_band_colors_persist(qapp, tmp_path):
    from app.controllers.drive_controller import DriveController
    db = Database(":memory:")
    run_migrations(db)
    settings = SettingsService(db)
    ctrl = DriveController(db, settings, DriveIconService(db, tmp_path / "icons"))
    letter = ctrl.drives[0]["letter"]

    ctrl.setMonitorColor(letter, "#9b5cff")
    entry = next(d for d in ctrl.drives if d["letter"] == letter)
    assert entry["customColor"] == "#9B5CFF" and entry["barColor"] == "#9B5CFF"

    ctrl.setMonitorColor(letter, "")                      # আবার স্বয়ংক্রিয়
    entry = next(d for d in ctrl.drives if d["letter"] == letter)
    assert entry["customColor"] == "" and entry["barColor"] == entry["autoColor"]

    ctrl.setBandColor("good", "#123456")
    assert settings.get("drive_band_colors")["good"] == "#123456"
    again = DriveController(db, settings, DriveIconService(db, tmp_path / "icons"))
    assert again.bandColors["good"] == "#123456"
    again.resetBandColors()
    assert again.bandColors["good"] == "#22C55E"

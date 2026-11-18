"""ডেস্কটপ উইজেটের টেস্ট (কোনো প্রোগ্রাম আসলে চালু করা হয় না)।"""

import sys

import pytest

from app.database.connection import Database
from app.database.migrations import run_migrations
from app.services import widget_service as ws


@pytest.fixture
def svc(qapp):
    db = Database(":memory:")
    run_migrations(db)
    return ws.WidgetService(db)


# ---------------- সেটিংস ----------------
def test_defaults_all_widgets_off(svc):
    for wid in ws.WIDGET_IDS:
        c = svc.config(wid)
        assert c["enabled"] is False                 # ব্যবহারকারী চালু না করলে ডেস্কটপে কিছু আসে না
        assert c["alwaysOnTop"] is False
        assert (c["width"], c["height"]) == ws.DEFAULTS[wid]["size"]
    assert svc.config("clock")["options"] == {"hour24": False, "showSeconds": False, "showDate": True}


def test_update_clamps_values(svc):
    svc.update("clock", opacity=5.0, width=10, height=10, enabled=True)
    c = svc.config("clock")
    assert c["opacity"] == 1.0
    assert (c["width"], c["height"]) == ws.DEFAULTS["clock"]["min"]
    svc.update("clock", opacity=0.0)
    assert svc.config("clock")["opacity"] == 0.2
    svc.update("unknown_widget", enabled=True)       # উপেক্ষিত


def test_options_only_known_keys(svc):
    svc.set_option("system", "cpu", False)
    svc.set_option("system", "hacker", True)
    opts = svc.config("system")["options"]
    assert opts["cpu"] is False and "hacker" not in opts


def test_corrupt_options_fall_back(svc):
    svc.update("clock", enabled=True)
    svc.db.execute("UPDATE widget_settings SET options = 'not json' WHERE widget_id = 'clock'")
    assert svc.config("clock")["options"]["showDate"] is True


# ---------------- শর্টকাট ----------------
def test_shortcuts_add_dup_max_remove(svc, tmp_path):
    files = []
    for i in range(ws.MAX_SHORTCUTS + 1):
        f = tmp_path / f"app{i}.exe"
        f.write_bytes(b"")
        files.append(f)
    first = svc.add_shortcut("App 0", str(files[0]))
    assert first is not None
    assert svc.add_shortcut("Again", str(files[0]).upper()) is None          # একই ফাইল দুবার নয়
    for f in files[1:ws.MAX_SHORTCUTS]:
        assert svc.add_shortcut(f.stem, str(f)) is not None
    assert svc.add_shortcut("Too many", str(files[-1])) is None              # সর্বোচ্চ সংখ্যা
    svc.remove_shortcut(first)
    assert len(svc.shortcuts()) == ws.MAX_SHORTCUTS - 1


def test_launch_missing_file_reports_error(tmp_path):
    assert ws.launch(str(tmp_path / "nope.exe")) == "sc_err_missing"
    assert ws.launch("") == "sc_err_missing"


@pytest.mark.skipif(sys.platform != "win32", reason="শুধু Windows")
def test_detect_presets_finds_system_tools():
    keys = {p["key"] for p in ws.detect_presets()}
    assert {"explorer", "settings"} <= keys


# ---------------- Controller ----------------
@pytest.fixture
def ctrl(svc):
    from app.controllers.app_controller import AppController
    from app.controllers.system_monitor import SystemMonitor
    from app.controllers.widget_controller import WidgetController
    from app.services.settings_service import SettingsService
    monitor = SystemMonitor()
    c = WidgetController(svc, monitor, AppController(SettingsService(svc.db)))
    return c, svc, monitor


def test_positions_are_on_screen(ctrl):
    c, svc, _ = ctrl
    for wid in ws.WIDGET_IDS:
        cfg = svc.config(wid)
        assert cfg["x"] is not None and cfg["y"] is not None


def test_offscreen_position_is_rescued(ctrl):
    c, svc, _ = ctrl
    svc.update("clock", x=-50000, y=-50000)          # যেমন দ্বিতীয় মনিটর খুলে ফেলা হয়েছে
    c.setEnabled("clock", True)
    cfg = svc.config("clock")
    assert cfg["x"] > -10000 and cfg["y"] > -10000


def test_geometry_save_and_reset(ctrl):
    c, svc, _ = ctrl
    c.saveGeometry("system", 100, 120, 400, 300)
    cfg = svc.config("system")
    assert (cfg["x"], cfg["y"], cfg["width"], cfg["height"]) == (100, 120, 400, 300)
    reset = []
    c.geometryReset.connect(reset.append)
    c.resetPosition("system")
    assert reset == ["system"]
    assert (svc.config("system")["width"], svc.config("system")["height"]) == ws.DEFAULTS["system"]["size"]


def test_system_widget_keeps_monitor_running(ctrl):
    c, svc, monitor = ctrl
    monitor.setPaused(True)                  # মূল উইন্ডো লুকানো
    assert monitor.running is False
    c.setEnabled("system", True)             # উইজেট চালু → তথ্য দরকার
    assert monitor.running is True
    c.setEnabled("system", False)
    assert monitor.running is False
    monitor.setPaused(False)
    assert monitor.running is True


def test_values_and_color(ctrl):
    c, svc, _ = ctrl
    c.setValue("clock", "color", "#ff4fa3")
    c.setValue("clock", "alwaysOnTop", 1)
    c.setValue("clock", "bogus", 1)
    cfg = svc.config("clock")
    assert cfg["color"] == "#FF4FA3" and cfg["alwaysOnTop"] is True
    c.setValue("clock", "color", "")
    assert svc.config("clock")["color"] == ""


@pytest.mark.skipif(sys.platform != "win32", reason="শুধু Windows")
def test_add_preset_and_custom(ctrl, tmp_path):
    c, svc, _ = ctrl
    c.addPreset("explorer")
    names = [s["name"] for s in c.shortcuts]
    assert names == ["File Explorer"]
    assert all(p["key"] != "explorer" for p in c.presets)     # যোগ করা preset আর তালিকায় নেই
    f = tmp_path / "MyTool.exe"
    f.write_bytes(b"")
    c.addCustom(str(f))
    assert [s["name"] for s in c.shortcuts] == ["File Explorer", "MyTool"]

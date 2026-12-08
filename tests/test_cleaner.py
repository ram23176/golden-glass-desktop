"""RAM Cleaner-এর টেস্ট — সব ফাইল pytest-এর অস্থায়ী ফোল্ডারে; আসল Temp/Recycle Bin ছোঁয়া হয় না।"""

import os
import subprocess
import sys
import time

import psutil
import pytest
from PySide6.QtCore import QCoreApplication

from app.database.connection import Database
from app.database.migrations import run_migrations
from app.services import cleaner_service as cs
from app.services.settings_service import SettingsService

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="শুধু Windows")
DAY = 24 * 3600


def make_file(path, size=1000, age_s=0):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    if age_s:
        t = time.time() - age_s
        os.utime(path, (t, t))
    return path


def age_dir(path, age_s):
    t = time.time() - age_s
    os.utime(path, (t, t))


# ---------------- স্ক্যান ও মোছা ----------------
def test_scan_and_clean_respect_age(tmp_path):
    root = tmp_path / "Temp"
    old = make_file(root / "old.tmp", 1000, 2 * DAY)
    new = make_file(root / "new.tmp", 500)
    nested_old = make_file(root / "sub" / "deep" / "a.log", 300, 2 * DAY)
    readonly = make_file(root / "ro.tmp", 200, 2 * DAY)
    os.chmod(readonly, 0o444)
    age_dir(root / "sub" / "deep", 2 * DAY)
    age_dir(root / "sub", 2 * DAY)

    found = cs._scan_dirs([root], cs.TEMP_MIN_AGE_S)
    assert (found.files, found.size) == (3, 1500)                      # নতুন ফাইল গোনা হয় না

    done = cs._clean_dirs([root], cs.TEMP_MIN_AGE_S)
    assert (done.files, done.freed, done.skipped) == (3, 1500, 0)
    assert new.exists() and root.is_dir()                              # নতুন ফাইল ও মূল ফোল্ডার থাকে
    assert not old.exists() and not nested_old.exists() and not readonly.exists()
    assert not (root / "sub").exists()                                 # খালি পুরনো ফোল্ডার মুছে যায়


def test_recent_empty_folder_is_kept(tmp_path):
    """এইমাত্র কোনো প্রোগ্রাম তৈরি করা খালি ফোল্ডার — মোছা হবে না।"""
    root = tmp_path / "Temp"
    (root / "just-made").mkdir(parents=True)
    cs._clean_dirs([root], cs.TEMP_MIN_AGE_S)
    assert (root / "just-made").is_dir()


def test_without_age_everything_inside_goes(tmp_path):
    root = tmp_path / "Cache"
    make_file(root / "f1", 10)
    make_file(root / "d" / "f2", 20)
    done = cs._clean_dirs([root], 0)
    assert (done.files, done.freed) == (2, 30)
    assert root.is_dir() and list(root.iterdir()) == []


@windows_only
def test_file_in_use_is_skipped(tmp_path):
    root = tmp_path / "Cache"
    busy = make_file(root / "busy.bin", 100)
    make_file(root / "free.bin", 50)
    with open(busy, "rb"):                     # Python delete-share ছাড়া খোলে → মোছা যায় না
        done = cs._clean_dirs([root], 0)
    assert (done.files, done.freed, done.skipped) == (1, 50, 1)
    assert busy.exists()


@windows_only
def test_junction_is_never_followed(tmp_path):
    """Temp-এর ভেতরের junction যদি অন্য ফোল্ডারে নির্দেশ করে — সেখানকার ফাইল অক্ষত থাকবে।"""
    import _winapi
    outside = tmp_path / "Documents"
    precious = make_file(outside / "important.docx", 999, 3 * DAY)
    root = tmp_path / "Temp"
    root.mkdir()
    _winapi.CreateJunction(str(outside), str(root / "link"))
    assert cs._scan_dirs([root], 0).files == 0
    cs._clean_dirs([root], 0)
    assert precious.exists() and (root / "link").exists()


def test_category_roots_find_browser_profiles(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    chrome = tmp_path / "Google" / "Chrome" / "User Data"
    for profile in ("Default", "Profile 1"):
        (chrome / profile / "Cache").mkdir(parents=True)
        (chrome / profile / "Preferences").write_text("{}")
    (chrome / "ShaderCache").mkdir()                                   # প্রোফাইল নয় — বাদ
    (tmp_path / "Mozilla" / "Firefox" / "Profiles" / "abc.default" / "cache2").mkdir(parents=True)
    (tmp_path / "D3DSCache").mkdir()

    browser = cs.category_roots("browser_cache")
    assert {p.parent.name for p in browser} == {"Default", "Profile 1", "abc.default"}
    assert all(p.is_dir() for p in browser)                            # না-থাকা ফোল্ডার বাদ
    assert cs.category_roots("shader_cache") == [tmp_path / "D3DSCache"]
    assert cs.category_roots("error_reports") == []
    assert cs.category_roots("unknown") == []


# ---------------- RAM ----------------
@windows_only
def test_trim_memory_only_touches_given_processes(monkeypatch):
    """শুধু নিজের চালানো একটি প্রোগ্রামে — বাকি কম্পিউটারের প্রোগ্রাম টেস্টে ছোঁয়া হয় না।"""
    child = subprocess.Popen([sys.executable, "-c",
                              "import time; b = bytearray(80 * 1024 * 1024); b[::4096] = b'x' * len(b[::4096]); time.sleep(30)"])
    try:
        proc = psutil.Process(child.pid)
        deadline = time.time() + 15
        while proc.memory_info().rss < 60 * 1024 ** 2 and time.time() < deadline:
            time.sleep(0.1)
        before = proc.memory_info().rss
        monkeypatch.setattr(cs.psutil, "pids", lambda: [0, 4, os.getpid(), child.pid])
        count, freed = cs.trim_memory(settle_s=0)
        assert count == 1 and freed >= 0
        assert proc.memory_info().rss < before / 2
    finally:
        child.kill()
        child.wait()


def test_memory_status_is_consistent():
    m = cs.memory_status()
    assert m["total"] > 0 and 0 <= m["percent"] <= 100
    assert m["used"] + m["available"] == m["total"]


# ---------------- Controller ----------------
def wait_until(cond, timeout=5.0):
    end = time.time() + timeout
    while not cond() and time.time() < end:
        QCoreApplication.processEvents()
        time.sleep(0.01)
    assert cond()


@pytest.fixture
def cleaner(qapp, tmp_path, monkeypatch):
    from app.controllers import cleaner_controller as cc
    sizes = {"temp": 3000, "recycle_bin": 0, "browser_cache": 5000, "error_reports": 100, "shader_cache": 0}
    cleaned = []

    def fake_clean(key):
        cleaned.append(key)
        freed, sizes[key] = sizes[key], 0
        return cs.CleanResult(files=1 if freed else 0, freed=freed, skipped=1 if key == "temp" else 0)

    monkeypatch.setattr(cc.cs, "scan", lambda k: cs.ScanResult(files=1 if sizes[k] else 0, size=sizes[k]))
    monkeypatch.setattr(cc.cs, "clean", fake_clean)
    monkeypatch.setattr(cc.cs, "trim_memory", lambda: (7, 300 * 1024 ** 2))
    db = Database(tmp_path / "c.db")
    run_migrations(db)
    settings = SettingsService(db)
    ctrl = cc.CleanerController(settings)
    msgs = []
    ctrl.notify.connect(lambda key, args: msgs.append((key, list(args))))
    return ctrl, settings, cleaned, msgs


def test_controller_scan_select_and_clean(cleaner):
    ctrl, settings, cleaned, msgs = cleaner
    assert not ctrl.scanned and all(c["selected"] for c in ctrl.categories)
    ctrl.ensureScanned()
    wait_until(lambda: ctrl.scanned and not ctrl.scanning)
    assert ctrl.foundSizeText == "8 KB" and ctrl.selectedSize == 8100

    ctrl.setSelected("browser_cache", False)
    assert ctrl.selectedSize == 3100
    assert settings.get("cleaner_selected") == ["temp", "recycle_bin", "error_reports", "shader_cache"]

    ctrl.clean()
    wait_until(lambda: not ctrl.cleaning and not ctrl.scanning and ("cl_n_cleaned", ["3 KB"]) in msgs)
    assert "browser_cache" not in cleaned                               # নির্বাচিত নয় → ছোঁয়া হয়নি
    assert ("cl_n_skipped", [1]) in msgs
    assert settings.get("cleaner_total_freed") == 3100 and ctrl.lastCleanAt
    assert {c["key"]: c["size"] for c in ctrl.categories}["browser_cache"] == 5000   # আবার স্ক্যান


def test_controller_nothing_selected_and_memory(cleaner):
    ctrl, settings, cleaned, msgs = cleaner
    for key in cs.CATEGORIES:
        ctrl.setSelected(key, False)
    ctrl.clean()
    assert msgs[-1] == ("cl_n_none_selected", []) and cleaned == []

    ctrl.cleanMemory()
    wait_until(lambda: not ctrl.memBusy)
    assert msgs[-1] == ("cl_n_mem_done", ["300 MB", 7]) and ctrl.memLastText == "300 MB"


def test_controller_survives_worker_error(cleaner, monkeypatch):
    ctrl, settings, cleaned, msgs = cleaner
    from app.controllers import cleaner_controller as cc

    def boom():
        raise OSError("ভাঙা")
    monkeypatch.setattr(cc.cs, "trim_memory", boom)
    ctrl.cleanMemory()
    wait_until(lambda: not ctrl.memBusy)
    assert msgs[-1] == ("cl_err_failed", [])

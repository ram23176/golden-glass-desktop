"""Folder Color Manager-এর টেস্ট।
আসল Windows API ব্যবহার হয়, কিন্তু শুধু pytest-এর অস্থায়ী (tmp) ফোল্ডারে — আপনার কোনো ফোল্ডার ছোঁয়া হয় না।"""

import struct
import sys

import pytest
from PySide6.QtGui import QColor, QImage, QImageReader

from app.database.connection import Database
from app.database.migrations import run_migrations
from app.services import windows_folder as wf
from app.services.folder_color_service import ICON_PREFIX, FolderColorService
from app.services.folder_icon_renderer import (
    FOLDER_COLORS, ICO_SIZES, folder_ico_bytes, image_ico_bytes, normalize_hex, render_folder,
)

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="শুধু Windows")


@pytest.fixture
def svc(qapp):
    db = Database(":memory:")
    run_migrations(db)
    return FolderColorService(db)


def explorer_color(folder):
    """Explorer এখন ফোল্ডারটির যে আইকন দেখাচ্ছে, তার সামনের অংশের রং।"""
    img = wf.shell_icon_image(folder, 96)
    assert not img.isNull()
    return img.pixelColor(48, 70)


def close_to(c: QColor, hex_color: str, tol=60):
    t = QColor(hex_color)
    return abs(c.red() - t.red()) + abs(c.green() - t.green()) + abs(c.blue() - t.blue()) < tol


# ---------------- আইকন তৈরি ----------------
def test_ico_contains_all_sizes_and_is_readable(qapp, tmp_path):
    data = folder_ico_bytes("#3B82F6")
    reserved, kind, count = struct.unpack("<HHH", data[:6])
    assert (reserved, kind, count) == (0, 1, len(ICO_SIZES))
    path = tmp_path / "x.ico"
    path.write_bytes(data)
    reader = QImageReader(str(path))
    sizes = []
    while True:
        img = reader.read()
        if img.isNull():
            break
        sizes.append(img.width())
        # সোজা আছে কি না: উপরের মাঝখান স্বচ্ছ, নিচের মাঝখান রঙিন
        assert img.pixelColor(img.width() // 2, 0).alpha() == 0
        assert img.pixelColor(img.width() // 2, int(img.height() * 0.8)).alpha() == 255
        if not reader.jumpToNextImage():
            break
    assert sorted(sizes) == sorted(ICO_SIZES)


def test_render_uses_requested_color(qapp):
    img = render_folder("#EF4444", 128)
    c = img.pixelColor(64, 100)
    assert c.red() > 200 and c.green() < 120 and c.blue() < 120


def test_custom_image_icon(qapp, tmp_path):
    src = tmp_path / "logo.png"
    img = QImage(300, 150, QImage.Format.Format_ARGB32)
    img.fill(QColor("#00AA00"))
    img.save(str(src))
    assert image_ico_bytes(src) is not None
    bad = tmp_path / "bad.png"
    bad.write_bytes(b"not an image")
    assert image_ico_bytes(bad) is None


def test_normalize_hex():
    assert normalize_hex("#ffb800") == "#FFB800"
    assert normalize_hex("not-a-color") is None
    assert len(FOLDER_COLORS) == 10


# ---------------- কোন ফোল্ডারে হাত দেওয়া যাবে না ----------------
@windows_only
def test_blocked_folders(tmp_path):
    import os
    assert wf.blocked_reason(tmp_path / "nope") == "fc_err_not_folder"
    assert wf.blocked_reason(tmp_path.anchor and type(tmp_path)(tmp_path.anchor)) == "fc_err_drive_root"
    assert wf.blocked_reason(type(tmp_path)(os.environ["SystemRoot"])) == "fc_err_system"
    assert wf.blocked_reason(tmp_path) is None


# ---------------- প্রয়োগ ও Restore (আসল Windows API) ----------------
@windows_only
def test_apply_and_restore_plain_folder(svc, tmp_path):
    folder = tmp_path / "আমার ফোল্ডার"
    folder.mkdir()
    attrs_before = wf.get_attributes(folder)

    assert svc.apply(folder, "blue", folder_ico_bytes("#3B82F6"), "#3B82F6") is None
    icons = list(folder.glob(f"{ICON_PREFIX}*.ico"))
    assert len(icons) == 1
    assert wf.get_attributes(icons[0]) & wf.FILE_ATTRIBUTE_HIDDEN
    assert wf.read_folder_icon(folder)[0] == icons[0].name          # আপেক্ষিক পাথ
    assert close_to(explorer_color(folder), "#3B82F6", tol=120)

    # রং বদলালে পুরনো .ico মুছে নতুন নামে নতুন ফাইল
    assert svc.apply(folder, "red", folder_ico_bytes("#EF4444"), "#EF4444") is None
    icons2 = list(folder.glob(f"{ICON_PREFIX}*.ico"))
    assert len(icons2) == 1 and icons2[0].name != icons[0].name
    assert svc.get(folder)["color_key"] == "red"

    assert svc.restore(folder) is None
    assert list(folder.iterdir()) == []                              # desktop.ini সহ সব পরিষ্কার
    assert wf.get_attributes(folder) == attrs_before
    assert svc.get(folder) is None
    assert [h["action"] for h in svc.history()] == ["restore", "apply", "apply"]


@windows_only
def test_existing_desktop_ini_is_preserved(svc, tmp_path):
    """আগে থেকে desktop.ini ও অন্য আইকন থাকলে Restore-এর পর হুবহু ফিরে আসে।"""
    folder = tmp_path / "Special"
    folder.mkdir()
    own_icon = folder / "mine.ico"
    own_icon.write_bytes(folder_ico_bytes("#22C55E"))
    wf.write_folder_icon(folder, "mine.ico", 0)
    ini = folder / "desktop.ini"
    wf.set_attributes(ini, wf.FILE_ATTRIBUTE_NORMAL)
    ini.write_text(ini.read_text(encoding="mbcs") + "LocalizedResourceName=My Special\n", encoding="mbcs")

    assert svc.apply(folder, "purple", folder_ico_bytes("#9B5CFF"), "#9B5CFF") is None
    assert "LocalizedResourceName=My Special" in ini.read_text(encoding="mbcs")
    assert svc.restore(folder) is None
    assert wf.read_folder_icon(folder)[0] == "mine.ico"
    assert "LocalizedResourceName=My Special" in ini.read_text(encoding="mbcs")
    assert own_icon.exists()


@windows_only
def test_restore_missing_folder_just_clears_record(svc, tmp_path):
    import shutil
    folder = tmp_path / "gone"
    folder.mkdir()
    svc.apply(folder, "green", folder_ico_bytes("#22C55E"), "#22C55E")
    shutil.rmtree(folder, onerror=lambda f, p, e: (wf.set_attributes(p, wf.FILE_ATTRIBUTE_NORMAL), f(p)))
    assert svc.list_customized()[0]["exists"] is False
    assert svc.restore(folder) is None
    assert svc.list_customized() == []


@windows_only
def test_restore_all_and_not_customized(svc, tmp_path):
    folders = []
    for i in range(3):
        f = tmp_path / f"f{i}"
        f.mkdir()
        svc.apply(f, "orange", folder_ico_bytes("#FF8C00"), "#FF8C00")
        folders.append(f)
    assert svc.restore_all() == (3, 0)
    assert all(list(f.iterdir()) == [] for f in folders)
    assert svc.restore(folders[0]) == "fc_err_not_customized"


def test_favorites(svc):
    svc.add_favorite("#14b8a6")
    svc.add_favorite("#14B8A6")       # ডুপ্লিকেট হবে না
    svc.add_favorite("#E11D48")
    assert svc.favorites() == ["#14B8A6", "#E11D48"]
    svc.remove_favorite("#14B8A6")
    assert svc.favorites() == ["#E11D48"]


# ---------------- Uninstaller-এর কমান্ড ----------------

@windows_only
def test_cli_restore_all_folders(qapp, tmp_path, monkeypatch):
    """Uninstaller যে `GoldenGlass.exe --restore-all-folders` চালায়, সেটি আসল ডেটাবেস থেকে সব রং ফেরায়।"""
    import main
    from app.core.paths import DATABASE_PATH
    from app.database.connection import open_database

    db, _ = open_database(DATABASE_PATH)
    run_migrations(db)
    svc = FolderColorService(db)
    folders = []
    for i in range(2):
        f = tmp_path / f"uninstall{i}"
        f.mkdir()
        assert svc.apply(f, "gold", folder_ico_bytes("#FFB800"), "#FFB800") is None
        folders.append(f)
    db.close()

    monkeypatch.setattr(sys, "argv", ["main.py", "--restore-all-folders"])
    assert main.main() == 0
    for f in folders:
        assert not list(f.glob(f"{ICON_PREFIX}*.ico"))
        assert not (f / "desktop.ini").exists()

    db, _ = open_database(DATABASE_PATH)
    run_migrations(db)
    assert all(str(f) not in {r["folder_path"] for r in FolderColorService(db).list_customized()} for f in folders)
    db.close()

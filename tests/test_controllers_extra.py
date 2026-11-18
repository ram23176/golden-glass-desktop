"""ছবির provider ও FolderController-এর টেস্ট (সবকিছু pytest-এর অস্থায়ী ফোল্ডারে)।"""

import sys

import pytest
from PySide6.QtCore import QSize
from PySide6.QtGui import QColor, QImage

from app.database.connection import Database
from app.database.migrations import run_migrations
from app.services.settings_service import SettingsService

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="শুধু Windows")


def make_png(path, w=1920, h=1080, color="#336699"):
    path.parent.mkdir(parents=True, exist_ok=True)
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(QColor(color))
    img.save(str(path))
    return path


# ---------------- Thumbnail ----------------
def test_thumbnail_created_cached_and_cleaned(qapp, tmp_path):
    from app.utils.thumbnail_provider import THUMB_WIDTH, ThumbnailProvider
    src = make_png(tmp_path / "big.png", 3840, 2160)
    tp = ThumbnailProvider(tmp_path / "thumbs")
    tp.set_index({7: str(src)})
    img = tp.requestImage("7", QSize(), QSize())
    assert img.width() == THUMB_WIDTH and img.height() == 270            # অনুপাত ঠিক রেখে ছোট
    cached = list((tmp_path / "thumbs").glob("*.jpg"))
    assert len(cached) == 1
    assert tp.requestImage("7", QSize(), QSize()).width() == THUMB_WIDTH  # cache থেকে
    assert tp.requestImage("999", QSize(), QSize()).isNull()             # অজানা id
    assert tp.requestImage("abc", QSize(), QSize()).isNull()
    assert tp.cleanup([]) == 1 and not list((tmp_path / "thumbs").glob("*.jpg"))


def test_wallpaper_provider_scales_and_handles_missing(qapp, tmp_path):
    from app.utils.image_provider import WallpaperImageProvider
    src = make_png(tmp_path / "wp.png", 3840, 2160)
    img = WallpaperImageProvider(lambda: src).requestImage("current/1", QSize(), QSize(1280, 720))
    assert img.width() == 1280 and img.height() == 720
    assert WallpaperImageProvider(lambda: None).requestImage("current/1", QSize(), QSize()).isNull()


def test_folder_and_drive_icon_providers(qapp):
    from app.utils.folder_icon_provider import DriveIconProvider, FolderIconProvider, decode_path, encode_path
    assert FolderIconProvider().requestImage("ef4444", QSize(), QSize(64, 64)).width() == 64
    assert FolderIconProvider().requestImage("nothex", QSize(), QSize(32, 32)).width() == 32
    assert DriveIconProvider().requestImage("22c55e/usb", QSize(), QSize(48, 48)).width() == 48
    p = "D:\\আমার ফোল্ডার\\x"
    assert decode_path(encode_path(p)) == p


# ---------------- FolderController ----------------
@pytest.fixture
def fctrl(qapp, tmp_path):
    from app.controllers.app_controller import AppController
    from app.controllers.folder_controller import FolderController
    from app.services.folder_color_service import FolderColorService
    db = Database(tmp_path / "f.db")
    run_migrations(db)
    settings = SettingsService(db)
    ctrl = FolderController(FolderColorService(db), settings, AppController(settings))
    msgs = []
    ctrl.notify.connect(lambda key, args: msgs.append(key))
    return ctrl, msgs


@windows_only
def test_folder_controller_flow(fctrl, tmp_path):
    ctrl, msgs = fctrl
    a, b = tmp_path / "A", tmp_path / "B ফোল্ডার"
    a.mkdir()
    b.mkdir()
    ctrl.addFolders([str(a), "file:///" + str(b).replace("\\", "/"), str(a), "C:\\", str(tmp_path / "missing")])
    assert ctrl.selectedCount == 2                                       # ডুপ্লিকেট, C:\ ও নেই-ফোল্ডার বাদ
    assert {"fc_err_drive_root", "fc_err_not_folder"} <= set(msgs)

    ctrl.applyColor("purple", "#9B5CFF")
    assert ctrl.selectedCustomizedCount == 2 and len(ctrl.customized) == 2
    assert all(e["colorKey"] == "purple" for e in ctrl.selected)

    ctrl.applyColor("whatever", "#123ABC")                             # অজানা key → custom
    assert {e["colorKey"] for e in ctrl.customized} == {"custom"}

    ctrl.addFavorite("#123abc")
    assert ctrl.favorites == ["#123ABC"]
    ctrl.removeFavorite("#123ABC")
    assert ctrl.favorites == []

    ctrl.restoreSelected()
    assert ctrl.selectedCustomizedCount == 0 and ctrl.customized == []
    assert list(a.iterdir()) == [] and list(b.iterdir()) == []
    assert [h["action"] for h in ctrl.history][:2] == ["restore", "restore"]

    ctrl.removeFolder(str(a.resolve()))
    ctrl.clearSelection()
    assert ctrl.selectedCount == 0


@windows_only
def test_folder_controller_custom_image_and_errors(fctrl, tmp_path):
    ctrl, msgs = fctrl
    ctrl.applyColor("golden", "#FFB800")
    assert msgs[-1] == "fc_n_none_selected"                            # কিছু নির্বাচিত নেই
    folder = tmp_path / "Img"
    folder.mkdir()
    ctrl.addFolders([str(folder)])
    logo = make_png(tmp_path / "logo.png", 300, 300, "#22C55E")
    ctrl.applyImage(str(logo))
    assert ctrl.customized[0]["colorKey"] == "image"
    (tmp_path / "bad.png").write_bytes(b"nope")
    ctrl.applyImage(str(tmp_path / "bad.png"))
    assert msgs[-1] == "fc_err_image"
    ctrl.restoreAll()
    assert ctrl.customized == []

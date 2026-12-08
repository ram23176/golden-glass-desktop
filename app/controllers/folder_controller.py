"""FolderController — QML-এ 'Folders' নামে পাওয়া যায়।

- ফোল্ডার নির্বাচন (একাধিক; Folder Dialog বা Drag & Drop)
- রং প্রয়োগ: প্রিসেট / কাস্টম রং / নিজের ছবি
- Restore: নির্বাচিত, একটি, বা সব
- রং করা ফোল্ডারের তালিকা, ইতিহাস, প্রিয় রং
- Explorer Right-click মেনু চালু/বন্ধ
"""

import logging
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from app.controllers.app_controller import AppController
from app.core import paths
from app.services import shell_integration
from app.services.folder_color_service import FolderColorService, normalize
from app.services.folder_icon_renderer import (
    COLOR_HEX, FOLDER_COLORS, folder_ico_bytes, image_ico_bytes, normalize_hex,
)
from app.services.settings_service import SettingsService
from app.services.windows_folder import blocked_reason
from app.utils.folder_icon_provider import encode_path

log = logging.getLogger(__name__)


def _to_path(item) -> str | None:
    if isinstance(item, QUrl):
        return item.toLocalFile() or None
    text = str(item)
    if text.startswith("file:"):
        return QUrl(text).toLocalFile() or None
    return text or None


class FolderController(QObject):
    selectionChanged = Signal()
    customizedChanged = Signal()
    favoritesChanged = Signal()
    contextMenuChanged = Signal()
    notify = Signal(str, "QVariantList")

    def __init__(self, service: FolderColorService, settings: SettingsService,
                 app_ctrl: AppController, parent: QObject | None = None):
        super().__init__(parent)
        self._svc = service
        self._settings = settings
        self._app = app_ctrl
        self._selected: list[str] = []
        self._version = 0                     # Explorer আইকনের ছবি নতুন করে পড়ার জন্য
        self._menu_enabled = shell_integration.is_registered()
        if self._menu_enabled:
            try:                                  # মেনু অন্য প্রোগ্রাম/পুরনো পাথের দিকে থাকলে ঠিক করা
                shell_integration.refresh(app_ctrl.strings)
            except OSError as exc:
                log.warning("Right-click মেনু হালনাগাদ ব্যর্থ: %s", exc)
        if bool(settings.get("folder_context_menu")) != self._menu_enabled:
            settings.set("folder_context_menu", self._menu_enabled)
        app_ctrl.languageChanged.connect(self._on_language_changed)

    # ================= সহায়ক =================
    def _icon_url(self, path: str) -> str:
        return f"image://shellicon/{encode_path(path)}/{self._version}"

    def _entry(self, path: str, record: dict | None) -> dict:
        p = Path(path)
        return {
            "path": path,
            "name": p.name or path,
            "parent": str(p.parent),
            "exists": p.is_dir(),
            "customized": record is not None,
            "colorKey": record["color_key"] if record else "",
            "colorHex": (record["color_hex"] or "") if record else "",
            "appliedAt": record["applied_at"] if record else "",
            "iconUrl": self._icon_url(path),
        }

    def _changed(self) -> None:
        self._version += 1
        self.selectionChanged.emit()
        self.customizedChanged.emit()

    # ================= Property =================
    @Property("QVariantList", constant=True)
    def palette(self):
        return [{"key": k, "hex": h} for k, h in FOLDER_COLORS]

    @Property("QVariantList", notify=selectionChanged)
    def selected(self):
        return [self._entry(p, self._svc.get(p)) for p in self._selected]

    @Property(int, notify=selectionChanged)
    def selectedCount(self):
        return len(self._selected)

    @Property(int, notify=selectionChanged)
    def selectedCustomizedCount(self):
        return sum(1 for p in self._selected if self._svc.get(p))

    @Property("QVariantList", notify=customizedChanged)
    def customized(self):
        return [self._entry(r["folder_path"], r) for r in self._svc.list_customized()]

    @Property("QVariantList", notify=customizedChanged)
    def history(self):
        return [
            {"name": Path(h["folder_path"]).name or h["folder_path"], "path": h["folder_path"],
             "action": h["action"], "colorKey": h["color_key"] or "", "colorHex": h["color_hex"] or "",
             "at": h["at"]}
            for h in self._svc.history(20)
        ]

    @Property("QVariantList", notify=favoritesChanged)
    def favorites(self):
        return self._svc.favorites()

    @Property(bool, constant=True)
    def contextMenuSupported(self):
        return shell_integration.IS_WINDOWS

    @Property(bool, notify=contextMenuChanged)
    def contextMenuEnabled(self):
        return self._menu_enabled

    # ================= নির্বাচন =================
    @Slot("QVariantList")
    def addFolders(self, items):
        added = 0
        for item in items:
            path = _to_path(item)
            if not path:
                continue
            reason = blocked_reason(Path(path))
            if reason:
                self.notify.emit(reason, [Path(path).name or path])
                continue
            norm = normalize(path)
            if norm.lower() not in (p.lower() for p in self._selected):
                self._selected.append(norm)
                added += 1
        if added:
            self.selectionChanged.emit()

    @Slot(str)
    def removeFolder(self, path: str):
        self._selected = [p for p in self._selected if p.lower() != path.lower()]
        self.selectionChanged.emit()

    @Slot()
    def clearSelection(self):
        self._selected = []
        self.selectionChanged.emit()

    @Slot(str)
    def openFolder(self, path: str):
        if Path(path).is_dir():
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    @Slot()
    def refresh(self):
        self._changed()

    # ================= রং প্রয়োগ =================
    def _apply_all(self, key: str, ico: bytes, hex_color: str | None) -> None:
        if not self._selected:
            self.notify.emit("fc_n_none_selected", [])
            return
        ok, errors = 0, []
        for path in self._selected:
            err = self._svc.apply(path, key, ico, hex_color)
            if err is None:
                ok += 1
            else:
                errors.append((path, err))
        self._changed()
        if errors:
            path, err = errors[0]
            self.notify.emit(err, [Path(path).name])
        if ok:
            self.notify.emit("fc_n_applied", [ok])

    @Slot(str, str)
    def applyColor(self, key: str, hex_color: str):
        hex_color = normalize_hex(hex_color or COLOR_HEX.get(key, "")) or "#FFB800"
        if key not in COLOR_HEX:
            key = "custom"
        self._apply_all(key, folder_ico_bytes(hex_color), hex_color)

    @Slot("QVariant")
    def applyImage(self, url):
        path = _to_path(url)
        ico = image_ico_bytes(Path(path)) if path else None
        if ico is None:
            self.notify.emit("fc_err_image", [])
            return
        self._apply_all("image", ico, None)

    # ================= Restore =================
    @Slot()
    def restoreSelected(self):
        targets = [p for p in self._selected if self._svc.get(p)]
        if not targets:
            self.notify.emit("fc_err_not_customized", [])
            return
        ok = sum(1 for p in targets if self._svc.restore(p) is None)
        self._changed()
        self.notify.emit("fc_n_restored", [ok])

    @Slot(str)
    def restoreFolder(self, path: str):
        err = self._svc.restore(path)
        self._changed()
        self.notify.emit(err or "fc_n_restored", [1] if err is None else [Path(path).name])

    @Slot()
    def restoreAll(self):
        ok, failed = self._svc.restore_all()
        self._changed()
        self.notify.emit("fc_n_restored", [ok])
        if failed:
            self.notify.emit("fc_err_restore_some", [failed])

    # ================= প্রিয় রং =================
    @Slot(str)
    def addFavorite(self, hex_color: str):
        hex_color = normalize_hex(hex_color)
        if hex_color:
            self._svc.add_favorite(hex_color)
            self.favoritesChanged.emit()

    @Slot(str)
    def removeFavorite(self, hex_color: str):
        self._svc.remove_favorite(hex_color)
        self.favoritesChanged.emit()

    # ================= Explorer মেনু =================
    @Slot(bool)
    def setContextMenuEnabled(self, enabled: bool):
        try:
            if enabled:
                shell_integration.register(self._app.strings)
            else:
                shell_integration.unregister()
        except OSError as exc:
            log.warning("Right-click মেনু পরিবর্তন ব্যর্থ: %s", exc)
            self.notify.emit("fc_err_menu", [])
        self._menu_enabled = shell_integration.is_registered()
        self._settings.set("folder_context_menu", self._menu_enabled)
        self.contextMenuChanged.emit()
        if enabled and self._menu_enabled:
            self.notify.emit("fc_n_menu_on", [])

    def _on_language_changed(self) -> None:
        if self._menu_enabled and not paths.SANDBOX:     # মেনুর লেখা নতুন ভাষায়
            try:
                shell_integration.register(self._app.strings)
            except OSError as exc:
                log.warning("মেনুর ভাষা আপডেট ব্যর্থ: %s", exc)

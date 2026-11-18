"""WidgetController — QML-এ 'Widgets' নামে পাওয়া যায়।

ঘড়ি, সিস্টেম মনিটর ও শর্টকাট উইজেটের সেটিংস, জায়গা সংরক্ষণ, শর্টকাট যোগ/বাদ ও চালু করা।
উইজেটগুলো আলাদা স্বচ্ছ উইন্ডো (ui/qml/DesktopWidgets.qml)।
"""

import logging
from pathlib import Path

from PySide6.QtCore import Property, QObject, QRect, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices, QGuiApplication

from app.controllers.app_controller import AppController
from app.controllers.system_monitor import SystemMonitor
from app.services import widget_service as ws
from app.services.folder_icon_renderer import normalize_hex
from app.utils.folder_icon_provider import encode_path

log = logging.getLogger(__name__)


def _to_path(item) -> str | None:
    if isinstance(item, QUrl):
        return item.toLocalFile() or None
    text = str(item)
    if text.startswith("file:"):
        return QUrl(text).toLocalFile() or None
    return text or None


class WidgetController(QObject):
    configChanged = Signal()
    shortcutsChanged = Signal()
    geometryReset = Signal(str)           # উইজেট উইন্ডোকে নতুন জায়গায় সরাতে বলা
    settingsRequested = Signal(str)       # উইজেটের ⚙ বাটন → মূল অ্যাপের উইজেট পেজ
    notify = Signal(str, "QVariantList")

    def __init__(self, service: ws.WidgetService, monitor: SystemMonitor, app_ctrl: AppController,
                 parent: QObject | None = None):
        super().__init__(parent)
        self._svc = service
        self._monitor = monitor
        self._app = app_ctrl
        self._presets = ws.detect_presets()
        for wid in ws.WIDGET_IDS:
            self._ensure_on_screen(wid)
        self._sync_monitor()

    # ================= জায়গা =================
    @staticmethod
    def _screens() -> list[QRect]:
        app = QGuiApplication.instance()
        return [s.availableGeometry() for s in app.screens()] if app else []

    def _default_position(self, widget_id: str, width: int, height: int) -> tuple[int, int]:
        """প্রধান স্ক্রিনের ডানদিকে ওপর থেকে নিচে সাজানো।"""
        screens = self._screens()
        area = screens[0] if screens else QRect(0, 0, 1920, 1080)
        if QGuiApplication.instance() and QGuiApplication.primaryScreen():
            area = QGuiApplication.primaryScreen().availableGeometry()
        y = area.top() + 30
        for wid in ws.WIDGET_IDS:
            if wid == widget_id:
                break
            y += ws.DEFAULTS[wid]["size"][1] + 16
        return area.right() - width - 30, min(y, area.bottom() - height - 20)

    def _ensure_on_screen(self, widget_id: str) -> None:
        """সংরক্ষিত জায়গা কোনো স্ক্রিনে না পড়লে (যেমন দ্বিতীয় মনিটর খুলে ফেলা হয়েছে) ডিফল্টে আনা।"""
        cfg = self._svc.config(widget_id)
        rect = QRect(cfg["x"] or 0, cfg["y"] or 0, cfg["width"], cfg["height"])
        visible = cfg["x"] is not None and any(s.intersected(rect).width() >= 60 and s.intersected(rect).height() >= 40
                                               for s in self._screens())
        if not visible:
            x, y = self._default_position(widget_id, cfg["width"], cfg["height"])
            self._svc.update(widget_id, x=x, y=y)

    def _sync_monitor(self) -> None:
        self._monitor.setWidgetActive(self._svc.config("system")["enabled"])

    # ================= Property =================
    @Property("QVariantMap", notify=configChanged)
    def config(self):
        return {wid: self._svc.config(wid) for wid in ws.WIDGET_IDS}

    @Property("QVariantList", notify=shortcutsChanged)
    def shortcuts(self):
        result = []
        for s in self._svc.shortcuts():
            target = s["target"]
            uri = ws.is_uri(target)
            result.append({
                "id": s["id"],
                "name": self._app.strings.get(f"sc_{s['preset']}", s["name"]) if s["preset"] else s["name"],
                "target": target,
                "isUri": uri,
                "exists": uri or Path(target).exists(),
                "iconUrl": "" if uri else f"image://shellicon/{encode_path(target)}/0",
            })
        return result

    @Property("QVariantList", notify=shortcutsChanged)
    def presets(self):
        added = {s["preset"] for s in self._svc.shortcuts() if s["preset"]}
        return [
            {"key": p["key"], "name": self._app.strings.get(f"sc_{p['key']}", p["key"]),
             "isUri": ws.is_uri(p["target"]),
             "iconUrl": "" if ws.is_uri(p["target"]) else f"image://shellicon/{encode_path(p['target'])}/0"}
            for p in self._presets if p["key"] not in added
        ]

    @Property(int, constant=True)
    def maxShortcuts(self):
        return ws.MAX_SHORTCUTS

    # ================= সেটিংস =================
    @Slot(str, bool)
    def setEnabled(self, widget_id: str, enabled: bool):
        if widget_id not in ws.WIDGET_IDS:
            return
        if enabled:
            self._ensure_on_screen(widget_id)
        self._svc.update(widget_id, enabled=enabled)
        if widget_id == "system":
            self._sync_monitor()
        self.configChanged.emit()

    @Slot(str, str, "QVariant")
    def setValue(self, widget_id: str, key: str, value):
        """সাধারণ সেটিং: opacity, alwaysOnTop, locked, color।"""
        if widget_id not in ws.WIDGET_IDS:
            return
        if key == "color":
            value = (normalize_hex(value) or "") if value else ""
        elif key in ("alwaysOnTop", "locked"):
            value = bool(value)
        elif key == "opacity":
            value = float(value)
        else:
            return
        self._svc.update(widget_id, **{key: value})
        self.configChanged.emit()

    @Slot(str, str, bool)
    def setOption(self, widget_id: str, key: str, value: bool):
        self._svc.set_option(widget_id, key, value)
        self.configChanged.emit()

    @Slot(str, int, int, int, int)
    def saveGeometry(self, widget_id: str, x: int, y: int, width: int, height: int):
        """উইজেট সরালে/আকার বদলালে (QML থেকে একটু দেরি করে ডাকা হয়)। configChanged পাঠানো হয় না —
        তাতে উইন্ডোর নিজের জায়গা নিয়ে টানাটানি হয় না।"""
        if widget_id in ws.WIDGET_IDS:
            self._svc.update(widget_id, x=x, y=y, width=width, height=height)

    @Slot(str)
    def resetPosition(self, widget_id: str):
        if widget_id not in ws.WIDGET_IDS:
            return
        w, h = ws.DEFAULTS[widget_id]["size"]
        x, y = self._default_position(widget_id, w, h)
        self._svc.update(widget_id, x=x, y=y, width=w, height=h)
        self.configChanged.emit()
        self.geometryReset.emit(widget_id)

    @Slot(str)
    def openSettings(self, widget_id: str):
        self.settingsRequested.emit(widget_id)

    # ================= শর্টকাট =================
    @Slot(str)
    def addPreset(self, key: str):
        preset = next((p for p in self._presets if p["key"] == key), None)
        if preset is None:
            return
        name = self._app.strings.get(f"sc_{key}", key)
        if self._svc.add_shortcut(name, preset["target"], key) is None:
            self.notify.emit("sc_err_full", [ws.MAX_SHORTCUTS])
        self.shortcutsChanged.emit()

    @Slot("QVariant")
    def addCustom(self, url):
        path = _to_path(url)
        if not path or not Path(path).exists():
            return
        p = Path(path)
        if self._svc.add_shortcut(p.stem if p.is_file() else (p.name or path), str(p)) is None:
            self.notify.emit("sc_err_full_or_dup", [ws.MAX_SHORTCUTS])
        else:
            self.notify.emit("sc_n_added", [p.stem or path])
        self.shortcutsChanged.emit()

    @Slot(int)
    def removeShortcut(self, shortcut_id: int):
        self._svc.remove_shortcut(shortcut_id)
        self.shortcutsChanged.emit()

    @Slot(int)
    def launch(self, shortcut_id: int):
        s = self._svc.get_shortcut(shortcut_id)
        if s is None:
            return
        if ws.is_uri(s["target"]):
            ok = QDesktopServices.openUrl(QUrl(s["target"]))
            err = None if ok else "sc_err_launch"
        else:
            err = ws.launch(s["target"])
        if err:
            self.notify.emit(err, [s["name"]])
        else:
            log.info("শর্টকাট চালু: %s", s["target"])
